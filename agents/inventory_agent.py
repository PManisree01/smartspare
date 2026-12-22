
from pathlib import Path
import pandas as pd

from core.inventory import get_part_inventory
from core.forecasting import get_part_forecast


BASE_DIR = Path(__file__).resolve().parent.parent
COMPATIBILITY_FILE = BASE_DIR / "data" / "compatibility.csv"


def check_machine_compatibility(part_code, machine_id):
    """Check whether a part is approved for a machine."""

    compatibility = pd.read_csv(COMPATIBILITY_FILE)

    match = compatibility[
        (
            compatibility["part_code"].astype(str).str.upper()
            == str(part_code).upper()
        )
        &
        (
            compatibility["machine_id"].astype(str).str.upper()
            == str(machine_id).upper()
        )
    ]

    if match.empty:
        return "UNCONFIRMED"

    return str(match.iloc[0]["status"])


def run_inventory_agent(maintenance_request):
    """Evaluate stock, forecast, compatibility and physical count."""

    part_code = maintenance_request.get("part_code")
    machine_id = maintenance_request.get("machine_id")
    required_qty = maintenance_request.get("quantity")

    if not part_code or not machine_id or required_qty is None:
        return {
            "agent": "Inventory Agent",
            "status": "CLARIFICATION REQUIRED",
            "message": "Machine ID, part code and quantity are required."
        }

    try:
        required_qty = int(required_qty)
    except (TypeError, ValueError):
        return {
            "agent": "Inventory Agent",
            "status": "INVALID REQUEST",
            "message": "Quantity must be a valid number."
        }

    if required_qty <= 0:
        return {
            "agent": "Inventory Agent",
            "status": "INVALID REQUEST",
            "message": "Required quantity must be greater than zero."
        }

    inventory = get_part_inventory(part_code)

    if not inventory:
        return {
            "agent": "Inventory Agent",
            "status": "PART NOT FOUND",
            "part_code": part_code,
            "message": "Part does not exist in inventory records."
        }

    forecast = get_part_forecast(part_code)

    compatibility_status = check_machine_compatibility(
        part_code,
        machine_id
    )

    usable_stock = int(inventory.get("usable_stock", 0))
    confirmed_incoming = int(
        inventory.get("confirmed_incoming", 0)
    )

    shortage = max(0, required_qty - usable_stock)
    count_mismatch = bool(
        inventory.get("count_mismatch", False)
    )

    if compatibility_status.lower() != "approved":
        decision = "BLOCK - COMPATIBILITY REVIEW REQUIRED"

    elif count_mismatch:
        decision = "BLOCK - PHYSICAL COUNT VERIFICATION REQUIRED"

    elif usable_stock >= required_qty:
        decision = "REQUEST CAN BE COVERED BY USABLE STOCK"

    elif usable_stock + confirmed_incoming >= required_qty:
        decision = "PARTIAL STOCK - CONFIRMED INCOMING AVAILABLE"

    else:
        decision = "INSUFFICIENT STOCK - PROCUREMENT REVIEW REQUIRED"

    return {
        "agent": "Inventory Agent",
        "part_code": part_code,
        "machine_id": machine_id,
        "required_quantity": required_qty,
        "usable_stock": usable_stock,
        "confirmed_incoming": confirmed_incoming,
        "shortage_before_incoming": shortage,
        "stockout_risk": inventory.get("stockout_risk"),
        "excess_inventory_risk": inventory.get(
            "excess_inventory_risk"
        ),
        "forecast_30_days": (
            forecast.get("forecast_30_days")
            if forecast else None
        ),
        "compatibility_status": compatibility_status,
        "count_mismatch": count_mismatch,
        "decision": decision,
        "status": "EVALUATION COMPLETE"
    }
