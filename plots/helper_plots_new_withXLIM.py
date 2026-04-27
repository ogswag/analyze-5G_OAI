#!/usr/bin/env python3
"""
Unified Plotting Helper Script.
Generates 3-sigma and Difference plots from a CSV file.
"""

import argparse
import logging
import secrets
import sys
from pathlib import Path
from typing import Optional, Tuple

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

# --- Configuration & Paths ---
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT_DIR = SCRIPT_DIR / "rebuilt_plots"


# --- Logging Setup ---
def setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


# --- Helpers ---
def parse_range(range_str: Optional[str]) -> Optional[Tuple[float, float]]:
    """Parses a 'min,max' string into a tuple of floats. Handles whitespace."""
    if not range_str:
        return None
    try:
        # Split by comma, strip whitespace, convert to float
        parts = [p.strip() for p in range_str.split(",")]
        if len(parts) != 2:
            # print(parts)
            raise ValueError("Expected exactly two values separated by a comma.")
        return float(parts[0]), float(parts[1])
    except ValueError as e:
        logging.error(f"Invalid range format '{range_str}': {e}")
        sys.exit(1)


def load_and_validate_csv(csv_path: Path) -> pd.DataFrame:
    """Loads CSV and ensures required columns exist."""
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    df = pd.read_csv(csv_path)
    required_cols = {"packet_size", "mean", "stdev"}
    if not required_cols.issubset(df.columns):
        missing = required_cols - set(df.columns)
        raise ValueError(f"CSV missing required columns: {missing}")

    return df.sort_values("packet_size").reset_index(drop=True)


def generate_suffix() -> str:
    """Generates a short random suffix to prevent overwrites."""
    return secrets.token_hex(3)  # 6 characters


# --- Plotting Logic ---
def plot_3sigma(
    df: pd.DataFrame, output_path: Path, ylim: Optional[Tuple[float, float]], xlim: Optional[Tuple[float, float]]
) -> None:
    """Generates the Mean ± 3σ plot."""
    logging.info("Generating 3-sigma plot...")
    sns.set_theme(style="whitegrid")
    sns.set_context("paper", font_scale=1.5)
    fig, ax = plt.subplots(figsize=(10, 6))

    sns.lineplot(data=df, x="packet_size", y="mean", marker="o", linewidth=2, label="среднее", ax=ax)
    sns.lineplot(
        data=df,
        x="packet_size",
        y=df["mean"] + 3 * df["stdev"],
        linestyle="--",
        linewidth=2,
        label="среднее + 3σ",
        ax=ax,
    )
    sns.lineplot(
        data=df,
        x="packet_size",
        y=df["mean"] - 3 * df["stdev"],
        linestyle="--",
        linewidth=2,
        label="среднее - 3σ",
        ax=ax,
    )

    ax.set_xlabel("Размер пакета (в байтах)")
    ax.set_ylabel("Круговая задержка (в мс.)")

    if ylim:
        ax.set_ylim(ylim)
    if xlim:
        ax.set_xlim(xlim)

    ax.legend()
    fig.tight_layout()

    for ext in ["png", "pdf"]:
        save_path = output_path.with_suffix(f".{ext}")
        fig.savefig(save_path, dpi=300)
        logging.debug(f"Saved {save_path}")

    plt.close(fig)


def plot_diff(
    df: pd.DataFrame, output_path: Path, ylim: Optional[Tuple[float, float]], xlim: Optional[Tuple[float, float]]
) -> None:
    """Generates the f(n) - f(n-1) difference plot."""
    logging.info("Generating difference plot...")
    df = df.copy()
    df["diff"] = df["mean"].diff()
    df_diff = df.dropna(subset=["diff"])

    sns.set_theme(style="whitegrid")
    sns.set_context("paper", font_scale=1.5)
    fig, ax = plt.subplots(figsize=(10, 6))

    sns.lineplot(data=df_diff, x="packet_size", y="diff", marker="o", linewidth=2, ax=ax)

    ax.set_xlabel("Размер пакета (в байтах)")
    ax.set_ylabel("Разница в средней круговой задержке (в мс.)")

    if ylim:
        ax.set_ylim(ylim)
    if xlim:
        ax.set_xlim(xlim)

    ax.grid(True)
    fig.tight_layout()

    for ext in ["png", "pdf"]:
        save_path = output_path.with_suffix(f".{ext}")
        fig.savefig(save_path, dpi=300)
        logging.debug(f"Saved {save_path}")

    plt.close(fig)


# --- CLI & Main ---
def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate plots from experiment CSV.")
    parser.add_argument("csv_file", type=Path, help="Path to the input .csv file")
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f"Output directory (default: {DEFAULT_OUTPUT_DIR})",
    )
    parser.add_argument(
        "--ylim", type=str, default=None, help="Y-axis limits as 'min,max' (e.g., '-50,50'). Default is auto-scale."
    )
    parser.add_argument(
        "--xlim", type=str, default=None, help="X-axis limits as 'min,max' (e.g., '56,1500'). Default is auto-scale."
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    setup_logging(args.verbose)

    # Parse limits
    ylim_tuple = parse_range(args.ylim)
    xlim_tuple = parse_range(args.xlim)

    if ylim_tuple:
        logging.info(f"Y-axis limits set to: {ylim_tuple}")
    if xlim_tuple:
        logging.info(f"X-axis limits set to: {xlim_tuple}")

    # Prepare Output Directory
    args.output_dir.mkdir(parents=True, exist_ok=True)
    logging.info(f"Output directory: {args.output_dir}")

    # Load Data
    try:
        df = load_and_validate_csv(args.csv_file)
    except (FileNotFoundError, ValueError) as e:
        logging.error(e)
        sys.exit(1)

    # Generate Unique Suffix based on CSV stem
    csv_stem = args.csv_file.stem
    suffix = generate_suffix()

    # Define Output Paths
    base_name_1 = args.output_dir / f"PLOT1_{csv_stem}_{suffix}"
    base_name_2 = args.output_dir / f"PLOT2_{csv_stem}_{suffix}"

    try:
        plot_3sigma(df, base_name_1, ylim_tuple, xlim_tuple)
        plot_diff(df, base_name_2, ylim_tuple, xlim_tuple)
        logging.info("Plots generated successfully.")
    except Exception as e:
        logging.exception("Failed to generate plots")
        sys.exit(1)


if __name__ == "__main__":
    main()
