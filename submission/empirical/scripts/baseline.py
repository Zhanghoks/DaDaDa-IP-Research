"""Read-only digest verification, explicit snapshot creation, and portable comparison."""
import hashlib
import re
from pathlib import Path

import numpy as np
import pandas as pd

from paths import EMPIRICAL, RESULTS, RESULT_FILES, SUBMISSION

MANIFEST = EMPIRICAL / "results.sha256"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_digests(manifest, root):
    mismatches = []
    recorded = set()
    for line in manifest.read_text().splitlines():
        expected, relative = line.split(maxsplit=1)
        if not re.fullmatch(r"[0-9a-f]{64}", expected) or relative in recorded:
            raise RuntimeError(f"Invalid or duplicate baseline entry: {relative}")
        recorded.add(relative)
        path = root / relative
        if not path.is_file() or digest(path) != expected:
            mismatches.append(relative)
    if manifest.resolve() == MANIFEST.resolve():
        required = {str(path.relative_to(SUBMISSION)) for path in RESULT_FILES.values()}
        if recorded != required:
            raise RuntimeError(f"Incomplete baseline inventory: missing {sorted(required-recorded)}, extra {sorted(recorded-required)}")
    if mismatches:
        raise RuntimeError("Result digest mismatch:\n" + "\n".join(mismatches))


def record_manifest():
    MANIFEST.write_text("".join(
        f"{digest(path)}  {path.relative_to(SUBMISSION)}\n"
        for path in sorted(RESULT_FILES.values())
    ))


def compare_median_solutions(actual, expected):
    """Validate equivalent LP optima and the manuscript's estimand.

    Median regression can have multiple parameter vectors with exactly the
    same absolute-deviation loss. Check each full-rank bootstrap draw against
    the same design and both coefficient vectors, then compare the reported
    RawRecord percentile endpoints. Other parameter-vector differences are
    explicitly logged as diagnostics.
    """
    from patsy import dmatrices

    sample = pd.read_csv(RESULT_FILES["api"], low_memory=False)
    response, design = dmatrices(
        "lnP~RawRecord+Score+Reason+Interval+C(market)+C(task)",
        sample, return_type="dataframe"
    )
    if list(actual.columns) != list(design.columns):
        raise RuntimeError("Median bootstrap model terms do not match its design")
    matrix = design.to_numpy()
    y = response.to_numpy().ravel()
    rng = np.random.default_rng(42)
    draws = []
    for _ in range(999):
        indices = rng.integers(len(y), size=len(y))
        if np.linalg.matrix_rank(matrix[indices]) == matrix.shape[1]:
            draws.append(indices)
    if len(draws) != len(actual) or len(actual) != len(expected):
        raise RuntimeError("Median bootstrap draw alignment cannot be established")
    # The solver reported success on all full-rank draws. If this is no
    # longer true, explicit draw identities must be supplied before comparison.
    left, right = actual.to_numpy(float), expected.to_numpy(float)
    if not np.isfinite(left).all() or not np.isfinite(right).all():
        raise RuntimeError("Nonfinite median bootstrap coefficient")
    differing = np.flatnonzero(~np.isclose(left,right,rtol=1e-6,atol=1e-8).all(axis=1))
    for index in range(len(draws)):
        draw = draws[index]
        loss_left = np.abs(y[draw] - matrix[draw] @ left[index]).sum()
        loss_right = np.abs(y[draw] - matrix[draw] @ right[index]).sum()
        if not np.isclose(loss_left,loss_right,rtol=1e-8,atol=1e-7):
            raise RuntimeError(f"Median bootstrap objective mismatch at draw row {index}")
    q_left = actual.RawRecord.quantile([.025,.975]).to_numpy()
    q_right = expected.RawRecord.quantile([.025,.975]).to_numpy()
    if not np.allclose(q_left,q_right,rtol=1e-6,atol=1e-8):
        raise RuntimeError(f"Median bootstrap RawRecord interval mismatch: {q_left} vs {q_right}")
    print(f"Median bootstrap: {len(draws)} objectives and RawRecord interval match; "
          f"{len(differing)} rows differ in equivalent solution vectors")

def compare_portable(reference):
    """Compare all deterministic data and estimates; diagnose unstable specifications.

    The reference is an independently preserved copy of the committed results.
    Exact hashes remain the default locally. Floating-point differences across
    BLAS/operating systems are permitted only within the declared precision.
    """
    for name, path in RESULT_FILES.items():
        expected = reference / path.relative_to(RESULTS)
        actual = pd.read_csv(path, low_memory=False, keep_default_na=False)
        old = pd.read_csv(expected, low_memory=False, keep_default_na=False)
        if list(actual.columns) != list(old.columns) or len(actual) != len(old):
            raise RuntimeError(f"Shape mismatch: {name}")
        if name == "bootstrap_median":
            compare_median_solutions(actual,old)
            continue
        # Numerically separated Poisson specifications are explicitly diagnostic.
        # Compare their identities and convergence/large-condition diagnostics,
        # rather than demand unstable coefficients to be portable.
        if name == "coefficients":
            bad = actual.model.isin(["platformP", "noMask"])
            if not actual.loc[bad, ["model","term","N","formula"]].equals(old.loc[bad, ["model","term","N","formula"]]):
                raise RuntimeError("Unstable specification metadata mismatch")
            print("Diagnostic-only Poisson rows excluded from numerical portability comparison")
            actual, old = actual.loc[~bad], old.loc[~bad]
        if name == "poisson":
            bad = actual.model.isin(["platformP", "noMask"])
            assert actual.loc[bad,"condition"].astype(float).gt(1e10).all()
            actual, old = actual.loc[~bad], old.loc[~bad]
        for col in actual.columns:
            a, b = actual[col].astype(str), old[col].astype(str)
            if a.equals(b):
                continue
            missing_a, missing_b = a.eq(""), b.eq("")
            if not missing_a.equals(missing_b):
                positions=np.flatnonzero((missing_a!=missing_b).to_numpy())[:5]
                identifiers=actual.iloc[positions][[key for key in ("model","term","id") if key in actual.columns]].to_dict("records")
                raise RuntimeError(f"Missingness mismatch: {name}.{col}, rows {identifiers}")
            a_num = pd.to_numeric(a[~missing_a], errors="coerce")
            b_num = pd.to_numeric(b[~missing_b], errors="coerce")
            if a_num.isna().any() or b_num.isna().any():
                raise RuntimeError(f"Value mismatch: {name}.{col}")
            if not np.allclose(a_num, b_num, rtol=1e-6, atol=1e-8, equal_nan=True):
                error = float(np.max(np.abs(a_num - b_num)))
                difference=~np.isclose(a_num,b_num,rtol=1e-6,atol=1e-8,equal_nan=True)
                sample=a_num.index[difference][:3]
                details=[(str(i),float(a_num.loc[i]),float(b_num.loc[i])) for i in sample]
                raise RuntimeError(f"Numerical portability mismatch: {name}.{col}, max abs diff {error:g}, first differences {details}")
    print("Portable comparison passed for all stable results")
