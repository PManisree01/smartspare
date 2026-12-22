
from core.suppliers import (
    get_all_suppliers,
    get_supplier,
    get_supplier_summary
)

print("SUPPLIER BACKEND TEST")

summary = get_supplier_summary()
print("\nSUPPLIER SUMMARY:")
print(summary)

supplier = get_supplier("S001")
print("\nS001 SUPPLIER DETAILS:")
print(supplier)

all_suppliers = get_all_suppliers()
print("\nTOTAL SUPPLIERS:", len(all_suppliers))

assert summary["total_suppliers"] == 4
assert supplier is not None
assert supplier["supplier_name"] == "Apex Bearings & Drives"
assert len(all_suppliers) == 4

print("\nALL SUPPLIER TESTS PASSED")
