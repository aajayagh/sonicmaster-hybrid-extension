"""Preregister a common comparison on all 42 candidates. No R23 or R29 results read."""
from . import round27 as earlier
from .common import R,ROOT,check,digest,read,git
from .dispatch import sha

RUN=R.parent/'r30'
LOCAL=earlier.LOCAL.parent/'r30'
TAGS=('r21','r23','r26','r28','r29')
OWNER=earlier.OWNER
SLUG='sc203-v38-r30-r1'
REF=OWNER+'/'+SLUG
CODE=earlier.CODE+('scripts/v38/method28.py','scripts/v38/r30_worker.py')


def tracked(p):
    check()
    assert git('rev-parse','HEAD:'+str(p.relative_to(ROOT)))==git('hash-object',str(p))
    return digest(p)


def fixed_files():
    data=earlier.dependency_files()
    for k in CODE[-2:]:
        data[k]=(ROOT/k).read_bytes()
        compile(data[k],k,'exec')
    return data


def definition():
    check()
    prev=read(earlier.RUN/'protocol.json')
    assert tracked(earlier.RUN/'protocol.json')==earlier.PROOF
    out=read(earlier.RUN/'result.json')
    assert out['positive']==['h100k5','n100k5'] and out['passed'] and out['protocol']==earlier.PROOF
    files={k:sha(b) for k,b in fixed_files().items()}
    assert all(files[k]==v for k,v in prev['payload'].items())
    studies=prev['studies'].copy()
    declarations={}
    universe=set(prev['direct'])|set(prev['routed'])
    new=[]
    for tag in TAGS:
        path=R.parent/tag/'protocol.json'
        declarations[tag]=tracked(path)
        spec=read(path)
        assert spec['run_id']==tag and spec['model']==prev['model']
        assert spec['data']['split_sha']==prev['data']['split_sha']
        assert spec['metrics']['absolute_gate']==prev['metrics']['absolute_gate']
        assert len(spec['alternatives'])==1 and spec['stats']['seed']==42 and spec['stats']['draws']==10000
        if tag=='r28':
            assert spec['payload']['scripts/v38/method28.py']==files['scripts/v38/method28.py']
            universe.update(spec['arms'])
        else:
            new+=spec['renders']
            universe.update(spec['renders'])
        studies[tag]=dict(controls=spec['control_names'],candidates=spec['alternatives'])
    assert len(new)==len(set(new))==16 and len(universe)==198
    proposals=[arm for s in studies.values() for arm in s['candidates']]
    assert len(studies)==16 and len(set(proposals))==len(proposals)==42
    assert {a for trial in studies.values() for k in ('controls','candidates') for a in trial[k]}|{'X'}==universe
    for trial in studies.values():
        controls=trial['controls']
        assert {'A0','M0'}<=set(controls) and len(controls)==len(set(controls))
        assert not set(controls)&set(trial['candidates'])
    pairs=sum(len(set(st['controls'])|{'X'})*len(st['candidates']) for st in studies.values())
    assert pairs==4622
    history={tag:{k:tracked(R.parent/tag/(k+'.json')) for k in ('protocol','result','receipt')}
             for tag in ('r25','r27')}
    assert not set(TAGS).intersection(prev['studies'])
    assert all(set(t['controls']+t['candidates'])<=universe for t in studies.values())
    assert set(prev['studies'])=={x['study'] for x in out['cases']}
    assert history['r25']==prev['parent']['r25']
    for tag,row in history.items():
        rec=read(R.parent/tag/'receipt.json')
        assert rec['proof']['payload']==row['result'] and rec['proof']['protocol']==row['protocol']
        assert rec['stage']['private'] and not rec['stage']['collaborators']
    index=read(earlier.old.FOLDER/'r25-index.json')
    assert files['plans.json']==prev['clean_manifest'] and index['provenance']['rounds']==prev['studies_parent']
    return dict(id='r30',run_id='r30',stage='joint_frontier',history=history,registrations=declarations,
        studies_parent=prev['studies_parent'],studies=studies,universe=sorted(universe),
        direct=prev['direct'],routed=prev['routed'],extra_outputs=sorted(new),focus=out['positive'],
        reference=dict(studies=sorted(prev['studies']),pairs=prev['counting']['pairs'],
                       critical=out['calibration']['critical'],tolerance=1e-9),
        boundary=dict(loss_count_at_least=1,reselect=False,
            loss='No guaranteed bracket at the candidate PQ, or guaranteed bracket and lower endpoint at most zero. Report each reason separately. No finite endpoint assigned to an infeasible match.',
            interpretation='Use R27 vs original plus X to isolate calibration, then plus X vs full to isolate the control set at fixed calibration. No simultaneous population coverage claim.'),
        exclusion='No test source, R3 or other confirmation, waveform, weights of a fitted model, source identifier or training data. Do not access partial scores to define any part of the study.',
        data=prev['data'],model=prev['model'],control_names=['A0','M0','X'],alternatives=[],
        clean_manifest=prev['clean_manifest'],payload=files,order=index['provenance']['source_order'],
        weights=prev['weights'],tolerances=prev['tolerances'],
        counting=dict(new_variants=0,policies=198,candidates=42,studies=16,historical_with_input=pairs,
                      directed_pairs=8274,coordinates=16548),
        decision=dict(status='diagnostic_only',eligible=[],proposed=None),
        hypothesis='At least one of the two R27 positive cases will lose guaranteed support or a strictly positive projected lower bound against the other 197 policies with common calibration.',
        prior='Forty decisions and R27 are known. R23 and R29 are registered and running. No partial outcome is used. This is a retrospective sensitivity analysis, never independent validation.',
        release='Only after all 16 studies have complete validated results in Git. Bind all five incremental result and receipt pairs and a de-identified numerical attachment by hash in bindings.json, commit and push before measurement. No smaller fallback or substitution. No R3 delay or change in priority.',
        metrics=dict(absolute_gate=prev['metrics']['absolute_gate'],
           main='List losses among the two fixed cases, distinguishing support and sign. Report all 42, including those failing other gates. No loss does not establish confirmation.',
           secondary='Project on original controls, original plus X and all other policies using the same radii. Keep each earlier decision intact. Report all omissions and the full-data technical discrepancies.',
           frozen='No new waveform, score model, gate, pooling, training or threshold. Reuse recorded KL, attribute ratios and paired pooled FAD comparisons unchanged. The additional comparison concerns PQ and SSIM only.'),
        stats=dict(unit='source_id',draws=10000,seed=42,confidence=.95,scale_floor=1e-9,
           paired='80 recordings, seven variants together, common source draws. Retain every source in the point estimates. Use the exact R25 weights.',
           calibration='Across all 42 times 197 directed pairs and both axes, use the maximum absolute centered paired deviation per draw divided by fixed recording SD over sqrt(80), floored at 1e-9. Use the higher empirical 0.95 quantile. Reverse duplicates leave the maximum unchanged.',
           matching=prev['stats']['matching'],projection=prev['stats']['projection'],
           omission=prev['stats']['omission'],limitation=prev['stats']['limitation']),
        technical=dict(constructed=18,lp_tolerance=1e-7,point_tolerance=1e-9,
           check_calibration='Within the same loop, reconstruct the R27 restricted maximum over 3694 contrasts for every draw. Match its registered critical value and require pointwise dominance by the full maximum.',
           required='Verify every original matched point and all 80 omissions, including undefined cases. Check available R25 augmented points. Check endpoint ordering, nested attainable sets, and extrema by linear programming. Hold on any discrepancy outside tolerance.'),
        compute=dict(owners=[OWNER],ref=REF,gpu_hours_max=0,cpu_hours_max=1,jobs=1,
                     dataset_sources=[earlier.old.DATASET],kernel_sources=[],private=True,internet=False))


def verify_design(spec):
    assert spec==dict(**definition(),registered_vn=spec['registered_vn'])


if __name__=='__main__':
    from .common import save
    from scripts.v37.remote import now
    check()
    assert not RUN.exists() and not LOCAL.exists()
    for tag in ('r23','r29'):
        assert not (R.parent/tag/'result.json').exists()
        assert not (LOCAL.parent/tag/'collected/summary/result.json').exists()
    record=dict(**definition(),registered_vn=now())
    verify_design(record)
    save(RUN/'protocol.json',record)
    print(digest(RUN/'protocol.json'))
