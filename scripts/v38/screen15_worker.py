"""Validate only constructed arrays in one private offline CPU session."""
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from scipy.linalg import lstsq
from threadpoolctl import threadpool_limits

from .covariance_gain import band_power

OUT = Path('/kaggle/working')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name, obj):
    with (OUT/name).open('x') as f:
        json.dump(obj, f, indent=2, allow_nan=False)


def fixture(kind, n, rng):
    z = rng.normal(size=(2,n)) + 1j*rng.normal(size=(2,n))
    db = rng.uniform(-3., 3., n)
    if kind == 'silence':
        z[:] = 0
    elif kind == 'singleton':
        z[:,1:] = 0
    elif kind == 'mono':
        z[1] = z[0]
    elif kind == 'antiphase':
        z[1] = -z[0]
    elif kind == 'quadrature':
        z[1] = 1j*z[0]
    elif kind == 'one_channel':
        z[0] = 0
    elif kind == 'real_pair':
        z = z.real.astype(complex)
    elif kind == 'nearly_mono':
        z[1] = z[0] + 1e-14*z[1]
    elif kind == 'sparse':
        z[:,::3] = 0
    elif kind == 'unchanged':
        db[:] = 0
    elif kind == 'constant':
        db[:] = 3.1
    elif kind == 'saturating':
        z = np.array([[1,1,1,0],[0,0,0,1]], dtype=complex)
        db = np.array([4.,-4.,-4.,4.])
    elif kind == 'tonal':
        z *= np.geomspace(1e-3,1.,n)
    elif kind not in ('diffuse','wide'):
        raise ValueError('Unknown fixture')
    return z, db


def reference(z, db):
    # Independent pivoted QR solve on the four real entries of the raw Hermitian matrix.
    power = np.linalg.norm(z,axis=0)**2
    pos = power > 0
    g = np.ones(len(db))
    if not np.any(pos):
        return g
    mass = power[pos]
    x, y = z[:,pos]
    cross = np.conjugate(x)*y
    features = np.stack([abs(x)**2, abs(y)**2, cross.real, cross.imag]).T
    d = np.exp(db[pos]*np.log(10.)/10.)
    avg = np.average(d,weights=mass)
    root = np.sqrt(mass)
    target = root*(d-avg)
    matrix = features/root[:,None]
    coef = lstsq(matrix,target,cond=1e-10,lapack_driver='gelsy')[0]
    residual = (target-matrix@coef)/root
    # Feasibility by bisection, independent of the analytic min/max step.
    lo,hi = 0.,1.
    for _ in range(54):
        test = (lo+hi)*.5
        trial = avg+test*residual
        if trial.min() >= 10.**(-.4) and trial.max() <= 10.**.4:
            lo = test
        else:
            hi = test
    g[pos] = avg + lo*residual
    return g


def moment_errors(z, db, gains):
    source = z @ z.conj().T
    total = np.trace(source).real
    if total == 0:
        return 0., 0.
    expected = np.sum(abs(z)**2 * 10.**(db/10.))
    processed = z * np.sqrt(gains)
    new = processed @ processed.conj().T
    actual = np.trace(new).real
    return float(abs(actual/expected-1)), float(np.linalg.norm(new/actual-source/total))


def run_case(plan, rng, spec):
    kind, count = plan
    z, db = fixture(kind,count,rng)
    assert z.shape == (2,count) and db.shape == (count,)
    g, retained, rank = band_power(z,db)
    perm = rng.permutation(count)
    silent = np.all(z==0,axis=0)
    def diff(a,b):
        return float(np.max(abs(a-b),initial=0.))
    energy, covariance = moment_errors(z,db,g)
    cast = moment_errors(z,db,np.sqrt(g).astype(np.float32).astype(float)**2)
    checks = dict(energy=energy,covariance=covariance,qr=diff(g,reference(z,db)),
                  exchange=diff(g,band_power(z[::-1],db)[0]),
                  gain=diff(g,band_power(-3.5*z,db)[0]),
                  permuted=diff(g[perm],band_power(z[:,perm],db[perm])[0]),
                  repeat=diff(g,band_power(z,db)[0]),silent=diff(g[silent],1.))
    if kind in ('mono','antiphase','one_channel','quadrature','nearly_mono','unchanged','constant','singleton','silence'):
        checks['expected'] = diff(g,np.where(silent,1.,10.**(db/10.)))
    if kind=='saturating':
        checks['expected'] = abs(retained-.75)
    proposed = 10.**(db/10.)
    spread = float(np.ptp(g[~silent])) if (~silent).any() else 0.
    correction = diff(g[~silent],proposed[~silent])
    limit = float(abs(10.*np.log10(g)).max())
    ok = (max(checks.values())<=spec['tolerance'] and max(cast)<=spec['cast_tolerance']
          and limit<=4+spec['tolerance'] and 0<=retained<=1)
    if kind in ('diffuse','wide','saturating'):
        ok = ok and spread>1e-4 and correction>1e-6
    return dict(kind=kind,count=count,rank=rank,retained=retained,spread=spread,
                correction=correction,db=limit,errors=checks,cast=max(cast),ok=bool(ok))


def invalid():
    z = np.ones((2,3),dtype=complex)
    d = np.zeros(3)
    samples = [('shape',z[:1],d),('length',z,d[:1]),('empty',z[:,:0],d[:0]),
               ('real',z.real,d),('complex',z,d.astype(complex)),('range',z,d+4.1),
               ('nan',z,d+np.nan),('infinite',z.copy(),d)]
    samples[-1][1][1,0] = np.inf
    rejected = []
    for tag,x,y in samples:
        try:
            band_power(x,y)
        except ValueError:
            rejected.append(tag)
    return rejected


def run():
    start = time.monotonic()
    assert Path.cwd()==Path('/kaggle/temp/screen15') and OUT.is_dir()
    spec = json.loads(Path('screen.json').read_bytes())
    lock = json.loads(Path('binding.json').read_bytes())
    assert spec['id']=='screen15' and lock['protocol']==sha('screen.json')
    assert all(sha(k)==v for k,v in lock['files'].items()) and spec['clean_manifest']==sha('plans.json')
    assert spec['payload']=={k:v for k,v in lock['files'].items() if k!='screen.json'}
    plans = json.loads(Path('plans.json').read_bytes())
    assert plans==spec['plans']
    rng = np.random.default_rng(spec['seed'])
    rows = [run_case(plan,rng,spec) for plan in plans]
    rejected = invalid()
    result = dict(protocol=lock['protocol'],stage=spec['stage'],cases=rows,rejected=rejected,
                  constructed_only=True,performance_scored=False,proposed=None,
                  passed=bool(all(r['ok'] for r in rows) and rejected==spec['invalid']))
    save('result.json',result)
    save('proof.json',dict(protocol=lock['protocol'],revision=lock['revision'],role=result['stage'],
         build=sha('binding.json'),meta=spec['clean_manifest'],gpu=False,numpy=np.__version__,
         payload=sha(OUT/'result.json'),elapsed=time.monotonic()-start))


if __name__=='__main__':
    with threadpool_limits(1):
        run()
