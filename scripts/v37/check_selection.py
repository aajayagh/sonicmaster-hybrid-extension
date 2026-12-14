"""Synthetic decision-boundary tests. No research data, audio or training."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import numpy as np
from .worker import c3, P, sha, OUT
from . import export
from .summary import frontier
from .paired import guard
from .m3route import decisions

def run():
    passed = []
    def check(name, value):
        if not value:
            raise AssertionError(name)
        passed.append(name)

    f, l, g = c3.CANDIDATES
    check('pinned_selector', sha(Path(c3.__file__)) == P['selection_script_sha256'])
    def select(eligible, **changes):
        scores = {name: dict(ssim=.50+.12, kl1000=1.05, pq=7., fad_clap=.10)
                  for name in c3.CANDIDATES}
        scores['A0'] = dict(ssim=.50, kl1000=1., pq=7., fad_clap=.10)
        for key, delta in changes.items():
            scores[key].update(delta)
        failures = {a: [] if a in eligible else ['bright'] for a in c3.CANDIDATES}
        return c3.select_candidate(scores, failures)[0]

    check('all_guards_fail', select([]) is None)
    for arm in c3.CANDIDATES:
        check('only_' + arm, select([arm]) == arm)
    check('fixed_inclusive_both_margins',
          select([f,l,g], **{f:dict(pq=7.-.01, fad_clap=.10+.005)}) == f)
    check('fixed_pq_just_outside', select([f,l,g], **{f:dict(pq=7.-.010001)}) == l)
    check('fixed_fad_just_outside', select([f,l,g], **{f:dict(fad_clap=.105001)}) == l)
    check('gamma1_when_higher_pq_tied_fad', select([l,g], **{g:dict(pq=7.001)}) == g)
    check('learned_when_quality_tradeoff', select([l,g], **{g:dict(pq=7.001, fad_clap=.101)}) == l)
    check('kl_outside', select([g], **{g:dict(kl1000=1.050001)}) is None)
    check('ssim_outside', select([g], **{g:dict(ssim=.619999)}) is None)

    for n, value, expected in [(9, .06, False), (10, .05, False), (10, .050001, True)]:
        obs=guard([str(i) for i in range(n)], [1.]*n, [0.]*n, [value]*n)
        check(f'guard_{n}_{value}', obs['eligible']==(n>=10) and obs['violated']==expected)
    check('non_dominated_ties', frontier([(1.,1.),(1.,2.),(2.,1.),(2.,1.),(.5,.2)])==[(1.,2.),(2.,1.)])

    # A single failing arm must block export even when the other three pass.
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        def make(bad):
            for i,arms in enumerate(((g,l),('base_ctf',f))):
                result={'protocol':sha(Path('A1.json')), 'records':[None]*560, 'arms':{}}
                for arm in arms:
                    result['arms'][arm]=dict(passed=True,mean_pq_delta=.01,
                        guard_delta={str(j):(1.01e-6 if bad and arm==f and j==14 else 1e-6) for j in range(15)})
                (root/f'parity{i}.json').write_text(json.dumps(result))
        with patch.object(export,'single',side_effect=lambda s:root/s):
            make(False)
            check('all_four_required', set(export.gates()) == set(P['arms']))
            make(True)
            try:
                export.gates()
            except AssertionError:
                passed.append('reject_one_failed_guard_even_if_flag_true')
            else:
                raise AssertionError('unexpected export acceptance')

    coefs = {a:dict(mean=[0.]*d,scale=[1.]*d,coef=[0.]*d,intercept=0.,
                     log_coef=[0.]*d,log_bias=0.,score80=0.) for a,d in [('R0',2),('R1',28)]}
    keep,_=decisions(np.zeros((560,30)), np.r_[np.zeros(211),np.ones(349)],coefs)
    check('M3_matched_count_tie_order', np.array_equal(np.flatnonzero(keep['R1_matched']), np.arange(211)))
    check('M3_80pct_count', int(keep['R1_80'].sum())==448)
    (OUT/'qa_selection.json').write_text(json.dumps(dict(
        scope='synthetic control-flow checks only',tests=passed,count=len(passed),
        sha256={p.name:sha(p) for p in [Path(c3.__file__),Path('A1.json'),Path('scripts/v37/summary.py'),
                    Path('scripts/v37/m3route.py'),Path('scripts/v37/export.py'),Path('scripts/v37/paired.py')]}),indent=2))

if __name__=='__main__':
    run()
