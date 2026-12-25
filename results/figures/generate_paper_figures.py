"""Generate IEEE-ready DFU paper figures from the recorded experiment values."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch


OUTPUT_DIR = Path(__file__).resolve().parent
SINGLE_COLUMN_WIDTH_IN = 3.5
DOUBLE_COLUMN_WIDTH_IN = 7.16
DPI = 300

OKABE_ITO = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "vermilion": "#D55E00",
    "purple": "#CC79A7",
    "sky_blue": "#56B4E9",
    "gray": "#666666",
}

MODEL_NAMES = [
    "EfficientNet-B0",
    "MobileNetV2",
    "InceptionV3",
    "ResNet50",
    "VGG16",
]
MODEL_SIZES_MB = np.array([27.82, 21.27, 106.97, 169.65, 177.49])
MODEL_ACCURACY_PERCENT = np.array([99.07, 100.00, 99.07, 99.07, 100.00])
MODEL_COLORS = [
    OKABE_ITO["blue"],
    OKABE_ITO["orange"],
    OKABE_ITO["green"],
    OKABE_ITO["vermilion"],
    OKABE_ITO["purple"],
]

TFLITE_NAMES = ["Float32", "Dynamic-range", "Full INT8"]
TFLITE_SIZES_MB = np.array([15.30, 4.34, 4.68])
TFLITE_ACCURACY_PERCENT = ["99.07%", "99.07%", "98.15%"]
TFLITE_LATENCY_MS = np.array([18.833, 32.678, 18.653])
TFLITE_DISAGREEMENTS = ["0/108", "0/108", "1/108"]
TFLITE_MAX_DELTA = ["1.818e-6", "0.1026", "0.5871"]
TFLITE_COLORS = [
    OKABE_ITO["blue"],
    OKABE_ITO["orange"],
    OKABE_ITO["vermilion"],
]

FONT_SIZE = 7.0


def _text_artists(fig: Figure) -> list[Artist]:
    """Collect visible text labels for a rendered-layout overlap check."""
    artists: list[Artist] = list(fig.texts)
    for ax in fig.axes:
        artists.extend(ax.texts)
        if ax.axison:
            artists.append(ax.xaxis.label)
            artists.append(ax.yaxis.label)
            artists.extend(ax.get_xticklabels())
            artists.extend(ax.get_yticklabels())
        legend = ax.get_legend()
        if legend is not None:
            artists.extend(legend.get_texts())
        for table in ax.tables:
            for cell in table.get_celld().values():
                artists.append(cell.get_text())
    return [
        artist
        for artist in artists
        if artist.get_visible()
        and isinstance(artist, Artist)
        and getattr(artist, "get_text", lambda: "")().strip()
    ]


def assert_no_overlapping_labels(fig: Figure, figure_name: str) -> int:
    """Raise if any visible text-label bounding boxes overlap."""
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    labels = _text_artists(fig)
    boxes = []

    for label in labels:
        box = label.get_window_extent(renderer).expanded(1.01, 1.08)
        if box.width > 0 and box.height > 0:
            boxes.append((label.get_text().replace("\n", " / "), box))

    overlaps: list[tuple[str, str]] = []
    for index, (left_text, left_box) in enumerate(boxes):
        for right_text, right_box in boxes[index + 1 :]:
            if left_box.overlaps(right_box):
                overlaps.append((left_text, right_text))

    if overlaps:
        details = "; ".join(f"{left!r} vs {right!r}" for left, right in overlaps)
        raise RuntimeError(f"{figure_name}: overlapping text labels: {details}")

    print(f"{figure_name}: verified 0 overlapping text labels ({len(boxes)} checked)")
    return len(boxes)


def _style_axis(ax: Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#B8B8B8")
    ax.spines["bottom"].set_color("#B8B8B8")
    ax.tick_params(axis="both", labelsize=FONT_SIZE, length=2.5, pad=2)
    ax.grid(axis="x", color="#D9D9D9", linewidth=0.55, zorder=0)
    ax.set_axisbelow(True)


def _save(fig: Figure, filename: str) -> None:
    fig.savefig(
        OUTPUT_DIR / filename,
        dpi=DPI,
        facecolor="white",
        bbox_inches=None,
    )
    plt.close(fig)


def make_model_complexity_figure(width: float) -> None:
    fig, (size_ax, accuracy_ax) = plt.subplots(
        2,
        1,
        figsize=(width, 5.2),
        sharey=True,
        gridspec_kw={"height_ratios": [1, 1]},
    )
    y = np.arange(len(MODEL_NAMES))

    for ax in (size_ax, accuracy_ax):
        _style_axis(ax)
        ax.set_yticks(y, MODEL_NAMES)
        ax.invert_yaxis()
        ax.tick_params(axis="y", length=0, pad=4)

    size_ax.barh(y, MODEL_SIZES_MB, color=MODEL_COLORS, height=0.58, zorder=3)
    size_ax.set_xlim(0, 210)
    size_ax.set_xticks([0, 50, 100, 150, 200])
    size_ax.set_xlabel("Checkpoint size (MB)", fontsize=FONT_SIZE, labelpad=4)
    for row, value in enumerate(MODEL_SIZES_MB):
        size_ax.text(value + 2.0, row, f"{value:.2f} MB", va="center", fontsize=6.6)

    accuracy_base = 98.3
    accuracy_ax.barh(
        y,
        MODEL_ACCURACY_PERCENT - accuracy_base,
        left=accuracy_base,
        color=MODEL_COLORS,
        height=0.58,
        zorder=3,
    )
    accuracy_ax.set_xlim(accuracy_base, 100.62)
    accuracy_ax.set_xticks([98.5, 99.0, 99.5, 100.0])
    accuracy_ax.set_xlabel("Test accuracy (%)", fontsize=FONT_SIZE, labelpad=4)
    for row, value in enumerate(MODEL_ACCURACY_PERCENT):
        accuracy_ax.text(value + 0.035, row, f"{value:.2f}%", va="center", fontsize=6.6)

    fig.subplots_adjust(left=0.31, right=0.97, top=0.985, bottom=0.15, hspace=0.58)
    fig.text(
        0.5,
        0.018,
        "Deduplicated test set (n=108)  |  Exact McNemar p = 1.0000",
        ha="center",
        va="bottom",
        fontsize=6.4,
        color="#444444",
    )
    assert_no_overlapping_labels(fig, "model_complexity_vs_accuracy.png")
    _save(fig, "model_complexity_vs_accuracy.png")


def make_tflite_tradeoff_figure(width: float) -> None:
    fig, (size_ax, latency_ax) = plt.subplots(
        2,
        1,
        figsize=(width, 5.5),
        sharey=True,
        gridspec_kw={"height_ratios": [1, 1]},
    )
    y = np.arange(len(TFLITE_NAMES))

    for ax in (size_ax, latency_ax):
        _style_axis(ax)
        ax.set_yticks(y, TFLITE_NAMES)
        ax.invert_yaxis()
        ax.tick_params(axis="y", length=0, pad=4)

    size_ax.barh(y, TFLITE_SIZES_MB, color=TFLITE_COLORS, height=0.58, zorder=3)
    size_ax.set_xlim(0, 19.5)
    size_ax.set_xticks([0, 5, 10, 15])
    size_ax.set_xlabel("TFLite checkpoint size (MB)", fontsize=FONT_SIZE, labelpad=4)
    for row, value in enumerate(TFLITE_SIZES_MB):
        size_ax.text(value + 0.25, row, f"{value:.2f} MB", va="center", fontsize=6.6)

    latency_ax.barh(
        y, TFLITE_LATENCY_MS, color=TFLITE_COLORS, height=0.58, zorder=3
    )
    latency_ax.set_xlim(0, 40.5)
    latency_ax.set_xticks([0, 10, 20, 30, 40])
    latency_ax.set_xlabel("Mean Kaggle CPU latency (ms/image)", fontsize=FONT_SIZE, labelpad=4)
    for row, value in enumerate(TFLITE_LATENCY_MS):
        latency_ax.text(value + 0.45, row, f"{value:.3f} ms", va="center", fontsize=6.6)

    fig.subplots_adjust(left=0.32, right=0.98, top=0.985, bottom=0.30, hspace=0.62)
    table_ax = fig.add_axes([0.08, 0.055, 0.86, 0.17])
    table_ax.set_axis_off()
    columns = [
        (0.00, "Variant", "left"),
        (0.45, "Accuracy", "left"),
        (0.68, "Disagree.", "left"),
        (1.00, "Max |Δp|", "right"),
    ]
    for x, label, alignment in columns:
        table_ax.text(
            x,
            0.92,
            label,
            ha=alignment,
            va="center",
            fontsize=6.0,
            fontweight="bold",
            transform=table_ax.transAxes,
        )
    rows: Iterable[tuple[str, str, str, str]] = zip(
        TFLITE_NAMES,
        TFLITE_ACCURACY_PERCENT,
        TFLITE_DISAGREEMENTS,
        TFLITE_MAX_DELTA,
    )
    for row_index, row_values in enumerate(rows):
        y_pos = 0.66 - 0.30 * row_index
        for (x, _, alignment), value in zip(columns, row_values):
            table_ax.text(
                x,
                y_pos,
                value,
                ha=alignment,
                va="center",
                fontsize=5.9,
                transform=table_ax.transAxes,
            )

    fig.text(
        0.5,
        0.012,
        "EfficientNet-B0  |  Held-out test set (n=108)",
        ha="center",
        va="bottom",
        fontsize=6.2,
        color="#444444",
    )
    assert_no_overlapping_labels(fig, "tflite_tradeoff.png")
    _save(fig, "tflite_tradeoff.png")


def make_dedup_funnel_figure(width: float) -> None:
    fig, (audit_ax, split_ax) = plt.subplots(
        2,
        1,
        figsize=(width, 5.5),
        gridspec_kw={"height_ratios": [1.15, 0.85]},
    )
    _style_axis(audit_ax)
    audit_labels = [
        "Audited file rows",
        "Exact SHA-256 groups\n(503 groups; 1,182 rows)",
        "pHash Hamming ≤ 6\n(90 groups; 248 rows)",
        "Deduplicated split\n(707 images)",
    ]
    audit_counts = np.array([2674, 1182, 248, 707])
    audit_colors = [
        OKABE_ITO["gray"],
        OKABE_ITO["orange"],
        OKABE_ITO["sky_blue"],
        OKABE_ITO["green"],
    ]
    audit_y = np.arange(len(audit_labels))
    audit_ax.barh(
        audit_y, audit_counts, color=audit_colors, height=0.62, zorder=3
    )
    audit_ax.set_yticks(audit_y, audit_labels)
    audit_ax.invert_yaxis()
    audit_ax.tick_params(axis="y", length=0, pad=4, labelsize=6.2)
    audit_ax.set_xlim(0, 3150)
    audit_ax.set_xticks([0, 1000, 2000, 3000])
    audit_ax.set_xlabel("Files / rows / images (count)", fontsize=FONT_SIZE, labelpad=4)
    for row, value in enumerate(audit_counts):
        audit_ax.text(value + 35, row, f"{value:,}", va="center", fontsize=6.5)

    _style_axis(split_ax)
    split_names = ["Train", "Validation", "Test"]
    healthy = np.array([167, 35, 37])
    ulcer = np.array([327, 70, 71])
    split_y = np.arange(len(split_names))
    split_ax.barh(
        split_y,
        healthy,
        color=OKABE_ITO["blue"],
        height=0.56,
        zorder=3,
        label="Healthy",
    )
    split_ax.barh(
        split_y,
        ulcer,
        left=healthy,
        color=OKABE_ITO["orange"],
        height=0.56,
        zorder=3,
        label="Ulcer",
    )
    split_totals = healthy + ulcer
    split_ax.set_yticks(split_y, split_names)
    split_ax.invert_yaxis()
    split_ax.tick_params(axis="y", length=0, pad=4, labelsize=6.5)
    split_ax.set_xlim(0, 1000)
    split_ax.set_xticks([0, 200, 400, 600, 800])
    split_ax.set_xlabel("Split image count", fontsize=FONT_SIZE, labelpad=4)
    for row, (total, normal_count, ulcer_count) in enumerate(
        zip(split_totals, healthy, ulcer)
    ):
        split_ax.text(
            total + 12,
            row,
            f"{total} ({normal_count} H, {ulcer_count} U)",
            va="center",
            fontsize=6.2,
        )
    split_ax.legend(
        handles=[
            Patch(facecolor=OKABE_ITO["blue"], label="Healthy"),
            Patch(facecolor=OKABE_ITO["orange"], label="Ulcer"),
        ],
        loc="lower right",
        frameon=False,
        fontsize=6.2,
        ncol=2,
        handlelength=1.0,
        columnspacing=0.8,
    )

    fig.subplots_adjust(left=0.36, right=0.97, top=0.985, bottom=0.14, hspace=0.72)
    fig.text(
        0.5,
        0.018,
        "Cross-split exact-hash overlap: 0",
        ha="center",
        va="bottom",
        fontsize=6.4,
        color="#444444",
    )
    assert_no_overlapping_labels(fig, "dedup_funnel.png")
    _save(fig, "dedup_funnel.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--double-column",
        action="store_true",
        help="Render at the IEEE double-column width instead of single-column width.",
    )
    args = parser.parse_args()
    width = DOUBLE_COLUMN_WIDTH_IN if args.double_column else SINGLE_COLUMN_WIDTH_IN

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "DejaVu Sans"],
            "font.size": FONT_SIZE,
            "axes.labelsize": FONT_SIZE,
            "axes.edgecolor": "#B8B8B8",
            "axes.linewidth": 0.65,
            "xtick.color": "#333333",
            "ytick.color": "#222222",
            "text.color": "#222222",
            "savefig.dpi": DPI,
        }
    )

    make_model_complexity_figure(width)
    make_tflite_tradeoff_figure(width)
    make_dedup_funnel_figure(width)

    print("\nIEEEtran includegraphics snippets:")
    for filename in (
        "model_complexity_vs_accuracy.png",
        "tflite_tradeoff.png",
        "dedup_funnel.png",
    ):
        print(
            f"\\includegraphics[width=\\columnwidth,keepaspectratio]"
            f"{{results/figures/{filename}}}"
        )


if __name__ == "__main__":
    main()
