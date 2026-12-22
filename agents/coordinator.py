
import math

from core.message_parser import parse_maintenance_message
from core.inventory import get_part_inventory

from agents.inventory_agent import run_inventory_agent
from agents.procurement_agent import run_procurement_agent


def run_coordinator(message, request_date=None):
    """Coordinate maintenance, inventory and procurement agents."""

    # STEP 1: Parse maintenance request.
    parsed_request = parse_maintenance_message(message)

    if parsed_request.get("missing_fields"):
        return {
            "coordinator": "Multi-Agent Coordinator",
            "status": "CLARIFICATION REQUIRED",
            "parsed_request": parsed_request,
            "message": "Required maintenance details are missing.",
        }

    part_code = parsed_request.get("part_code")

    # STEP 2: Run Inventory Agent.
    inventory_result = run_inventory_agent(parsed_request)

    if inventory_result.get("status") != "EVALUATION COMPLETE":
        return {
            "coordinator": "Multi-Agent Coordinator",
            "status": "INVENTORY CHECK BLOCKED",
            "parsed_request": parsed_request,
            "inventory_result": inventory_result,
        }

    # STEP 3: Retrieve inventory record.
    inventory_record = get_part_inventory(part_code)

    if not inventory_record:
        return {
            "coordinator": "Multi-Agent Coordinator",
            "status": "PART NOT FOUND",
            "parsed_request": parsed_request,
            "inventory_result": inventory_result,
        }

    inventory_assessment = {
        **inventory_result,
        "suggested_order_qty": inventory_record.get(
            "suggested_order_qty", 0
        ),
        "unit_price_inr": inventory_record.get("unit_price_inr"),
        "reorder_trigger": inventory_record.get(
            "reorder_trigger", False
        ),
        "safety_stock": inventory_record.get("safety_stock", 0),
        "forecast_30_days": inventory_record.get(
            "forecast_30_days", 0
        ),
    }

    # STEP 4: Stop if compatibility or physical count needs review.
    if inventory_result.get("decision", "").startswith("BLOCK"):
        return {
            "coordinator": "Multi-Agent Coordinator",
            "status": "PROCUREMENT BLOCKED",
            "parsed_request": parsed_request,
            "inventory_result": inventory_result,
            "message": "Resolve the inventory validation issue first.",
            "automatic_purchase_order": False,
        }

    required_qty = int(parsed_request.get("quantity", 0))
    usable_stock = int(inventory_result.get("usable_stock", 0))
    confirmed_incoming = int(
        inventory_result.get("confirmed_incoming", 0)
    )

    emergency_shortage = max(
        0,
        required_qty - usable_stock - confirmed_incoming
    )

    reorder_trigger = inventory_record.get(
        "reorder_trigger", False
    )

    # STEP 5: Determine purchase quantity.
    if emergency_shortage > 0:
        purchase_quantity = emergency_shortage
        procurement_reason = "MAINTENANCE REQUEST SHORTAGE"

    elif reorder_trigger:
        forecast_30_days = float(
            inventory_record.get("forecast_30_days", 0)
        )

        safety_stock = int(
            inventory_record.get("safety_stock", 0)
        )

        projected_usable_stock = max(
            0,
            usable_stock - required_qty
        )

        purchase_quantity = max(
            0,
            math.ceil(forecast_30_days)
            + safety_stock
            - projected_usable_stock
            - confirmed_incoming
        )

        procurement_reason = (
            "INVENTORY REORDER TRIGGER AFTER MAINTENANCE ALLOCATION"
        )

    else:
        return {
            "coordinator": "Multi-Agent Coordinator",
            "status": "NO PROCUREMENT REQUIRED",
            "parsed_request": parsed_request,
            "inventory_result": inventory_result,
            "message": (
                "Available stock and inventory policy do not "
                "require a purchase draft."
            ),
            "automatic_purchase_order": False,
        }

    if purchase_quantity <= 0:
        return {
            "coordinator": "Multi-Agent Coordinator",
            "status": "NO PROCUREMENT REQUIRED",
            "parsed_request": parsed_request,
            "inventory_result": inventory_result,
            "message": "Calculated purchase quantity is zero.",
            "automatic_purchase_order": False,
        }

    # STEP 6: Run Procurement Agent.
    procurement_request = {
        **parsed_request,
        "purchase_quantity": purchase_quantity,
    }

    procurement_result = run_procurement_agent(
        procurement_request,
        inventory_assessment,
        request_date=request_date,
    )

    # STEP 7: Return combined result.
    return {
        "coordinator": "Multi-Agent Coordinator",
        "status": "WORKFLOW COMPLETED",
        "parsed_request": parsed_request,
        "inventory_result": inventory_result,
        "procurement_reason": procurement_reason,
        "procurement_result": procurement_result,
        "human_approval_required": True,
        "automatic_purchase_order": False,
    }
