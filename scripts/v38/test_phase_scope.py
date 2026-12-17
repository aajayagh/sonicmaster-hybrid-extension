"""Paper counts for a possible future R32 result, tested without reading a render."""
from unittest import TestCase
from unittest.mock import patch
from . import make_tables as paper
from .test_phase_tables import stub


class SelectionCounts(TestCase):
    def test_gate_intersection_uses_full_precision(self):
        for lower,passed in ((1.e-9,True),(0.,False),(-1.e-9,False)):
            cfg,data = stub(0,.1,True)
            data['matched']['common32']['simple']['conservative_lower'] = lower
            if not passed:
                data['decision'].update(eligible=[],proposed=None)
            self.assertEqual(paper.panel_flags(cfg['alternatives'],data),[(True,passed)])

    def test_no_missing_or_substitute_nomination(self):
        for eligible,proposed in (([],None),(['common32'],'mirror32'),(['mirror32'],'mirror32')):
            cfg,data = stub(0,.1,True)
            data['decision'].update(eligible=eligible,proposed=proposed)
            with self.assertRaises(AssertionError):
                paper.panel_flags(cfg['alternatives'],data)

    def test_eligibility_moves_with_real_gate_flags(self):
        for passed in (True,False):
            spec,data = stub(0,-.02,passed)
            with patch.dict(paper.SOURCES,clear=True):
                paper.committed('r32','protocol')
                macros=dict(FullCount=43,FullAbsolute=29,FullAbove=5,LedgerOpen=3,
                            LedgerRegistered=214,FullAnalyzed=191)
                def fake_append(m,load,ledger):
                    absolute,above = paper.panel_flags(spec['alternatives'],data)[0]
                    m.update(FullCount=m['FullCount']+1,FullAbsolute=m['FullAbsolute']+int(absolute),
                             FullAbove=m['FullAbove']+int(above),PhaseHistory=202,
                             PhaseEligible=int(absolute and above),LedgerOpen=0,FullAnalyzed=194)
                    return {'r32_phase.tex':'fixture'}
                with patch('scripts.v38.phase_tables.append',side_effect=fake_append):
                    self.assertEqual(paper.include_phase(macros),{'r32_phase.tex':'fixture'})
                self.assertEqual(macros['PhaseEligible'],int(passed))
                self.assertEqual(macros['FullCount'],44)
                self.assertEqual(macros['LedgerRegistered'],217)
                self.assertEqual(macros['LedgerOpen'],3)
                self.assertNotIn(('r34','result'),paper.SOURCES)
