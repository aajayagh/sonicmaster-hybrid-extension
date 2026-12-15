"""Check aggregate manuscript CSVs in a private Kaggle CPU session. No model or resampling."""
import csv
from fractions import Fraction as F
import hashlib
import io
import json
from pathlib import Path
import time
from .replay_points import verify,certificate

OUT=Path('/kaggle/working')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name,record):
    with (OUT/name).open('x') as f:
        json.dump(record,f,indent=2,allow_nan=False)


def constructed():
    points=[(F(0),F(0)),(F(1),F(1)),(F(1),F(2)),(F(2),F(0)),(F(3),F(1))]
    assert certificate(points,F(1))==2 and certificate(points,F(2))==F(3,2)
    assert certificate(points,F(0))==0 and certificate(points,F(4)) is None
    assert certificate(points[1:3],F(1))==2
    return True


def reject(meta,sheets,kind):
    # Deliberately refresh the CSV hash. The semantic checks must still detect a fault.
    study='C'
    local=dict(sheets)
    source=json.loads(json.dumps(meta))
    reader=csv.DictReader(io.StringIO(sheets[study].decode()))
    items=list(reader)
    row=next(t for t in items if t['role']=='candidate')
    if kind=='endpoint':
        row['left']=row['arm']
    elif kind=='weight':
        row['weight_right']='2'
    elif kind=='gap':
        row['gap_all']='1'
    elif kind=='status':
        row['pass']='False' if row['pass']=='True' else 'True'
    elif kind=='ratio':
        source['studies'][study]['ratios'][row['arm']].pop()
    elif kind=='role':
        row['role']='control'
    elif kind=='duplicate':
        items.append(row)
    else:
        raise ValueError('unexpected fault')
    stream=io.StringIO()
    writer=csv.DictWriter(stream,fieldnames=reader.fieldnames,lineterminator='\n')
    writer.writeheader()
    writer.writerows(items)
    local[study]=stream.getvalue().encode()
    source['studies'][study]['csv_sha256']=hashlib.sha256(local[study]).hexdigest()
    try:
        verify(dict(studies={study:source['studies'][study]},tolerance=source['tolerance']),{study:local[study]})
    except ValueError:
        return True
    return False


def run():
    start=time.monotonic()
    assert OUT.is_dir()
    spec,lock,archive=[json.loads(Path(k).read_bytes()) for k in ('screen.json','binding.json','plans.json')]
    assert spec['id']=='screen10' and sha('screen.json')==lock['protocol']
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    assert all(sha(name)==h for name,h in lock['files'].items())
    assert sha('plans.json')==spec['clean_manifest']
    sheets={k:v.encode() for k,v in archive['tables'].items()}
    assert set(sheets)==set(spec['panels'])
    meta=archive['meta']
    assert meta['tolerance']==spec['tolerance']
    smoke=constructed()
    summary=verify(meta,sheets)
    errors=[k for k in spec['invalid_cases'] if reject(meta,sheets,k)]
    counts={field:sum(entry[field] for entry in summary.values())
            for field in ('candidates','absolute','matched','supported','points')}
    counts['joint']=sum(len(entry['joint']) for entry in summary.values())
    passed=all(counts[k]==v for k,v in spec['reported'].items()) and errors==spec['invalid_cases']
    assert all(summary[k]['points']==spec['panels'][k]['points'] and
               summary[k]['candidates']==spec['panels'][k]['candidates'] for k in summary)
    result=dict(stage=spec['stage'],protocol=lock['protocol'],panels=summary,counts=counts,
                rejected=errors,constructed=smoke,performance_scored=False,proposed=None,passed=passed)
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,
         payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    run()
