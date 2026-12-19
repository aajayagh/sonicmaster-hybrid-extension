# TRACE-B2 POST + M19 - REEVALUATION V4

## Run All, no config edits needed
Import the five GPU notebooks as new Kaggle notebooks. Each has MODE=FULL and ACTION=REEVALUATE in the first code cell. JOB_ID is already set. Attach Restoration64 (same version as B2) and the corresponding extracted B2 report/model folders. GPU T4 or P100, Internet ON if dependencies need installation. Keep REAL_IR_PATH and REAL_IR_SHA256 blank. No HF token, .pt checkpoint, training, or original ZIP preservation required.

| GPU | Job | Original reference ID |
|---|---|---|
|1|J0|c429bfdcec|
|2|J1|05e2cc8c36|
|3|J2|a1c3f25496|
|4|J3|428a7a3ff7|
|5|J4|a8b6decdb6|

## Artifact policy
V4 verifies original reports against embedded FULL pins, validates actual .pth members against either the report-pinned manifest or their own manifest, checks model identity/architecture, strict-loads weights with weights_only=True, and checks finite tensors. It prefers exact originals before inference, never chooses weights based on scores, and rejects corrupted or ambiguous alternate bundles. It works with Kaggle-extracted directories first. Original-pinned and self-consistent alternate artifacts both proceed directly to fresh evaluation. An alternate artifact does not establish original training provenance, even if replay NMSE matches. The reference B2 reports are not rewritten.

## Evaluation
Each job recalculates 444 x 5 = 2,220 B2 rows from actual weights, compares them with the original report, then evaluates 444 x 9 = 3,996 POST replay/ablation rows and 768 x 7 = 5,376 M19 rows. All methods and evaluation code are unchanged from the original M19 proxy protocol. No training; no measured RIR; no FAD/PQ. Across five jobs: 46,860 POST/M19 rows plus 11,100 fresh B2 rows. Independent test remains reserved. Local per-case output; no durable cross-session resume.

## Output and merge
Send TRACE_B2_REEVAL_FULL_J*_reports.zip (one per job). The V4 evaluation output contains actual model member hashes, original comparison, fresh B2 metrics, and POST/M19 metrics. Use 06_TRACE_B2_POST_MERGE_REEVAL_V4_CPU.ipynb, with the five V4 reports (extracted or ZIP) only, Accelerator None, MODE=FULL. The old POST merge is incompatible. Inspect artifact_provenance.csv and interpretation.json. Pooled results with unverified main-job provenance are marked EXPLORATORY; held-out claims require verified training provenance.

## QA and remaining limitations
See QA_V4.txt for executed synthetic tests. All five original FULL reports are pinned and verified, but FULL model files and real Kaggle CUDA sessions are not available in this environment. J1 self-manifest PASS is from the user's Kaggle log. Other FULL model files must still pass V4's actual member checks. Data/library parity is still enforced. If a job stops, send its TRACE_B2_J<job>_ARTIFACT_AUDIT.json and the new log; do not train again blindly.
