"""Copy existing guard observations for every changed omission flag after adjudication."""
import argparse
from . import round29, round31, round32, round34, round35, round36
from .audit import hold, require
from .common import R, check, read, digest
from .dispatch import encode, sha
from .eligibility import evaluate
from .history29 import index

ROUNDS = {'r29':round29, 'r31':round31, 'r32':round32, 'r34':round34, 'r35':round35, 'r36':round36}


def changes(candidate, source_ids, data):
    table = data['guards'][candidate]
    failures = set(data['gates'][candidate]['violations'])
    counts = {k:0 for k in table}
    rows = []
    omitted = data['leave_source_out'][candidate]
    require(set(omitted)=={str(i) for i in range(len(source_ids))}, 'omission coverage')
    for i,source in enumerate(source_ids):
        key = str(i)
        for tag in sorted(failures ^ set(omitted[key]['violations'])):
            guard = table[tag]
            require(guard['eligible'] and key in guard['leave_source_out'], 'unattributed switch')
            value = guard['leave_source_out'][key]
            require((guard['guard']>.05)==(tag in failures) and
                    (value>.05)!=(tag in failures), 'inconsistent switch')
            counts[tag]+=1
            rows.append(dict(source_index=i, source_id=source, attribute=tag, full=guard['guard'],
                             omission=value, passed_points_if_omitted=omitted[key]['passed']))
    require(all(not g['eligible'] or g['flips']==counts[tag] for tag,g in table.items()), 'missing switch')
    return rows


def inspect(tag):
    check()
    module = ROUNDS[tag]
    root = module.RUN
    spec,rec,data = [read(root/(k+'.json')) for k in ('protocol','receipts','result')]
    require(module.PROOF==digest(root/'protocol.json')==rec['protocol']==data['protocol']
            and rec['jobs'][-1]['proof']['payload']==digest(root/'result.json'), 'summary source')
    evaluate(tag,spec,data)
    arm, = spec['alternatives']
    ids = index()
    groups = sorted({sid.rsplit('_',1)[0] for sid in ids})
    require(len(groups)==80 and ids==[s+'_deg'+str(i) for s in groups for i in range(1,8)], 'record order')
    order = spec['inputs']['history']['order'] if tag=='r29' else spec['inputs']['order']
    require(sha(encode(ids))==order,'order binding')
    by_role = {'render':module.ARMS} if tag=='r29' else module.GROUPS
    base = R/'c3b/spectral.json'
    checks = {'original':digest(base)}
    require(checks['original']==spec['data']['inputs']['c3b/spectral.json'], 'A0 input binding')
    original = read(base)
    require(sorted(original)==ids,'A0 roster')
    tables = {}
    for role,arms in by_role.items():
        job, = [j for j in rec['jobs'] if j['proof']['role']==role]
        path = module.paths(role)[-1]/'spectral.json'
        checks[role] = digest(path)
        require(checks[role]==job['proof']['payload']['spectral.json'], 'spectral binding')
        raw = read(path)
        require(sorted(raw)==ids and all(set(v)==set(arms) for v in raw.values()),'render roster')
        for name in arms:
            tables[name] = {s:raw[s][name]['guard_errors'] for s in ids}
    require(set(tables)==set(module.ARMS), 'roster')
    records = changes(arm,groups,data)
    for entry in records:
        k = entry['attribute']
        observed = {}
        for sid in ids:
            if sid.rsplit('_',1)[0]!=entry['source_id'] or k not in original[sid]['A0']['guard_errors']:
                continue
            values = {a:original[sid][a]['guard_errors'][k] for a in ('input','A0')}
            values.update({a:t[sid][k] for a,t in tables.items()})
            observed[sid] = values
        require(observed, 'no observed clip')
        entry['recorded_errors'] = observed
    return dict(stage='Retrospective transcription only. No reselection or exclusion.',
                candidate=arm, result=digest(root/'result.json'), receipts=digest(root/'receipts.json'),
                spectral_sha256=checks, order=order, changes=records)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('tag', choices=ROUNDS)
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    doc = inspect(args.tag)
    path = ROUNDS[args.tag].RUN/'guard_changes.json'
    if not args.check:
        hold(path,encode(doc))
    require(path.read_bytes()==encode(doc),'transcription drift')
    print('Verified',len(doc['changes']),'changes',digest(path))
