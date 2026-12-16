"""Check that the transcription preserves both directions and rejects missing evidence."""
import unittest
from .guard_changes import changes


def example():
    return dict(gates={'x':dict(violations=['clip'])},
                guards={'x':dict(clip=dict(eligible=True,guard=.12,leave_source_out={'0':.05},flips=1),
                                 bright=dict(eligible=True,guard=.01,leave_source_out={'1':.08},flips=1))},
                leave_source_out={'x':{'0':dict(violations=[],passed=True),
                                       '1':dict(violations=['bright','clip'],passed=False)}})


class SwitchTest(unittest.TestCase):
    def test_both_directions(self):
        rows = changes('x',['p','q'],example())
        self.assertEqual([(v['source_id'],v['attribute'],v['passed_points_if_omitted']) for v in rows],
                         [('p','clip',True),('q','bright',False)])

    def test_missing(self):
        for key in ('0','1'):
            data = example()
            del data['leave_source_out']['x'][key]
            with self.assertRaises(ValueError):
                changes('x',['p','q'],data)

    def test_changed_evidence(self):
        for bad in (dict(eligible=False),dict(guard=.04),dict(flips=0),
                    dict(leave_source_out={'0':.06}),dict(leave_source_out={})):
            data = example()
            data['guards']['x']['clip'].update(bad)
            with self.assertRaises(ValueError):
                changes('x',['p','q'],data)
