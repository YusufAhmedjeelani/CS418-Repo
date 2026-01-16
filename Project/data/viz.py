"""
weather_effect_viz.py

Make "effect of weather on time" plots using ONLY matplotlib.pyplot.

- First figure: raw / pre-clean data (from TomTom + CTA APIs)
- Second figure: cleaned / processed data

Each figure shows a scatter of precipitation vs travel_time, with
different colors per mode (CTA, Driving, etc.)
"""

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


RAW_DATA_PATH = Path("data/raw_commute.csv")           
CLEAN_DATA_PATH = Path("data/cleaned_commute.csv") 

FIG_DIR = Path("figures")


def ensure_fig_dir():
    FIG_DIR.mkdir(parents=True, exist_ok=True)


def load_csv(path: Path, label: str) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"[{label}] CSV not found at {path}. "
            f"Update RAW_DATA_PATH / CLEAN_DATA_PATH in weather_effect_viz.py."
        )
    df = pd.read_csv(path)
    print(f"[INFO] Loaded {label} data from {path} with {len(df)} rows.")
    return df


def filter_weather_time_cols(df: pd.DataFrame) -> pd.DataFrame:
    col_map = {}

    if "mode" not in df.columns:
        raise KeyError("'mode' column not found")

    if "travel_time" not in df.columns:
        raise KeyError("travel_time' column not found.")

    if "precipitation" not in df.columns:
        raise KeyError("'precipitation' column not found.")

    if col_map:
        df = df.rename(columns=col_map)


    df = df[["mode", "travel_time", "precipitation"]].dropna()

 
    df = df[df["travel_time"] > 0]
    df = df[df["precipitation"] >= 0]

    return df


# Plotting
def plot_weather_effect(df: pd.DataFrame, title: str, filename: str):

    plt.figure(figsize=(9, 6))

    modes = sorted(df["mode"].unique())
    markers = ["o", "s", "D", "^", "x"]
    for i, mode in enumerate(modes):
        sub = df[df["mode"] == mode]
        marker = markers[i % len(markers)]

        sc = plt.scatter(
            sub["precipitation"],
            sub["travel_time"],
            c=sub["precipitation"],       
            cmap="viridis",              
            marker=marker,
            edgecolor="black",
            alpha=0.8,
            s=70
        )

    cbar = plt.colorbar(sc)
    cbar.set_label("Precipitation Level", fontsize=11)

    plt.title(title, fontsize=14)
    plt.xlabel("Precipitation", fontsize=12)
    plt.ylabel("Travel Time (minutes)", fontsize=12)
    plt.grid(True, linestyle="--", alpha=0.4)
    handles = [
        plt.Line2D([0], [0], marker=markers[i], color="w", label=modes[i],
                   markerfacecolor="gray", markersize=10, markeredgecolor="black")
        for i in range(len(modes))
    ]
    plt.legend(handles=handles, title="Mode")

    plt.tight_layout()
    out_path = FIG_DIR / filename
    plt.savefig(out_path, dpi=150)
    plt.close()

    print(f"[OK] Saved gradient plot: {out_path}")


def plot_side_by_side(raw_df: pd.DataFrame, clean_df: pd.DataFrame):
    raw_modes = sorted(raw_df["mode"].unique())
    clean_modes = sorted(clean_df["mode"].unique())

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 10), sharex=True)

    markers = ["o", "s", "x", "D", "^"]

    for i, mode in enumerate(raw_modes):
        sub = raw_df[raw_df["mode"] == mode]
        marker = markers[i % len(markers)]
        ax1.scatter(
            sub["precipitation"],
            sub["travel_time"],
            label=mode,
            marker=marker,
            alpha=0.7
        )
    ax1.set_title("Effect of Weather on Travel Time for Des Plaines to UIC")
    ax1.set_ylabel("Travel Time (minutes)")
    ax1.grid(True, linestyle="--", alpha=0.4)
    ax1.legend(title="Mode")

    for i, mode in enumerate(clean_modes):
        sub = clean_df[clean_df["mode"] == mode]
        marker = markers[i % len(markers)]
        ax2.scatter(
            sub["precipitation"],
            sub["travel_time"],
            label=mode,
            marker=marker,
            alpha=0.7
        )
    ax2.set_title("Effect of Weather on Travel Time for Des Plaines to UIC")
    ax2.set_xlabel("Precipitation")
    ax2.set_ylabel("Travel Time (minutes)")
    ax2.grid(True, linestyle="--", alpha=0.4)
    ax2.legend(title="Mode")

    plt.tight_layout()
    out_path = FIG_DIR / "weather_effect_raw_vs_clean.png"
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"[OK] Saved side-by-side comparison plot: {out_path}")

def main():
    ensure_fig_dir()
    raw = load_csv(RAW_DATA_PATH, "RAW (TomTom + CTA)")
    raw = filter_weather_time_cols(raw)
    clean = load_csv(CLEAN_DATA_PATH, "CLEAN")
    clean = filter_weather_time_cols(clean)
    plot_weather_effect(
        raw,
        title="Effect of Weather on Travel Time (Raw TomTom + CTA Data)",
        filename="weather_effect_raw.png"
    )

    plot_weather_effect(
        clean,
        title="Effect of Weather on Travel Time (Cleaned Data)",
        filename="weather_effect_clean.png"
    )

    plot_side_by_side(raw, clean)

    print("[DONE] Weather vs time visualizations generated.")


if __name__ == "__main__":
    main()
