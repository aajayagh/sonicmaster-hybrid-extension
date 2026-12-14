"""Create the r05 declarations once, before scoring any new export."""
from pathlib import Path
import json,hashlib,subprocess
from .remote import check
from scripts.extension.v5_c3_release import SMOKE_IDS
check()
V=Path('artifacts/10_extension/v5')
R=V/'post_c3b/r05'
C=V/'clean_retrain'
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
lock=read(C/'public_release.json')
assert sha(C/'clean_splits.json')==lock['split_sha256']
for m in lock['checkpoints']:
    assert m['sha256']==sha(C/m['path'])==read(next((C/m['path']).parent.glob('*training_receipt.json')))['checkpoint_sha256']
c3=read(R/'c3b/summary.json')
assert c3['split_sha256']==lock['split_sha256']
common=dict(run_id='r05',role='development on previously examined C3 validation',sources=80,clips=560,
    code_base='15dcbfc791a89f2fdec7f8cec17091adc91f9a40',release=lock,seed_original=20261201,
    val_manifest=c3['validation_manifest_sha256'],a0_manifest=c3['a0_manifest_sha256'],
    scores={p.name:sha(p) for p in sorted((R/'c3b').glob('*.json'))},
    scorers={k:v['sha256'] for k,v in read(Path('artifacts/v36/blind_prompt/scorer_assets.json')).items()},
    evaluator=sha(Path('SonicMaster/evaluation/evaluate_control_multiple_degs_mass.py')),
    audio=dict(sr=44100,frames=1320960,channels=2,chunk_seconds=8,overlap=.5,window='Hann',align_max_samples=512,
        norm='compute_track_norm; RMS to aligned A0 as in C3b, clamp [-1,1], FLAC PCM_24, no dither',
        unchanged=['clean','input','A0 original PCM16']),
    stats=dict(unit='source_id',paired=True,draws=10000,seed=42,confidence=.95,ci='BCa, paired delete-group jackknife fallback for FAD',
        fad='Pooled once per group. Pair the two FADs within every draw, no absolute percentile intervals.',
        sensitivity='Ratio of sums per draw. Median of eY-eS divided by median of eX. Leave out each source, report flips and maximum absolute shift. Undefined values counted separately.'),
    metrics=['PQ','SSIM','KLx1000','pooled FAD-CLAP','Reverb MSD','15 guards'],groups=['all','reverb','non_reverb','single','double','triple'],
    hard_gate=dict(min_guard_n=10,max_guard=.05,guard='sum(eY-eS)/sum(eX)',max_KL_ratio=1.05,min_SSIM_delta=.12),
    group_PQ_margin_vs_A0=-.05,never_train_on=['PQ','degradation labels'])
def write(name,value):
    data=json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    p=R/(name+'.json')
    if p.exists():
        assert p.read_text()==data, 'Already registered, do not replace'
    else:
        with p.open('x') as f:f.write(data)
write('protocol_A1',dict(**common,why='r04 C3c.3 X3 versus X4, strong quantization sensitivity on quiet frames',
    arms=['base_ctf','c4_gamma1_fixed','c4_v3_learned','c4_v3_learned_gamma1'],
    parity_first=dict(reference='score-r1 C3b via WAV16 to FLAC16 round-trip',max_abs_guard=1e-6,max_abs_mean_pq=.01,
                      rule='All arms must pass before PCM24. Retain float32 waveform until gate verified.'),
    selection='Call v5_c3_validation.select_candidate exactly on unrounded PCM24 results. Base is reference only. No C4 lock.',
    selection_script_sha256=sha(Path('scripts/extension/v5_c3_validation.py'))))
