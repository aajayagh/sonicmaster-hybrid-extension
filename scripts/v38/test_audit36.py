"""Reject broken R36 manifests, counters and claims on synthetic metadata only."""
from copy import deepcopy
from unittest import TestCase
from . import audit36 as a, report36 as r
from .common import read


def example():
    cfg=read(a.trial.RUN/'protocol.json')
    h='0'*64
    src=tuple(str(i) for i in range(80))
    tech=dict(constructed=True,passed=True,weights=cfg['weights'],old_point_error=dict(pq=0.,ssim=0.),
              network=h,fixed_exports=h,manifest=h,previous=dict(r34=cfg['inputs']['previous'],r35=dict.fromkeys(a.trial.round35.GROUPS,h)),
              prior=dict.fromkeys(('protocol','result','receipts','review','training'),h),render=dict.fromkeys(a.trial.GROUPS,h))
    def ci(value=0.):
        return dict(estimate=value,ci95=[value-.01,value+.01],method='paired source BCa',omissions=80,
                    valid_draws=10000,omit_min=value-.01,omit_max=value+.01)
    def mix():
        return dict(pq=1.,estimate=0.,valid_draws=10000,undefined=0,supported=True,
                    conditional_ci95=[-.01,.01],conservative_lower=-.01,leave_source_out=dict.fromkeys(src,0.),
                    mixture=dict(left='M0',right='r1',prob_right=.5))
    bits=dict(pq=True,ssim=False,kl=True,violations=[],passed=False)
    guards={k:dict(n=n,sources=m,eligible=n>=10,guard=0.,ci95=[-.01,.01],flips=0,undefined=0,
                   violated=False,leave_source_out=dict.fromkeys(src[:m],0.))
            for k,(n,m) in cfg['guard_support'].items()}
    fields=('nrmse','width','peak_change')
    diag=dict(support_audit=dict(both=10000,added=0,neither=0,higher=0,reversed=0,boundary=10000),
              arms={},agree_minus={},energy_pairs=560,maximum_energy_error=1.e-15)
    for arm in (a.FIXED,*a.ARMS):
        d=diag['arms'][arm]=dict(means=dict.fromkeys(fields,0.),clipped=0)
        if arm!=a.FIXED:
            d.update(counts=dict(zero=20,silent=5,knots=560*2581),worst_budget=1.e-16,
                     controller=dict(uniform=.5,variation=.1,mean_gate=.6,displacement=.1,full_displacement=.2))
        if arm!=a.P:
            diag['agree_minus'][arm]={k:ci() for k in fields}
    pairs={u+'_minus_'+v:dict(pq=ci(),ssim=ci(),kl1000=ci(),
           fad_clap=dict(ci(),paired_percentile_ci95=[-.01,.01])) for u in a.ARMS for v in a.FOCUS[:-1] if u!=v}
    fs=a.FOCUS
    data=dict(version='r36',protocol=a.trial.PROOF,technical=tech,seed=42,sources=80,clips=560,draws=10000,
              coverage=dict.fromkeys(a.ARMS,560),systems={k:dict(pq=1.,ssim=.5,kl1000=.1,fad_clap=.3)
              for k in cfg['control_names']+[a.P]},guards={k:deepcopy(guards) for k in fs},
              gates={k:deepcopy(bits) for k in fs},leave_source_out={k:{i:deepcopy(bits) for i in src} for k in fs},
              matched={a.P:dict(simple=mix())},historical_comparison={k:mix() for k in a.ARMS},
              m1_comparison={k:mix() for k in a.ARMS},paired_contrasts=pairs,diagnostics=diag,
              decision=dict(eligible=[],proposed=None,status='review_required'),
              reverb=dict(clips=214,sources=79,paired_vs_A0={k:dict(pq=ci(),ssim=ci()) for k in fs[1:]}))
    rec=dict(cpu_worker_wall_seconds=3.,gpu_seconds=0,jobs=
             [dict(proof=dict(role=k,elapsed=1.)) for k in (*a.trial.GROUPS,'summary')])
    return cfg,data,rec


class AuditTests(TestCase):
    def test_complete_record_and_report(self):
        cfg,data,rec=example()
        verdict=a.verify_result(data,cfg)
        self.assertEqual(verdict,({'agree36':['ssim','adjusted_lower']},None))
        out=r.export(data,rec,verdict)
        self.assertEqual(len(out['omissions.csv'].splitlines()),81)
        doc=out['review_tables.md'].decode()
        for label in ('211 hệ cũ','212 đối chứng','Chưa đạt điều kiện','Chỉ agree36','Sát 0'):
            self.assertIn(label,doc)
        self.assertNotIn('lapped34',doc)

    def test_zero_upper_is_not_helpful(self):
        cfg,data,rec=example()
        row=data['diagnostics']['agree_minus']['uniform36']['nrmse']
        for upper in (0.,-1e-10):
            row['ci95'][1]=upper
            doc=r.display(data,rec,a.verify_result(data,cfg)).decode()
            self.assertEqual('Cận trên với uniform36 âm' in doc,upper<0)

    def test_energy_and_pairing(self):
        cfg,data,rec=example()
        d=data['diagnostics']
        c=d['arms'][a.P]
        q=c['controller']
        f=c['counts']
        for row,k,v in [(d,'energy_pairs',559),(d,'energy_pairs',True),(d,'maximum_energy_error',1.1e-10),
                        (q,'mean_gate',.500001),(q,'variation',.52),(q,'displacement',.3),
                        (c,'worst_budget',1.1e-10),(f,'silent',21),(f,'zero',19),(f,'knots',0)]:
            old=row[k]
            row[k]=v
            with self.subTest(key=k),self.assertRaises(ValueError):
                a.verify_result(data,cfg)
            row[k]=old

    def test_wrong_parent(self):
        cfg,data,rec=example()
        del data['technical']['prior']['training']
        with self.assertRaises(ValueError):
            a.verify_result(data,cfg)

    def test_reject_invalid_counts_and_omissions(self):
        cfg,data,rec=example()
        metrics=data['diagnostics']
        s=metrics['support_audit']
        for field,v in [('reversed',1),('added',1),('both',9999),('boundary',10001),('higher',True)]:
            old=s[field]
            s[field]=v
            with self.subTest(field=field),self.assertRaises(ValueError):
                a.verify_result(data,cfg)
            s[field]=old
        data['matched'][a.P]['simple']['leave_source_out']['79']=None
        with self.assertRaises(ValueError):
            a.verify_result(data,cfg)

    def test_distinct_added_and_shared(self):
        leave=dict.fromkeys(a.IDS,None)
        old=dict(valid_draws=9400,leave_source_out=leave)
        full=dict(valid_draws=9850,undefined=150,leave_source_out=leave)
        s=dict(both=9400,added=450,neither=150,higher=40,reversed=8,boundary=1)
        a.support(s,old,full)
        for edit in (dict(higher=7),dict(boundary=9393),dict(added=449),dict(neither=0)):
            with self.assertRaises(ValueError):
                a.support(dict(s,**edit),old,full)
