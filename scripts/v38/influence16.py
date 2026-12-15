"""Reproduce the historical illustration exactly. Never use its c3b M0 as PCM24.

See influence_correction.json for the panel0 field that supersedes the historical
one. The original R16 reducer already uses panel0. No new metrics.
"""
import json

from .audit import hold,require
from .round16 import RUN,RENDERS,R,PROOF,check,check_wave,collected,digest,previous,read


def inspect():
    check()
    data=read(RUN/'result.json')
    receipts=read(RUN/'receipts.json')
    spec=read(RUN/'protocol.json')
    require(data['technical']['passed'] and data['protocol']==PROOF==receipts['protocol'],'R16 scope')
    require(receipts['jobs'][-1]['proof']['payload']==digest(RUN/'result.json'),'R16 reducer')
    paths={'original':R/'c3b/spectral.json','paired':previous.collected('paired')/'spectral.json'}
    refs={'original':spec['data']['inputs']['c3b/spectral.json']}
    old=read(previous.RUN/'receipts.json')
    require(digest(previous.RUN/'receipts.json')==spec['inputs']['r13_receipts'],'R13 chain')
    native,=[c for c in old['jobs'] if c['proof']['role']=='paired']
    refs['paired']=native['proof']['payload']['spectral.json']
    for name in RENDERS:
        paths[name]=collected(name)/'spectral.json'
        card,=[c for c in receipts['jobs'] if c['proof']['role']==name]
        require(card['proof']==check_wave(name),'render provenance')
        refs[name]=card['proof']['payload']['spectral.json']
    require({k:digest(v) for k,v in paths.items()}==refs,'spectral sources')
    stored={k:read(p) for k,p in paths.items()}
    roster=sorted(stored['original'])
    require(len(roster)==560 and all(sorted(t)==roster for t in stored.values()),'all records required')
    evidence=[]
    for arm in spec['alternatives']:
        original=data['gates'][arm]
        for source,omitted in data['leave_source_out'][arm].items():
            if omitted['passed']==original['passed']:
                continue
            for tag in sorted(set(omitted['violations'])^set(original['violations'])):
                guard=data['guards'][arm][tag]
                require(guard['eligible'] and source in guard['leave_source_out'],'attribution')
                subset=[s for s in roster if s.rsplit('_',1)[0]==source]
                require(len(subset)==7,'incomplete source')
                rows={}
                for sid in subset:
                    base=stored['original'][sid]
                    if tag not in base['A0']['guard_errors']:
                        continue
                    values={key:base[name]['guard_errors'][tag] for key,name in
                            [('input','input'),('A0','A0'),('M0',spec['model']['arm'])]}
                    values.update({name:table[sid][name]['guard_errors'][tag]
                                   for name,table in stored.items() if name!='original'})
                    rows[sid]=values
                require(rows,'no affected clip')
                evidence.append(dict(arm=arm,source=source,tag=tag,full=guard['guard'],
                                     omission=guard['leave_source_out'][source],recorded_errors=rows))
    return dict(stage='posthoc_diagnostic_only',result=digest(RUN/'result.json'),inputs=refs,
                scientific_decision=data['decision'],all_sources_retained=True,flips=evidence)


if __name__=='__main__':
    report=inspect()
    hold(RUN/'influence.json',(json.dumps(report,indent=2,allow_nan=False)+'\n').encode())
    print('Verified existing records',len(report['flips']),digest(RUN/'influence.json'))
