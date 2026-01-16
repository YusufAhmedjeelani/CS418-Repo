from pathlib import Path
import pandas as pd
from processing import get_clean_snapshot_for_place


TEST_CSV = Path("oakPark.csv")
def append_to_csv(df_new: pd.DataFrame, csv_path: Path) -> pd.DataFrame:
    if csv_path.exists():
        df_old = pd.read_csv(csv_path)
        df_combined = pd.concat([df_old, df_new], ignore_index=True)
    else:
        df_combined = df_new.copy()

    df_combined.to_csv(csv_path, index=False)
    return df_combined


def main() -> None:
    region = "City West"
    place = "Forest-Oak Park"
    df_snapshot = get_clean_snapshot_for_place(region, place)
    df_all = append_to_csv(df_snapshot, TEST_CSV)
    print("\n=== Current combined snapshot (test.csv) ===\n")
    print(df_all)


if __name__ == "__main__":
    main()
