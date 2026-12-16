"""Only metadata on the coordinator. The private worker checks numerical joins and resamples."""
import builtins
import copy
import json
import symtable
import unittest
from unittest.mock import patch

from . import screen14_dispatch as run
from . import control_roster
from .common import read,digest
from .dispatch import sha
from .screen14_audit import verify_result
from .switch_panel import cue_digest,scope


class TwoEndpointPanel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec=read(run.RUN/'protocol.json')
        cls.files=run.dependency_files()
        cls.plan,=json.loads(cls.files['plans.json'])

    def test_pack(self):
        self.assertEqual(digest(run.RUN/'protocol.json'),run.PROOF)
        run.verify_sources(self.spec)
        self.assertEqual(self.spec['payload'],{k:sha(v) for k,v in self.files.items()})
        self.assertEqual(self.spec['compute']['dataset_sources'],[])
        self.assertEqual(self.spec['compute']['kernel_sources'],[])
        self.assertEqual(len(self.spec['invalid_cases']),14)
        self.assertTrue(all(k.endswith('.py') or k=='plans.json' for k in self.files))
        self.assertEqual(self.plan['endpoints'],['n100k5','h100k5'])
        self.assertFalse(any(s in self.files['plans.json'] for s in (b'_deg',b'flac',b'weight',b'labels')))
        scope(self.plan,self.spec['panel_digests']['rise28'])

    def test_registry_without_local_outcomes(self):
        prior=control_roster.committed
        def resolved(name,k):
            if name=='r28' and k=='protocol':
                return read(run.round28.RUN/'protocol.json')
            return prior(name,k)
        with patch.object(control_roster,'committed',side_effect=resolved):
            plans=control_roster.plan_outputs('r28')
            roles=control_roster.frozen_weights('r28')
        self.assertEqual(set(plans),{'rise28'})
        row=plans['rise28']
        self.assertEqual(row['direct_outputs'],self.plan['direct'])
        self.assertEqual((row['evaluated_policies'],row['comparators'],row['routed']),(182,181,141))
        self.assertIn('fitboth',roles)
        self.assertNotIn('waveform26',roles)

    def test_forbidden_recipient(self):
        for field,value in [('candidate','reverse28'),('endpoints',['n100k5','A0']),
                            ('endpoints',['h100k5','n100k5']),('direct',self.plan['direct'][:-1]),
                            ('switches',['rise28','rise28'])]:
            bad=dict(self.plan,**{field:value})
            with self.assertRaises(ValueError):
                scope(bad,run.panel_digest(bad))
        bad=copy.deepcopy(self.plan)
        bad['routes']['R1_train_k0']='X'
        with self.assertRaises(ValueError):
            scope(bad,run.panel_digest(bad))

    def test_incomplete_observations(self):
        for obs in ({'a':1.},{'a':1.,'b':True},{'a':1.,'b':float('inf')}):
            with self.assertRaises(ValueError):
                cue_digest(['a','b'],obs,'roster')

    def test_reject_outcome_claim(self):
        data=dict(stage=self.spec['stage'],protocol=run.PROOF,constructed_only=True,performance_scored=True,
                  proposed='rise28')
        with self.assertRaises(ValueError):
            verify_result(data,self.spec)

    def test_static_symbols(self):
        for path in ('scripts/v38/switch_panel.py','scripts/v38/screen14_worker.py'):
            st=symtable.symtable(self.files[path].decode(),path,'exec')
            known={s.get_name() for s in st.get_symbols() if s.is_imported() or s.is_assigned()}
            def walk(table):
                for s in table.get_symbols():
                    if s.is_referenced() and s.is_global():
                        self.assertIn(s.get_name(),known|set(dir(builtins))|{'__name__'})
                for child in table.get_children():
                    walk(child)
            walk(st)
