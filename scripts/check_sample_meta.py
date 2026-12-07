import csv

with open('data/manifests/test_manifest.csv', 'r', encoding='utf-8') as f:
    r = csv.DictReader(f)
    for row in r:
        if row['source_id'] in ['1115233', '1464612']:
            print(f"{row['sample_id']} | var={row['variant']} | group={row['degradation_group']} | degs={row['degradations']} | prompt='{row['prompt']}'")
