import csv
import json
import random
from collections import defaultdict

def main():
    with open('data/manifests/test_manifest.csv', 'r', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))

    by_source = defaultdict(list)
    for r in rows:
        by_source[r['source_id']].append(r)

    sources = sorted(list(by_source.keys()))
    random.seed(42)
    selected_sources = sorted(random.sample(sources, 4))

    print(f"Total test sources: {len(sources)}")
    print(f"Selected 4 pilot sources (seed=42): {selected_sources}")

    pilot_rows = []
    covered_groups = set()
    covered_specifics = set()

    for s in selected_sources:
        s_rows = sorted(by_source[s], key=lambda x: x['variant'])
        for r in s_rows:
            pilot_rows.append(r)
            for g in r['degradations'].split(';'):
                if g.strip():
                    covered_groups.add(g.strip())
            for sp in r['degradations_specifics'].split(';'):
                if sp.strip():
                    covered_specifics.add(sp.strip())

    print(f"\nTotal selected pilot samples: {len(pilot_rows)}")
    print(f"Covered degradation groups ({len(covered_groups)}/5): {sorted(list(covered_groups))}")
    all_groups = {'EQ', 'Dynamics', 'Reverb', 'Amplitude', 'Stereo'}
    missing_groups = all_groups - covered_groups
    print(f"Missing degradation groups: {missing_groups if missing_groups else 'None (100% coverage)'}")
    print(f"Covered specific degradation types ({len(covered_specifics)}): {sorted(list(covered_specifics))}")

    # Write pilot_manifest.csv
    fieldnames = list(rows[0].keys())
    csv_path = 'data/manifests/pilot_manifest.csv'
    with open(csv_path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(pilot_rows)
    print(f"\nExported: {csv_path}")

    # Write pilot_manifest.jsonl
    jsonl_path = 'data/manifests/pilot_manifest.jsonl'
    with open(jsonl_path, 'w', encoding='utf-8') as f:
        for r in pilot_rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(f"Exported: {jsonl_path}")

    print("\n=== PILOT SAMPLE BREAKDOWN ===")
    for r in pilot_rows:
        print(f"  {r['sample_id']:15s} | {r['variant']} | group={r['degradation_group']:6s} | degs={r['degradations']:22s} | specifics={r['degradations_specifics']:18s} | prompt='{r['prompt']}'")

if __name__ == '__main__':
    main()
