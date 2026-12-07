import urllib.request
import json
import os

print("Fetching dataset file info from Hugging Face API...")
api_url = "https://huggingface.co/api/datasets/amaai-lab/SonicMasterDataset/revision/04cc0dd51ff748b41373308d9ee152796c840233"
req = urllib.request.Request(api_url, headers={"User-Agent": "SonicMaster-Manifest"})
with urllib.request.urlopen(req, timeout=30) as res:
    data = json.loads(res.read().decode('utf-8'))

siblings = data.get('siblings', [])
print(f"Total siblings: {len(siblings)}")

# Find SonicMasterdataset.jsonl and sample json files
jsonl_file = [s for s in siblings if s['rfilename'].endswith('.jsonl')]
json_files = [s for s in siblings if s['rfilename'].endswith('.json')]
parquet_files = [s for s in siblings if s['rfilename'].endswith('.parquet')]

print(f"JSONL files: {[s['rfilename'] for s in jsonl_file]}")
print(f"Number of JSON files: {len(json_files)}")
print(f"First 5 JSON files: {[s['rfilename'] for s in json_files[:5]]}")
print(f"Number of Parquet files: {len(parquet_files)}")
print(f"First 5 Parquet files: {[s['rfilename'] for s in parquet_files[:5]]}")

# Check size of SonicMasterdataset.jsonl using HEAD request
url_raw = "https://huggingface.co/datasets/amaai-lab/SonicMasterDataset/raw/04cc0dd51ff748b41373308d9ee152796c840233/SonicMasterdataset.jsonl"
req_head = urllib.request.Request(url_raw, method='HEAD', headers={"User-Agent": "SonicMaster-Manifest"})
try:
    with urllib.request.urlopen(req_head, timeout=30) as res_head:
        length = res_head.headers.get('Content-Length')
        print(f"SonicMasterdataset.jsonl Content-Length: {length} bytes ({int(length)/(1024*1024):.2f} MB)")
except Exception as e:
    print(f"HEAD request failed: {e}")

# Check 00001.json
url_00001 = "https://huggingface.co/datasets/amaai-lab/SonicMasterDataset/raw/04cc0dd51ff748b41373308d9ee152796c840233/00001.json"
req_00001 = urllib.request.Request(url_00001, headers={"User-Agent": "SonicMaster-Manifest"})
try:
    with urllib.request.urlopen(req_00001, timeout=30) as res_00001:
        sample_json = json.loads(res_00001.read().decode('utf-8'))
        print("00001.json sample keys / type:", type(sample_json))
        if isinstance(sample_json, dict):
            print("Keys:", list(sample_json.keys())[:10])
            for k in list(sample_json.keys())[:2]:
                print(f"  {k} -> {sample_json[k]}")
        elif isinstance(sample_json, list):
            print(f"Length: {len(sample_json)}")
            print("Item 0:", sample_json[0])
except Exception as e:
    print(f"00001.json fetch failed: {e}")
