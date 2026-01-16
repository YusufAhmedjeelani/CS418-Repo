import pandas as pd
from clients.clean_schema import ensure_all_columns, REQUIRED_COLS, coerce_dtypes

def test_ensure_all_columns_orders_and_fills():
    df = pd.DataFrame({"agency": ["X"]})
    out = ensure_all_columns(df)
    assert list(out.columns) == REQUIRED_COLS
    # unknown cols should be NaN
    assert out["mode"].isna().all()

def test_coerce_dtypes_runs():
    df = pd.DataFrame({c: [None] for c in REQUIRED_COLS})
    out = coerce_dtypes(df)
    assert set(out.columns) == set(REQUIRED_COLS)
