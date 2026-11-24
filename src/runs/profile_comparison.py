"""Profile-level comparison between hierarchical and K-Means groups.

Runs as the comparison stage of main.py (--compare), or alone on an existing
K-Means validation run with python -m src.runs.profile_comparison. For each
validated k it explains how students move between methods: who stays in,
leaves or joins each profile, and which features pull them to another
center. Outputs contain group-level aggregates in the original feature units,
never student identifiers or individual rows.

Label numbers are method-specific. A K-Means group is linked to the
hierarchical group with which it shares the most students (one-to-one
assignment); hierarchical groups left without a partner are fragmented.
"""

import argparse
import json
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike, NDArray
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import pdist, squareform

from src.data.constants import CSV_REPORT_COLUMNS, Columns
from src.data.preparation import prepare_input
from src.data.schemas import ClusteringInput
from src.methods import hierarchical, kmeans
from src.methods.schemas import ClusteringResult
from src.runs.comparison import REFERENCE_DATE
from src.runs.schemas import ValidationRepresentative
from src.runs.visualization.comparison import (
    plot_contributions,
    plot_silhouette_by_k,
)
from src.runs.visualization.saving import save_figure

PROGRESS_COLUMNS = (
    Columns.PASSED_COURSES,
    Columns.PASSED_FINALS,
    Columns.FINAL_COMPLETION_RATIO,
)
# Hierarchical groups 1, 4 and 7 are the clusters developed by Clementi and
# Salias; their K-Means counterparts are analyzed in detail.
STUDIED_GROUPS = (1, 4, 7)
MIN_FLOW_STUDENTS = 2
SILHOUETTE_K_VALUES = range(2, 11)
SILHOUETTE_N_INIT = 25
SILHOUETTE_SEED = 123


def representative_seed(metrics: pd.DataFrame, k: int) -> int:
    """Return the lowest-inertia seed for k, breaking ties by file order."""
    rows = metrics[metrics["k"] == k]
    if rows.empty:
        raise ValueError(f"The validation run has no metrics for k={k}.")
    inertia = CSV_REPORT_COLUMNS["inertia"]
    best = rows[rows[inertia] == rows[inertia].min()].iloc[0]
    return int(best[CSV_REPORT_COLUMNS["seed"]])


def load_representative(
    directory: str | Path, k: int, entry: ClusteringInput
) -> ValidationRepresentative:
    """Read one representative and check it against the common input order."""
    directory = Path(directory)
    metrics = pd.read_csv(directory / "metrics.csv")
    seed = representative_seed(metrics, k)
    folders = sorted(directory.glob(f"k{k}_n*"))
    if len(folders) != 1:
        raise ValueError(f"Expected one representative folder for k={k}.")
    folder = folders[0]
    assignments = pd.read_csv(folder / "assignments.csv")
    if not np.array_equal(assignments[Columns.STUDENT_ID], entry["student_ids"]):
        raise ValueError("Assignments must retain input student order and identity.")
    row = metrics[(metrics["k"] == k) & (metrics[CSV_REPORT_COLUMNS["seed"]] == seed)]
    return {
        "k": k,
        "seed": seed,
        "labels": assignments[Columns.KMEANS_GROUP].to_numpy(dtype=np.int64),
        "silhouette": float(row["silhouette"].iloc[0]),
        "ari_hierarchical": float(row[CSV_REPORT_COLUMNS["ari_hierarchical"]].iloc[0]),
        "silhouette_by_group": pd.read_csv(
            folder / "silhouette_by_group.csv", index_col=Columns.GROUP
        ),
        "profile_stability": pd.read_csv(
            folder / "profile_subsample_stability.csv", index_col="reference_group"
        ),
        "subsample_metrics": pd.read_csv(folder / "subsample_metrics.csv"),
        "standardized_centers": pd.read_csv(
            folder / "standardized_centers.csv", index_col=Columns.GROUP
        ),
    }


