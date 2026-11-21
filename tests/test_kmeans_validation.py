"""Membership-level validation, label invariance and shared subsampling."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.data.constants import Columns
from src.data.schemas import ClusteringInput
from src.runs.kmeans_experiments import explore
from src.runs.kmeans_validation import (
    align_labels,
    compare_fragments,
    validate_cases,
)


def test_fragment_membership_is_label_invariant_and_local() -> None:
    reference = np.array([1, 1, 2, 2, 1, 1, 2, 2])
    origins = np.repeat([1, 2], 4)
    permuted = np.where(reference == 1, 9, 4)
    np.testing.assert_array_equal(align_labels(reference, permuted), reference)
    unchanged = compare_fragments(origins, reference, permuted)
    assert (unchanged.jaccard == 1).all()
    changed = np.array([9, 4, 9, 4, 9, 9, 4, 4])
    table = compare_fragments(origins, reference, changed)
    first = table.query("hierarchical_group == 1 and reference_group == 1").iloc[0]
    assert first.jaccard == pytest.approx(1 / 3)
    assert first.retention == 0.5
    assert (table.query("hierarchical_group == 2").jaccard == 1).all()


def test_empty_intersections_are_not_perfect_and_missing_groups_are_allowed() -> None:
    table = compare_fragments(
        np.array([1, 1, 2, 2]), np.array([1, 1, 2, 2]), np.array([5, 5, 5, 5])
    )
    assert (
        table.query("hierarchical_group == 1 and reference_group == 2")
        .retention.isna()
        .all()
    )
    lost = table.query("hierarchical_group == 2 and reference_group == 2").iloc[0]
    assert lost.retention == 0
    assert lost.jaccard == 0
    with pytest.raises(ValueError, match="aligned"):
        align_labels(np.array([1, 2]), np.array([1]))


def test_subsampling_preserves_features_ids_and_shared_samples(
    entry: ClusteringInput, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def reference_labels(*args: object, **kwargs: object) -> dict[str, np.ndarray]:
        return {"labels": np.repeat(np.arange(1, 8), 10)}

    def create_case_folder(*args: object, **kwargs: object) -> None:
        folder = Path(args[3])
        folder.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({Columns.KMEANS_GROUP: args[1]["labels"]}).to_csv(
            folder / "assignments.csv", index=False
        )

    monkeypatch.setattr(
        "src.runs.kmeans_experiments.hierarchical.analyze", reference_labels
    )
    monkeypatch.setattr("src.runs.kmeans_experiments.save_case", create_case_folder)
    original_matrix = entry["matrix"].copy()
    original_values = entry["original_values"].copy()
    exploration = explore(
        entry,
        tmp_path,
        k_values=(2, 3),
        seeds=(123, 0, 1),
        n_init=2,
        n_init_control=3,
        control_threshold=0,
    )
    validate_cases(
        entry, exploration, tmp_path, repeats=3, fraction=0.8, control_n_init=3
    )
    pd.testing.assert_frame_equal(entry["matrix"], original_matrix)
    pd.testing.assert_frame_equal(entry["original_values"], original_values)
    membership = pd.read_csv(tmp_path / "subsample_membership.csv")
    assert membership.groupby("repeat").size().tolist() == [56, 56, 56]
    assert not membership.duplicated(["repeat", Columns.STUDENT_ID]).any()
    for case in exploration["representatives"]:
        folder = tmp_path / case["name"]
        sampled = pd.read_csv(folder / "subsample_assignments.csv")
        pd.testing.assert_frame_equal(
            sampled[["repeat", Columns.STUDENT_ID]],
            membership[["repeat", Columns.STUDENT_ID]],
        )
        seeds = pd.read_csv(folder / "fragment_seed_trials.csv")
        assert seeds.seed.nunique() == 2
        assert case["result"]["parameters"]["random_state"] not in seeds.seed.unique()
        distributions = pd.read_csv(
            folder / "intersection_distributions.csv", header=[0, 1]
        )
        assert Columns.DROPPED_OUT in distributions.columns.get_level_values(0)
        assert len(pd.read_csv(folder / "subsample_metrics.csv")) == 3
    protocol = json.loads((tmp_path / "protocol.json").read_text())
    assert protocol["validation"]["state"] == "complete"
    assert protocol["validation"]["sample_size"] == 56
    with pytest.raises(ValueError, match="fraction"):
        validate_cases(entry, exploration, tmp_path, fraction=1)
