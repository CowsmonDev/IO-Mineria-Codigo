"""Report figures for initialized and subsampled K-Means partitions."""

import json
from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from src.data.constants import Columns
from src.data.schemas import ClusteringInput
from src.runs.visualization.saving import save_figure

FEATURE_LABELS = {
    Columns.DAYS_SINCE_ENROLLMENT: "Days since enrollment",
    Columns.PASSED_COURSES: "Passed courses",
    Columns.PROMOTED_COURSES: "Promoted courses",
    Columns.FAILED_COURSES: "Failed courses",
    Columns.LAST_YEAR_SUBJECTS: "Subjects enrolled in 2023",
    Columns.PASSED_FINALS: "Passed finals",
    Columns.FAILED_FINALS: "Failed finals",
    Columns.DAYS_SINCE_LAST_FINAL: "Days since last final",
    Columns.FINAL_COMPLETION_RATIO: "Final completion ratio",
    Columns.DROPPED_OUT: "Dropout indicator",
}


def plot_fragment_stability(folder: Path, origin: int) -> Figure:
    """Contrast minimum and median Jaccard for observed reference fragments."""
    counts = pd.read_csv(folder / "correspondence.csv", index_col=0).loc[origin]
    protocol = json.loads((folder.parent / "protocol.json").read_text())
    seed_count = len(protocol["seeds"]) - 1
    repeats = protocol["validation"]["repeats"]
    fraction = protocol["validation"]["fraction"]
    figure, axes = plt.subplots(1, 2, figsize=(11, 4.7), sharey=True)
    for ax, mode in zip(axes, ("seed", "subsample")):
        table = pd.read_csv(folder / f"fragment_{mode}_stability.csv")
        table = table.loc[table.hierarchical_group == origin].set_index(
            "reference_group"
        )
        table = table.reindex([int(k) for k in counts.index[counts > 0]])
        positions = np.arange(len(table))
        ax.bar(
            positions - 0.17,
            table.jaccard_min,
            width=0.34,
            label="Minimum",
            color="#b4c9dc",
        )
        ax.bar(
            positions + 0.17,
            table.jaccard_median,
            width=0.34,
            label="Median",
            color="#1d577a",
        )
        ax.set_xticks(positions, [f"K{k}\nn={counts[str(k)]}" for k in table.index])
        ax.set_ylim(0, 1.07)
        ax.set_ylabel("Jaccard of the intersection")
        ax.set_title(
            f"Initialization ({seed_count} other seeds)"
            if mode == "seed"
            else f"{repeats} subsamples ({fraction:.0%} of students)"
        )
        ax.legend(loc="upper right")
    figure.suptitle(
        f"J{origin} fragment persistence | {folder.name} | analysis date {protocol['analysis_date']}"
    )
    return figure


def plot_fragment_distributions(
    entry: ClusteringInput, folder: Path, origin: int
) -> Figure:
    """Show raw distributions of students inside a fixed hierarchical group."""
    assignments = pd.read_csv(folder / "assignments.csv")
    mask = assignments[Columns.HIERARCHICAL_GROUP].to_numpy() == origin
    labels = assignments[Columns.KMEANS_GROUP].to_numpy()[mask]
    values = entry["original_values"].reset_index(drop=True).loc[mask]
    groups = np.unique(labels)
    features = [
        Columns.PASSED_FINALS,
        Columns.FAILED_COURSES,
        Columns.PROMOTED_COURSES,
        Columns.DAYS_SINCE_ENROLLMENT,
    ]
    figure, axes = plt.subplots(2, 2, figsize=(10.5, 7))
    for ax, feature in zip(axes.flat, features):
        data = [values.loc[labels == group, feature].to_numpy() for group in groups]
        ax.boxplot(
            data,
            tick_labels=[
                f"K{group}\nn={int((labels == group).sum())}" for group in groups
            ],
            showfliers=True,
        )
        ax.set_title(FEATURE_LABELS[feature])
        ax.grid(axis="y", alpha=0.2)
    figure.suptitle(
        f"J{origin}: raw distributions within K-Means destinations | {folder.name}"
    )
    return figure


def plot_profile_stability(folder: Path) -> Figure:
    """Show conditional subsample Jaccard and the observed global ARI range."""
    protocol = json.loads((folder.parent / "protocol.json").read_text())
    fraction = protocol["validation"]["fraction"]
    table = pd.read_csv(folder / "profile_subsample_stability.csv")
    metrics = pd.read_csv(folder / "subsample_metrics.csv")
    figure, axes = plt.subplots(1, 2, figsize=(10.5, 4.5))
    axes[0].plot(metrics["repeat"] + 1, metrics.ari, "o-", color="#1d577a")
    axes[0].set(
        xlabel="Subsample repeat",
        ylabel="ARI against full reference on sampled IDs",
        ylim=(0, 1.03),
    )
    positions = np.arange(len(table))
    axes[1].bar(
        positions - 0.17, table.jaccard_min, 0.34, label="Minimum", color="#b4c9dc"
    )
    axes[1].bar(
        positions + 0.17, table.jaccard_median, 0.34, label="Median", color="#1d577a"
    )
    axes[1].set_xticks(positions, [f"K{k}" for k in table.reference_group])
    axes[1].set(ylabel="Profile Jaccard on sampled IDs", ylim=(0, 1.03))
    axes[1].legend()
    figure.suptitle(
        f"Subsample sensitivity | {folder.name} | {len(metrics)} paired {fraction:.0%} samples"
    )
    return figure


def plot_centers(folder: Path) -> Figure:
    """Display every retained standardized feature, including dropout."""
    table = pd.read_csv(folder / "standardized_centers.csv", index_col=0)
    figure, ax = plt.subplots(figsize=(11, 5.8))
    limit = max(1, float(np.abs(table.to_numpy()).max()))
    image = ax.imshow(table, cmap="RdBu_r", vmin=-limit, vmax=limit, aspect="auto")
    ax.set_xticks(
        range(len(table.columns)),
        [FEATURE_LABELS[c] for c in table.columns],
        rotation=50,
        ha="right",
    )
    ax.set_yticks(range(len(table)), [f"K{k}" for k in table.index])
    ax.set_title(f"All ten standardized feature means | {folder.name}")
    figure.colorbar(
        image, ax=ax, label="Full-population sample standard deviations from the mean"
    )
    return figure


def generate_validation_plots(
    entry: ClusteringInput,
    directory: str | Path,
    k_values: Sequence[int] = (6, 7, 8),
) -> None:
    """Keep final report figures with the completed validation bundle."""
    directory = Path(directory)
    for k in k_values:
        folder = directory / f"k{k}_n200"
        save_figure(
            plot_fragment_stability(folder, 3), folder / "plots/fragment_stability_j3"
        )
        save_figure(
            plot_fragment_distributions(entry, folder, 3),
            folder / "plots/fragment_distributions_j3",
        )
        save_figure(
            plot_profile_stability(folder), folder / "plots/subsample_stability"
        )
        save_figure(plot_centers(folder), folder / "plots/all_features")
