
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

ANOMALY_FILE = OUTPUT_DIR / "anomaly_detection_report.csv"


def load_anomalies():
    """Load the precomputed anomaly detection report."""

    if not ANOMALY_FILE.exists():
        raise FileNotFoundError(
            f"Anomaly report not found: {ANOMALY_FILE}"
        )

    df = pd.read_csv(ANOMALY_FILE)

    if df.empty:
        return df

    return df


def get_all_anomalies():
    """Return all detected anomalies."""

    return load_anomalies().to_dict(orient="records")


def get_anomaly_summary():
    """Return anomaly counts by severity."""

    df = load_anomalies()

    if df.empty:
        return {
            "total_anomalies": 0,
            "high_severity": 0,
            "medium_severity": 0,
            "low_severity": 0
        }

    severity = df["severity"].astype(str).str.upper()

    return {
        "total_anomalies": int(len(df)),
        "high_severity": int((severity == "HIGH").sum()),
        "medium_severity": int((severity == "MEDIUM").sum()),
        "low_severity": int((severity == "LOW").sum())
    }



def get_part_anomalies(part_code):
    """Find anomalies associated with a spare part."""

    df = load_anomalies()

    if df.empty:
        return []

    code = part_code.strip().upper()

    reference_match = (
        df["reference"].astype(str).str.upper() == code
    )

    details_match = (
        df["details"].astype(str).str.upper().str.contains(
            code, regex=False, na=False
        )
    )

    result = df[reference_match | details_match]

    return result.to_dict(orient="records")