write('protocol_envA0',dict(**common,m0='learned epoch 20, infer gamma=1, F111',kappa=[0,.5,1],
    hypothesis='Broad A0 tone may correct brightness while preserving detail.',
    ltas='Full-track orthonormal Mid/Side. Periodic Hann 2048, hop 512, centered, 24 decoder bands. Mean power over time, sum over bins. Aligned S and unclipped M0 after RMS. Power floor 1e-20 for both.',
    gain='(S_b/Y_b)^(kappa/2), cap at +/-6 dB then interpolate linear amplitude along log Hz between arithmetic bin centers. Constant outside edge centers, DC takes first. Inverse STFT exact length then RMS match S and A1.',
    smoke_ids=SMOKE_IDS,smoke='finite, length, peak, wall time, identity k=0 bypass vs M0 PCM24 <=1e-6, then 560',
    select='smallest k meeting all hard gates and PQ>=PQ(k0)-0.01. If none return k0 with failed flag. No retuning.',
    M1=dict(r=[0,.25,.5,.75,1],rule='u_eff+r*(1-u_eff), recompute magnitude phase residual gates. r0=M0. Check r1 against aligned and original S.'),
    M2='Switch M0 to unaligned A0 if mean u_eff_mean across chunks >=0.5. A0 fallback re-encoded losslessly PCM24. No threshold search.',
    pareto='Remove dominated points in PQ,SSIM maximizing both. Highest SSIM at tied PQ. Linear interpolation only inside frontier. Rebuild per paired source draw. Report undefined matches. Claim only if matched SSIM difference CI lower bound positive with >=9500 valid draws and observed point in range.',
    blind=dict(prompt='Restore and master this music track',arms=['A0_blind','M0_blind','EnvA0_blind if k>0'],warn='PQ delta <=-0.05 with upper CI <0, SSIM delta <=-0.02, or more violations. Report only.')))
write('confirm_protocol',dict(run_id='r05',status='preregistered, no outcome yet',attempts=1,
    selection='one candidate from A1 and EnvA0 rules; never switch seed based on results',
    deployment_seed=20261201,replicate_seeds=[20261202,20261203],train='V3 original schedule, fixed C3 radar and split, select from epoch 6 using original validation formula',
    independent='At least 60 unique licensed non-SonicMaster recordings, seven new corruptions each, screened for source and audio overlap before use; report differences vs Val. No Pilot, Dev, Val, Locked Confirm or Official Test.',
    fallback='Fresh degradations on training sources are biased diagnostics only. They cannot establish independent confirmation.',
    hard_gate=common['hard_gate'],min_pq_vs_A0=-.05,min_ssim_delta_ci95_lower_exclusive=0,stats=common['stats'],
    open_C4_only_if=['development gate A1 and group PQ','independent confirmation passes','notebook parity same hashes on independent data','zero-clip dry run, lock and push before evaluation']))
write('protocol_diagnostics',dict(run_id='r05',stats=common['stats'],scope='diagnostic only',
    screen=dict(min_relative_mrstft_improvement=.05,ci_lower_exclusive=0,min_pq_delta=-.01,max_fad_delta=.005,requires_independent_confirmation=True),
    codec=dict(ids=SMOKE_IDS,baseline='A0 GT released WAV16 PCM payload hash',identity_tol=2e-6,
               formula='N codec roundtrip, S_float before export, T=X+(S_float-N). Retain only if byte parity for all eight.'),
    o3=dict(sources='first 16 validation source IDs sorted as strings; retain 7 variants',bands=4,seconds=1,transition_ms=50,
            criterion='start O2, local complex STFT absolute error then one whole-track MR-STFT acceptance pass, ties keep start, never deploy'),
    c3e=dict(split_seed=42,folds=5,held_out=84,fit=336,inner_validation=48,crop_seconds=5,
        actions=['A0','111'],target='MR-STFT(Y,C)-MR-STFT(S,C)',epsilon=0,primary_coverage=.8,coverages=[.1,.2,.3,.4,.5,.6,.7,.8,.9,1],
        features=['R0','R1','R2'],models=['logistic','ridge'],standardize_train_only=True,
        escalate='Only when a new feature beats R0 on out-of-source loss at primary coverage and preserves benefit group. No deployment from this screen.')))
