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
