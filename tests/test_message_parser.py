
from core.message_parser import parse_maintenance_message

print("=" * 60)
print("MAINTENANCE MESSAGE PARSER TEST")
print("=" * 60)

# Test 1: Complete urgent request
message1 = (
    "Machine M01 needs 3 BRG-204 bearings "
    "urgently within 24 hours."
)

result1 = parse_maintenance_message(message1)

print("\nTEST 1: COMPLETE REQUEST")
print(result1)

assert result1["machine_id"] == "M01"
assert result1["part_code"] == "BRG-204"
assert result1["quantity"] == 3
assert result1["urgency"] == "HIGH"
assert result1["required_within_hours"] == 24
assert result1["missing_fields"] == []

# Test 2: Missing information
message2 = "Machine M01 needs BRG-204 urgently."

result2 = parse_maintenance_message(message2)

print("\nTEST 2: INCOMPLETE REQUEST")
print(result2)

assert result2["machine_id"] == "M01"
assert result2["part_code"] == "BRG-204"
assert result2["quantity"] is None
assert result2["status"] == "CLARIFICATION REQUIRED"

# Test 3: Delivery time in days
message3 = "Machine M05 requires 2 BRG-204 within 3 days."

result3 = parse_maintenance_message(message3)

print("\nTEST 3: DELIVERY TIME")
print(result3)

assert result3["required_within_hours"] == 72

# Test 4: Empty message
result4 = parse_maintenance_message("")

print("\nTEST 4: EMPTY MESSAGE")
print(result4)

assert result4["status"] == "CLARIFICATION REQUIRED"

print("\nALL MESSAGE PARSER TESTS PASSED")
