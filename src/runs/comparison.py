"""Prepare the common input and coordinate method runs."""

import os
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

from src.data.preparation import prepare_input, validate_input
from src.runs import dbscan, hierarchical, kmeans
from src.runs.schemas import ComparisonResult

ROOT = Path(__file__).resolve().parents[2]
REFERENCE_DATE = "2025-08-26"
# k values of the optional profile comparison: k=6 is the most stable
# K-Means solution and k=7 matches the hierarchical group count.
COMPARE_K_VALUES = (6, 7)


def main(
    *,
    date: str | pd.Timestamp | None = None,
    output: str | Path | None = None,
    eps: float = dbscan.EPS,
    min_samples: int = dbscan.MIN_SAMPLES,
    compare: bool = False,
    compare_k: Sequence[int] = COMPARE_K_VALUES,
) -> ComparisonResult:
    """Delegate methods and outputs to their runs using the same input.

    With compare, also validate K-Means for compare_k and export the
    hierarchical/K-Means profile comparison."""
    date = (
        pd.Timestamp(date or os.environ.get("ANALYSIS_DATE") or REFERENCE_DATE)
        .date()
        .isoformat()
    )
    output = Path(output) if output is not None else ROOT / "output"
    stages = 5 if compare else 4
    print(f"Stage 1/{stages}: common preparation (date {date})", flush=True)
    entry = prepare_input(analysis_date=date)
    validate_input(entry)

    print(f"Stage 2/{stages}: hierarchical cases and outputs", flush=True)
    hierarchical_run = hierarchical.run_cases(entry, output)
    print(f"Stage 3/{stages}: K-Means cases and outputs", flush=True)
    kmeans_run = kmeans.run_cases(entry, output)
    print(
        f"Stage 4/{stages}: DBSCAN cases and outputs (eps={eps}, min_samples={min_samples})",
        flush=True,
    )
    dbscan_run = dbscan.run_cases(entry, output, eps=eps, min_samples=min_samples)
    if compare:
        # Imported here: both modules import this one for REFERENCE_DATE.
        from src.runs.kmeans_validation import run_validation
        from src.runs.profile_comparison import export_comparison

        validation = output / "k-means" / "validation"
        print(
            f"Stage 5/5: K-Means validation (k={', '.join(map(str, compare_k))}) "
            "and profile comparison",
            flush=True,
        )
        run_validation(entry, validation, k_values=compare_k)
        export_comparison(
            entry,
            validation,
            output / "comparison",
            reference=hierarchical_run["result"],
            k_values=compare_k,
        )
    print(f"\nPlots saved to: {output.resolve()}")
    return {
        "entry": entry,
        "results": {
            "hierarchical": hierarchical_run["result"],
            "kmeans": kmeans_run["result"],
            "dbscan": dbscan_run["result"],
        },
        "dbscan_cases": dbscan_run["cases"],
    }
