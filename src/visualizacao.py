from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from src.config import FIGURES_DIR

COLORS = {
    "primary": "#1f4e79",
    "secondary": "#2e86ab",
    "accent": "#e07a5f",
    "success": "#3d9970",
    "warning": "#d4a017",
    "danger": "#c0392b",
    "neutral": "#6c757d",
    "light": "#edf2f7",
}


def apply_style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlecolor": "#103A63",
        "axes.labelcolor": "#3B4A5A",
        "axes.edgecolor": "#C9D6E4",
        "axes.linewidth": 0.9,
        "axes.labelsize": 11,
        "xtick.color": "#5A6B7C",
        "ytick.color": "#5A6B7C",
        "xtick.labelsize": 9.5,
        "ytick.labelsize": 9.5,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.22,
        "grid.linestyle": "--",
        "grid.color": "#B9C9DA",
        "legend.frameon": False,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.dpi": 160,
    })


def save_figure(fig, filename: str) -> Path:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    apply_style()
    fig.tight_layout()
    path = FIGURES_DIR / filename
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path
