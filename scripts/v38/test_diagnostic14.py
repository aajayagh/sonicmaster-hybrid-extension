"""Offline contract checks only, with fabricated schema fixtures and no evaluation calls."""
from copy import deepcopy
import unittest

from .audit14 import SUPPORT, screen, verify_domain


def row():
    status={'a':'both','b':'global_only','c':'clip_only','d':'pq_floor','e':'denominator','f':'neither'}
    draws={'both':9000,'global_only':120,'clip_only':260,'denominator':50,'pq_floor':550,'neither':20}
    result=dict(omission_status=status,draw_status=draws,contrasts={})
    vals=dict(unrestricted=.5,clip_cost=.125,global_cost=.25,against_full=.375,joint=.625)
    for key,allowed in SUPPORT.items():
        n=sum(v for name,v in draws.items() if name in allowed)
        result['contrasts'][key]=dict(supported_draws=n,missing=10000-n,point=vals[key],
            conditional_ci95=[-.1,.9],conservative_low=-2.,conservative_high=2.,
            leave_source_out={s:vals[key] if state in allowed else None for s,state in status.items()})
    return result


class Reporting(unittest.TestCase):
    def test_defined_domains(self):
        r=row()
        count=verify_domain(r,set(r['omission_status']))
        self.assertEqual(count['both'],9002)
        self.assertEqual(count['clip_only'],261)

    def test_no_omission_substitution(self):
        for field,key,value in [('joint','b',.1),('clip_cost','a',None),('against_full','a',-.1),
                                ('unrestricted','d',None),('global_cost','b',-.25)]:
            r=row()
            r['contrasts'][field]['leave_source_out'][key]=value
            with self.subTest(field=field,key=key), self.assertRaises(ValueError):
                verify_domain(r,set(r['omission_status']))

    def test_coverage_and_tails(self):
        for k,v in [('missing',0),('supported_draws',10000),('conditional_ci95',None),
                    ('conservative_low',-.5),('conservative_high',.5)]:
            r=row()
            r['contrasts']['joint'][k]=v
            with self.subTest(key=k), self.assertRaises(ValueError):
                verify_domain(r,set(r['omission_status']))

    def test_direction_is_not_selection(self):
        anchors={k:deepcopy(row()) for k in 'abcd'}
        for v in anchors.values():
            v['contrasts']['joint'].update(conservative_low=.1,supported_draws=10000)
        self.assertEqual(screen(anchors),'indeterminate')
        q=anchors['a']['contrasts']['against_full']
        q.update(conservative_low=.006,supported_draws=10000)
        self.assertEqual(screen(anchors),'indeterminate')
        q['leave_source_out']={str(i):.006 for i in range(80)}
        self.assertEqual(screen(anchors),'robust_headroom')
        q['leave_source_out']['0']=.005
        self.assertEqual(screen(anchors),'indeterminate')
        for v in anchors.values():
            v['contrasts']['against_full'].update(conservative_low=-.1,conservative_high=.004)
        self.assertEqual(screen(anchors),'limited_headroom')
        q['conservative_high']=.005
        self.assertEqual(screen(anchors),'indeterminate')


if __name__=='__main__':
    unittest.main()
