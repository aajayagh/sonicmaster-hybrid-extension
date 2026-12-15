"""Test inventory reuse with synthetic metadata only."""
import unittest
from unittest.mock import patch
from . import dispatch


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.ref = 'owner/sc203-v38-r18-abc-r1'
        self.stamp = [0, 0, '2026-12-15 19:50:58.333000']
        self.cache = {self.ref: [self.stamp, 'COMPLETE']}

    def test_only_completed_verified_sc203_session(self):
        with patch.object(dispatch, 'verified_terminal', return_value=True) as marker:
            self.assertTrue(dispatch.reusable(self.ref, self.stamp, self.cache))
            marker.assert_called_once_with(self.ref)
            for other in ('owner/other', 'owner/sc203-v37-test'):
                self.assertFalse(dispatch.reusable(other, self.stamp, {other: self.cache[self.ref]}))
        with patch.object(dispatch, 'verified_terminal', return_value=False):
            self.assertFalse(dispatch.reusable(self.ref, self.stamp, self.cache))

    def test_live_and_changed_sessions_always_checked(self):
        with patch.object(dispatch, 'verified_terminal', return_value=True):
            for status in ['QUEUED','RUNNING','SUBMITTED','UNKNOWN','ERROR','PENDING','STARTING']:
                self.assertFalse(dispatch.reusable(self.ref,self.stamp,{self.ref:[self.stamp,status]}))
            for version in [[1,0,self.stamp[2]],[0,1,self.stamp[2]],[0,0,'2026-12-16 00:00:00']]:
                self.assertFalse(dispatch.reusable(self.ref,version,self.cache))
            self.assertFalse(dispatch.reusable(self.ref,self.stamp,{}))
            unset=[0,0,'2010-04-01 00:00:00']
            self.assertFalse(dispatch.reusable(self.ref,unset,{self.ref:[unset,'COMPLETE']}))

    def test_capacity_includes_any_other_job(self):
        cached = {**self.cache, 'owner/other':[self.stamp,'COMPLETE']}
        catalog = {key:self.stamp for key in (*cached, 'owner/fresh')}
        with patch.object(dispatch, 'check'), patch.object(dispatch, 'save'), \
             patch.object(dispatch,'listing',return_value=catalog), \
             patch.object(dispatch,'last_inventory',return_value=cached), \
             patch.object(dispatch,'verified_terminal',return_value=True), \
             patch.object(dispatch,'state',side_effect=['RUNNING','QUEUED']) as state, \
             patch.object(dispatch,'quota',return_value={'available_hours':2}) as quota:
            current,live,snapshot=dispatch.inventory(None,'owner')
        self.assertEqual(state.call_count,2)
        self.assertEqual(live,{'owner/other':'RUNNING','owner/fresh':'QUEUED'})
        self.assertEqual(snapshot['active'],2)
        self.assertEqual(current[self.ref][1],'COMPLETE')
        quota.assert_called_once_with(None)

    def test_foreign_sessions_need_exact_role_and_identity(self):
        from .shared_capacity import concurrent_cpu
        from . import round21, screen06_dispatch
        with self.assertRaises(ValueError):
            concurrent_cpu(None,round21.job('summary')['ref'],'r21')
        with self.assertRaises(ValueError):
            concurrent_cpu(None,screen06_dispatch.REF+'-other','screen06')

    def test_screen_requires_matching_private_cpu_receipts(self):
        from . import shared_capacity as cap, screen06_dispatch as sc
        ticket=dict(ref=sc.REF,owner=sc.OWNER,gpu=False,job_sha='sha')
        pin=dict(kernel='sha',binding={'protocol':sc.PROOF})
        remote=dict(ref=sc.REF,version=1,private=True,sha256='sha',internet=False,gpu=False)
        with patch.object(cap,'read',return_value=ticket), patch.object(sc,'audit',return_value=pin), \
             patch.object(cap,'verify_remote',return_value=remote):
            self.assertEqual(cap.concurrent_cpu(None,sc.REF,'screen06'),'screen06')
            remote['gpu']=True
            with self.assertRaises(AssertionError):
                cap.concurrent_cpu(None,sc.REF,'screen06')
