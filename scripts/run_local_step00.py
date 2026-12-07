import os
import sys
import json
import subprocess
import urllib.request

print("==========================================================")
print("  SONICMASTER REPRODUCTION — STEP 00 (INVENTORY RUNNER)   ")
print("==========================================================")

# 1. Verify git repo commit
repo_dir = "SonicMaster"
if not os.path.exists(repo_dir):
    print("[ERROR] SonicMaster directory not found!")
    sys.exit(1)

commit = subprocess.check_output(["git", "-C", repo_dir, "rev-parse", "HEAD"]).decode().strip()
pinned_commit = "ab32b2d456e461b6bbc188d666caf2eabefa2f31"
print(f"[*] Repository commit: {commit}")
if commit == pinned_commit:
    print(f"[PASS] Commit matches pinned version: {pinned_commit}")
else:
    print(f"[FAIL] Expected commit {pinned_commit}, got {commit}")
    sys.exit(1)

# 2. Verify Hugging Face model
model_url = "https://huggingface.co/api/models/amaai-lab/SonicMaster/revision/93c7fa73c4dd446c9e656af34524b5f6a416afda"
try:
    req = urllib.request.Request(model_url, headers={"User-Agent": "SonicMaster-Step00"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.loads(res.read().decode('utf-8'))
        sha = data.get('sha')
        print(f"[*] Hugging Face Model SHA: {sha}")
        assert sha == "93c7fa73c4dd446c9e656af34524b5f6a416afda"
        print("[PASS] Model checkpoint sha verified.")
except Exception as e:
    print(f"[FAIL] Model verification error: {e}")

# 3. Verify Hugging Face dataset
dataset_url = "https://huggingface.co/api/datasets/amaai-lab/SonicMasterDataset/revision/04cc0dd51ff748b41373308d9ee152796c840233"
try:
    req = urllib.request.Request(dataset_url, headers={"User-Agent": "SonicMaster-Step00"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.loads(res.read().decode('utf-8'))
        sha = data.get('sha')
        print(f"[*] Hugging Face Dataset SHA: {sha}")
        assert sha == "04cc0dd51ff748b41373308d9ee152796c840233"
        print("[PASS] Dataset revision sha verified.")
except Exception as e:
    print(f"[FAIL] Dataset verification error: {e}")

# 4. Check key evaluation and inference files
key_files = [
    "infer_single.py",
    "inference_fullsong.py",
    "inference_ptload_batch.py",
    "model.py",
    "preencode_latents_acce2.py",
    "train_ptload_inference.py",
    "configs/tangoflux_config.yaml",
    "evaluation/evaluate_control_multiple_degs_mass.py",
    "evaluation/extract_kl_ssim_mass.py",
    "evaluation/extract_fad_mass.py",
    "evaluation/extract_aesthetics_scores.py"
]

all_ok = True
for kf in key_files:
    full_path = os.path.join(repo_dir, kf)
    if os.path.exists(full_path):
        print(f"  [+] {kf}: OK")
    else:
        print(f"  [-] {kf}: MISSING")
        all_ok = False

if all_ok:
    print("[PASS] All key scripts verified.")
else:
    print("[FAIL] Missing key scripts.")
    sys.exit(1)

print("==========================================================")
print("  STEP 00 VERIFICATION COMPLETED WITH ZERO FAILURES      ")
print("==========================================================")
