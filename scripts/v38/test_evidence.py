"""Small offline regression tests for the public provenance checks."""
import unittest
from unittest.mock import patch

from . import evidence_links as refs
from . import run_index


class LocalLinks(unittest.TestCase):
    def test_portable(self):
        self.assertEqual(refs.target('docs/v38/a.md','../../artifacts/b.json#field'),'artifacts/b.json')
        self.assertIsNone(refs.target('docs/v38/a.md','https://example.org/x'))
        self.assertIsNone(refs.target('docs/v38/a.md','#section'))

    def test_nonportable(self):
        for link in ('../..//Users/local/x','file:///etc/example','/abs','%2Fabs','//host/path',
                     '../../../escape','../../%2e%2e/outside','a\\windows\\path'):
            with self.subTest(link=link), self.assertRaises(ValueError):
                refs.target('docs/v38/a.md',link)


class RunLedger(unittest.TestCase):
    def test_check_does_not_accept_tampering(self):
        real=run_index.record
        def different(path):
            data,revision,digest=real(path)
            if path.endswith('/r06/receipts.json'):
                data['jobs'][-1]['proof']['result_sha256']='0'*64
            return data,revision,digest
        with patch.object(run_index,'record',different):
            with self.assertRaisesRegex(ValueError,'result digest'):
                list(run_index.entries('r06'))

    def test_missing_lease_fails(self):
        git=run_index.git
        def omit(*args):
            if args==('show','HEAD:docs/v38/LEASE.md'):
                return b''
            return git(*args)
        with patch.object(run_index,'git',omit):
            with self.assertRaisesRegex(ValueError,'lease coverage'):
                list(run_index.entries('r06'))


class TechnicalHold(unittest.TestCase):
    def test_no_comparison_for_failed_parity(self):
        from . import make_tables
        with self.assertRaisesRegex(AssertionError,'Held waveform panel'):
            make_tables.section('r12',{})

    def test_reject_claim_of_repaired_scores(self):
        from . import make_tables
        real=make_tables.committed
        def modified(run,stem):
            data=real(run,stem)
            if (run,stem)==('r12','parity'):
                data['repairs'][0]['proof']['scored']=14
            return data
        with patch.object(make_tables,'committed',modified), self.assertRaises(AssertionError):
            make_tables.generate([f'r{i:02d}' for i in range(6,13)])

    def test_no_generated_tables_without_committed_result(self):
        from . import make_tables
        real=make_tables.git
        def uncommitted(*args):
            if args[0]=='log' and str(args[-1]).endswith('r13/result.json'):
                return b''
            return real(*args)
        with patch.object(make_tables,'git',uncommitted), self.assertRaisesRegex(
                ValueError, 'No committed record for .+/r13/result.json'):
            make_tables.section('r13',{})


class FoldInventory(unittest.TestCase):
    def test_outer_and_inner_leakage(self):
        import copy
        import json
        from .fold_inventory import CROPS, git_file, inventory, partition
        split=json.loads(git_file(CROPS+'/clean_splits.json'))
        train=set(split['train_sources'])
        visited=set()
        jobs=inventory()['jobs']
        self.assertEqual(len(jobs),5)
        for job in jobs:
            fold=json.loads(git_file(job['receipt_path']))['fold']
            held,_=partition(fold,train,visited)
            cases=[('held_out_sources',split['val_sources'][0]),
                   ('inner_validation_sources',fold['held_out_sources'][0]),
                   ('inner_fit_sources',fold['inner_validation_sources'][0]),
                   ('fit_sources',split['val_sources'][-1])]
            for key,other in cases:
                changed=copy.deepcopy(fold)
                changed[key][0]=other
                changed[key].sort()
                with self.subTest(key=key,fold=job['fold']), self.assertRaises(ValueError):
                    partition(changed,train,visited)
            with self.assertRaises(ValueError):
                partition(fold,train,visited|held)
            visited.update(held)
        self.assertEqual(visited,train)


if __name__=='__main__':
    unittest.main()
