
from core.inventory import (
    get_inventory_overview,
    get_part_inventory,
    get_all_inventory
)

print("INVENTORY BACKEND TEST")

overview = get_inventory_overview()
print("\nINVENTORY OVERVIEW:")
print(overview)

result = get_part_inventory("BRG-204")
print("\nBRG-204 INVENTORY:")
print(result)

all_parts = get_all_inventory()
print("\nTOTAL INVENTORY RECORDS:", len(all_parts))

assert overview["total_parts"] == 27
assert result is not None
assert result["usable_stock"] == 8
assert len(all_parts) == 27

print("\nALL INVENTORY TESTS PASSED")
