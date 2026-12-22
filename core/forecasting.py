
from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
FORECAST_FILE = BASE_DIR / "outputs" / "demand_forecasts.csv"


def load_forecasts():
    """Load precomputed demand forecasts."""

    if not FORECAST_FILE.exists():
        raise FileNotFoundError(
            f"Forecast file not found: {FORECAST_FILE}"
        )

    df = pd.read_csv(FORECAST_FILE)

    required_columns = [
        "part_code",
        "history_weeks",
        "confidence",
        "forecast_7_days",
        "forecast_30_days",
        "forecast_90_days",
        "method"
    ]

    missing = set(required_columns) - set(df.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    return df


def get_all_forecasts():
    """Return forecasts for all spare parts."""

    df = load_forecasts()
    return df.to_dict(orient="records")


def get_part_forecast(part_code):
    """Return forecast for one spare part."""

    df = load_forecasts()

    result = df[
        df["part_code"].str.upper() == part_code.strip().upper()
    ]

    if result.empty:
        return None

    return result.iloc[0].to_dict()


def get_forecast_summary():
    """Return overall forecasting statistics."""

    df = load_forecasts()

    return {
        "total_parts": int(len(df)),
        "high_confidence": int(
            (df["confidence"] == "High").sum()
        ),
        "medium_confidence": int(
            (df["confidence"] == "Medium").sum()
        ),
        "low_confidence": int(
            (df["confidence"] == "Low").sum()
        ),
        "average_30_day_demand": round(
            float(df["forecast_30_days"].mean()), 2
        ),
        "average_90_day_demand": round(
            float(df["forecast_90_days"].mean()), 2
        )
    }