def equivalent_groups(
    hierarchical_labels: NDArray[np.integer], kmeans_labels: NDArray[np.integer]
) -> dict[int, int]:
    """Map each K-Means group to the hierarchical group of maximum overlap."""
    table = pd.crosstab(kmeans_labels, hierarchical_labels)
    rows, columns = linear_sum_assignment(-table.to_numpy())
    return {int(table.index[i]): int(table.columns[j]) for i, j in zip(rows, columns)}


def group_centers(matrix: pd.DataFrame, labels: NDArray[np.integer]) -> pd.DataFrame:
    """Return standardized group means indexed by label."""
    return matrix.reset_index(drop=True).groupby(labels).mean()


def squared_distances(matrix: pd.DataFrame, centers: pd.DataFrame) -> pd.DataFrame:
    """Squared Euclidean distance from each student to every center."""
    x = matrix.to_numpy(dtype=float)
    c = centers.to_numpy(dtype=float)
    return pd.DataFrame(
        ((x[:, None, :] - c[None, :, :]) ** 2).sum(axis=2), columns=centers.index
    )


def nearest_hierarchical(
    entry: ClusteringInput, labels: NDArray[np.integer]
) -> tuple[NDArray[np.int64], pd.DataFrame]:
    """Nearest hierarchical center of each student and all squared distances."""
    distances = squared_distances(
        entry["matrix"], group_centers(entry["matrix"], labels)
    )
    return distances.idxmin(axis=1).to_numpy(dtype=np.int64), distances


def flow_table(
    entry: ClusteringInput,
    hierarchical_labels: NDArray[np.integer],
    kmeans_labels: NDArray[np.integer],
    equivalents: Mapping[int, int],
) -> pd.DataFrame:
    """Summarize every nonempty hierarchical x K-Means intersection.

    nearer_other counts students nearer another hierarchical center than their
    own; nearer_destination counts those nearest to the hierarchical group
    equivalent to their K-Means group. distance_J<g> is the mean squared
    distance to hierarchical center g. Feature means use original units.
    """
    values = entry["original_values"].reset_index(drop=True)
    nearest, distances = nearest_hierarchical(entry, hierarchical_labels)
    row_sizes = pd.Series(hierarchical_labels).value_counts()
    records = []
    for (origin, destination), positions in (
        pd.DataFrame({"j": hierarchical_labels, "k": kmeans_labels})
        .groupby(["j", "k"])
        .indices.items()
    ):
        target = equivalents.get(int(destination))
        record = {
            "origin": int(origin),
            "destination": int(destination),
            "destination_equivalent": target if target is not None else 0,
            "students": len(positions),
            "row_pct": 100 * len(positions) / row_sizes[origin],
            "nearer_other": int((nearest[positions] != origin).sum()),
            "nearer_destination": int((nearest[positions] == target).sum()),
        }
        record.update(values.iloc[positions].mean().to_dict())
        record.update(
            {f"distance_J{g}": distances.iloc[positions][g].mean() for g in distances}
        )
        records.append(record)
    return pd.DataFrame(records)


def group_table(
    entry: ClusteringInput, labels: NDArray[np.integer], prefix: str
) -> pd.DataFrame:
    """Group sizes and feature means in original units."""
    grouped = entry["original_values"].reset_index(drop=True).groupby(labels)
    table = grouped.mean()
    table.insert(0, "students", grouped.size())
    table.insert(0, "group", [f"{prefix}{g}" for g in table.index])
    return table


