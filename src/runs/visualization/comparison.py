"""Figures explaining how students move between hierarchical and K-Means groups."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from src.runs.visualization.kmeans_validation import FEATURE_LABELS


def plot_contributions(table: pd.DataFrame, *, title: str) -> Figure:
    """Bar per feature of its mean contribution to d2(origin) - d2(destination).

    Positive bars pull students toward the destination center; negative bars
    hold them near the origin center. The bars add up to the mean distance gap.
    """
    figure, ax = plt.subplots(figsize=(8, 4.8))
    values = table["contribution"].to_numpy(dtype=float)
    labels = [FEATURE_LABELS.get(f, f) for f in table["feature"]]
    colors = np.where(values > 0, "#e8853d", "#6f8fd1")
    ax.barh(labels, values, color=colors)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.invert_yaxis()
    ax.grid(axis="x", alpha=0.3)
    ax.set(
        title=title,
        xlabel=(
            "Mean contribution to d²(origin) − d²(destination); "
            f"total {values.sum():.2f}"
        ),
    )
    return figure


def plot_silhouette_by_k(table: pd.DataFrame) -> Figure:
    """Mean Silhouette of Ward cuts and K-Means fits by number of groups."""
    figure, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(table["k"], table["hierarchical"], marker="o", label="Hierarchical (Ward)")
    ax.plot(table["k"], table["kmeans"], marker="s", label="K-Means")
    ax.set(
        title="Mean Silhouette by number of groups",
        xlabel="Number of groups (k)",
        ylabel="Mean Silhouette",
        xticks=table["k"],
    )
    ax.grid(alpha=0.3)
    ax.legend()
    return figure
