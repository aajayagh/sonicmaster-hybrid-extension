"""Bind R13 sufficient statistics, fit, access records and worker budgets. No weights in Git."""
import json
from .audit import hold, require
from .round13 import (D, FOLDS, OWNERS, LOCAL, RUN, PROOF, PRIMARY, CROPS, LIMIT, GPU_LIMIT,
                      digest, read, collected, audit, job, receipt, protocol, training_receipt)


def inspect(rev,spec):
    lease=(D/'LEASE.md').read_text().splitlines()
    jobs=[]
    for key in [*FOLDS,'fit']:
        j=job(key)
        proof=training_receipt(key,spec)
        remote=read(collected(key)/'remote.json')
        pin=audit(key)
        ticket=read(receipt(key))
        ack=read(LOCAL/'submitted'/j['slug'])
        require(pin['source']['revision']==rev==proof['revision'],'source commit')
        require(remote==dict(ref=j['ref'],version=1,sha256=pin['sha'],private=True,gpu=j['gpu'],internet=False),
                'training provenance')
        require(pin['source']['role']==key and pin['source']['index']==j['index'],'owner or fold')
        require(ticket['ref']==remote['ref'] and ticket['job_sha']==pin['sha'] and
                ticket['gpu']==j['gpu'] and ticket['owner']==j['owner'],'metadata')
        require(all(ack[k]==v for k,v in ticket.items()) and ticket['time']<=ack['acknowledged'],'ack')
        label='GPU' if j['gpu'] else 'CPU'
        lines=[s for s in lease if j['ref']+' · '+label in s]
        require(len(lines)==1 and ticket['time'] in lines[0] and pin['sha'] in lines[0],'lease')
        require(0<=ticket['gpu_active']<=2-int(j['gpu']) and
                0<=ticket['cpu_active']<=5-int(not j['gpu']),'capacity')
        if j['gpu']:
            require(ticket['quota']['available_hours']>=.5,'GPU headroom')
            require(j['kernels']==[spec['train']['jobs'][j['index']]['ref']] and j['datasets']==[CROPS],
                    'fold mounts')
            require(set(pin['source']['files'])==set(spec['inputs']['training_base'])|{
                    'split.json','scripts/v38/static13.py','scripts/v38/method13.py',
                    'scripts/v38/learn13.py','spec13.json'},'training file scope')
            require(all(pin['source']['files'][k]==h for k,h in spec['inputs']['training_base'].items()),'base code')
        else:
            require(not j['kernels'] and not j['datasets'],'fit isolation')
            require(set(pin['source']['files'])=={'spec13.json','scripts/v38/learn13.py',
                    *(f'gram{i}.bin' for i in range(5))},'fit inputs')
            for i,block in enumerate(proof['folds']):
                parent=jobs[i]['proof']
                require(all(parent[k]==v for k,v in block.items()) and
                        block['payload']==pin['source']['files'][f'gram{i}.bin'],'Gram provenance')
        jobs.append(dict(remote=remote,time=ticket['time'],ack=ack['acknowledged'],metadata=pin['meta'],
                         source=pin['source'],proof=proof))
    require(len({card['proof']['source_hash'] for card in jobs[:-1]})==5,'repeated fold')
    rows=[json.loads(line) for line in (D/'ACCESS.jsonl').read_text().splitlines()]
    events=[row for row in rows if row.get('run_id')=='r13' and row.get('scope')=='crops']
    require({v['reader'] for v in events}==set(OWNERS)-{PRIMARY},'crop readers')
    for user in sorted(set(OWNERS)-{PRIMARY}):
        docs=[v for v in events if v['reader']==user]
        require([v['action'] for v in docs]==['grant-intent','grant','readback','revoke-intent','revoke','denied'],
                'permission order')
        require(all(v['protocol']==PROOF and v['manifest']==spec['train']['crop_manifest_sha256']
                    and v['private'] and v['role']=='READER' and v['resource']==CROPS for v in docs),'scope')
        require(all(read(LOCAL/'crops'/(user+'-'+v['action']+'.json'))==v for v in docs),'local access evidence')
        require(docs[-1]['http'] in (403,404) and not docs[-1]['can_read'] and docs[-1]['time']<jobs[-1]['time'],
                'temporary access remained open')
        require(docs[1]['signature']==docs[4]['signature'],'dataset metadata drift')
        for entry in jobs[:-1]:
            if entry['remote']['ref'].split('/')[0]==user:
                require(docs[2]['time']<=entry['time']<=entry['ack']<=docs[3]['time'],'reader timing')
    gpu=sum(row['proof']['elapsed'] for row in jobs[:-1])
    cpu=jobs[-1]['proof']['elapsed']
    require(0<gpu<GPU_LIMIT and 0<cpu<LIMIT,'worker budget')
    return dict(protocol_commit=rev,protocol=PROOF,scope='Training only. No validation outcomes.',
                jobs=jobs,gpu_seconds=gpu,cpu_worker_wall_seconds=cpu,
                fit_sha256=jobs[-1]['proof']['payload'],
                cost_definition='Sum of wall times inside GPU or CPU workers. Excludes queue and setup.')


if __name__=='__main__':
    evidence=inspect(*protocol(True))
    path=RUN/'training.json'
    hold(path,(json.dumps(evidence,indent=2,allow_nan=False)+'\n').encode())
    print(len(evidence['jobs']),evidence['gpu_seconds'],evidence['cpu_worker_wall_seconds'],digest(path))
