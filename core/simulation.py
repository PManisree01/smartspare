
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

SIMULATION_FILE = OUTPUT_DIR / "what_if_simulation_report.csv"


def load_simulation_data():
    """Load the prepared what-if simulation report."""

    if not SIMULATION_FILE.exists():
        raise FileNotFoundError(
            f"Simulation report not found: {SIMULATION_FILE}"
        )

    df = pd.read_csv(SIMULATION_FILE)

    if df.empty:
        raise ValueError("Simulation report is empty.")

    return df


def get_all_simulations():
    """Return all prepared simulation records."""

    df = load_simulation_data()
    return df.to_dict(orient="records")


def get_scenario_names():
    """Return available simulation scenarios."""

    df = load_simulation_data()

    return sorted(
        df["scenario"].dropna().astype(str).unique().tolist()
    )


def get_scenario_results(scenario_name):
    """Return results for a selected scenario."""

    df = load_simulation_data()

    result = df[
        df["scenario"].astype(str).str.upper()
        == scenario_name.strip().upper()
    ]

    return result.to_dict(orient="records")


def get_part_simulations(part_code):
    """Return all simulation results for one spare part."""

    df = load_simulation_data()

    result = df[
        df["part_code"].astype(str).str.upper()
        == part_code.strip().upper()
    ]

    return result.to_dict(orient="records")


def get_simulation_summary():
    """Return overall simulation statistics."""

    df = load_simulation_data()

    return {
        "total_records": int(len(df)),
        "total_scenarios": int(df["scenario"].nunique()),
        "total_parts": int(df["part_code"].nunique())
    }