def balance_table(
    flows: pd.DataFrame,
    hierarchical_groups: pd.DataFrame,
    kmeans_groups: pd.DataFrame,
    group: int,
    equivalents: Mapping[int, int],
    *,
    min_students: int = MIN_FLOW_STUDENTS,
) -> pd.DataFrame:
    """Students who stay in, leave or join the K-Means equivalent of a group.

    Flows smaller than min_students are omitted from the rows; the origin and
    destination rows always describe the full groups.
    """
    partner = {j: k for k, j in equivalents.items()}
    if group not in partner:
        raise ValueError(f"Hierarchical group {group} has no K-Means equivalent.")
    target = partner[group]
    features = [
        c for c in hierarchical_groups.columns if c not in ("group", "students")
    ]
    columns = ["row", "students", *features, "nearer_other", "nearer_destination"]

    def rows(frame: pd.DataFrame, label: pd.Series) -> pd.DataFrame:
        return frame.assign(row=label.to_numpy())[columns].sort_values(
            "students", ascending=False, kind="stable"
        )

    leaving = flows[
        (flows.origin == group)
        & (flows.destination != target)
        & (flows.students >= min_students)
    ]
    joining = flows[
        (flows.origin != group)
        & (flows.destination == target)
        & (flows.students >= min_students)
    ]
    stay = flows[(flows.origin == group) & (flows.destination == target)]
    empty = {"nearer_other": np.nan, "nearer_destination": np.nan}
    return pd.concat(
        [
            hierarchical_groups.loc[[group]].assign(row="origin", **empty)[columns],
            stay.assign(row="stay")[columns],
            rows(leaving, "leave-K" + leaving.destination.astype(str)),
            rows(joining, "join-J" + joining.origin.astype(str)),
            kmeans_groups.loc[[target]].assign(row="destination", **empty)[columns],
        ],
        ignore_index=True,
    )


def contribution_table(
    entry: ClusteringInput,
    mask: NDArray[np.bool_],
    centers: pd.DataFrame,
    origin: int,
    destination: int,
) -> pd.DataFrame:
    """Mean per-feature contribution to d2(origin) - d2(destination).

    Positive values pull the students toward the destination center.
    """
    x = entry["matrix"].to_numpy(dtype=float)[mask]
    terms = (x - centers.loc[origin].to_numpy()) ** 2 - (
        x - centers.loc[destination].to_numpy()
    ) ** 2
    mean = terms.mean(axis=0)
    return pd.DataFrame(
        {
            "feature": list(entry["matrix"].columns),
            "contribution": mean,
            "positive": np.where(mean > 0, mean, 0.0),
            "negative": np.where(mean < 0, mean, 0.0),
            "students": int(mask.sum()),
        }
    )


