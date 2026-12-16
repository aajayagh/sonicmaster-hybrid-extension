"""No requests and no array processing. Validate the two distinct R23 service conditions."""
import ast
import copy
import unittest
from unittest.mock import patch
from . import round23 as r, recovery23 as recovery
from .common import digest,read
from .dispatch import sha


class Recovery(unittest.TestCase):
    def test_error_scope(self):
        info=read(r.RUN/'failure_sum23.json')
        fix=read(r.RUN/'repair_sum23.json')
        self.assertEqual(fix['failure'],digest(r.RUN/'failure_sum23.json'))
        self.assertEqual(fix['hold'],digest(r.RUN/'dispatch_hold.json'))
        self.assertEqual(fix['parent'],r.PROOF)
        self.assertEqual(recovery.FIX,digest(r.RUN/'repair_sum23.json'))
        self.assertEqual(info['remote']['ref'],fix['old_ref'])
        self.assertEqual(info['remote']['sha256'],fix['old_hash'])
        self.assertEqual((info['scored'],info['output_files'],info['first_index']),(0,0,0))
        self.assertEqual(fix['ref'],r.job('sum23')['ref'])
        self.assertNotEqual(fix['old_ref'],fix['ref'])
        self.assertNotEqual(fix['old_hash'],fix['new_hash'])
        self.assertEqual(info['network'],r.predictors()['fitboth'])
        self.assertEqual(info['observed'],read(r.prior_round.RUN/'failure_mean21.json')['observed'])
        self.assertEqual(info['expected'],read(r.prior_round.RUN/'failure_mean21.json')['expected'])
        self.assertEqual(r.pin_file('sum23').name,'sum23-r2.json')

    def test_original_embedded_files(self):
        fix=recovery.verify_fix()
        code=(r.LOCAL/'packages'/fix['old_ref'].split('/')[1]/'kernel.py').read_bytes()
        repaired=recovery.wrap(code.decode()).encode()
        self.assertEqual(sha(repaired),fix['new_hash'])
        self.assertEqual(r.unpack(code),r.unpack(repaired))
        original=ast.parse(code).body
        changed=ast.parse(repaired).body
        self.assertEqual(list(map(ast.dump,original)),list(map(ast.dump,changed[:-1]+changed[-1].body)))
        with self.assertRaises(AssertionError):
            recovery.wrap(repaired.decode())

    def test_decline_ambiguous_submission(self):
        with patch.object(recovery,'verify_unassigned') as verify:
            with self.assertRaises(AssertionError):
                recovery.verify_pending(None,{r.job('log23')['ref']:['v1','RUNNING']})
            verify.assert_not_called()
        denied=recovery.denials()
        self.assertEqual([x['refused']['http'] for x in denied['requests']],[429,429])
        self.assertEqual(denied['job_sha'],r.audit('log23')['sha'])
        self.assertEqual(denied['ref'],r.job('log23')['ref'])

    def test_no_third_request_without_evidence(self):
        record=read(r.RUN/'dispatch_hold.json')
        plan=read(r.RUN/'repair_sum23.json')
        with patch.object(recovery,'verify_fix',return_value=plan), \
             patch.object(recovery,'verify_pending',return_value=record), \
             patch.object(r,'RENDERS',('log23',)),patch.object(recovery,'read',return_value={'acknowledged':record['checked']}):
            for count in (3,4):
                with self.assertRaises(ValueError):
                    recovery.basis(None,{},count)
            with self.assertRaises(AssertionError):
                recovery.basis(None,{},5)
            self.assertEqual(recovery.basis(None,{},2)['basis'],'reduced_occupancy')

    def test_reject_changed_receipt(self):
        changed=copy.deepcopy(read(r.RUN/'dispatch_hold.json'))
        changed['requests'][1]['cpu']=0
        def alter(path):
            return changed if path.name=='dispatch_hold.json' else read(path)
        with patch.object(recovery,'read',side_effect=alter), self.assertRaises(AssertionError):
            recovery.denials()
