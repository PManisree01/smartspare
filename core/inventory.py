
from pathlib import Path
import pandas as pd
import math

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"


def load_inventory_data():
    inventory = pd.read_csv(DATA_DIR / "inventory.csv")
    parts = pd.read_csv(DATA_DIR / "parts.csv")
    risk = pd.read_csv(OUTPUT_DIR / "inventory_risk_analysis.csv")
    return inventory, parts, risk


def get_inventory_overview():
    inventory, parts, risk = load_inventory_data()

    return {
        "total_parts": int(len(inventory)),
        "total_on_hand": int(inventory["on_hand"].sum()),
        "total_reserved": int(inventory["reserved"].sum()),
        "total_usable": int(
            (inventory["on_hand"] - inventory["reserved"]).sum()
        ),
        "high_stockout_risk": int(
            (risk["stockout_risk"] == "HIGH").sum()
        ),
        "medium_stockout_risk": int(
            (risk["stockout_risk"] == "MEDIUM").sum()
        ),
        "high_excess_risk": int(
            (risk["excess_inventory_risk"] == "HIGH").sum()
        )
    }


def get_part_inventory(part_code):
    inventory, parts, risk = load_inventory_data()

    code = part_code.strip().upper()

    stock = inventory[
        inventory["part_code"].str.upper() == code
    ]

    if stock.empty:
        return None

    part = parts[
        parts["part_code"].str.upper() == code
    ]

    risk_row = risk[
        risk["part_code"].str.upper() == code
    ]

    result = stock.iloc[0].to_dict()

    if not part.empty:
        result.update(part.iloc[0].to_dict())

    if not risk_row.empty:
        result.update(risk_row.iloc[0].to_dict())

    result["usable_stock"] = (
        int(result["on_hand"]) - int(result["reserved"])
    )

    return result


def get_all_inventory():
    inventory, parts, risk = load_inventory_data()

    result = inventory.merge(
        parts,
        on="part_code",
        how="left"
    )

    result = result.merge(
        risk,
        on="part_code",
        how="left",
        suffixes=("", "_risk")
    )

    result["usable_stock"] = (
        result["on_hand"] - result["reserved"]
    )

    return result.to_dict(orient="records")
