"""Canonical paths for the fixed-version DaDaDa study."""

from pathlib import Path

SUBMISSION = Path(__file__).resolve().parents[2]
EMPIRICAL = SUBMISSION / "empirical"
SCRIPTS = EMPIRICAL / "scripts"
MANUSCRIPT = SUBMISSION / "manuscript"
MARKDOWN = MANUSCRIPT / "markdown"
RESEARCH = SUBMISSION / "research"
DATASET = SUBMISSION.parent / "data" / "source" / "DaDaDa"
FIGURES = EMPIRICAL / "figures"
NOTEBOOKS = EMPIRICAL / "notebooks"
RESULTS = EMPIRICAL / "results"

RESULT_GROUPS = {
    "audit": (
        "hash", "lineage", "audit", "audit_counts", "api_screen", "mismatch", "evidence", "pair_qc", "rights"
    ),
    "samples": (
        "candidates", "pairs", "international", "api", "interaction_sample"
    ),
    "tables": (
        "matrix", "combinations", "descriptives", "frequencies", "api_prices",
        "near", "margins"
    ),
    "models": ("coefficients", "bootstrap", "bootstrap_median"),
    "diagnostics": ("poisson", "support", "leverage", "loo"),
}
RESULT_FILES = {
    name: RESULTS / group / (name + ".csv")
    for group, names in RESULT_GROUPS.items()
    for name in names
}


def result_file(name):
    """Return the unique output path for an empirical CSV."""
    path = RESULT_FILES[name]
    path.parent.mkdir(parents=True, exist_ok=True)
    return path
