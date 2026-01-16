"""
viz_time_of_day.py

Visualize how time of day (Morning, Rush Hour, Evening) affects
travel time and gamma scores for Driving, CTA, and Metra.

Uses:
    - data/time_of_day_raw.csv
    - data/time_of_day_clean.csv

All plots are made with matplotlib.pyplot only.
"""

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

RAW_PATH = Path("data/raw_times.csv")
CLEAN_PATH = Path("data/cleaned_times.csv")
FIG_DIR = Path("figures")


def ensure_fig_dir():
    FIG_DIR.mkdir(parents=True, exist_ok=True)


def load_csv(path: Path, label: str) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"[{label}] CSV not found at {path}")
    df = pd.read_csv(path)
    print(f"[INFO] Loaded {label} ({len(df)} rows) from {path}")
    return df


def agg_by_time_and_mode(df: pd.DataFrame, value_col: str) -> pd.DataFrame:
    """
    Compute mean of value_col grouped by (time_of_day, mode).
    Returns a pivoted table: index=time_of_day, columns=mode, values=mean(value_col).
    """
    grouped = (
        df.dropna(subset=[value_col])
          .groupby(["time_of_day", "mode"], as_index=False)[value_col]
          .mean()
    )
    pivot = grouped.pivot(index="time_of_day", columns="mode", values=value_col)
    # order rowes
    order = ["Morning", "Rush Hour", "Evening"]
    pivot = pivot.reindex([t for t in order if t in pivot.index])
    return pivot


def plot_grouped_bar(pivot: pd.DataFrame, title: str, ylabel: str, filename: str):
    """
    Make a grouped bar chart from a pivot table (index=timeOfDay, columns=mode).
    """
    time_labels = list(pivot.index)
    modes = list(pivot.columns)

    x = range(len(time_labels))
    width = 0.25  # bar width

    plt.figure(figsize=(9, 6))

    for i, mode in enumerate(modes):
        offset = (i - (len(modes) - 1) / 2) * width
        values = pivot[mode].values
        plt.bar(
            [xi + offset for xi in x],
            values,
            width=width,
            label=mode
        )

    plt.xticks(list(x), time_labels)
    plt.title(title)
    plt.xlabel("Time of Day")
    plt.ylabel(ylabel)
    plt.legend()
    plt.grid(axis="y", linestyle="--", alpha=0.3)

    plt.tight_layout()
    out = FIG_DIR / filename
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"[OK] Saved {out}")


def plot_raw_vs_clean_travel_time(raw_df: pd.DataFrame, clean_df: pd.DataFrame):
    """
    Side-by-side comparison:
      Left  = raw means (includes noise/missing)
      Right = cleaned means
    """
    raw_pivot = agg_by_time_and_mode(raw_df, "travel_time")
    clean_pivot = agg_by_time_and_mode(clean_df, "travel_time")

    time_labels = list(clean_pivot.index)
    modes = list(clean_pivot.columns)
    x = range(len(time_labels))
    width = 0.25

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5), sharey=True)

    # --- Raw ---
    for i, mode in enumerate(modes):
        if mode not in raw_pivot.columns:
            continue
        offset = (i - (len(modes) - 1) / 2) * width
        vals = raw_pivot[mode].values
        ax1.bar(
            [xi + offset for xi in x],
            vals,
            width=width,
            label=mode
        )
    ax1.set_title("Average Travel Time by Time of Day (Raw)")
    ax1.set_xlabel("Time of Day")
    ax1.set_ylabel("Travel Time (minutes)")
    ax1.set_xticks(list(x))
    ax1.set_xticklabels(time_labels)
    ax1.grid(axis="y", linestyle="--", alpha=0.3)
    ax1.legend()

    # --- Clean ---
    for i, mode in enumerate(modes):
        offset = (i - (len(modes) - 1) / 2) * width
        vals = clean_pivot[mode].values
        ax2.bar(
            [xi + offset for xi in x],
            vals,
            width=width,
            label=mode
        )
    ax2.set_title("Average Travel Time by Time of Day (Clean)")
    ax2.set_xlabel("Time of Day")
    ax2.set_xticks(list(x))
    ax2.set_xticklabels(time_labels)
    ax2.grid(axis="y", linestyle="--", alpha=0.3)
    ax2.legend()

    plt.tight_layout()
    out = FIG_DIR / "time_of_day_travel_time_raw_vs_clean.png"
    plt.savefig(out, dpi=150)
    plt.close()
    print(f"[OK] Saved {out}")


def main():
    ensure_fig_dir()

    raw_df = load_csv(RAW_PATH, "RAW time-of-day data")
    clean_df = load_csv(CLEAN_PATH, "CLEAN time-of-day data")
    travel_pivot = agg_by_time_and_mode(clean_df, "travel_time")
    gamma_pivot = agg_by_time_and_mode(clean_df, "gamma")

    plot_grouped_bar(
        travel_pivot,
        title="Average Travel Time by Time of Day and Mode (Clean)",
        ylabel="Travel Time (minutes)",
        filename="time_of_day_travel_time_clean.png"
    )

    plot_grouped_bar(
        gamma_pivot,
        title="Average γ Delay factor by Time of Day and Mode (Clean)",
        ylabel="γ (delay factor) in minutes",
        filename="time_of_day_gamma_clean.png"
    )

    plot_raw_vs_clean_travel_time(raw_df, clean_df)

    print("[DONE] Time-of-day visualizations generated.")


if __name__ == "__main__":
    main()
