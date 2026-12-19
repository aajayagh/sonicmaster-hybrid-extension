# D027 - Intervention-Consistent Flow Matching (IFM)

Research-only protocol. No superiority or novelty claim is made. These studies are separate from D025/D026 hybrid engineering. The main question is whether explicit transport consistency reduces unwanted changes under compatible nuisance interventions without sacrificing the requested restoration. The FULL held-out Restoration64 test split is reserved.

## Run order and data

| Notebook | Default accelerator | Kaggle inputs | FULL scope |
|---|---|---|---|
| D027A | CPU | Restoration64 | 336 quartets, 1008 diagnostic rows |
| D027B | GPU T4 | Restoration64, ResearchBank v1 Final | 24 new paired upstream SonicMaster runs (48 flows), 72 endpoint rows, 72 decoded-geometry rows, plus parity canary |
| D027C | GPU T4 | Restoration64 | 4 objectives x 3 seeds x 600 updates = 7200; 80 calibration pairs, 1120 rows; exports 12 final weights |
| D027D | GPU T4 | Restoration64, D027C FULL output | 336 validation pairs, 4704 rows; fixed C weights only |
| D027E | GPU T4 | Restoration64 | Same 7200 updates on a different multiscale backbone; 336 validation pairs, 4704 rows |
| D027F | CPU | None (sklearn digits bundled dataset) | 4 objectives x 3 seeds x 400 updates = 4800; 672 pairs, 9408 rows; toy cross-domain pilot |

A and F can run independently on CPU now. C and B can run independently once GPU resources are available. D depends on C only. E is independent of C but compare it after D. Run SMOKE before FULL on each Kaggle environment. D SMOKE requires C SMOKE, D FULL requires C FULL. Attach C output as an input dataset; D discovers extracted D027C_models_manifest.json and weights, or final_reports.zip, validates identities and SHA-256. No Checkpoints_2 or A1 CandidateBank is required for any D027 study.

## Kaggle settings

- Python; CPU (Accelerator=None) for A and F; GPU T4 for B/C/D/E. C/D/E can explicitly set ACCELERATOR='CPU' for a slower run; do not change device mid-run. B needs GPU.
- Internet ON, Persistence Files only, Private notebook.
- Add Kaggle Secret HF_CHECKPOINT_TOKEN (write permission for a private HF dataset). Default checkpoint repository: `<username>/sonicmaster-d027[a-f]-resume`.
- Defaults: MODE='FULL', CPU_THREADS=4, RESUME_EXISTING=True, BACKUP_MODE='cloud'. 25 units per batch or 600 s at unit boundaries, 300 s minimum between write attempts, training checkpoint every 50 updates. Backup cadence is per process, not an account-wide quota coordinator. The write/read probe and final flush can involve waiting due to pacing.
- `BACKUP_MODE='restore_only'` reads verified shards from an existing private repo without uploading new data. `BACKUP_MODE='local'` uses local checkpoints only, without requiring a token. Both sacrifice new off-session durability. Never delete the repository while a run is active. Do not share the token.
- Use one writer per benchmark/run. Resume by importing the same notebook and retaining scientific settings and device. Changing scientific identity is rejected instead of mixing checkpoints. The cloud identity is distinct for SMOKE and FULL.
- Only store data you have the rights to store. The D027 checkpoints are metrics and model states, not raw training waveforms/images. Backup verification is based on immutable content-addressed ZIP shards with manifest and SHA-256 read-back.

## Experimental design

