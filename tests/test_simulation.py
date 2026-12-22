
from core.simulation import (
    get_all_simulations,
    get_scenario_names,
    get_scenario_results,
    get_part_simulations,
    get_simulation_summary
)

print("WHAT-IF SIMULATION BACKEND TEST")

summary = get_simulation_summary()
print("\nSIMULATION SUMMARY:")
print(summary)

scenarios = get_scenario_names()
print("\nAVAILABLE SCENARIOS:")
print(scenarios)

normal = get_scenario_results("NORMAL")
print("\nNORMAL SCENARIO RECORDS:", len(normal))

brg_results = get_part_simulations("BRG-204")
print("\nBRG-204 SIMULATION RESULTS:")
for result in brg_results:
    print(
        result["scenario"],
        "| Suggested quantity:",
        result["suggested_order_qty"],
        "| Risk:",
        result["stock_risk"]
    )

all_results = get_all_simulations()

assert summary["total_records"] == 135
assert summary["total_scenarios"] == 5
assert summary["total_parts"] == 27
assert len(normal) == 27
assert len(brg_results) == 5
assert len(all_results) == 135

print("\nALL SIMULATION TESTS PASSED")
