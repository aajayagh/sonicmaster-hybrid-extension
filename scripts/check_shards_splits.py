import urllib.request
import json

print("Checking first few and last few json shards on Hugging Face...")
# Let's inspect 00001.json, 00002.json, 01800.json, 01894.json
test_shards = ["00001.json", "00002.json", "01000.json", "01800.json", "01890.json", "01894.json"]

for s in test_shards:
    url = f"https://huggingface.co/datasets/amaai-lab/SonicMasterDataset/resolve/04cc0dd51ff748b41373308d9ee152796c840233/{s}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SonicMaster-Checker"})
        with urllib.request.urlopen(req, timeout=15) as res:
            lines = res.readlines()
            splits = set()
            ids = []
            for line in lines:
                if not line.strip(): continue
                d = json.loads(line)
                meta = d.get("meta", {})
                splits.add(meta.get("split"))
                ids.append(d.get("id"))
            print(f"Shard {s}: {len(lines)} items, splits={splits}, ID range={ids[0]} .. {ids[-1]}")
    except Exception as e:
        print(f"Shard {s} failed: {e}")
