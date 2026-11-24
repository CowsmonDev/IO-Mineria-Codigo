"""Profile comparison: group matching, flows, balances and contributions."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.data.constants import Columns
from src.data.schemas import ClusteringInput
from src.runs.kmeans_validation import parse_k_values
from src.runs.profile_comparison import (
    balance_table,
    contribution_table,
    correspondence_cells,
    equivalent_groups,
    flow_table,
    group_centers,
    group_table,
    solution_summary,
    squared_distances,
)
from src.runs.schemas import ValidationRepresentative


def test_equivalents_follow_overlap_not_label_numbers() -> None:
    hierarchical = np.array([1, 1, 1, 2, 2, 3, 3, 3])
    kmeans = np.array([5, 5, 6, 6, 6, 4, 4, 6])
    assert equivalent_groups(hierarchical, kmeans) == {5: 1, 6: 2, 4: 3}


def test_unmatched_hierarchical_groups_have_no_partner() -> None:
    hierarchical = np.array([1, 1, 2, 2, 3, 3])
    kmeans = np.array([1, 1, 2, 2, 1, 2])
    assert sorted(equivalent_groups(hierarchical, kmeans).values()) == [1, 2]


def test_flow_means_keep_original_units(entry: ClusteringInput) -> None:
    labels = np.repeat(np.arange(1, 8), 10)
    flows = flow_table(entry, labels, labels, {g: g for g in range(1, 8)})
    first = flows.set_index("origin").loc[1]
    original = entry["original_values"].iloc[:10]
    assert first[Columns.DAYS_SINCE_ENROLLMENT] == pytest.approx(
        original[Columns.DAYS_SINCE_ENROLLMENT].mean()
    )
    assert flows[Columns.DROPPED_OUT].isin([0.0, 1.0]).all()


def test_correspondence_percentages_use_hierarchical_rows() -> None:
    cells, rows = correspondence_cells(np.array([1, 1, 1, 2]), np.array([1, 1, 2, 2]))
    row = cells[cells.y == 1].set_index("x")
    assert row.loc[1, "n"] == 2
    assert row.loc[1, "pct"] == pytest.approx(200 / 3)
    assert cells.groupby("y").pct.sum().tolist() == pytest.approx([100, 100])
    assert rows.label.tolist() == ["J1 (3)", "J2 (1)"]


def test_contributions_decompose_the_distance_gap(entry: ClusteringInput) -> None:
    labels = np.repeat([1, 2], 35)
    centers = group_centers(entry["matrix"], labels)
    mask = np.zeros(70, dtype=bool)
    mask[30:40] = True
    table = contribution_table(entry, mask, centers, 1, 2)
    distances = squared_distances(entry["matrix"], centers)[mask]
    gap = (distances[1] - distances[2]).mean()
    assert table.contribution.sum() == pytest.approx(gap)
    assert (table.positive >= 0).all() and (table.negative <= 0).all()
    assert (table.positive + table.negative).tolist() == pytest.approx(
        table.contribution.tolist()
    )
    assert table.students.unique().tolist() == [10]


def test_balance_rows_partition_stay_leave_and_join(entry: ClusteringInput) -> None:
    hierarchical = np.repeat(np.arange(1, 8), 10)
    kmeans = np.repeat(np.arange(1, 8), 10)
    kmeans[:3] = 2  # three students leave group 1 for group 2
    kmeans[10:12] = 1  # two students join group 1 from group 2
    kmeans[20] = 1  # a single student below the reporting threshold
    equivalents = equivalent_groups(hierarchical, kmeans)
    flows = flow_table(entry, hierarchical, kmeans, equivalents)
    assert flows.students.sum() == 70
    table = balance_table(
        flows,
        group_table(entry, hierarchical, "J"),
        group_table(entry, kmeans, "K"),
        1,
        equivalents,
    ).set_index("row")
    assert table.loc["origin", "students"] == 10
    assert table.loc["stay", "students"] == 7
    assert table.loc["leave-K2", "students"] == 3
    assert table.loc["join-J2", "students"] == 2
    assert "join-J3" not in table.index
    assert table.loc["destination", "students"] == 10
    assert table.index[0] == "origin" and table.index[-1] == "destination"


def test_solution_summary_counts_moves_of_matched_groups(
    entry: ClusteringInput, tmp_path: Path
) -> None:
    hierarchical = np.repeat(np.arange(1, 8), 10)
    kmeans = np.where(hierarchical == 7, 6, hierarchical)  # group 7 is fragmented
    kmeans[:3] = 2
    equivalents = equivalent_groups(hierarchical, kmeans)
    flows = flow_table(entry, hierarchical, kmeans, equivalents)
    pd.DataFrame({"k": [6], "ari_minimo": [1.0]}).to_csv(
        tmp_path / "stability.csv", index=False
    )
    representative: ValidationRepresentative = {
        "k": 6,
        "seed": 123,
        "labels": kmeans,
        "silhouette": 0.5,
        "ari_hierarchical": 0.8,
        "silhouette_by_group": pd.DataFrame(),
        "profile_stability": pd.DataFrame(),
        "subsample_metrics": pd.DataFrame({"ari": [0.9, 1.0, 0.95]}),
        "standardized_centers": pd.DataFrame(),
    }
    summary = solution_summary(tmp_path, representative, flows, equivalents)
    assert summary["fragmented_groups"] == 1
    assert summary["moved"] == 3
    assert summary["retention_min_pct"] == pytest.approx(70)
    assert summary["retention_max_pct"] == pytest.approx(100)
    assert summary["ari_subsample_median"] == pytest.approx(0.95)


def test_k_values_accept_commas_and_spaces() -> None:
    assert parse_k_values(["6,7"]) == (6, 7)
    assert parse_k_values(["6", "7,8"]) == (6, 7, 8)
    with pytest.raises(ValueError, match="distinct"):
        parse_k_values(["6,6"])
