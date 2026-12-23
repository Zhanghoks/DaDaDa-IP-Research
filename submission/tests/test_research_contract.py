"""Checks at the published sample and validation interfaces."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "empirical" / "results"


def table(name):
    return pd.read_csv(next(RESULTS.rglob(f"{name}.csv")), low_memory=False)


def test_api_return_evidence_and_exclusion_contract():
    candidates = table("api_screen").set_index("id")
    sample = table("api").set_index("id")
    assert candidates.loc["beijing156", "filter"] == "入样"
    assert candidates.loc["zhejiang62", "filter"] == "入样"
    assert sample.loc["beijing156", "BinaryResult"] == 1
    assert sample.loc["zhejiang62", "BinaryResult"] == 1
    # Listing 18 claims phone-name verification; its response describes a duration.
    assert candidates.loc["beijing18", "filter"] == "任务与响应冲突"
    assert not candidates.filter(like="filter").eq("任务或输出证据未纳入").any().any()
    assert candidates.loc[candidates["filter"] == "入样", "evidence_locator"].notna().all()


def test_dollars_and_unknown_trial_are_separate():
    listings = table("international")
    sample = listings[listings.h3]
    assert sample.trial_state.isin(["confirmed_rule", "not_observed"]).all()
    assert sample.fee_component_count.eq(1).all()
    assert not sample.raw_pricing_type.isin(["USAGE_BASED", "usage_only"]).any()
    assert listings.loc[listings.trial_state == "pending", "trial"].isna().all()


def test_review_evidence_and_public_fields():
    candidates = table("candidates")
    pairs = table("pairs")
    assert candidates.decision.notna().all()
    assert pairs.decision.eq("confirmed_rule").all()
    assert "data_sample" not in table("audit")
    assert "data_sample" not in table("international")
    assert set(table("pair_qc").review_status) == {"awaiting_independent_review"}
    assert table("rights").state.isin(["allowed","prohibited","conditional","unknown"]).all()


def test_validation_does_not_refresh_a_mismatching_baseline(tmp_path):
    import hashlib
    import subprocess
    import sys

    relative = "empirical/results/tables/example.csv"
    target = tmp_path / relative
    target.parent.mkdir(parents=True)
    target.write_text("n\n1\n")
    manifest = tmp_path / "results.sha256"
    manifest.write_text(f"{hashlib.sha256(target.read_bytes()).hexdigest()}  {relative}\n")
    original = manifest.read_bytes()
    target.write_text("n\n2\n")
    command = [sys.executable, str(ROOT / "empirical/scripts/validate.py"),
               "--check-digests", "--baseline", str(manifest), "--root", str(tmp_path)]
    failed = subprocess.run(command, capture_output=True, text=True)
    assert failed.returncode != 0 and relative in failed.stdout + failed.stderr
    assert manifest.read_bytes() == original
    target.write_text("n\n1\n")
    succeeded = subprocess.run(command, capture_output=True)
    assert succeeded.returncode == 0
    assert manifest.read_bytes() == original


def test_input_requirements_are_not_output_limits():
    evidence = table("evidence")
    listing = "databricks" + str(4)
    match = evidence[(evidence.id == listing) & (evidence.code == "GRANULARITY")]
    assert match.decision.eq("input_requirement").any()
    assert table("international").set_index("id").loc[listing, "GRANULARITY"] == 0


def test_disclosure_review_examples():
    evidence = table("evidence")
    review = pd.read_csv(ROOT / "empirical/disclosure_qc.csv")
    for record in review.itertuples():
        hits = evidence[(evidence.id == record.id) & (evidence.code == record.code)]
        assert record.expected_phrase_disposition in set(hits.decision), record.id


def test_identical_api_listing_is_audited_once():
    screen = table("api_screen").set_index("id")
    assert screen.loc["beijing27","filter"] == "重复挂牌"
    assert screen.loc["beijing27","duplicate_of"] == "beijing26"
    assert {"beijing24","beijing26"}.issubset(set(table("api").id))


def test_numerically_degenerate_fixed_effect_variance_is_reported():
    coefficients = table("coefficients")
    degenerate = coefficients[coefficients.inference_status == "variance_degenerate"]
    assert len(degenerate) > 0
    assert degenerate.se.isna().all()
    assert degenerate.p.isna().all()
    main_terms = {"H1share": "share", "H2": "same", "H3": "trial", "H4": "RawRecord"}
    for model, term in main_terms.items():
        main = coefficients[(coefficients.model == model) & (coefficients.term == term)]
        assert main.inference_status.eq("estimated").all()
        assert main.se.notna().all()


def test_median_portability_validation_detects_incorrect_objective():
    import sys
    import pytest

    sys.path.insert(0, str(ROOT / "empirical/scripts"))
    from baseline import compare_median_solutions

    reference = table("bootstrap_median")
    compare_median_solutions(reference.copy(), reference)
    erroneous = reference.copy()
    erroneous.loc[0, "Intercept"] += 100
    with pytest.raises(RuntimeError, match="objective mismatch"):
        compare_median_solutions(erroneous, reference)
