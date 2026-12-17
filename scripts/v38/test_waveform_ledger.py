"""Test the R34 ledger on host fixtures, without reading any worker result."""
from copy import deepcopy
import hashlib
import unittest

from .common import read, digest
from .dispatch import encode
from .round34 import RUN
from .run_index import validate_waveform_schedule


class LedgerWaveform(unittest.TestCase):
    def setUp(self):
        self.cfg = read(RUN/'protocol.json')
        self.note = read(RUN/'render_preflight.json')
        self.revision = 'b'*40
        reg = digest(RUN/'protocol.json')
        jobs = []
        for plan in self.cfg['compute']['jobs']:
            role = plan['role']
            source = dict(role=role,revision=self.revision,protocol=reg,files={'spec34.json':reg})
            p = dict(role=role,revision=self.revision,protocol=reg,gpu=False,elapsed=1.,
                     build=hashlib.sha256(encode(source)).hexdigest())
            remote = dict(ref=plan['ref'],sha256=self.note['worker_sha'].get(role,'c'*64),
                          gpu=False,internet=False,private=True,version=1)
            jobs.append(dict(remote=remote,source=source,proof=p,time='2026-12-17T10:00:00+07:00',
                             ack='2026-12-17T10:00:01+07:00'))
        jobs[-1].update(time='2026-12-17T13:00:00+07:00',ack='2026-12-17T13:00:01+07:00')
        first,second = self.cfg['compute']['jobs'][-1]['datasets']
        self.rec = dict(jobs=jobs,gpu_seconds=0,protocol=reg,prior_stage=dict(target=first),
                        stage=dict(target=second))

    def validate(self):
        validate_waveform_schedule(self.cfg,self.rec,self.revision,self.note)

    def test_four_workers_exactly(self):
        self.validate()
        self.rec['jobs'].append(deepcopy(self.rec['jobs'][0]))
        with self.assertRaisesRegex(ValueError,'roster'):
            self.validate()

    def test_preflight_is_not_a_job(self):
        self.note['push_called'] = True
        with self.assertRaisesRegex(ValueError,'preflight'):
            self.validate()

    def test_cannot_replace_a_registered_worker(self):
        self.rec['jobs'][0]['remote']['sha256'] = self.note['worker_sha']['lapped']
        with self.assertRaisesRegex(ValueError,'program'):
            self.validate()

    def test_inputs_tied_to_package_and_mounts(self):
        self.rec['jobs'][-1]['source']['files']['extra'] = 'd'*64
        with self.assertRaisesRegex(ValueError,'package'):
            self.validate()
        del self.rec['jobs'][-1]['source']['files']['extra']
        self.rec['stage']['target'] = 'unexpected'
        with self.assertRaisesRegex(ValueError,'mounts'):
            self.validate()

    def test_ack_after_summary_cannot_be_used(self):
        self.rec['jobs'][1]['ack'] = '2026-12-17T13:00:01+07:00'
        with self.assertRaisesRegex(ValueError,'chronology'):
            self.validate()
