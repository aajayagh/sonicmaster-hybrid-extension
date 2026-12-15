"""Preflight only: metadata, decision contracts and receipt cases, no array operations."""
import ast
import builtins
import copy
import json
import symtable
from pathlib import Path
import unittest

from . import screen07_dispatch as run
from .panel_join import digest,plan_check,roster_hash
from .screen07_audit import verify_result


class PanelParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=run.read(run.FILE)
        cls.files=run.dependency_files()
        cls.plans=json.loads(cls.files['plans.json'])

    def test_manifest_and_limits(self):
        spec=self.spec
        self.assertEqual(run.digest(run.FILE),run.PROOF)
        self.assertEqual({k:run.sha(v) for k,v in self.files.items()},spec['payload'])
        self.assertEqual(spec['clean_manifest'],run.sha(self.files['plans.json']))
        self.assertEqual(spec['compute']['kernel_sources']+spec['compute']['dataset_sources'],[])
        self.assertEqual((spec['compute']['gpu_hours_max'],spec['compute']['cpu_hours_max']),(0,1))
        self.assertEqual(spec['compute']['owners'],[run.OWNER])
        self.assertEqual(spec['compute']['ref'],run.REF)
        self.assertEqual(spec['draws'],10000)
        self.assertEqual(spec['seed'],42)
        self.assertEqual(set(self.files),{'scripts/v37/frozen_stats.py','scripts/v36/summarize_scores.py',
            'plans.json','scripts/v38/panel_join.py','scripts/v38/screen07_worker.py'})
        self.assertEqual(list(spec['panel_digests']),[p['candidate'] for p in self.plans])

    def test_direct_return_and_panel_isolation(self):
        from .panel_join import JoinedPanel
        # Identity-only sentinels, no tensors or statistics.
        panel=object.__new__(JoinedPanel)
        panel._token=object()
        panel.routes={}
        panel.arms=panel.direct=('A0','M0')
        direct={'A0':object(),'M0':object()}
        for arm in panel.direct:
            self.assertIs(panel.resolve((panel._token,direct),arm),direct[arm])
        with self.assertRaisesRegex(ValueError,'foreign assembly'):
            panel.resolve((object(),direct),'A0')

    def test_repair_changes_only_the_direct_branch(self):
        source=run.verify_repair(self.spec)
        self.assertEqual(source['completed_cases'],0)
        self.assertEqual(source['remote']['ref'],self.spec['repair']['old_ref'])
        wrong=copy.deepcopy(self.spec)
        wrong['tolerance']=1e-3
        with self.assertRaises(AssertionError):
            run.verify_repair(wrong)
        wrong=copy.deepcopy(self.spec)
        wrong['payload']['scripts/v38/screen07_worker.py']='a'*64
        with self.assertRaises(AssertionError):
            run.verify_repair(wrong)

    def test_plan_excludes_other_candidates(self):
        self.assertEqual(len(self.plans),4)
        for plan in self.plans:
            spec=run.read(run.RUN.parent/plan['run']/'protocol.json')
            tag=self.spec['panel_digests'][plan['candidate']]
            plan_check(plan,tag)
            self.assertEqual(plan['arms'],spec['control_names']+[plan['candidate']])
            self.assertEqual(set(plan['arms'])&set(spec['alternatives']),{plan['candidate']})
            self.assertEqual(self.spec['paired_route'],list(plan['routes'])[4])
            self.assertEqual(self.spec['dimensions'][plan['candidate']],
                             [len(plan['arms']),len(plan['direct']),len(plan['routes'])])
            bad=copy.deepcopy(plan)
            bad['routes'][self.spec['paired_route']]='A0'
            with self.assertRaises(ValueError):
                plan_check(bad,tag)
            with self.assertRaises(ValueError):
                plan_check(bad,digest(bad))

    def test_roster_and_order(self):
        keys=[str(i) for i in range(14)]
        ids=['a','b']*7
        pin=roster_hash(keys,ids)
        self.assertNotEqual(pin,roster_hash(keys[::-1],ids))
        self.assertNotEqual(pin,roster_hash(keys,ids[::-1]))
        for changed in ((keys[:-1],ids),(keys,ids[:-1]+['a']),(keys[:-1]+[keys[0]],ids)):
            with self.assertRaises(ValueError):
                roster_hash(*changed)

    def test_receipt_rejects_a_false_pass(self):
        cases=[]
        for candidate,key in self.spec['panel_digests'].items():
            a,b,c=self.spec['dimensions'][candidate]
            for n in self.spec['sizes']:
                groups=20 if n%20==0 else n
                cases.append(dict(panel=key,sources=n,clips=7*n,systems=a,direct=b,routed=c,groups=groups,
                    weights=10001+n+groups,omissions=n,draws=10000,worst_drift=0.,passed=True,
                    rejected=self.spec['invalid_cases']))
        record=dict(stage='panel_parity',seed=42,protocol=run.PROOF,proposed=None,performance_scored=False,
                    constructed_only=True,cases=cases,passed=True)
        verify_result(record,self.spec)
        for changes in (dict(worst_drift=1e-4),dict(omissions=0),dict(rejected=[]),dict(routed=138)):
            changed=copy.deepcopy(record)
            changed['cases'][0].update(changes)
            with self.assertRaises(ValueError):
                verify_result(changed,self.spec)
        with self.assertRaises(ValueError):
            verify_result(dict(record,proposed='time20'),self.spec)

    def test_offline_imports(self):
        def missing(t,known):
            for sym in t.get_symbols():
                if sym.is_referenced() and sym.is_global() and sym.get_name() not in known:
                    yield sym.get_name()
            for child in t.get_children():
                yield from missing(child,known)
        for file,text in self.files.items():
            if not file.endswith('.py'):
                continue
            table=symtable.symtable(text.decode(),file,'exec')
            known={s.get_name() for s in table.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}
            self.assertEqual(list(missing(table,known|set(dir(builtins))|{'__file__','__name__'})),[])
            imports=[n.module for n in ast.walk(ast.parse(text)) if isinstance(n,ast.ImportFrom)]
            self.assertFalse(any(k in ('requests','soundfile','torch','kaggle') for k in imports))
        worker=ast.parse(self.files['scripts/v38/screen07_worker.py'])
        declaration,=[n for n in ast.walk(worker) if isinstance(n,ast.Assign) and
                      any(isinstance(k,ast.Name) and k.id=='changes' for k in n.targets)]
        self.assertEqual(sorted([k.value for k in declaration.value.keys]+['nan']),self.spec['invalid_cases'])


if __name__=='__main__':
    unittest.main()
