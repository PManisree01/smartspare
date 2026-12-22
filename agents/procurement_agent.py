
from pathlib import Path
from datetime import date, datetime

import pandas as pd

from core.suppliers import get_all_suppliers


BASE_DIR = Path(__file__).resolve().parent.parent
CATALOG_FILE = BASE_DIR / "data" / "supplier_catalog.csv"


def get_approval_authority(total_cost, request_date=None):
    """Determine approval authority using the policy effective on the request date."""

    if request_date is None:
        request_date = date.today()

    if isinstance(request_date, str):
        request_date = datetime.strptime(request_date, "%Y-%m-%d").date()

    if request_date >= date(2026, 9, 1):
        if total_cost <= 25000:
            return "Store Manager", "DOC3 v2"
        elif total_cost <= 200000:
            return "Purchase Manager", "DOC3 v2"
        return "Plant Head", "DOC3 v2"

    if total_cost <= 50000:
        return "Store Manager", "DOC3 v1"
    elif total_cost <= 300000:
        return "Purchase Manager", "DOC3 v1"

    return "Plant Head", "DOC3 v1"


def load_supplier_catalog():
    """Load supplier catalogue and validate required columns."""

    if not CATALOG_FILE.exists():
        raise FileNotFoundError(
            f"Supplier catalogue not found: {CATALOG_FILE}"
        )

    catalog = pd.read_csv(CATALOG_FILE)

    required_columns = [
        "supplier_id",
        "part_code",
        "supplier_part_code",
        "unit_price_inr",
        "quoted_lead_days",
        "express_lead_days",
        "available_qty",
    ]

    missing = [
        column for column in required_columns
        if column not in catalog.columns
    ]

    if missing:
        raise ValueError(
            f"Supplier catalogue is missing columns: {missing}"
        )

    catalog["part_code"] = (
        catalog["part_code"].astype(str).str.upper().str.strip()
    )

    return catalog


def find_supplier_options(part_code, quantity, required_within_hours=None):
    """Find available suppliers and compare standard/express delivery."""

    catalog = load_supplier_catalog()

    suppliers = {
        supplier["supplier_id"]: supplier
        for supplier in get_all_suppliers()
    }

    matching = catalog[
        catalog["part_code"] == str(part_code).upper().strip()
    ]

    options = []

    for _, item in matching.iterrows():

        supplier_id = str(item["supplier_id"])
        supplier = suppliers.get(supplier_id)

        if supplier is None:
            continue

        available_qty = int(item["available_qty"])

        if available_qty < quantity:
            continue

        standard_days = float(item["quoted_lead_days"])
        unit_price = float(item["unit_price_inr"])

        standard_cost = unit_price * quantity

        standard_option = {
            "supplier_id": supplier_id,
            "supplier_name": supplier["supplier_name"],
            "supplier_part_code": item["supplier_part_code"],
            "unit_price_inr": unit_price,
            "quantity": quantity,
            "available_qty": available_qty,
            "delivery_type": "STANDARD",
            "lead_days": standard_days,
            "total_cost_inr": round(standard_cost, 2),
            "on_time_rate_pct": supplier["on_time_rate_pct"],
            "express_surcharge_pct": 0,
        }

        options.append(standard_option)

        express_days = item["express_lead_days"]

        if (
            supplier["express_available"] == "Yes"
            and pd.notna(express_days)
        ):
            surcharge = float(supplier["express_surcharge_pct"])
            express_unit_price = unit_price * (1 + surcharge / 100)

            express_option = {
                "supplier_id": supplier_id,
                "supplier_name": supplier["supplier_name"],
                "supplier_part_code": item["supplier_part_code"],
                "unit_price_inr": round(express_unit_price, 2),
                "quantity": quantity,
                "available_qty": available_qty,
                "delivery_type": "EXPRESS",
                "lead_days": float(express_days),
                "total_cost_inr": round(
                    express_unit_price * quantity, 2
                ),
                "on_time_rate_pct": supplier["on_time_rate_pct"],
                "express_surcharge_pct": surcharge,
            }

            options.append(express_option)

    if required_within_hours is not None:
        for option in options:
            option["delivery_feasible"] = (
                option["lead_days"] * 24 <= required_within_hours
            )
    else:
        for option in options:
            option["delivery_feasible"] = True

    # Prefer feasible delivery, shorter lead time, better supplier
    # performance, and then lower total cost.
    options.sort(
        key=lambda option: (
            not option["delivery_feasible"],
            option["lead_days"],
            -option["on_time_rate_pct"],
            option["total_cost_inr"],
        )
    )

    return options


