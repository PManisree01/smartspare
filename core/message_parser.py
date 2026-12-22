
from pathlib import Path
import pandas as pd
import re

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def load_known_parts():
    """Load valid spare-part codes."""

    parts = pd.read_csv(DATA_DIR / "parts.csv")

    return set(
        parts["part_code"]
        .dropna()
        .astype(str)
        .str.upper()
    )


def load_known_machines():
    """Load valid machine IDs."""

    machines = pd.read_csv(DATA_DIR / "machines.csv")

    return set(
        machines["machine_id"]
        .dropna()
        .astype(str)
        .str.upper()
    )


def parse_maintenance_message(message):
    """
    Extract structured information from a maintenance message.
    Missing or uncertain fields are flagged for human clarification.
    """

    if not message or not message.strip():
        return {
            "original_message": message,
            "machine_id": None,
            "part_code": None,
            "quantity": None,
            "urgency": "UNKNOWN",
            "required_within_hours": None,
            "missing_fields": [
                "machine_id",
                "part_code",
                "quantity",
                "required_within_hours"
            ],
            "status": "CLARIFICATION REQUIRED"
        }

    text = message.upper()

    known_parts = load_known_parts()
    known_machines = load_known_machines()

    # Extract machine ID.
    machine_matches = re.findall(
        r"\bM\d{2}\b",
        text
    )

    machine_id = next(
        (m for m in machine_matches if m in known_machines),
        None
    )

    # Extract part code using the known parts catalogue.
    part_code = None

    for code in sorted(known_parts, key=len, reverse=True):
        pattern = (
            r"(?<![A-Z0-9])" +
            re.escape(code) +
            r"(?![A-Z0-9])"
        )

        if re.search(pattern, text):
            part_code = code
            break

    # Remove part code before quantity extraction.
    quantity_text = text

    if part_code:
        quantity_text = re.sub(
            re.escape(part_code),
            " ",
            quantity_text
        )

    # Extract quantity from phrases such as:
    # needs 3, require 3, quantity 3.
    quantity_match = re.search(
        r"\b(?:NEED|NEEDS|REQUIRE|REQUIRES|QTY|QUANTITY)\s*[:=]?\s*(\d+)\b",
        quantity_text
    )

    quantity = (
        int(quantity_match.group(1))
        if quantity_match
        else None
    )

    # Extract required delivery time.
    time_match = re.search(
        r"\b(?:WITHIN|IN|REQUIRED IN)\s*(\d+)\s*(HOURS?|HRS?|DAYS?)\b",
        text
    )

    required_within_hours = None

    if time_match:
        value = int(time_match.group(1))
        unit = time_match.group(2)

        required_within_hours = (
            value * 24
            if unit.startswith("DAY")
            else value
        )

    # Determine urgency.
    urgent_keywords = [
        "URGENT",
        "EMERGENCY",
        "CRITICAL",
        "BREAKDOWN",
        "IMMEDIATELY"
    ]

    if any(word in text for word in urgent_keywords):
        urgency = "HIGH"
    elif any(word in text for word in ["PRIORITY", "SOON"]):
        urgency = "MEDIUM"
    else:
        urgency = "NORMAL"

    missing_fields = []

    if not machine_id:
        missing_fields.append("machine_id")

    if not part_code:
        missing_fields.append("part_code")

    if quantity is None:
        missing_fields.append("quantity")

    if required_within_hours is None:
        missing_fields.append("required_within_hours")

    status = (
        "STRUCTURED REQUEST EXTRACTED"
        if not missing_fields
        else "CLARIFICATION REQUIRED"
    )

    return {
        "original_message": message,
        "machine_id": machine_id,
        "part_code": part_code,
        "quantity": quantity,
        "urgency": urgency,
        "required_within_hours": required_within_hours,
        "missing_fields": missing_fields,
        "status": status
    }
