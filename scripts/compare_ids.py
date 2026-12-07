import json

# Check first 5 IDs in 00001.json vs SonicMasterdataset.jsonl
with open(r"d:\SonicMaster_Reproducing\data\metadata\SonicMasterdataset.jsonl", "r", encoding="utf-8") as f:
    first_jsonl_ids = [json.loads(f.readline())["id"] for _ in range(10)]

print("First 10 IDs in SonicMasterdataset.jsonl:")
for i in first_jsonl_ids:
    print(" ", i)
