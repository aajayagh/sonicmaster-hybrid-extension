"""Check reported point comparisons from aggregate tables. Uses the Python standard library."""
import csv
import hashlib
import io
import json
from fractions import Fraction
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def upper_chain(controls):
    """Keep the highest SSIM for each distinct PQ, then the upper concave chain."""
    by_pq={}
    for x,y in controls:
        by_pq[x]=max(y,by_pq.get(x,y))
    chain=[]
    for x,y in sorted(by_pq.items()):
        while len(chain)>=2:
            a,b=chain[-2]
            c,d=chain[-1]
            if (d-b)*(x-c)>(y-d)*(c-a):
                break
            chain.pop()
        chain.append((x,y))
    return chain


def certificate(controls,x):
    """Return a supporting affine upper bound and check it against every control."""
    chain=upper_chain(controls)
    require(bool(chain),'empty panel')
    if x<chain[0][0] or x>chain[-1][0]:
        return None
    if len(chain)==1:
        return chain[0][1]
    for (a,b),(c,d) in zip(chain,chain[1:]):
        if a<=x<=c:
            slope=(d-b)/(c-a)
            intercept=b-slope*a
            require(all(intercept+slope*u>=v for u,v in controls),'dual infeasibility')
            return intercept+slope*x
    raise ValueError('bracketing failed')


def check_study(table,spec,tolerance):
    require(hashlib.sha256(table).hexdigest()==spec['csv_sha256'],'changed CSV')
    reader=csv.DictReader(io.StringIO(table.decode('utf-8')))
    require(reader.fieldnames and len(set(reader.fieldnames))==len(reader.fieldnames),'duplicate header')
    rows=list(reader)
    data={row['arm']:row for row in rows}
    roles=spec['roles']
    require(len(data)==len(rows) and data.keys()==roles.keys()==spec['ratios'].keys(),'wrong roster')
    require(all(row['role']==roles[name] and roles[name] in ('control','candidate')
                for name,row in data.items()),'wrong role')
    def point(name):
        return tuple(Fraction(data[name][k]) for k in ('pq','ssim','kl_x1000'))
    controls={name:point(name)[:2] for name in data if roles[name]=='control'}
    require({'A0','M0'}<=set(controls),'missing anchors')
    x0,y0,k0=point('A0')
    limits=spec['absolute_gate']
    attrs=spec['tags']
    require(len(set(attrs))==len(attrs)==len(spec['counts'])==15,'attribute fields')
    results=[]
    errors=[]
    for name,row in data.items():
        x,y,k=point(name)
        ratios=spec['ratios'][name]
        require(len(ratios)==len(attrs),'missing ratio')
        violations={a for a,count,value in zip(attrs,spec['counts'],ratios)
                    if count>=limits['guard_n_min'] and Fraction(value)>Fraction(limits['guard_ratio_max'])}
        passed=(x-x0>=Fraction(limits['pq_delta_min']) and y-y0>=Fraction(limits['ssim_delta_min'])
                and k<=k0*Fraction(limits['kl1000_ratio_max']) and not violations)
        require(violations==set(row['failed_attributes'].split()) and str(passed)==row['pass'],'point criteria')
        if name in controls:
            require(not any(row[field] for field in ('gap_all','weight_right','left','right','adjusted_lower')),
                    'control carries a proposal')
            continue
        best=certificate(list(controls.values()),x)
        if best is None:
            require(not any(row[f] for f in ('left','right','weight_right','gap_all')),'extrapolation')
        else:
            left,right=row['left'],row['right']
            require(left in controls and right in controls and left!=right,'ineligible endpoint')
            p=Fraction(row['weight_right'])
            require(0<=p<=1,'invalid weight')
            u,v=controls[left]
            a,b=controls[right]
            require(min(u,a)<=x<=max(u,a),'outside chord')
            residuals=(abs((1-p)*u+p*a-x),abs((1-p)*v+p*b-best),abs(y-best-Fraction(row['gap_all'])))
            require(max(residuals)<=tolerance,'matched point mismatch')
            errors.extend(residuals)
        draws=int(row['supported_draws'])
        require(0<=draws<=spec['draws'],'draw count')
        ready=best is not None and draws>=spec['min_draws'] and Fraction(row['adjusted_lower'])>0
        results.append((name,passed,ready))
    require(bool(results),'missing candidates')
    return dict(points=len(rows),candidates=len(results),absolute=sum(t[1] for t in results),
                matched=sum(t[2] for t in results),joint=[n for n,a,b in results if a and b],
                worst=float(max(errors,default=0)),supported=len(errors)//3)


def verify(payload,tables):
    require(set(tables)==set(payload['studies']),'study roster')
    tolerance=Fraction(payload['tolerance'])
    require(0<tolerance<=Fraction('1e-10'),'tolerance')
    return {key:check_study(tables[key],spec,tolerance) for key,spec in payload['studies'].items()}


if __name__=='__main__':
    folder=Path(__file__).resolve().parent
    meta=json.loads((folder/'point_inputs.json').read_bytes())
    sheets={p.name[:-len('_policies.csv')]:p.read_bytes() for p in folder.glob('*_policies.csv')}
    print(json.dumps(verify(meta,sheets),indent=2))
    print('The bootstrap counts and lower bounds are reported inputs. No resampling or model evaluation is performed.')
