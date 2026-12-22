
from core.anomalies import (
    get_all_anomalies,
    get_anomaly_summary,
    get_part_anomalies
)

print("ANOMALY BACKEND TEST")

summary = get_anomaly_summary()
print("\nANOMALY SUMMARY:")
print(summary)

all_anomalies = get_all_anomalies()
print("\nTOTAL ANOMALIES:", len(all_anomalies))

sns_anomalies = get_part_anomalies("SNS-PX18")
print("\nSNS-PX18 ANOMALIES:")
print(sns_anomalies)

brg_anomalies = get_part_anomalies("BRG-305")
print("\nBRG-305 ANOMALIES:", len(brg_anomalies))

assert summary["total_anomalies"] == 21
assert summary["high_severity"] == 21
assert len(all_anomalies) == 21
assert len(sns_anomalies) == 1
assert len(brg_anomalies) >= 2

print("\nALL ANOMALY TESTS PASSED")
