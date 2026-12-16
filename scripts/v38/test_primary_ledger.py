"""Test Git-only reconstruction of the amended dispatch, including negative cases."""
from copy import deepcopy
import unittest

from . import primary_store as store, run_index as ledger, report30
from .common import digest, read


class ReductionEvidence(unittest.TestCase):
    def example(self,tag):
        doc,commit,transport = ledger.record(ledger.BASE+'/primary_reduction/transport.json')
        trial = store.TRIALS[tag]
        protocol = read(trial.RUN/'protocol.json')
        cfg = protocol['compute']
        plan = doc['plans'][tag]
        ref = plan['ref']
        before = '2026-12-17T05:20:00+07:00'
        when = '2026-12-17T05:30:00+07:00'
        def stage(idx):
            return dict(doc['prior'],owner=doc['primary'],target=plan['datasets'][idx],
                        time=before,transport=transport)
        last = dict(remote=dict(ref=ref,gpu=False,internet=False,private=True))
        proof = dict(transport_commit=commit,transport=transport)
        if tag=='r30':
            proof.update(**last,lease=when,stage=stage(0))
        else:
            proof.update(jobs=[dict(last,time=when)],prior_stage=stage(0),stage=stage(1))
        lease = [f'- {when} {ref} · CPU · {transport}']
        return protocol,proof,lease,plan

    def test_mounted_owner(self):
        for tag,trial in store.TRIALS.items():
            cfg,data,rows,plan = self.example(tag)
            actual = ledger.reduction_refs(tag,cfg,data,trial.PROOF,rows)
            earlier = [] if tag=='r30' else [j['ref'] for j in cfg['compute']['jobs'][:-1]]
            self.assertEqual(actual,earlier+[plan['ref']])
            self.assertEqual(plan['protocol'],digest(trial.RUN/'protocol.json'))

    def test_undeclared_or_late_dispatch(self):
        cfg,rec,lines,plan = self.example('r29')
        def verify(proof,leases):
            return ledger.reduction_refs('r29',cfg,proof,store.round29.PROOF,leases)
        for change in (dict(transport='0'*64),dict(transport_commit='1'*40),
                       dict(stage=dict(rec['stage'],private=False)),
                       dict(prior_stage=dict(rec['prior_stage'],manifest='2'*64)),
                       dict(stage=dict(rec['stage'],time='2026-12-17T00:00:00+07:00')),
                       dict(stage=dict(rec['stage'],collaborators=1))):
            with self.assertRaises(ValueError):
                verify(dict(rec,**change),lines)
        for bad in ([],lines*2,lines+[plan['old_ref']+' · CPU']):
            with self.assertRaises(ValueError):
                verify(rec,bad)
        copy = deepcopy(rec)
        copy['jobs'][0]['remote']['ref'] = plan['old_ref']
        with self.assertRaises(ValueError):
            verify(copy,lines)

    def test_diagnostic_mount_matches_bound_parent(self):
        cfg,rec,_,plan = self.example('r30')
        rec['stage'] = ledger.record(ledger.BASE+'/r29/receipts.json')[0]['prior_stage']
        rec['proof'] = dict(meta=cfg['clean_manifest'])
        rec['lease'] = '2026-12-17T05:30:31+07:00'
        lines = [f"- {rec['lease']} {plan['ref']} · CPU · {rec['transport']}"]
        report30.verify_anchor(cfg,rec,lines)
        original = ledger.record(ledger.BASE+'/r25/receipt.json')[0]['stage']
        self.assertEqual(original['manifest'],rec['stage']['manifest'])
        for bad in (dict(stage=original),dict(stage=dict(rec['stage'],dataset_id=1)),
                    dict(proof=dict(meta='0'*64)),dict(transport='0'*64),
                    dict(remote=dict(rec['remote'],internet=True))):
            with self.assertRaises(ValueError):
                report30.verify_anchor(cfg,dict(rec,**bad),lines)
        with self.assertRaises(ValueError):
            report30.verify_anchor(cfg,rec,[])