def correspondence_cells(
    hierarchical_labels: NDArray[np.integer], kmeans_labels: NDArray[np.integer]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Heatmap cells (x = K-Means, y = hierarchical) and row labels.

    Percentages use the hierarchical row size as denominator.
    """
    table = pd.crosstab(hierarchical_labels, kmeans_labels)
    shares = table.div(table.sum(axis=1), axis=0) * 100
    cells = pd.DataFrame(
        [
            (int(k), int(j), int(table.loc[j, k]), float(shares.loc[j, k]))
            for j in table.index
            for k in table.columns
        ],
        columns=["x", "y", "n", "pct"],
    )
    rows = pd.DataFrame(
        {"label": [f"J{j} ({table.loc[j].sum()})" for j in table.index]}
    )
    return cells, rows


def silhouette_by_k(
    entry: ClusteringInput,
    hierarchical_by_k: pd.Series,
    k_values: Sequence[int] = SILHOUETTE_K_VALUES,
) -> pd.DataFrame:
    """Mean Silhouette for Ward cuts and K-Means fits over the same k values."""
    distances = squareform(pdist(entry["matrix"].to_numpy(dtype=float)))
    records = []
    for k in k_values:
        fit = kmeans.analyze(
            entry["matrix"],
            entry["original_values"],
            n_clusters=k,
            n_init=SILHOUETTE_N_INIT,
            random_state=SILHOUETTE_SEED,
            silhouette_distances=distances,
        )
        records.append((k, float(hierarchical_by_k[k]), fit["silhouette_mean"]))
    return pd.DataFrame(records, columns=["k", "hierarchical", "kmeans"])


def solution_summary(
    directory: str | Path,
    representative: ValidationRepresentative,
    flows: pd.DataFrame,
    equivalents: Mapping[int, int],
) -> dict[str, float]:
    """Separation, stability and migration totals of one K-Means solution.

    Matched rows exclude hierarchical groups without a K-Means equivalent.
    moved counts students whose K-Means group is not the equivalent of their
    hierarchical group; moved_nearer_other counts those already nearer another
    hierarchical center; retention is the share kept by each equivalent group.
    """
    stability = pd.read_csv(Path(directory) / "stability.csv").set_index("k")
    matched = flows[flows.origin.isin(equivalents.values())]
    moved = matched[matched.origin != matched.destination_equivalent]
    kept = matched[matched.origin == matched.destination_equivalent]["row_pct"]
    subsamples = representative["subsample_metrics"]["ari"]
    return {
        "k": representative["k"],
        "seed": representative["seed"],
        "silhouette": representative["silhouette"],
        "ari_hierarchical": representative["ari_hierarchical"],
        "ari_seed_min": float(
            stability.loc[representative["k"], CSV_REPORT_COLUMNS["ari_min"]]
        ),
        "ari_subsample_min": float(subsamples.min()),
        "ari_subsample_median": float(subsamples.median()),
        "fragmented_groups": len(set(flows.origin) - set(equivalents.values())),
        "moved": int(moved["students"].sum()),
        "moved_nearer_other": int(moved["nearer_other"].sum()),
        "misplaced_matched": int(matched["nearer_other"].sum()),
        "retention_min_pct": float(kept.min()),
        "retention_max_pct": float(kept.max()),
    }


def population_summary(
    entry: ClusteringInput, labels: NDArray[np.integer], silhouette: ArrayLike
) -> pd.DataFrame:
    """Population totals and hierarchical diagnostics independent of k."""
    values = entry["original_values"]
    nearest, _ = nearest_hierarchical(entry, labels)
    correlation = values[list(PROGRESS_COLUMNS)].corr().to_numpy()
    return pd.DataFrame(
        [
            {
                "students": len(values),
                "dropouts": int(values[Columns.DROPPED_OUT].sum()),
                "last_year_active": int((values[Columns.LAST_YEAR_SUBJECTS] > 0).sum()),
                "progress_correlation_min": float(
                    correlation[np.triu_indices(len(PROGRESS_COLUMNS), 1)].min()
                ),
                "hierarchical_silhouette": float(np.mean(silhouette)),
                "misplaced": int((nearest != labels).sum()),
            }
        ]
    )


def export_solution(
    entry: ClusteringInput,
    labels: NDArray[np.int64],
    representative: ValidationRepresentative,
    hierarchical_groups: pd.DataFrame,
    validation: Path,
    target: Path,
) -> dict[str, float]:
    """Write the comparison tables and plots of one k; return its summary."""
    target.mkdir(parents=True, exist_ok=True)
    k_labels = representative["labels"]
    equivalents = equivalent_groups(labels, k_labels)
    kmeans_groups = group_table(entry, k_labels, "K")
    kmeans_groups.assign(
        equivalent=[
            f"J{equivalents[g]}" if g in equivalents else ""
            for g in kmeans_groups.index
        ],
        silhouette=representative["silhouette_by_group"]["silhouette_media"],
        jaccard=representative["profile_stability"]["jaccard_median"],
    ).to_csv(target / "kmeans_profiles.csv", index=False)

    cells, rows = correspondence_cells(labels, k_labels)
    cells.to_csv(target / "correspondence.csv", index=False)
    rows.to_csv(target / "correspondence_rows.csv", index=False)

    flows = flow_table(entry, labels, k_labels, equivalents)
    flows.to_csv(target / "flows.csv", index=False)
    partner = {j: k for k, j in equivalents.items()}
    for group in STUDIED_GROUPS:
        if group in partner:
            balance_table(
                flows, hierarchical_groups, kmeans_groups, group, equivalents
            ).to_csv(target / f"balance_J{group}.csv", index=False)
    for group in sorted(set(np.unique(labels)) - set(equivalents.values())):
        flows[flows.origin == group].to_csv(
            target / f"fragmentation_J{group}.csv", index=False
        )

    centers = representative["standardized_centers"]
    for row in flows.itertuples():
        origin = partner.get(row.origin)
        if (
            origin is None
            or origin == row.destination
            or row.students < MIN_FLOW_STUDENTS
        ):
            continue
        name = f"J{row.origin}-K{row.destination}"
        mask = (labels == row.origin) & (k_labels == row.destination)
        table = contribution_table(entry, mask, centers, origin, row.destination)
        (target / "contributions").mkdir(exist_ok=True)
        table.to_csv(target / "contributions" / f"{name}.csv", index=False)
        save_figure(
            plot_contributions(
                table,
                title=(
                    f"{row.students} students J{row.origin} -> K{row.destination} "
                    f"(origin center K{origin}) | k={representative['k']}"
                ),
            ),
            target / "plots" / f"contributions_{name}",
        )
    return solution_summary(validation, representative, flows, equivalents)


def export_comparison(
    entry: ClusteringInput,
    validation: str | Path,
    target: str | Path,
    *,
    reference: ClusteringResult | None = None,
    k_values: Sequence[int] | None = None,
) -> None:
    """Write shared tables and one folder per k.

    k_values defaults to every k of the validation run.
    """
    validation, target = Path(validation), Path(target)
    target.mkdir(parents=True, exist_ok=True)
    if reference is None:
        reference = hierarchical.analyze(entry["matrix"], entry["original_values"])
    labels = np.asarray(reference["labels"], dtype=np.int64)
    silhouette = np.asarray(reference["silhouette"], dtype=float)
    if k_values is None:
        protocol = json.loads((validation / "protocol.json").read_text())
        k_values = protocol["k_values"]
    representatives = [load_representative(validation, k, entry) for k in k_values]
    first = next(validation.glob(f"k{k_values[0]}_n*")) / "assignments.csv"
    if not np.array_equal(pd.read_csv(first)[Columns.HIERARCHICAL_GROUP], labels):
        raise ValueError("The validation run used different hierarchical labels.")

    hierarchical_groups = group_table(entry, labels, "J")
    by_group = pd.Series(silhouette).groupby(labels)
    hierarchical_groups.assign(
        silhouette=by_group.mean(),
        silhouette_negative_fraction=by_group.apply(lambda s: float((s < 0).mean())),
    ).to_csv(target / "hierarchical_profiles.csv", index=False)
    population_summary(entry, labels, silhouette).to_csv(
        target / "population.csv", index=False
    )
    summaries = [
        export_solution(
            entry,
            labels,
            representative,
            hierarchical_groups,
            validation,
            target / f"k{representative['k']}",
        )
        for representative in representatives
    ]
    pd.DataFrame(summaries).to_csv(target / "solutions.csv", index=False)

    by_k = silhouette_by_k(entry, reference["silhouette_by_k"])
    by_k.to_csv(target / "silhouette_by_k.csv", index=False)
    save_figure(plot_silhouette_by_k(by_k), target / "plots" / "silhouette_by_k")


def main() -> None:
    """Export the comparison from an existing validation run."""
    from src.runs.kmeans_validation import parse_k_values

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default=REFERENCE_DATE)
    parser.add_argument(
        "--validation", type=Path, default=Path("output/k-means/validation")
    )
    parser.add_argument("--output", type=Path, default=Path("output/comparison"))
    parser.add_argument(
        "--k",
        nargs="+",
        default=None,
        help="k values, separated by spaces or commas (default: all validated).",
    )
    args = parser.parse_args()
    export_comparison(
        prepare_input(analysis_date=args.date),
        args.validation,
        args.output,
        k_values=parse_k_values(args.k) if args.k else None,
    )
    print(f"Profile comparison written to {args.output}", flush=True)


if __name__ == "__main__":
    main()
