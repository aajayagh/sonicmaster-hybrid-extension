"""R25. Assemble only pinned numerical exports. Never evaluate a score or route on the host."""
from collections import Counter
import json
import zipfile
from scripts.v37.build_recovery import stats
from . import round20 as parent
from .common import ROOT, R, LOCAL, CACHE, check, checked_index, stage, read, digest
from .control_roster import registry
from .dispatch import encode, sha
from .make_tables import committed, SOURCES

ROUNDS=('r06','r07','r08','r10','r11','r13','r15','r16','r17','r18','r20')
PARENT='6e5571a58887714f0ce2ebe46aef853eeee69a3a'
M0='c4_v3_learned_gamma1'
TEMP=LOCAL.parent/'r25'
CODE=('scripts/v38/r25_worker.py','scripts/v38/worker.py','scripts/v38/summary.py',
      'scripts/v38/method07.py','scripts/v38/method08.py',
      'scripts/v36/summarize_scores.py','scripts/v37/paired.py')


def evidence():
    check()
    previous={}
    for name in ROUNDS:
        spec,res,rec=(committed(name,k) for k in ('protocol','result','receipts'))
        assert spec['run_id']==res['version']==name
        assert rec['protocol_commit']==SOURCES[name,'protocol'][1]
        assert rec['protocol']==res['protocol']==SOURCES[name,'protocol'][2]
        proof=rec['jobs'][-1]['proof']
        assert proof.get('payload',proof.get('result_sha256'))==SOURCES[name,'result'][2]
        assert set(res['matched'])==set(spec['alternatives']) and not res['decision']['eligible']
        assert {'A0','M0'}<=set(spec['control_names']) and 'X' not in res['systems']
        assert not set(spec['control_names']) & set(spec['alternatives'])
        previous[name]=(spec,res,rec)
    assert SOURCES['r20','result'][1]==SOURCES['r20','receipts'][1]==PARENT
    assert sum(len(s['alternatives']) for s,_,_ in previous.values())==37
    hashes={r:{k:SOURCES[r,k][2] for k in ('protocol','result','receipts')} for r in ROUNDS}
    return previous,hashes


def strip_controls(p):
    return dict(controls=p['control_names'],candidates=p['alternatives'])


def basis(records):
    spec,res,rec=records['r20']
    data=spec['data']
    assert all(digest(R/k)==h for k,h in data['inputs'].items())
    assert checked_index('inputs')==spec['inputs']['original_embeddings']
    assert digest(CACHE/'registry.json')==data['metadata_registry']
    ids=read(R/'c3b/pq.json')['ids']
    keys=[s.rsplit('_',1)[0] for s in ids]
    sources=sorted(set(keys))
    assert ids==sorted(set(ids)) and len(sources)==80 and Counter(keys)==dict.fromkeys(sources,7)
    assert {s+'_deg'+str(i) for s in sources for i in range(1,8)}==set(ids)
    path=parent.LOCAL/'packages'/parent.job('summary')['slug']/'kernel.py'
    last=rec['jobs'][-1]
    assert digest(path)==last['remote']['sha256']
    packed=parent.unpack(path.read_bytes())
    assert sha(packed.pop('lock20.json'))==last['proof']['build']
    assert {k:sha(v) for k,v in packed.items()}==last['source']['files']
    ids7,u,d=json.loads(packed['historical_routing.json'])
    ids8,u8,change=json.loads(packed['routing.json'])
    q=json.loads(packed['routes.json'])
    assert ids==ids7==ids8==q['ids'] and u==u8 and len(u)==len(d)==len(change)==len(ids)
    assert all(json.loads(packed['utility'+r+'.json'])==[ids,u] for r in ('11','13','15'))
    direct,routes,_=registry('r20')
    assert len(direct)==40 and len(routes)==139
    frozen={k:v[1] for k,v in routes.items()}
    assert set(res['systems'])==direct|set(frozen)
    score_tags=json.loads(packed['tags_for_scoring_only.json'])
    assert sorted(score_tags)==ids
    fields={n:{k:records[n][0][k] for k in kk} for n,kk in (
        ('r07',['new_utility_threshold_percent','cutoffs_milli']),('r08',['risk_cutoffs_percent']),
        ('r11',['modes','cutoffs']),('r13',['modes','cutoffs']),('r15',['modes','cutoffs']))}
    cue=dict(utility=u,structure=d,modulation=change,risk=q['routes'],fields=fields,targets=frozen)
    order=[sources.index(k) for k in keys]
    assert order==[i for i in range(80) for _ in range(7)]
    return ids,sources,order,direct,cue,[score_tags[k] for k in ids],packed


