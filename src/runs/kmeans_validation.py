"""Report-oriented K-Means validation on unchanged original features.

Run with python -m src.runs.kmeans_validation. Initialization experiments use
one common budget; subsamples retain the full-population standardization.
"""

import argparse
import json
import shutil
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from scipy.optimize import linear_sum_assignment
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score

from src.data.constants import Columns
from src.data.preparation import prepare_input
from src.data.schemas import ClusteringInput
from src.methods.kmeans import PARAMETERS
from src.runs.comparison import REFERENCE_DATE

# Validated k values: k=6 is the most stable solution, k=7 matches the
# hierarchical group count and k=8 is a stability contrast.
VALIDATION_K_VALUES = (6, 7, 8)
from src.runs.kmeans_experiments import SEEDS, explore
from src.runs.schemas import KMeansExploration


def align_labels(
    reference: NDArray[np.integer], labels: NDArray[np.integer]
) -> NDArray[np.int64]:
    """Match positive labels by global overlap; allow missing sampled groups.

    Unmatched destinations receive negative labels, so they cannot be mistaken
    for any positive reference group. This matching is only within the same k,
    never between hierarchical and K-Means partitions.
    """
    if reference.ndim != 1 or labels.shape != reference.shape or not len(reference):
        raise ValueError("Labels must be nonempty aligned vectors.")
    if (reference <= 0).any() or (labels <= 0).any():
        raise ValueError("Input labels must be positive.")
    table = pd.crosstab(reference, labels)
    rows, columns = linear_sum_assignment(-table.to_numpy())
    mapping = {
        int(table.columns[j]): int(table.index[i]) for i, j in zip(rows, columns)
    }
    return np.array(
        [mapping.get(int(label), -int(label)) for label in labels], dtype=np.int64
    )


def compare_fragments(
    hierarchical: NDArray[np.integer],
    reference: NDArray[np.integer],
    labels: NDArray[np.integer],
) -> pd.DataFrame:
    """Compare intersections on the same observed students after global matching.

    Absent reference intersections have undefined retention; they are not
    counted as perfect agreement. Jaccard is also undefined for empty unions.
    """
    if hierarchical.shape != reference.shape or hierarchical.ndim != 1:
        raise ValueError("Hierarchical labels must align with the reference.")
    aligned = align_labels(reference, labels)
    records = []
    for origin in np.unique(hierarchical):
        for destination in np.unique(reference):
            a = (hierarchical == origin) & (reference == destination)
            b = (hierarchical == origin) & (aligned == destination)
            intersection = int((a & b).sum())
            union = int((a | b).sum())
            count = int(a.sum())
            records.append(
                (
                    int(origin),
                    int(destination),
                    count,
                    int(b.sum()),
                    intersection,
                    intersection / count if count else np.nan,
                    intersection / union if union else np.nan,
                )
            )
    return pd.DataFrame(
        records,
        columns=[
            "hierarchical_group",
            "reference_group",
            "reference_count",
            "fit_count",
            "intersection_count",
            "retention",
            "jaccard",
        ],
    )


