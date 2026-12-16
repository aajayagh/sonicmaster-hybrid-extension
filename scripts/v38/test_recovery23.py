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
        self.assertEqual(denied['job_sha'],read(r.LOCAL/'pins/log23.json')['sha'])
        self.assertEqual(denied['ref'],r.PRIMARY+'/'+recovery.ORIGINAL_LOG)
        self.assertNotEqual(denied['ref'],r.job('log23')['ref'])

    def test_separate_log_repair(self):
        plan=recovery.verify_fix(role='log23')
        self.assertEqual(plan['ref'],r.job('log23')['ref'])
        self.assertEqual(plan['old_ref'],recovery.denials()['ref'])
        self.assertEqual(r.pin_file('log23').name,'log23-r2.json')
        self.assertEqual(recovery.RESERVE,7200)
        code=(r.LOCAL/'packages'/recovery.ORIGINAL_LOG/'kernel.py').read_bytes()
        self.assertEqual(sha(code),plan['old_hash'])
        self.assertEqual(sha(recovery.wrap(code.decode()).encode()),plan['new_hash'])
        for mode in ({'capacity':True},{'retry':True}):
            with self.assertRaises(AssertionError):
                r.submit('log23',**mode)
        for field,value in [('scored',1),('output_files',1),('first_index',1),('status','COMPLETE')]:
            def changed(path):
                data=read(path)
                return {**data,field:value} if path.name=='failure_log23.json' else data
            with patch.object(recovery,'read',side_effect=changed),self.assertRaises(AssertionError):
                recovery.verify_fix(role='log23')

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

    def test_reconcile_refused_control_only(self):
        role='median23'
        job=r.job(role)
        with patch.object(recovery,'verify_unassigned') as verify:
            with self.assertRaises(AssertionError):
                recovery.verify_control_refusal(None,{job['ref']:['v1','RUNNING']},role)
            for other in ('log23','shape23','sum23','summary','part1'):
                with self.assertRaises(AssertionError):
                    recovery.verify_control_refusal(None,{},other)
            verify.assert_not_called()

    def test_only_explicit_429_without_remote_assignment(self):
        import tempfile
        from pathlib import Path
        role='median23'
        spec=r.job(role)
        h='1'*64
        ticket=dict(ref=spec['ref'],gpu=False,owner=spec['owner'],time='11:01',job_sha=h)
        denial=dict(ref=spec['ref'],time='11:02',http=429,retry_after=None,attempt=1,job_sha=h)
        with tempfile.TemporaryDirectory(dir=r.LOCAL) as tmp, patch.object(r,'LOCAL',Path(tmp)), \
             patch.object(recovery,'D',Path(tmp)), patch.object(r,'audit',return_value={'sha':h}), \
             patch.object(recovery,'verify_unassigned') as verify:
            lease=Path(tmp)/'LEASE.md'
            lease.write_text(f"{spec['ref']} · CPU 11:01 {h}\n")
            r.save(r.receipt(role),ticket)
            first=r.LOCAL/'rate-limited'/spec['slug']
            with self.assertRaises(FileNotFoundError):
                recovery.verify_control_refusal(None,{},role)
            r.save(first,denial)
            for change in (dict(ref='other'),dict(http=503),dict(job_sha='2'*64),dict(time='11:00'),
                           dict(retry_after='120'),dict(attempt=2)):
                with patch.object(recovery,'read',side_effect=lambda p: {**denial,**change} if p==first else read(p)):
                    with self.assertRaises(AssertionError):
                        recovery.verify_control_refusal(None,{},role)
            verify.assert_not_called()
            self.assertEqual(recovery.verify_control_refusal(None,{},role),1)
            verify.assert_called_once_with(None,spec)
            verify.side_effect=RuntimeError('remote assignment')
            with self.assertRaises(RuntimeError):
                recovery.verify_control_refusal(None,{},role)
            verify.side_effect=None
            r.save(r.recovered(role),dict(ticket,time='11:03'))
            with self.assertRaises(AssertionError):
                recovery.verify_control_refusal(None,{},role)
            r.save(r.LOCAL/'rate-limited-again'/spec['slug'],dict(denial,attempt=2,time='11:04'))
            with self.assertRaises(AssertionError):
                recovery.verify_control_refusal(None,{},role)
            with lease.open('a') as f:
                f.write(f"{spec['ref']} · CPU 11:03 {h}\n")
            self.assertEqual(recovery.verify_control_refusal(None,{},role),2)
            r.save(r.LOCAL/'submitted'/spec['slug'],ticket)
            with self.assertRaises(AssertionError):
                recovery.verify_control_refusal(None,{},role)
