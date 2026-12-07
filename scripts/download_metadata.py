import os
import sys
import time
import urllib.request
import hashlib

url = "https://huggingface.co/datasets/amaai-lab/SonicMasterDataset/resolve/04cc0dd51ff748b41373308d9ee152796c840233/SonicMasterdataset.jsonl"
expected_sha256 = "33dde207934aa8ef167bf601a7777d07cd6d8a6b758c18b2e51e836d02ff39bb"
dest_dir = r"d:\SonicMaster_Reproducing\data\metadata"
os.makedirs(dest_dir, exist_ok=True)
dest_path = os.path.join(dest_dir, "SonicMasterdataset.jsonl")
part_path = dest_path + ".part"

print(f"Downloading {url} to {dest_path}...")
start_time = time.time()

# Check if already exists and matches hash
if os.path.exists(dest_path):
    print("File exists, checking SHA-256...")
    h = hashlib.sha256()
    with open(dest_path, "rb") as f:
        while chunk := f.read(1024*1024):
            h.update(chunk)
    if h.hexdigest() == expected_sha256:
        print(f"[PASS] File already exists and verified SHA-256: {h.hexdigest()}")
        sys.exit(0)
    else:
        print("[WARN] Hash mismatch, re-downloading...")

req = urllib.request.Request(url, headers={"User-Agent": "SonicMaster-Downloader"})
with urllib.request.urlopen(req, timeout=60) as resp, open(part_path, "wb") as out_f:
    total_size = int(resp.headers.get("Content-Length", 0))
    downloaded = 0
    last_print = 0
    h = hashlib.sha256()
    
    while chunk := resp.read(1024 * 512):
        out_f.write(chunk)
        h.update(chunk)
        downloaded += len(chunk)
        if time.time() - last_print > 3:
            last_print = time.time()
            pct = (downloaded / total_size * 100) if total_size else 0
            mb = downloaded / (1024 * 1024)
            speed = mb / (time.time() - start_time + 1e-5)
            print(f"Downloaded: {mb:.1f} MB ({pct:.1f}%) at {speed:.2f} MB/s")

# Verify hash
calc_hash = h.hexdigest()
print(f"Calculated SHA-256: {calc_hash}")
if calc_hash == expected_sha256:
    if os.path.exists(dest_path):
        os.remove(dest_path)
    os.rename(part_path, dest_path)
    print(f"[SUCCESS] Download completed and verified in {time.time() - start_time:.1f}s")
else:
    print(f"[ERROR] Hash mismatch! Expected {expected_sha256}, got {calc_hash}")
    sys.exit(1)
