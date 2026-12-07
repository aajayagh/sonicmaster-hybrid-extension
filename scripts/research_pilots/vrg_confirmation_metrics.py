"""Reuse the exact selection metric body, evaluating only the locked branches."""
import os
for name in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS']:
    os.environ[name]='1'
from pathlib import Path
import inspect
import vrg_grid_metrics as original
BRANCHES=[('input',None),('vae',None),('sonicmaster',0),('blend',.1)]
def variants(z):
    for b in ['input','vae']:
        yield b,None,z[b]
    yield 'sonicmaster',0,z['sonicmaster']
    yield 'blend',.1,.9*z['sonicmaster']+.1*z['input']
source=inspect.getsource(original.score_sample)
anchor="    endpoint = next(r for r in rows if r['branch'] == 'blend' and r['coefficient'] == 1)"
assert source.count(anchor)==1
source=source.split(anchor)[0]+'    return rows\n'
namespace=dict(vars(original));namespace.update(BRANCHES=BRANCHES,variants=variants)
exec(compile(source,str(Path(__file__)), 'exec'),namespace)
score_sample=namespace['score_sample']
