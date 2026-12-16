"""Check the release interlock and audit schemas without running the worker."""
import base64
import copy
import csv
import io
import unittest
import zlib
from unittest.mock import patch

from . import round30 as run,audit30 as audit,report30 as report
from .common import read,digest
from .dispatch import encode,sha


def panel(upper=.3,positive=True):
    region=dict(possible=True,guaranteed=upper is not None,lower=.1 if positive else -.1,upper=upper)
    return dict(region=region,point=.2,omit=[.2]*80,lp_error=0.,positive=positive,omit_positive_fixed_width=[])


class Release(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rev,cls.cfg=run.offline.protocol(run,False)
        cls.ids=run.index()
        cls.sources=run.order(cls.ids)

    def test_source_map(self):
        for ids in (self.ids[:-1],self.ids[::-1],self.ids[:-1]+self.ids[:1],self.ids[:-1]+['zzz_deg7']):
            with self.assertRaises(AssertionError):
                run.order(ids)
        for tag in ('r21','r26','r28'):
            trial=self.cfg['studies'][tag]
            result=read(run.RUN.parent/tag/'result.json')
            q=result['matched'][trial['candidates'][0]]['simple']
            v=audit.reference(tag,q,self.sources)
            self.assertEqual(len(v['omit']),80)
            if tag=='r21':
                self.assertEqual(v['omit'],[q['leave_source_out'][s] for s in self.sources])
            else:
                self.assertEqual(v['omit'],[q['leave_source_out'][str(i)] for i in range(80)])
            with self.assertRaises(ValueError):
                audit.reference('r26' if tag=='r21' else 'r21',q,self.sources)

    def test_remote_tip_must_contain_same_bytes(self):
        protocol=run.RUN/'protocol.json'
        self.assertEqual(run.committed(protocol,'HEAD'),run.PROOF)
        real=run.git
        def changed(*args):
            if args[0]=='rev-parse' and args[1].startswith('remote_tip:'):
                return '0'*40
            return real(*args)
        with patch.object(run,'git',side_effect=changed),patch.object(run.subprocess,'run',wraps=run.subprocess.run) as verify:
            with self.assertRaises(AssertionError):
                run.committed(protocol,'remote_tip')
            self.assertFalse(any('merge-base' in v.args[0] for v in verify.call_args_list))

    def test_missing_parent_fails_before_data(self):
        from pathlib import Path
        real=Path.is_file
        def unavailable(p):
            return False if p==run.RUN.parent/'r23/result.json' else real(p)
        with patch.object(Path,'is_file',unavailable),patch.object(run,'index') as index:
            with self.assertRaises(AssertionError):
                run.package_data(self.cfg,'HEAD')
            index.assert_not_called()

    def test_supplement_attached_only_after_lock(self):
        with patch.object(run,'bound_files',return_value={}):
            with self.assertRaises(AssertionError):
                run.offline.package(run,self.rev,self.cfg)
        extra=encode(dict(constructed=True))
        bound=encode(dict(protocol=run.PROOF,extra=sha(extra)))
        with patch.object(run,'bound_files',return_value={'bindings.json':bound,'extra.json':extra}):
            files,meta,info=run.offline.package(run,self.rev,self.cfg)
        self.assertEqual(set(files),set(self.cfg['payload'])|{'extra.json','bindings.json','binding.json','screen.json'})
        self.assertEqual(info['files']['extra.json'],sha(extra))
        self.assertEqual(info['files']['bindings.json'],sha(bound))
        self.assertEqual((meta['is_private'],meta['enable_internet'],meta['enable_gpu']),(True,False,False))
        self.assertEqual(meta['dataset_sources'],self.cfg['compute']['dataset_sources'])
        self.assertFalse(meta['kernel_sources'])
        blob=base64.b64encode(zlib.compress(encode({k:base64.b64encode(v).decode() for k,v in files.items()}),9))
        self.assertEqual(run.offline.unpack('data='+repr(blob)),files)

    def test_historical_proofs(self):
        for tag in ('r21','r26'):
            root=run.RUN.parent/tag
            entry={k:digest(root/(k+'.json')) for k in ('protocol','result','receipts')}
            values,_=run.additions(tag,entry,self.ids)
            self.assertEqual(set(values),set(read(root/'protocol.json')['renders']))
            self.assertTrue(all(set(pair)=={'pq','ssim'} for pair in values.values()))
            with self.assertRaises(AssertionError):
                run.additions(tag,dict(entry,receipts='0'*64),self.ids)
            with self.assertRaises(AssertionError):
                run.additions(tag,entry,self.ids[::-1])

    def test_omission_identity(self):
        history=read(run.RUN.parent/'r27/result.json')
        self.assertEqual(len(history['cases']),37)
        for v in history['cases']:
            tag=v['study']
            trial=read(run.RUN.parent/tag/'result.json')
            q=trial['matched'][v['arm']]['simple']
            prior=audit.reference(tag,q,self.sources)
            audit.validate_panel(v['base'],self.cfg['technical'],prior)
            audit.nested(v['base'],v['expanded'],1e-9)
        for field,value in (('point',float('nan')),('omit',[None]),('omit',[float('inf')]*80)):
            with self.assertRaises(ValueError):
                audit.validate_panel({**panel(),field:value},self.cfg['technical'])

    def test_support_and_gap(self):
        narrow=panel()
        wide=panel(upper=None,positive=False)
        # Isolate support from the gap. A possible-only bracket can have a positive lower edge.
        wide['region']['lower']=narrow['region']['lower']
        audit.wider(narrow,wide,1e-9)
        audit.nested(wide,narrow,1e-9)
        with self.assertRaises(ValueError):
            audit.wider(wide,narrow,1e-9)
        with self.assertRaises(ValueError):
            audit.nested(narrow,wide,1e-9)
        b=copy.deepcopy(narrow)
        b['omit'][31]=None
        with self.assertRaises(ValueError):
            audit.nested(narrow,b,1e-9)

    def test_calibration(self):
        c=dict(restricted=self.cfg['reference']['critical'],restricted_pairs=3694,critical=5.,
               within=9501,increased=1,floored=0,draws_sha256='a'*64)
        audit.check_calibration(c,self.cfg)
        for k,v in (('restricted',2.),('restricted_pairs',3693),('critical',1.),('within',9500),
                    ('increased',10001),('floored',16549),('draws_sha256','')):
            with self.assertRaises(ValueError):
                audit.check_calibration({**c,k:v},self.cfg)

    def test_reason_and_csv(self):
        rows=[dict(arm='a',study='x',counts=[2,3,4],original=panel(),expanded=panel(),
                   common=panel(upper=None,positive=False)),
              dict(arm='b',study='x',counts=[2,3,4],original=panel(),expanded=panel(),
                   common=panel(positive=False))]
        data=dict(cases=rows,positive={'original':['a','b'],'expanded':['a','b'],'common':[]},
                  reasons={'a':'support','b':'sign'},sensitivity=True,lost=['a','b'],calibration={'critical':5.})
        audit.check_losses(data,['a','b'])
        with self.assertRaises(ValueError):
            audit.check_losses(dict(data,reasons={'a':'sign','b':'sign'}),['a','b'])
        out=list(csv.DictReader(io.StringIO(report.export(data).decode())))
        self.assertEqual([c['loss_reason'] for c in out],['','','support','','','sign'])
        self.assertEqual(out[2]['upper'],'')