AB means apply B, then A; BA means apply A, then B. For either explicitly generated sequence, the desired endpoint is B(x) when instruction requests removal of A only. For commuting compatible linear nuisance transformations, the valid vector relation is v(B(z),t,B(y),c)=B(v(z,t,y,c)). For incompatible operator pairs, never impose that relation; use the explicit supervised endpoints instead. All four arms see both branches of every quartet, the same per-step generated samples, architecture, optimizer, training updates and number of model forwards. The factorial arms are FM, ENDPOINT (+0.25 two-step decoded endpoint loss), TRANSPORT (+0.25 compatible transport loss) and IFM (both). The weights are predeclared rather than chosen on validation. C calibration is diagnostic, not a tuning loop. Inference uses the degraded waveform and requested operator family; no clean target, exact severity, B transform or operator parameters are passed to model. Family labels are controlled instructions, not free-form text. B uses a new explicit text prompt on the pinned upstream SonicMaster and is a geometry audit, not a learned adapter.

Music experiments A/C/D/E use stereo 22,050 Hz, 32,768 samples (~1.486 s), orthogonal block-DCT coordinates without codec reconstruction loss at that sample rate. B uses 44,100 Hz native 30 s upstream context and 10 s central evaluation. C/D/E are newly trained small models, not fine-tuned SonicMaster. E is replication across two small architectures, not transfer to another pretrained backbone. F is a toy 8x8 image pilot; no claims about natural images or speech. Controlled operators are synthetic and some (e.g. circular filtering/shift) are offline mathematical probes, not industry-standard degradation simulations. Restoration64 validation has already influenced prior studies; treat these results as exploratory, not final held-out evidence. No PQ/FAD in this mechanism-focused series, and no mastering delivery claim.

Seven evaluation regimes: ID, unseen severity, unseen composition of nuisance transforms, alternate degradation algorithm within a known family, order change, unseen nuisance, identity. In particular, the order regime is informative for nonlinear clipping/compression with gain; commuting examples are separately reported. The order test must not be interpreted as success on genuinely unidentifiable blind inverse problems. All arms use the same target information at training time. COPY and fixed nominal DSP are basic controls, not strong state-of-the-art restoration baselines. The oracle in A is a target sanity check, not a deployable method.

Metrics: NMSE/MSE, relative edit error (undefined for identity), endpoint protected drift, protected gain error, MRSTFT spectral convergence, LUFS error for audio; PSNR for image; harm relative to COPY. Endpoint protected drift is not independently sufficient to establish correct edit. B estimates decoded velocity with finite differences at steps 0/4/9; step 4 also compares half epsilon. This is a local numerical probe, not a proof of latent-space equivariance. Report per family/regime/seed and commuting vs noncommuting groups; bootstrap by content item, aggregating seeds first. The small number of validation tracks limits inference.

## Reports to send

Download `final_reports.zip` from each notebook's `/kaggle/working/D027*_FULL_V1/`. Rename with study identifier when downloading if desired. C includes final weights and model manifest required by D. The relevant logs are `[DEPENDENCIES OK]`, `[DURABLE STORAGE PREFLIGHT PASS]`, `[REAL VALIDATION CANARY PASS]`, `[TRAIN]`, `[EVAL]`, `[DURABLE COMMIT VERIFIED]`, and `[FULL REPORT READY]`. B has `[ASSET AUDIT PASS]`, `[HOOK PARITY PASS]`, `[REAL FLOW GEOMETRY CANARY PASS]`, `[FLOW PAIR]`. The final output says whether the report is cloud-verified. Only a verified remote commit protects against total Kaggle output loss.

## Verification performed in authoring environment

All six notebook structures and Python cells compile. A/C/D/E completed SMOKE on a synthetic Restoration64-shaped fixture (not actual music). F completed SMOKE on sklearn's actual bundled digits dataset. C -> D load of actual smoke checkpoint ZIP succeeded. After removing the entire C working directory, 9 files in a midpoint shard were restored; all four training arms resumed at step 2/4, and every final state_dict tensor exactly matched the uninterrupted CPU run. A corrupted shard was rejected. Local tests used BACKUP_MODE=local and CPU, not a real HF account. B is statically checked only: no GPU or ResearchBank was available here, so upstream parity, actual model assets, GPU training, real HF upload/429 and Kaggle FULL execution remain unverified. No experimental FULL claims are made.
