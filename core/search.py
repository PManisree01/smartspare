
from pathlib import Path
import pandas as pd
import re
from difflib import SequenceMatcher

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def load_search_data():
    """Load spare parts and supplier information."""

    parts = pd.read_csv(DATA_DIR / "parts.csv")
    suppliers = pd.read_csv(DATA_DIR / "suppliers.csv")
    compatibility = pd.read_csv(DATA_DIR / "compatibility.csv")

    return parts, suppliers, compatibility


def normalize_text(value):
    """Normalize text for matching."""

    if pd.isna(value):
        return ""

    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def search_spare_parts(query, limit=10):
    """Search spare parts using codes, names and related information."""

    if not query or not query.strip():
        return []

    parts, suppliers, compatibility = load_search_data()

    search_query = normalize_text(query)
    results = []

    for _, part in parts.iterrows():
        supplier_id = str(part.get("supplier_id", ""))

        supplier_match = suppliers[
        suppliers["supplier_id"].astype(str) == supplier_id
        ]

        supplier_name = (
        supplier_match.iloc[0]["name"]
        if not supplier_match.empty
        else "Unknown"
       )

        fields = {
            "part_code": part.get("part_code", ""),
            "description": part.get("description", ""),
            "common_name": part.get("common_name", ""),
            "abbreviation": part.get("abbreviation", ""),
            "supplier_id": part.get("supplier_id", ""),
            "supplier_name": supplier_name,
            "compatible_machines": part.get("compatible_machines", "")
            
        }

        scores = []

        for field_name, value in fields.items():

            text = normalize_text(value)

            if not text:
                continue

            if search_query == text:
                scores.append(1.0)

            elif search_query in text:
                scores.append(0.85)

            else:
                scores.append(
                    SequenceMatcher(
                        None,
                        search_query,
                        text
                    ).ratio()
                )

        score = max(scores, default=0)

        if score >= 0.35:

          code = str(part["part_code"])

          compatible = compatibility[
          compatibility["part_code"].astype(str).str.upper()
          == code.upper()
          ]

          compatibility_info = compatible.to_dict(
          orient="records"
          )

          results.append({
          "part_code": code,
          "description": part.get("description", ""),
          "common_name": part.get("common_name", ""),
          "abbreviation": part.get("abbreviation", ""),
          "supplier_name": supplier_name,
          "compatible_machines": part.get(
            "compatible_machines", ""
          ),
          "compatibility_details": compatibility_info,
          "similarity_score": round(score, 3)
    })

    results.sort(
        key=lambda item: item["similarity_score"],
        reverse=True
    )

    return results[:limit]
