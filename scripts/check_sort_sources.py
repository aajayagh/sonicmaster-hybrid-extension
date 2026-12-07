import json

# Check source IDs in SonicMasterdataset.jsonl
sources = set()
with open(r"d:\SonicMaster_Reproducing\data\metadata\SonicMasterdataset.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        item = json.loads(line)
        sources.add(str(item["source_id"]))

sorted_sources = sorted(list(sources))
print(f"Total unique sources in SonicMasterdataset.jsonl: {len(sorted_sources)}")
print(f"First 10 sorted sources: {sorted_sources[:10]}")
