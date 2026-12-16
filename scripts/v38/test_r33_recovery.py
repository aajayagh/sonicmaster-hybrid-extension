"""Synthetic receipt checks and release integrity. Do not execute the Kaggle numerical code."""
import ast
from copy import deepcopy
import csv
import io
import unittest
from unittest.mock import patch

from . import audit33, repair33 as job, report33
from .common import digest, read


def fixture(spec):
    def row(point, count=0, bca=False, support=10000):
        obj = dict(point=point, support=support, nonpositive=count, percentile95=[-1,1], omit=[point]*80)
        if bca:
            obj['bca95'] = [-1,1]
        return obj
    p = spec['fixed']['prob_right']
    cases = dict(D=row(.25,bca=True), F=row(.5,100,bca=True), E=row(.5,20,support=9970),
                 M=row(.5,200,bca=True))
    extra = dict(D_pq=row(0),F_pq=row(0),E_right=row(p,support=9970),M_right=row(p))
    for key in ('E_right','M_right'):
        extra[key]['percentile95'] = [0,1]
    changes = {'F-D':row(.25),'E-F':row(0,support=9970),'M-E':row(0,support=9970),'M-F':row(0)}
    for key in ('E-F','M-E'):
        changes[key]['omit'][0] = None
    cases['E']['omit'][0] = extra['E_right']['omit'][0] = None
    reasons = dict(fixed_nonpositive=100,unsupported=30,retuned=20,reoptimized=50)
    signs = {'positive/nonpositive/positive/nonpositive':100, 'positive/positive/missing/nonpositive':30,
             'positive/positive/nonpositive/nonpositive':20, 'positive/positive/positive/nonpositive':50,
             'positive/positive/positive/positive':9800}
    pairs = [dict(left='A0',right='M0',draws=180,nonpositive=180),
             dict(left='e100k5',right='sum23',draws=9820,nonpositive=20)]
    info = dict(losses=200,reversals=100,majority=False,reasons=reasons,support_lost=30,switched=180,
                strict_gain=150,optimizer=pairs,signs=signs,max_residual=0,
                omission_pairs=[['A0','M0']]+[['e100k5','sum23']]*79,increments=changes)
    errors = dict.fromkeys(('pq','ssim','direct','matched','hull'),0.)
    fields = {k:spec[k] for k in ('stage','decision','weights','parent')}
    return dict(**fields, protocol=job.PROOF, sources=80, clips=560, seed=42, draws=10000, new_variants=0,
                passed=True, constructed=5, errors=errors, cases=cases, decomposition=info, diagnostic=extra)


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = read(job.REGISTRATION)
        cls.record = fixture(cls.spec)
        cls.reference = dict(paired_contrasts={'shape23_minus_sum23':dict(ssim=dict(estimate=.25,ci95=[-1,1]))},
            matched={'shape23':{'simple':dict(mixture=cls.spec['fixed'], estimate=.5, conditional_ci95=[-1,1],
                                           leave_source_out={str(i):.5 for i in range(80)})}})

    def verify(self, data):
        with patch.object(audit33,'read',return_value=self.reference):
            audit33.verify_result(data,self.spec)

    def test_repair_registration(self):
        self.assertEqual(digest(job.REGISTRATION),job.PROOF)
        job.verify_sources(self.spec)
        self.assertEqual(digest(job.FAILURE),self.spec['repair']['failure'])
        self.assertEqual(job.OWNER,job.original.OWNER)
        self.assertNotEqual(job.REF,job.original.REF)
        self.assertNotEqual(job.LOCAL,job.original.LOCAL)
        self.assertEqual(job.LOCAL.parent,job.original.LOCAL.parent)
        self.assertEqual(3600*self.spec['compute']['cpu_hours_max']+self.spec['repair']['reserved_seconds'],3600)
        self.assertEqual(job.failure()['output_files'],0)

    def test_exact_patch(self):
        old = job.original.dependency_files()[job.WORKER]
        new = job.corrected(old)
        self.assertEqual(new.replace(job.NEW,job.OLD),old)
        self.assertEqual(new.count(job.NEW),1)
        # The PQ check must contain two scalar indices selecting row zero and coordinate zero.
        tree = ast.parse(new)
        scalar = [node for node in ast.walk(tree) if isinstance(node,ast.Subscript)
                  and isinstance(node.value,ast.Name) and node.value.id == 'anchor' and node.lineno==182]
        self.assertEqual(len(scalar),1)
        self.assertEqual(ast.literal_eval(scalar[0].slice),(0,0))
        for data in (old+b' ', new, old+job.OLD):
            with self.assertRaises(AssertionError):
                job.corrected(data)

    def test_package_parity(self):
        rev = self.spec['repair']['registration']
        previous = read(job.RUN/'protocol.json')
        old, meta, _ = job.offline.package(job.original,rev,previous)
        new, after, _ = job.offline.package(job,rev,self.spec)
        self.assertEqual(set(new),set(old))
        self.assertEqual({k for k in new if new[k]!=old[k]}, {'binding.json','screen.json',job.WORKER})
        self.assertEqual(meta, dict(after,id=job.original.REF,title=job.original.SLUG))
        self.assertEqual(self.spec['attachment'], previous['attachment'])

    def test_partition_equality_is_not_majority(self):
        self.verify(self.record)
        for k, value in [('majority',True),('reversals',99),('switched',181),
                         ('support_lost',29),('strict_gain',151),('max_residual',1e-5)]:
            item = deepcopy(self.record)
            item['decomposition'][k] = value
            with self.assertRaises(ValueError):
                self.verify(item)

    def test_missing_or_corrupted_cells(self):
        def change(item, path, value):
            for key in path[:-1]:
                item = item[key]
            item[path[-1]] = value
        for path, value in [(('decomposition','optimizer',0,'left'),'X'),
                            (('decomposition','optimizer',0,'draws'),181),
                            (('decomposition','reasons','retuned'),21),
                            (('cases','E','omit',0),0.),(('cases','M','support'),9999),
                            (('decomposition','increments','M-E','omit',0),0.),
                            (('diagnostic','E_right','point'),1.1),(('errors','hull'),1e-7),
                            (('decomposition','omission_pairs',0),['M0','A0']),
                            (('cases','F','omit',1),None),(('cases','M','bca95'),[1,0]),
                            (('cases','D','bca95'),None),(('new_variants',),1)]:
            item = deepcopy(self.record)
            change(item,path,value)
            with self.assertRaises(ValueError):
                self.verify(item)

    def test_empty_cells_stay_empty(self):
        tables = report33.export(self.record)
        self.assertEqual(len(tables),5)
        omissions = list(csv.DictReader(io.StringIO(tables['gap_omissions.csv'].decode())))
        self.assertEqual(len(omissions),80)
        for k in ('E','E-F','M-E','E_right'):
            self.assertEqual(omissions[0][k],'')
        self.assertEqual(omissions[0]['M-F'],'0')
        self.assertEqual(len(tables['gap_intervals.csv'].splitlines()),13)
