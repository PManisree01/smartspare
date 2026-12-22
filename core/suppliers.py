
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

SUPPLIER_FILE = OUTPUT_DIR / "supplier_performance_analysis.csv"


def load_supplier_data():
    """Load precomputed supplier performance analysis."""

    if not SUPPLIER_FILE.exists():
        raise FileNotFoundError(
            f"Supplier report not found: {SUPPLIER_FILE}"
        )

    df = pd.read_csv(SUPPLIER_FILE)

    if df.empty:
        raise ValueError("Supplier performance report is empty.")

    return df


def get_all_suppliers():
    """Return performance records for all suppliers."""

    df = load_supplier_data()
    return df.to_dict(orient="records")


def get_supplier(supplier_id):
    """Return performance details for one supplier."""

    df = load_supplier_data()

    result = df[
        df["supplier_id"].astype(str).str.upper()
        == supplier_id.strip().upper()
    ]

    if result.empty:
        return None

    return result.iloc[0].to_dict()


def get_supplier_summary():
    """Return overall supplier statistics."""

    df = load_supplier_data()

    return {
        "total_suppliers": int(len(df)),
        "total_orders": int(df["total_orders"].sum()),
        "total_received": int(df["received_orders"].sum()),
        "total_open": int(df["open_orders"].sum()),
        "total_delayed": int(df["delayed_open_orders"].sum())
    }
