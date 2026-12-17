"""Host-only regression test. All paths and API calls are confined to a fixture."""
import contextlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from . import dispatch34_render as dispatch, round34 as original
from .common import digest, read, save


class RenderDispatch(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = root = Path(tmp.name)
        for name in ('WAKE_READS','STATE','NEXT_ACTIONS','PLAN_V38','LEASE','OWNERSHIP','BLOCKED_FOR_BAO'):
            (root/(name+'.md')).touch()
        self.ledger = root/'LEASE.md'
        self.api = Mock()
        self.before = {}
        current = {}
        def paths(tag, role):
            folder = root/tag/role
            return tuple(folder/k for k in ('package','pin','ticket','ack','result'))
        prior = SimpleNamespace(GROUPS=('shared','separate'), paths=lambda role: paths('r32',role),
                                assignment=lambda role: {'ref':'r32-'+role})
        for role, status in zip(prior.GROUPS, ('RUNNING','COMPLETE')):
            _,pin,ticket,ack,_ = prior.paths(role)
            save(pin,dict(sha=role))
            save(ticket,dict(job_sha=role))
            save(ack,dict(job_sha=role,acknowledged=True))
            self.before.update({p:p.read_bytes() for p in (pin,ticket,ack)})
            current[prior.assignment(role)['ref']] = (None,status)
        self.paths = lambda role: paths('r34',role)
        plan = lambda role: dict(owner=original.PRIMARY,ref='r34-'+role)
        self.sha = {}
        for role in dispatch.GROUPS:
            folder,pin,*_ = self.paths(role)
            folder.mkdir(parents=True)
            (folder/'kernel.py').write_text('# '+role)
            save(folder/'kernel-metadata.json',dict(id=plan(role)['ref']))
            self.sha[role] = digest(folder/'kernel.py')
            save(pin,dict(sha=self.sha[role]))
        self.record = root/'record.json'
        item = read(dispatch.RECORD)
        self.assertEqual(item['host_after'],digest(dispatch.__file__))
        self.assertEqual(item['host_before'],digest(original.__file__))
        self.assertEqual(item['registration'],digest(original.RUN/'protocol.json'))
        save(self.record,dict(item,worker_sha=self.sha))
        self.args = dict(D=root,LOCAL=root/'r34',check=Mock(),paths=self.paths,
            protocol=Mock(return_value=('reg',{})),assignment=plan,round32=prior,
            audit=lambda role: read(self.paths(role)[1]),authenticate=Mock(return_value=self.api),
            verify_unassigned=Mock(),service21=Mock(),primary_summary=SimpleNamespace(capacity=lambda *_:(1,0)),
            inventory=Mock(return_value=(current,{},dict(time='now',quota=dict(available_hours=0.0)))))

    def test_original_stop_then_one_ack_per_role(self):
        with patch.multiple(original,**self.args),self.assertRaises(AssertionError):
            original.submit('lapped')
        self.api.kernels_push.assert_not_called()
        self.assertFalse(self.ledger.read_text())
        with patch.multiple(dispatch,RECORD=self.record,**self.args):
            for index, role in enumerate(('lapped','energy','direct'),1):
                folder,pin,ticket,ack,out = self.paths(role)
                dispatch.verified(role)
                def fake_push(path):
                    self.assertEqual(Path(path),folder)
                    self.assertIn('r34-'+role,self.ledger.read_text())
                    self.assertEqual(read(ticket)['job_sha'],self.sha[role])
                    self.assertFalse(ack.exists())
                    return SimpleNamespace(error='')
                self.api.kernels_push.side_effect = fake_push
                with contextlib.redirect_stdout(io.StringIO()):
                    dispatch.submit(role)
                self.assertEqual(read(ack)['job_sha'],self.sha[role])
                self.assertEqual(read(ack)['ref'],'r34-'+role)
                self.assertEqual(self.ledger.read_text().count('r34-'+role),1)
                self.assertFalse(out.exists())
                for method in (dispatch.verified,dispatch.submit):
                    with self.assertRaises(AssertionError):
                        method(role)
                self.assertEqual(self.api.kernels_push.call_count,index)
                self.assertEqual(self.before,{p:p.read_bytes() for p in self.before})

    def test_mismatch_or_prior_intent_never_dispatches(self):
        with patch.multiple(dispatch,RECORD=self.record,**self.args):
            for role,path in zip(dispatch.GROUPS,(2,3,4)):
                self.paths(role)[path].touch()
                with self.assertRaises(AssertionError):
                    dispatch.verified(role)
            with self.assertRaises(AssertionError):
                dispatch.verified('summary')
        self.api.kernels_push.assert_not_called()

    def test_bad_predecessor_ack_stops_before_lease(self):
        self.args['round32'].paths('separate')[3].write_text('{"job_sha":"other"}')
        with patch.multiple(dispatch,RECORD=self.record,**self.args),self.assertRaises(AssertionError):
            dispatch.submit('lapped')
        self.assertFalse(self.ledger.read_text())
        self.assertFalse(self.paths('lapped')[2].exists())
        self.api.kernels_push.assert_not_called()
