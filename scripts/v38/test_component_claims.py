"""Exercise the reporting rules on synthetic booleans and interval endpoints only."""
import copy
import unittest
from unittest.mock import patch

from .component_claims import RULES, append_review, components
from .make_tables import committed


def fixture(name, passed=False):
    if name == 'r23':
        from .round23 import RUN, PROOF, digest, read
        assert digest(RUN / 'protocol.json') == PROOF
        spec = read(RUN / 'protocol.json')
    else:
        spec = committed(name, 'protocol')
    arm, = spec['alternatives']
    first = arm if passed else None
    pairs = spec['importance']['effects']
    def contrast():
        return {'ssim': {'ci95': [1, 2], 'valid_draws': 10000}}
    data = dict(version=name, decision={'proposed': first},
                importance={k: {'arms': v.copy()} for k, v in pairs.items()},
                paired_contrasts={a + '_minus_' + b: contrast() for a, b in pairs.values()})
    if name in ('r21', 'r23'):
        data['interaction'] = contrast()
    return spec, data, first


class ComponentReview(unittest.TestCase):
    def test_registered_pairs_and_primary_failure(self):
        for name in RULES:
            spec, data, first = fixture(name)
            original = copy.deepcopy(data)
            out = components(spec, data, first)
            self.assertTrue(all(v['positive'] and not v['supported'] for v in out['direct'].values()))
            self.assertEqual(data, original)

    def test_direct_interval_must_be_strictly_positive(self):
        for name, (arm, rules) in RULES.items():
            for key, control in rules.items():
                for span in ([-2, -1], [-1, 1], [0, 1], None):
                    spec, data, first = fixture(name, True)
                    item = data['paired_contrasts'][arm + '_minus_' + control]['ssim']
                    item['ci95'] = span
                    out = components(spec, data, first)['direct']
                    self.assertEqual({k for k, v in out.items() if not v['supported']}, {key})

    def test_wrong_direction_incomplete_or_nonfinite(self):
        for name in RULES:
            spec, data, first = fixture(name)
            arm, rules = RULES[name]
            label = next(iter(rules))
            item = data['paired_contrasts'][arm + '_minus_' + rules[label]]['ssim']
            for span in ([2, 1], [1, float('inf')], [float('nan'), 0]):
                item['ci95'] = span
                with self.assertRaisesRegex(ValueError, 'Invalid interval'):
                    components(spec, data, first)
            item.update(ci95=[1, 2], valid_draws=9999)
            with self.assertRaisesRegex(ValueError, 'Incomplete'):
                components(spec, data, first)
            data['importance'][label]['arms'].reverse()
            with self.assertRaisesRegex(ValueError, 'directed'):
                components(spec, data, first)

    def test_interaction_never_substitutes_for_selection(self):
        spec, data, first = fixture('r21')
        self.assertTrue(components(spec, data, first)['positive_ssim_interaction'])
        data['interaction']['ssim']['ci95'] = [0, 1]
        self.assertFalse(components(spec, data, first)['positive_ssim_interaction'])
        self.assertIsNone(data['decision']['proposed'])

    def test_review_table_uses_verified_proposal(self):
        for name in RULES:
            spec, data, first = fixture(name)
            lines = []
            with patch('scripts.v38.component_claims.evaluate', return_value=({}, first)) as verify:
                append_review(lines, spec, data)
                verify.assert_called_once_with(name, spec, data)
                self.assertEqual(sum('| không | có | không |' in line for line in lines), len(RULES[name][1]))
            with self.assertRaisesRegex(ValueError, 'Wrong proposal'):
                components(spec, data, RULES[name][0])


if __name__ == '__main__':
    unittest.main()
