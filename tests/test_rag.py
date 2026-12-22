
from core.rag import load_rag_data, retrieve_policy_chunks

print("=" * 60)
print("RAG KNOWLEDGE RETRIEVAL TEST")
print("=" * 60)

# Test 1: Load policy dataset
df = load_rag_data()

print("\nTOTAL DOCUMENT CHUNKS:", len(df))
print("COLUMNS:", list(df.columns))
assert len(df) > 0

# Test 2: Retrieve inventory policy
inventory_results = retrieve_policy_chunks(
    "inventory reorder safety stock",
    request_date="2026-12-22"
)

print("\nINVENTORY POLICY RESULTS:", len(inventory_results))

for result in inventory_results[:3]:
    print(
        result["source_file"],
        "|",
        result["heading"],
        "| Score:",
        result["relevance_score"]
    )

assert inventory_results

# Test 3: July 2026 policy version
july_results = retrieve_policy_chunks(
    "urgent procurement approval purchase manager",
    request_date="2026-07-15"
)

print("\nJULY 2026 RESULTS:", len(july_results))

for result in july_results:
    if "DOC3" in result["source_file"]:
        print("JULY POLICY:", result["source_file"])

# Test 4: December 2026 policy version
december_results = retrieve_policy_chunks(
    "urgent procurement approval purchase manager",
    request_date="2026-12-22"
)

print("\nDECEMBER 2026 RESULTS:", len(december_results))

for result in december_results:
    if "DOC3" in result["source_file"]:
        print("DECEMBER POLICY:", result["source_file"])

print("\nALL BASIC RAG TESTS PASSED")