def run_procurement_agent(
    maintenance_request,
    inventory_assessment=None,
    request_date=None,
):
    """
    Procurement Agent:
    Evaluates suppliers and prepares a purchase draft.
    It never creates or sends a purchase order.
    """

    if inventory_assessment is None:
        inventory_assessment = {}

    part_code = maintenance_request.get("part_code")
    machine_id = maintenance_request.get("machine_id")

    if not part_code:
        return {
            "agent": "Procurement Agent",
            "status": "CLARIFICATION REQUIRED",
            "message": "Part code is required.",
        }

    # Determine procurement quantity.
    quantity = maintenance_request.get("purchase_quantity")

    if quantity is None:
        quantity = inventory_assessment.get("suggested_order_qty")

    if quantity is None:
        required_qty = maintenance_request.get("quantity", 0)
        usable_stock = inventory_assessment.get("usable_stock", 0)
        incoming = inventory_assessment.get("confirmed_incoming", 0)

        quantity = max(
            0,
            required_qty - usable_stock - incoming
        )

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        return {
            "agent": "Procurement Agent",
            "status": "INVALID REQUEST",
            "message": "Purchase quantity must be numeric.",
        }

    if quantity <= 0:
        return {
            "agent": "Procurement Agent",
            "status": "NO PURCHASE REQUIRED",
            "purchase_quantity": quantity,
            "message": "No additional quantity is required for this request.",
        }

    # Safety checks before supplier selection.
    compatibility = inventory_assessment.get(
        "compatibility_status", "APPROVED"
    )

    if str(compatibility).lower() != "approved":
        return {
            "agent": "Procurement Agent",
            "status": "BLOCKED",
            "decision": "COMPATIBILITY REVIEW REQUIRED",
            "message": "Procurement cannot proceed until compatibility is approved.",
            "automatic_purchase_order": False,
        }

    if inventory_assessment.get("count_mismatch", False):
        return {
            "agent": "Procurement Agent",
            "status": "BLOCKED",
            "decision": "PHYSICAL COUNT VERIFICATION REQUIRED",
            "message": "Verify the physical stock count before procurement.",
            "automatic_purchase_order": False,
        }

    required_hours = maintenance_request.get(
        "required_within_hours"
    )

    options = find_supplier_options(
        part_code,
        quantity,
        required_hours,
    )

    if not options:
        return {
            "agent": "Procurement Agent",
            "status": "NO SUPPLIER AVAILABLE",
            "part_code": part_code,
            "purchase_quantity": quantity,
            "message": (
                "No supplier has sufficient catalogue availability "
                "for this part and quantity."
            ),
            "automatic_purchase_order": False,
        }

    selected = options[0]

    unit_price = selected["unit_price_inr"]
    total_cost = selected["total_cost_inr"]

    approver, policy_version = get_approval_authority(
        total_cost,
        request_date,
    )

    # Compare supplier catalogue price against the inventory reference.
    reference_price = maintenance_request.get("reference_unit_price")

    if reference_price is None:
        reference_price = inventory_assessment.get("unit_price_inr")

    price_review_required = False

    if reference_price is not None and float(reference_price) > 0:
        difference_pct = (
            abs(unit_price - float(reference_price))
            / float(reference_price)
        ) * 100

        price_review_required = difference_pct > 20
    else:
        difference_pct = None

    purchase_draft = {
        "draft_id": (
            f"DRAFT-{str(part_code).upper()}-"
            f"{date.today().strftime('%Y%m%d')}"
        ),
        "part_code": str(part_code).upper(),
        "machine_id": machine_id,
        "purchase_quantity": quantity,
        "supplier_id": selected["supplier_id"],
        "supplier_name": selected["supplier_name"],
        "supplier_part_code": selected["supplier_part_code"],
        "delivery_type": selected["delivery_type"],
        "quoted_lead_days": selected["lead_days"],
        "unit_price_inr": unit_price,
        "total_cost_inr": total_cost,
        "approval_authority": approver,
        "policy_version": policy_version,
        "price_review_required": price_review_required,
        "price_difference_pct": (
            round(difference_pct, 2)
            if difference_pct is not None else None
        ),
        "approval_status": "NOT APPROVED",
        "purchase_order_status": "NOT CREATED",
        "human_approval_required": True,
    }

    return {
        "agent": "Procurement Agent",
        "status": "PURCHASE DRAFT PREPARED",
        "part_code": str(part_code).upper(),
        "purchase_quantity": quantity,
        "selected_supplier": selected,
        "supplier_options": options,
        "approval_authority": approver,
        "policy_version": policy_version,
        "price_review_required": price_review_required,
        "purchase_draft": purchase_draft,
        "decision": "PREPARE PURCHASE DRAFT FOR HUMAN REVIEW",
        "automatic_purchase_order": False,
        "message": (
            "Purchase draft prepared. Human approval is required. "
            "No purchase order has been created or sent."
        ),
    }
