import os
import json
from collections import Counter, defaultdict

jsonl_path = r"d:\SonicMaster_Reproducing\data\metadata\SonicMasterdataset.jsonl"

print("==========================================================")
print("  SONICMASTER METADATA AUDIT (STEP 01 — MANIFEST)        ")
print("==========================================================")

total_rows = 0
splits_count = Counter()
split_sources = defaultdict(set)
split_sample_ids = defaultdict(set)
test_variants = Counter()
test_source_variants = defaultdict(list)
test_deg_count = Counter()
test_deg_types = Counter()
test_hidden_clipping_count = Counter()

with open(jsonl_path, "r", encoding="utf-8") as f:
    for line_idx, line in enumerate(f):
        if not line.strip():
            continue
        total_rows += 1
        item = json.loads(line)
        
        sample_id = item.get("id")
        source_id = str(item.get("source_id"))
        split = item.get("split", "unknown")
        
        splits_count[split] += 1
        split_sources[split].add(source_id)
        split_sample_ids[split].add(sample_id)
        
        if split == "test":
            # Extract variant from ID, e.g. "1000079_deg1" -> "deg1"
            variant = sample_id.split("_")[-1] if "_" in sample_id else "unknown"
            test_variants[variant] += 1
            test_source_variants[source_id].append(variant)
            
            degs = item.get("degradations", [])
            num_degs = len(degs)
            test_deg_count[num_degs] += 1
            for d in degs:
                test_deg_types[d] += 1
                
            hc = item.get("hidden_clipping", [False, 0])
            is_hc = hc[0] if isinstance(hc, list) and len(hc) > 0 else bool(hc)
            test_hidden_clipping_count[is_hc] += 1

print(f"Total Rows: {total_rows}")
print("\n--- SPLIT BREAKDOWN ---")
for s, count in splits_count.items():
    print(f"Split '{s}': {count} samples, {len(split_sources[s])} unique source_ids")

print("\n--- SOURCE-DISJOINT CHECK ---")
splits = list(splits_count.keys())
overlap_found = False
for i in range(len(splits)):
    for j in range(i + 1, len(splits)):
        s1, s2 = splits[i], splits[j]
        intersection = split_sources[s1].intersection(split_sources[s2])
        if intersection:
            print(f"[FAIL] Overlap between '{s1}' and '{s2}': {len(intersection)} source_ids!")
            overlap_found = True
        else:
            print(f"[PASS] Splits '{s1}' and '{s2}' are strictly source-disjoint (0 overlapping sources).")

if not overlap_found:
    print("[PASS] STRICT SOURCE-DISJOINT PROPERTY VERIFIED ACROSS ALL SPLITS.")

print("\n--- TEST SET DEEP DIVE (Target: 1,000 sources x 7 variants = 7,000 samples) ---")
test_total = splits_count.get("test", 0)
test_unique_sources = len(split_sources.get("test", set()))
print(f"Total test samples: {test_total}")
print(f"Unique test sources: {test_unique_sources}")

# Check variant counts per source
variant_count_per_source = Counter(len(v) for v in test_source_variants.values())
print(f"Distribution of variant counts per test source: {dict(variant_count_per_source)}")

print("\nVariant breakdown in test set:")
for v, cnt in sorted(test_variants.items()):
    print(f"  {v}: {cnt}")

print("\nDegradation count breakdown in test set (Single vs Multiple):")
for num_d, cnt in sorted(test_deg_count.items()):
    print(f"  {num_d} degradations: {cnt} samples")

single_count = test_deg_count.get(1, 0)
multiple_count = sum(test_deg_count[k] for k in test_deg_count if k > 1)
print(f"  -> Single variant count: {single_count} (Paper expectation: 4,000)")
print(f"  -> Double + Triple variant count: {multiple_count} (Paper expectation: 3,000)")

print("\nDegradation categories in test set:")
for d_type, cnt in sorted(test_deg_types.items()):
    print(f"  {d_type}: {cnt} occurrences")

print("\nHidden clipping in test set:")
for hc_val, cnt in test_hidden_clipping_count.items():
    print(f"  Hidden clipping == {hc_val}: {cnt} samples")

print("==========================================================")