def summarize_persistence(table: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Summarize observed trials, retaining the denominator and lower tail."""
    return table.groupby(keys).agg(
        observed_trials=("retention", "count"),
        jaccard_min=("jaccard", "min"),
        jaccard_q25=("jaccard", lambda values: values.quantile(0.25)),
        jaccard_median=("jaccard", "median"),
        retention_min=("retention", "min"),
        retention_median=("retention", "median"),
    )


def validate_cases(
    entry: ClusteringInput,
    exploration: KMeansExploration,
    directory: str | Path,
    *,
    repeats: int = 20,
    fraction: float = 0.8,
    sample_seed: int = 20261019,
    fit_seed: int = 123,
    control_n_init: int = 1000,
) -> None:
    """Export seed and subsample stability, aligned assignments and distributions.

    Each subsample is drawn without replacement once and reused for every k.
    Fits use a fixed optimization seed and the representative's n_init. Scores
    compare sampled students to their own full-population reference labels.
    They measure conditional perturbation stability, not predictive accuracy.
    """
    if isinstance(repeats, bool) or not isinstance(repeats, int) or repeats < 2:
        raise ValueError("Require at least two subsample repeats.")
    if (
        isinstance(control_n_init, bool)
        or not isinstance(control_n_init, int)
        or control_n_init < 1
    ):
        raise ValueError("control_n_init must be a positive integer.")
    if not 0 < fraction < 1:
        raise ValueError("The sample fraction must be strictly between zero and one.")
    folder = Path(directory)
    assignments = pd.read_csv(folder / "all_assignments.csv")
    if not np.array_equal(assignments[Columns.STUDENT_ID], entry["student_ids"]):
        raise ValueError("Assignments must retain input student order and identity.")
    hierarchical = assignments["jerarquico"].to_numpy(dtype=np.int64)
    x = entry["matrix"].to_numpy(dtype=float)
    sample_size = int(np.floor(len(x) * fraction))
    if sample_size <= max(
        c["result"]["parameters"]["n_clusters"] for c in exploration["representatives"]
    ):
        raise ValueError("Subsamples must contain more students than clusters.")
    protocol_path = folder / "protocol.json"
    protocol = json.loads(protocol_path.read_text())
    protocol["validation"] = {"state": "running"}
    protocol_path.write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    rng = np.random.default_rng(sample_seed)
    samples = [
        np.sort(rng.choice(len(x), sample_size, replace=False)) for _ in range(repeats)
    ]
    membership = pd.concat(
        [
            pd.DataFrame(
                {
                    "repeat": i,
                    "position": positions,
                    Columns.STUDENT_ID: entry["student_ids"][positions],
                }
            )
            for i, positions in enumerate(samples)
        ],
        ignore_index=True,
    )
    membership.to_csv(folder / "subsample_membership.csv", index=False)
    for case in exploration["representatives"]:
        result, name = case["result"], case["name"]
        target = folder / name
        reference = result["labels"]
        parameters = result["parameters"]
        seed_fragments = []
        for column in assignments.columns:
            if column.startswith(f"{name}_s"):
                seed = int(column.rsplit("_s", 1)[1])
                if seed == parameters["random_state"]:
                    continue
                seed_fragments.append(
                    compare_fragments(
                        hierarchical,
                        reference,
                        assignments[column].to_numpy(dtype=np.int64),
                    ).assign(seed=seed)
                )
        seed_table = pd.concat(seed_fragments, ignore_index=True)
        seed_table.to_csv(target / "fragment_seed_trials.csv", index=False)
        keys = ["hierarchical_group", "reference_group"]
        summarize_persistence(seed_table, keys).to_csv(
            target / "fragment_seed_stability.csv"
        )
        fragments, profiles, metrics, sampled_assignments = [], [], [], []
        for repeat, positions in enumerate(samples):
            model = KMeans(
                **{
                    **PARAMETERS,
                    "n_clusters": parameters["n_clusters"],
                    "n_init": parameters["n_init"],
                    "random_state": fit_seed,
                }
            ).fit(x[positions])
            labels = (model.labels_ + 1).astype(np.int64)
            if len(np.unique(labels)) != parameters["n_clusters"]:
                raise ValueError(
                    "A subsample fit produced fewer groups than requested."
                )
            observed = reference[positions]
            aligned = align_labels(observed, labels)
            fragments.append(
                compare_fragments(hierarchical[positions], observed, labels).assign(
                    repeat=repeat
                )
            )
            # A constant origin makes each intersection a whole K-Means profile.
            profiles.append(
                compare_fragments(
                    np.ones(len(positions), dtype=np.int64), observed, labels
                ).assign(repeat=repeat)
            )
            metrics.append(
                (
                    repeat,
                    len(positions),
                    adjusted_rand_score(observed, labels),
                    int(model.n_iter_),
                    model.n_iter_ >= PARAMETERS["max_iter"],
                )
            )
            sampled_assignments.append(
                pd.DataFrame(
                    {
                        "repeat": repeat,
                        Columns.STUDENT_ID: entry["student_ids"][positions],
                        "hierarchical_group": hierarchical[positions],
                        "reference_group": observed,
                        "fit_group": labels,
                        "aligned_group": aligned,
                    }
                )
            )
        fragment_table = pd.concat(fragments, ignore_index=True)
        fragment_table.to_csv(target / "fragment_subsample_trials.csv", index=False)
        summarize_persistence(fragment_table, keys).to_csv(
            target / "fragment_subsample_stability.csv"
        )
        profile_table = pd.concat(profiles, ignore_index=True).drop(
            columns="hierarchical_group"
        )
        profile_table.to_csv(target / "profile_subsample_trials.csv", index=False)
        summarize_persistence(profile_table, ["reference_group"]).to_csv(
            target / "profile_subsample_stability.csv"
        )
        pd.DataFrame(
            metrics,
            columns=[
                "repeat",
                "students",
                "ari",
                "iterations",
                "iteration_limit_reached",
            ],
        ).to_csv(target / "subsample_metrics.csv", index=False)
        pd.concat(sampled_assignments, ignore_index=True).to_csv(
            target / "subsample_assignments.csv", index=False
        )
        values = (
            entry["original_values"]
            .reset_index(drop=True)
            .assign(hierarchical_group=hierarchical, reference_group=reference)
        )
        grouped = values.groupby(keys)
        grouped.agg(["mean", "median", "std", "min", "max"]).to_csv(
            target / "intersection_distributions.csv"
        )
        grouped.quantile([0.25, 0.75]).to_csv(target / "intersection_quartiles.csv")
        print(
            f"{name}: completed {repeats} subsamples; minimum ARI={min(m[2] for m in metrics):.6f}",
            flush=True,
        )
    protocol_path = folder / "protocol.json"
    protocol = json.loads(protocol_path.read_text())
    subsample_controls(entry, folder, n_init=control_n_init)
    protocol["validation"] = {
        "state": "complete",
        "repeats": repeats,
        "fraction": fraction,
        "sample_size": sample_size,
        "sample_seed": sample_seed,
        "fit_seed": fit_seed,
        "sampling": "without replacement; same positions for all k",
        "standardization": "frozen full-population ddof=1 transform",
        "comparison": "full reference restricted to sampled IDs; no held-out accuracy",
        "matching": "maximum global overlap; fragments inherit the global mapping",
        "seed_self_comparison": "excluded",
        "worst_subsample_control_n_init": control_n_init,
        "worst_subsample_control_seeds": [123, 0, 1],
    }
    protocol_path.write_text(json.dumps(protocol, indent=2), encoding="utf-8")


def subsample_controls(
    entry: ClusteringInput, directory: str | Path, *, n_init: int = 1000
) -> None:
    """Refit the lowest-ARI sample per k with a larger initialization budget.

    This targeted diagnostic is selected after the primary samples. It checks
    an optimization explanation and is not a separate robustness estimate.
    """
    directory = Path(directory)
    membership = pd.read_csv(directory / "subsample_membership.csv")
    x = entry["matrix"].to_numpy(dtype=float)
    assignments = pd.read_csv(directory / "all_assignments.csv")
    for folder in sorted(directory.glob("k*_n*")):
        if not (folder / "subsample_metrics.csv").exists():
            continue
        k = int(folder.name.split("_", 1)[0][1:])
        metrics = pd.read_csv(folder / "subsample_metrics.csv")
        repeat = int(metrics.loc[metrics.ari.idxmin(), "repeat"])
        positions = membership.loc[membership["repeat"] == repeat, "position"].to_numpy(
            dtype=np.int64
        )
        reference = pd.read_csv(folder / "assignments.csv")[
            Columns.KMEANS_GROUP
        ].to_numpy(dtype=np.int64)[positions]
        hierarchical = assignments["jerarquico"].to_numpy(dtype=np.int64)[positions]
        records, fragments = [], []
        for seed in (123, 0, 1):
            model = KMeans(
                **{
                    **PARAMETERS,
                    "n_clusters": k,
                    "n_init": n_init,
                    "random_state": seed,
                }
            ).fit(x[positions])
            labels = (model.labels_ + 1).astype(np.int64)
            records.append(
                (
                    repeat,
                    seed,
                    n_init,
                    float(model.inertia_),
                    adjusted_rand_score(reference, labels),
                    int(model.n_iter_),
                )
            )
            fragments.append(
                compare_fragments(hierarchical, reference, labels).assign(
                    seed=seed, repeat=repeat
                )
            )
        pd.DataFrame(
            records,
            columns=["repeat", "seed", "n_init", "inertia", "ari", "iterations"],
        ).to_csv(folder / "worst_subsample_controls.csv", index=False)
        pd.concat(fragments, ignore_index=True).to_csv(
            folder / "worst_subsample_control_fragments.csv", index=False
        )
        print(
            f"{folder.name}: worst-sample control completed ({n_init} initializations)",
            flush=True,
        )


def export_report_bundle(directory: str | Path, target: str | Path) -> None:
    """Preserve aggregate evidence and figures without copying student IDs."""
    directory, target = Path(directory), Path(target)
    target.mkdir(parents=True, exist_ok=True)
    (target / "figures").mkdir(exist_ok=True)
    (target / "tables").mkdir(exist_ok=True)
    for filename in ("protocol.json", "stability.csv", "metrics.csv"):
        shutil.copy2(directory / filename, target / filename)
    tables = (
        "means",
        "quartiles",
        "silhouette_by_group",
        "correspondence",
        "fragmentation",
        "merges",
        "proportions_by_hierarchical",
        "proportions_by_kmeans",
        "profile_stability",
        "profile_subsample_stability",
        "subsample_metrics",
        "fragment_seed_stability",
        "fragment_subsample_stability",
        "intersection_distributions",
        "intersection_quartiles",
        "intersection_medians",
        "worst_subsample_controls",
        "worst_subsample_control_fragments",
    )
    for folder in sorted(directory.glob("k*_n*")):
        for name in tables:
            shutil.copy2(
                folder / f"{name}.csv", target / "tables" / f"{folder.name}_{name}.csv"
            )
        figure_names = ["correspondence"]
        if folder.name == "k6_n200":
            figure_names.extend(
                [
                    "fragment_distributions_j3",
                    "fragment_stability_j3",
                    "subsample_stability",
                ]
            )
        for name in figure_names:
            path = folder / "plots" / f"{name}.png"
            shutil.copy2(path, target / "figures" / f"{folder.name}_{path.name}")


def run_validation(
    entry: ClusteringInput,
    directory: str | Path,
    *,
    k_values: Sequence[int] = VALIDATION_K_VALUES,
    repeats: int = 20,
    fraction: float = 0.8,
    deliverables: str | Path | None = None,
) -> None:
    """Explore seeds, validate subsamples, plot and bundle the given k values.

    Deliverables default to a bundle folder inside the run directory."""
    directory = Path(directory)
    exploration = explore(
        entry,
        directory,
        k_values=tuple(k_values),
        seeds=SEEDS,
        n_init=200,
        n_init_control=201,
        control_threshold=0,
    )
    validate_cases(entry, exploration, directory, repeats=repeats, fraction=fraction)
    from src.runs.visualization.kmeans_validation import generate_validation_plots

    generate_validation_plots(entry, directory, k_values)
    export_report_bundle(
        directory, deliverables if deliverables is not None else directory / "bundle"
    )


def parse_k_values(values: Sequence[str]) -> tuple[int, ...]:
    """Accept k values separated by spaces, commas or both."""
    parsed = tuple(int(v) for value in values for v in value.split(",") if v.strip())
    if not parsed or len(set(parsed)) != len(parsed):
        raise ValueError("Require distinct values of k.")
    return parsed


def main() -> None:
    """Run the fixed report protocol without altering the main reference."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default=REFERENCE_DATE)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(f"output/k-means/validation-{REFERENCE_DATE}"),
    )
    # The versioned manuscript folder documents the 2026-10-01 run; write new
    # aggregate bundles next to the run unless a destination is given.
    parser.add_argument("--deliverables", type=Path, default=None)
    parser.add_argument(
        "--k",
        nargs="+",
        default=[str(k) for k in VALIDATION_K_VALUES],
        help="k values, separated by spaces or commas (default: 6 7 8).",
    )
    parser.add_argument("--repeats", type=int, default=20)
    parser.add_argument("--fraction", type=float, default=0.8)
    args = parser.parse_args()
    run_validation(
        prepare_input(analysis_date=args.date),
        args.output,
        k_values=parse_k_values(args.k),
        repeats=args.repeats,
        fraction=args.fraction,
        deliverables=args.deliverables,
    )


if __name__ == "__main__":
    main()
