
from core.forecasting import (
    get_all_forecasts,
    get_part_forecast,
    get_forecast_summary
)

print("FORECASTING BACKEND TEST")

forecasts = get_all_forecasts()
print("Total parts:", len(forecasts))

result = get_part_forecast("BRG-204")
print("\nBRG-204 FORECAST:")
print(result)

summary = get_forecast_summary()
print("\nFORECAST SUMMARY:")
print(summary)

assert len(forecasts) == 27
assert result is not None
assert result["forecast_30_days"] == 16.28

print("\nALL FORECASTING TESTS PASSED")
