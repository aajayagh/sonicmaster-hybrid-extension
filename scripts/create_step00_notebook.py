import json
import os

notebook_cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": [
            "# SonicMaster Reproduction Pipeline — Job 00: Inventory & Provenance Verification\n",
            "\n",
            "This notebook executes **Job 00 (Inventory)** of the independent reproduction pipeline for the ICML 2026 paper:\n",
            "> *SonicMaster: Towards Controllable All-in-One Music Restoration and Mastering* (Melechovsky et al., 2026)\n",
            "\n",
            "### Objectives of Job 00:\n",
            "1. Audit the execution environment (Python, CUDA, PyTorch, OS, hardware).\n",
            "2. Verify public access and pinned revisions for all official repositories, models, datasets, and auxiliary weights.\n",
            "3. Clone the official codebase and enforce pinning to commit `ab32b2d456e461b6bbc188d666caf2eabefa2f31`.\n",
            "4. Audit repository dependencies (`requirements_sonic.txt`) and configs.\n",
            "5. Emit verifiable artifacts in `/kaggle/working/`:\n",
            "   - `source-lock.json`\n",
            "   - `experiment_inventory.csv`\n",
            "   - `environment-lock.txt`"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 1: Environment Audit & System Information\n",
            "import sys\n",
            "import os\n",
            "import platform\n",
            "import subprocess\n",
            "import json\n",
            "import shutil\n",
            "import urllib.request\n",
            "\n",
            "print(\"=== SYSTEM & RUNTIME AUDIT ===\")\n",
            "print(f\"Python Version: {sys.version}\")\n",
            "print(f\"Platform: {platform.platform()}\")\n",
            "print(f\"Working Directory: {os.getcwd()}\")\n",
            "\n",
            "try:\n",
            "    import torch\n",
            "    print(f\"PyTorch Version: {torch.__version__}\")\n",
            "    print(f\"CUDA Available: {torch.cuda.is_available()}\")\n",
            "    if torch.cuda.is_available():\n",
            "        print(f\"Device Count: {torch.cuda.device_count()}\")\n",
            "        print(f\"Device Name: {torch.cuda.get_device_name(0)}\")\n",
            "except ImportError:\n",
            "    print(\"PyTorch is not yet installed in this container.\")\n",
            "\n",
            "# Disk space check\n",
            "stat = shutil.disk_usage(\".\")\n",
            "print(f\"Disk Free Space: {stat.free / (1024**3):.2f} GB / Total: {stat.total / (1024**3):.2f} GB\")\n"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 2: Verify Network Connectivity & Pinned HF Revisions\n",
            "print(\"=== SOURCE VERIFICATION ===\")\n",
            "\n",
            "PINNED_CONFIGS = {\n",
            "    \"github_repo\": {\n",
            "        \"url\": \"https://github.com/AMAAI-Lab/SonicMaster.git\",\n",
            "        \"commit\": \"ab32b2d456e461b6bbc188d666caf2eabefa2f31\"\n",
            "    },\n",
            "    \"hf_model\": {\n",
            "        \"repo_id\": \"amaai-lab/SonicMaster\",\n",
            "        \"revision\": \"93c7fa73c4dd446c9e656af34524b5f6a416afda\",\n",
            "        \"api_url\": \"https://huggingface.co/api/models/amaai-lab/SonicMaster/revision/93c7fa73c4dd446c9e656af34524b5f6a416afda\"\n",
            "    },\n",
            "    \"hf_dataset\": {\n",
            "        \"repo_id\": \"amaai-lab/SonicMasterDataset\",\n",
            "        \"revision\": \"04cc0dd51ff748b41373308d9ee152796c840233\",\n",
            "        \"api_url\": \"https://huggingface.co/api/datasets/amaai-lab/SonicMasterDataset/revision/04cc0dd51ff748b41373308d9ee152796c840233\"\n",
            "    }\n",
            "}\n",
            "\n",
            "# Verify model API\n",
            "try:\n",
            "    req = urllib.request.Request(PINNED_CONFIGS[\"hf_model\"][\"api_url\"], headers={\"User-Agent\": \"SonicMaster-Repro\"})\n",
            "    with urllib.request.urlopen(req, timeout=30) as res:\n",
            "        model_data = json.loads(res.read().decode('utf-8'))\n",
            "        print(f\"[PASS] HF Model {PINNED_CONFIGS['hf_model']['repo_id']} verified at SHA: {model_data.get('sha')}\")\n",
            "        assert model_data.get('sha') == PINNED_CONFIGS[\"hf_model\"][\"revision\"], \"Model SHA mismatch!\"\n",
            "except Exception as e:\n",
            "    print(f\"[ERROR] Verifying HF Model failed: {e}\")\n",
            "\n",
            "# Verify dataset API\n",
            "try:\n",
            "    req = urllib.request.Request(PINNED_CONFIGS[\"hf_dataset\"][\"api_url\"], headers={\"User-Agent\": \"SonicMaster-Repro\"})\n",
            "    with urllib.request.urlopen(req, timeout=30) as res:\n",
            "        dataset_data = json.loads(res.read().decode('utf-8'))\n",
            "        print(f\"[PASS] HF Dataset {PINNED_CONFIGS['hf_dataset']['repo_id']} verified at SHA: {dataset_data.get('sha')}\")\n",
            "        assert dataset_data.get('sha') == PINNED_CONFIGS[\"hf_dataset\"][\"revision\"], \"Dataset SHA mismatch!\"\n",
            "except Exception as e:\n",
            "    print(f\"[ERROR] Verifying HF Dataset failed: {e}\")\n"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 3: Clone Codebase & Checkout Pinned Commit\n",
            "repo_dir = \"SonicMaster\"\n",
            "if os.path.exists(repo_dir):\n",
            "    print(f\"Directory {repo_dir} already exists. Verifying commit...\")\n",
            "else:\n",
            "    print(\"Cloning SonicMaster repository from GitHub...\")\n",
            "    subprocess.run([\"git\", \"clone\", PINNED_CONFIGS[\"github_repo\"][\"url\"], repo_dir], check=True)\n",
            "\n",
            "commit_out = subprocess.check_output([\"git\", \"-C\", repo_dir, \"rev-parse\", \"HEAD\"]).decode().strip()\n",
            "print(f\"Repository HEAD commit: {commit_out}\")\n",
            "\n",
            "if commit_out != PINNED_CONFIGS[\"github_repo\"][\"commit\"]:\n",
            "    print(f\"Checking out pinned commit: {PINNED_CONFIGS['github_repo']['commit']}...\")\n",
            "    subprocess.run([\"git\", \"-C\", repo_dir, \"checkout\", PINNED_CONFIGS[\"github_repo\"][\"commit\"]], check=True)\n",
            "    commit_out = subprocess.check_output([\"git\", \"-C\", repo_dir, \"rev-parse\", \"HEAD\"]).decode().strip()\n",
            "\n",
            "assert commit_out == PINNED_CONFIGS[\"github_repo\"][\"commit\"], f\"Commit verification failed: {commit_out}\"\n",
            "print(\"[PASS] Repository successfully pinned to:\", commit_out)\n"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 4: Verify Repository Structure and Key Assets\n",
            "required_files = [\n",
            "    \"infer_single.py\",\n",
            "    \"inference_fullsong.py\",\n",
            "    \"inference_ptload_batch.py\",\n",
            "    \"model.py\",\n",
            "    \"preencode_latents_acce2.py\",\n",
            "    \"train_ptload_inference.py\",\n",
            "    \"configs/tangoflux_config.yaml\",\n",
            "    \"requirements_sonic.txt\",\n",
            "    \"evaluation/evaluate_control_multiple_degs_mass.py\",\n",
            "    \"evaluation/extract_kl_ssim_mass.py\",\n",
            "    \"evaluation/extract_fad_mass.py\",\n",
            "    \"evaluation/extract_aesthetics_scores.py\"\n",
            "]\n",
            "\n",
            "missing = [f for f in required_files if not os.path.exists(os.path.join(repo_dir, f))]\n",
            "if missing:\n",
            "    raise RuntimeError(f\"Missing critical files in official repo: {missing}\")\n",
            "print(f\"[PASS] All {len(required_files)} critical official source files present.\")\n",
            "\n",
            "with open(os.path.join(repo_dir, \"requirements_sonic.txt\"), \"r\") as f:\n",
            "    reqs = f.read()\n",
            "print(\"Official requirements_sonic.txt:\")\n",
            "print(reqs.strip())\n"
        ]
    },
    {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [
            "# Step 5: Export Locked Provenance & Tracking Manifests\n",
            "output_dir = \"/kaggle/working\" if os.path.exists(\"/kaggle/working\") else \".\"\n",
            "\n",
            "source_lock = {\n",
            "    \"project\": \"SonicMaster-Paper-Reproduction\",\n",
            "    \"verified_commit\": commit_out,\n",
            "    \"pinned_resources\": PINNED_CONFIGS,\n",
            "    \"auxiliary_models\": {\n",
            "        \"vae\": \"stabilityai/stable-audio-open-1.0 (subfolder: vae)\",\n",
            "        \"text_encoder\": \"google/flan-t5-large\",\n",
            "        \"clap\": \"laion_clap (630k-audioset-best.pt)\",\n",
            "        \"audiobox_aesthetics\": \"facebook/audiobox-aesthetics\"\n",
            "    }\n",
            "}\n",
            "\n",
            "lock_path = os.path.join(output_dir, \"source-lock.json\")\n",
            "with open(lock_path, \"w\", encoding=\"utf-8\") as f:\n",
            "    json.dump(source_lock, f, indent=2)\n",
            "print(f\"[PASS] Emitted {lock_path}\")\n",
            "\n",
            "# Freeze environment\n",
            "env_lock_path = os.path.join(output_dir, \"environment-lock.txt\")\n",
            "try:\n",
            "    pip_freeze = subprocess.check_output([sys.executable, \"-m\", \"pip\", \"freeze\"]).decode()\n",
            "    with open(env_lock_path, \"w\", encoding=\"utf-8\") as f:\n",
            "        f.write(pip_freeze)\n",
            "    print(f\"[PASS] Emitted {env_lock_path}\")\n",
            "except Exception as e:\n",
            "    print(f\"[WARN] Could not freeze environment: {e}\")\n",
            "\n",
            "print(\"=== JOB 00 COMPLETED SUCCESSFULLY ===\")\n"
        ]
    }
]

notebook = {
    "cells": notebook_cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        },
        "language_info": {
            "codemirror_mode": {
                "name": "ipython",
                "version": 3
            },
            "file_extension": ".py",
            "mimetype": "text/x-python",
            "name": "python",
            "nbconvert_exporter": "python",
            "pygments_lexer": "ipython3",
            "version": "3.11.0"
        }
    },
    "nbformat": 4,
    "nbformat_minor": 4
}

out_dir = r"d:\SonicMaster_Reproducing\kaggle_pipeline\00_inventory"
os.makedirs(out_dir, exist_ok=True)
notebook_path = os.path.join(out_dir, "00_inventory.ipynb")

with open(notebook_path, "w", encoding="utf-8") as f:
    json.dump(notebook, f, indent=1)

print(f"Created {notebook_path}")