def exports(records,ids,direct):
    values={}
    paths={}
    def extract(pqfile,spfile,binding,fields):
        pq,sp=read(pqfile),read(spfile)
        assert pq['ids']==sorted(sp)==ids
        assert digest(pqfile)==binding['pq.json'] and digest(spfile)==binding['spectral.json']
        for name,field in fields.items():
            assert name not in values and len(pq['scores'][field])==len(ids)
            a={'pq':pq['scores'][field],'ssim':[sp[k][field]['ssim'] for k in ids]}
            if name in ('X','A0','M0'):
                a.update(kl1000=[sp[k][field]['kl1000'] for k in ids],
                         err=[sp[k][field]['guard_errors'] for k in ids])
            values[name]=a
            paths[name]={f:binding[f] for f in ('pq.json','spectral.json')}
    ref=records['r20'][0]['data']['inputs']
    fields=('pq.json','spectral.json')
    extract(R/'c3b/pq.json',R/'c3b/spectral.json',{k:ref['c3b/'+k] for k in fields},{'X':'input','A0':'A0'})
    private=TEMP/'scores'
    extract(private/'panel0-pq.json',LOCAL.parent/'r19/panel0-spectral.json',
            read(R/'export0/receipt.json')['scores'],{'M0':M0})
    extract(private/'panel2-pq.json',private/'panel2-spectral.json',
            read(R/'export2/receipt.json')['scores'],{'k05':'k05','k1':'k1'})
    arms=CACHE/'m1-return'/'sc203-v37-m1scores-r1'
    for i in range(4):
        card=read(R/f'arm-score{i}/receipt.json')
        k,=card['arms']
        extract(arms/f'arm{i}_pq_json.bin',arms/f'arm{i}_spectral_json.bin',card['scores'],{k:k})
    for run in ('r11','r13','r15','r16','r17','r18','r20'):
        cfg,_,r=records[run]
        for k in cfg['renders']:
            folder=LOCAL.parent/run/'collected'/k
            p=read(folder/'proof.json')
            assert p['protocol']==r['protocol'] and p['role']==k
            assert any(job['proof']==p for job in r['jobs'])
            extract(folder/'pq.json',folder/'spectral.json',p['payload'],{k:k})
    assert set(values)==direct|{'X'}
    return values,paths


def select_blobs(archive,fields):
    with zipfile.ZipFile(archive) as z:
        assert len(z.namelist())==len(set(z.namelist()))
        return {k:z.read(k+'.npy') for k in fields}


def numerical():
    records,hashes=evidence()
    ids,sources,order,direct,cue,tags,code=basis(records)
    values,paths=exports(records,ids,direct)
    files={'decisions25.bin':encode(cue),'scores25.bin':encode(dict(values=values,sources=order,tags=tags))}
    # Copy byte strings only. No audio, file paths, names, track keys or weights of a learned model.
    original=stage('inputs')/'a0.bin'
    assert digest(original)==read(stage('inputs')/'r06-index.json')['files']['a0.bin']
    for k,v in select_blobs(original,('clean','input')).items():
        files[k+'25.bin']=v
    old=records['r06'][2]['jobs']
    part_shas=[]
    for i in range(8):
        block=LOCAL/'collected'/f'part{i}'/'draws.bin'
        p=old[i]['proof']
        assert p['index']==i and p['draws_sha256']==digest(block)
        assert p['weights']==records['r20'][1]['technical']['resamples_sha256']
        part_shas.append(p['draws_sha256'])
        blob=select_blobs(block,('indices','A0','M0'))
        for k,b in blob.items():
            files[f'part{i}-{k}.bin']=b
    controls={}
    ref=records['r20'][1]
    for r,(cfg,record,_) in records.items():
        previous={}
        for arm in cfg['alternatives']:
            data=record['matched'][arm]['simple']
            assert set(data['leave_source_out'])==set(sources)
            previous[arm]={k:data[k] for k in ('estimate','valid_draws','conservative_lower','conditional_ci95','supported')}
            previous[arm].update(omit=[data['leave_source_out'][s] for s in sources],
                                 passed=record['gates'][arm]['passed'])
        controls[r]=dict(**strip_controls(cfg),history=previous)
    anchors={k:{metric:row[metric] for metric in ('pq','ssim')} for k,row in ref['systems'].items()}
    target={k:ref['systems'][k] for k in ('A0','M0')}
    flags={k:ref['gates'][k] for k in target}
    guards={k:{t:q['guard'] for t,q in ref['guards'][k].items()} for k in target}
    # Previously measured X is included only as an integrity anchor, before the new matched comparison.
    original_summary=read(R/'c3b/summary.json')
    assert original_summary['split_sha256']==records['r20'][0]['data']['split_sha']
    target['X']=original_summary['groups']['all']['systems']['input']
    files['history25.bin']=encode(dict(studies=controls,points=anchors,metrics=target,flags=flags,guards=guards))
    assert all(encode(k) not in files[name] for name in ('scores25.bin','decisions25.bin','history25.bin')
               for k in [*ids,*sources])
    assert len(files)==29
    info=dict(rounds=hashes,score_files=paths,old_kernel=records['r20'][2]['jobs'][-1]['remote']['sha256'],
              input_archive=digest(original),input_index=checked_index('inputs'),source_order=sha(encode(ids)),
              original_summary=digest(R/'c3b/summary.json'),fad_anchors=part_shas)
    return files,info


def payload():
    files=stats()
    for k in CODE:
        files[k]=(ROOT/k).read_bytes()
        compile(files[k],k,'exec')
    data,info=numerical()
    files['plans.json']=encode(dict(files={k:sha(v) for k,v in data.items()},provenance=info))
    return files
