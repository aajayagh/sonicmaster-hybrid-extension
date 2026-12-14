"""Metadata isolation tests for the authorized, private independent job sequence."""
import copy
import unittest

from .confirm_contract import PHASES, read, run_name
from .confirm_dispatch import AUDIT, RENDER, constraints, original
from .independent_access import REFS, read_binding
from .remote import CACHE, CONFIRM_READER, PRIMARY


class DispatchTests(unittest.TestCase):
    def test_render_is_unchanged_and_private(self):
        src=read(CACHE/'packages'/RENDER/'kernel-metadata.json')
        proof=original()
        self.assertEqual(proof['inputs'],REFS)
        sent=constraints(RENDER,src)
        self.assertEqual({**sent,'id':src['id']},src)
        self.assertEqual(sent['id'],CONFIRM_READER+'/'+RENDER)
        for k,bad in [('is_private',False),('enable_gpu',False),('dataset_sources',['extra']),
                      ('model_sources',['extra']),('competition_sources',['extra']),('enable_internet',True),
                      ('kernel_sources',REFS[:-1]),('kernel_sources',REFS+REFS[:1])]:
            with self.subTest(key=k),self.assertRaises(ValueError):
                constraints(RENDER,{**src,k:bad})
        with self.assertRaises(ValueError):
            constraints(RENDER.replace('-r1','-r2'),src)

    def test_columns_reference_exactly_one_render(self):
        head=read(CACHE/'packages'/RENDER/'kernel-metadata.json')
        for phase in PHASES[1:]:
            slug=run_name(phase)
            deps=[RENDER]
            if phase=='reduce':
                deps.extend(run_name(f'column{i}') for i in range(4))
            meta={**head,'id':PRIMARY+'/'+slug,'enable_gpu':False,
                  'kernel_sources':REFS+[PRIMARY+'/'+n for n in deps]}
            mapped=constraints(slug,meta)
            self.assertEqual(mapped['kernel_sources'],REFS+[CONFIRM_READER+'/'+n for n in deps])
            with self.assertRaises(ValueError):
                constraints(slug,{**meta,'enable_gpu':True})
        with self.assertRaises(ValueError):
            constraints(AUDIT,{**head,'id':PRIMARY+'/'+AUDIT})

    def test_policy_checks(self):
        class Policy:
            def __init__(self,rows):
                self.rows=copy.deepcopy(rows)
            def to_dict(self):
                return {'bindings':self.rows}
        viewer=dict(role='CANONICAL_ROLE_VIEWER',members=[{'user':{'userName':CONFIRM_READER}}])
        editor=dict(role='CANONICAL_ROLE_EDITOR',members=[])
        before=read_binding(Policy([editor]))
        after=read_binding(Policy([viewer,editor]))
        self.assertEqual(before[1],after[1])
        self.assertEqual(after[0],viewer['members'])
        with self.assertRaises(ValueError):
            read_binding(Policy([viewer,editor,viewer]))


if __name__=='__main__':
    unittest.main()
