
from core.search import search_spare_parts

print("INTELLIGENT SPARE PARTS SEARCH TEST")

queries = [
    "BRG-204",
    "conveyor roller bearing",
    "DGBB",
    "Apex Bearings & Drives",
    "M01"
]

for query in queries:
    results = search_spare_parts(query)

    print(f"\nQUERY: {query}")
    print("RESULT COUNT:", len(results))

    for result in results[:3]:
        print(
            result["part_code"],
            "|",
            result["description"],
            "| Score:",
            result["similarity_score"]
        )

assert search_spare_parts("BRG-204")
assert search_spare_parts("conveyor roller bearing")
assert search_spare_parts("DGBB")
assert search_spare_parts("Apex Bearings & Drives")
assert search_spare_parts("M01")

print("\nALL SEARCH TESTS PASSED")
