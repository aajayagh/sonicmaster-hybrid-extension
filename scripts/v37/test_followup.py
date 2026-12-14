"""Exercise import checks in memory using the A1 receipt structure, without scoring."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from .build_val import R
from .verify_followup import verify_blind, verify_replicas
from .verify_panel import OVERRIDE, load, sha


class TestValFollowup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a1 = load(R/'c3b_A1_selection.json')
        cls.versions = load(R/'export0/receipt.json')['versions']

    def panel(self, names, contrasts, arms):
        data = {'groups': {}, 'guards': {k: deepcopy(self.a1['guards'][OVERRIDE]) for k in arms}}
        for label, ref in self.a1['groups'].items():
            group = {k: ref[k] for k in ('sources', 'clips', 'seed', 'draws')}
            group['systems'] = {
                k: ref['systems']['A0' if k == 'A0' else OVERRIDE].copy() for k in names
            }
            group['paired_contrasts'] = {
                k: deepcopy(ref['paired_contrasts'][OVERRIDE + '_minus_A0']) for k in contrasts
            }
            data['groups'][label] = group
        return data

    def blind(self):
        controls = ['A0_blind', OVERRIDE]
        contrasts = ['M0_blind_minus_' + b for b in controls]
        arms = [*controls, 'M0_blind']
        data = self.panel([*arms, 'A0'], contrasts, arms)
        data.update(stage=2, env_protocol=sha(R/'protocol_envA0.json'),
                    blind_receipts=[sha(R/'blindref0/receipt.json'), 'score'],
                    warnings={k: {'pq': False, 'ssim': False, 'guards': False} for k in contrasts})
        return data

    def check_blind(self, data):
        measured = R/'arm-score4/receipt.json'
        fake = {'arms': ['M0_blind'], 'kappa': 0, 'versions': self.versions,
                'manifest': 'render', 'baseline': sha(R/'blindref0/receipt.json')}
        mapping = {measured: 'score', R/'blind0/blind_manifest.json': 'render'}
        with patch('scripts.v37.verify_followup.sha', side_effect=lambda p: mapping[p] if p in mapping else sha(p)), \
             patch('scripts.v37.verify_followup.load', side_effect=lambda p: fake if p == measured else load(p)):
            verify_blind(R, data)

    def test_warning_boundaries(self):
        data = self.blind()
        name = 'M0_blind_minus_A0_blind'
        measurements = data['groups']['all']['paired_contrasts'][name]
        measurements['pq'].update(estimate=-.05, ci95=[-.09, 0.])
        measurements['ssim']['estimate'] = -.02
        data['warnings'][name]['ssim'] = True
        self.check_blind(data)
        measurements['pq']['ci95'][1] = -1e-10
        with self.assertRaisesRegex(ValueError, 'warning mismatch'):
            self.check_blind(data)
        data['warnings'][name]['pq'] = True
        self.check_blind(data)
        data['guards']['A0_blind']['violations'] = []
        for row in data['guards']['A0_blind']['attributes'].values():
            row.update(guard=0., violated=False)
        with self.assertRaisesRegex(ValueError, 'warning mismatch'):
            self.check_blind(data)
        data['warnings'][name]['guards'] = True
        self.check_blind(data)

    def test_wrong_anchor_group_or_receipt(self):
        for change in ('anchor', 'missing group', 'receipt', 'sources', 'comparison'):
            data = self.blind()
            if change == 'anchor':
                data['groups']['reverb']['systems'][OVERRIDE]['pq'] = 0.
            elif change == 'missing group':
                del data['groups']['double']
            elif change == 'receipt':
                data['blind_receipts'].reverse()
            elif change == 'sources':
                data['guards']['M0_blind']['attributes']['clip']['leave_source_out'].popitem()
            else:
                data['groups']['single']['paired_contrasts'].popitem()
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.check_blind(data)

    def test_seeds(self):
        seeds = ['20261201', '20261202', '20261203']
        contrasts = [s + '_minus_A0' for s in seeds] + [s + '_minus_20261201' for s in seeds[1:]]
        data = self.panel([*seeds, 'A0', 'input'], contrasts, seeds)
        data.update(systems=seeds, deployment_seed=20261201, versions=self.versions,
                    inputs={'baseline': sha(R/'export0/receipt.json')}, hard_gate=dict.fromkeys(seeds, False),
                    by_group={k: {name: {'mean': score, 'sd': 0.} for name, score in group['systems'][seeds[0]].items()}
                              for k, group in data['groups'].items()})
        verify_replicas(R, data)
        for key, value in [('deployment_seed', 20261203), ('versions', {}), ('by_group', {}),
                           ('hard_gate', dict.fromkeys(seeds, True))]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_replicas(R, {**data, key: value})
        data['by_group']['all']['pq']['sd'] = -1.
        with self.assertRaisesRegex(ValueError, 'seed summary'):
            verify_replicas(R, data)


class TestC5Report(unittest.TestCase):
    def test_groups(self):
        from .verify_c5 import check_groups
        spec = load(R/'protocol_C5_report.json')
        result = {'systems': {a: dict.fromkeys(spec['metrics'], 1.) for a in spec['systems']}}
        interval = {'estimate': 0., 'ci95': [0., 0.], 'valid_draws': 10000}
        groups = {}
        for label, n in spec['groups'].items():
            groups[label] = {
                'systems': deepcopy(result['systems']), 'sources': n, 'clips': n, 'seed': 42, 'draws': 10000,
                'paired_contrasts': {'_minus_'.join(pair): dict.fromkeys(spec['metrics'], interval)
                                     for pair in spec['contrasts']},
                'diagnostics': {k: {'mean': interval, 'p10_p50_p90': [0., 0., 0.]} for k in spec['diagnostics']},
            }
        check_groups(groups, result, spec)
        for key, bad in [('sources', 49), ('seed', 0), ('paired_contrasts', {}), ('diagnostics', {})]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_groups({**groups, 'all': {**groups['all'], key: bad}}, result, spec)
        groups['all']['systems']['candidate']['fad_clap'] = 0.
        with self.assertRaisesRegex(ValueError, 'Pooled C5'):
            check_groups(groups, result, spec)
        groups['all']['systems']['candidate']['fad_clap'] = 1.
        groups['real']['diagnostics']['gate_one']['p10_p50_p90'] = [.7, .1, .9]
        with self.assertRaisesRegex(ValueError, 'distribution'):
            check_groups(groups, result, spec)


class TestM3Report(unittest.TestCase):
    def test_reporting_contract(self):
        from .verify_followup import verify_m3
        a1 = load(R/'c3b_A1_selection.json')
        protocol = R/'protocol_M3_report.json'
        spec = load(protocol)
        policy = {arm: [True] * 404 + [False] * 156 for arm in spec['diagnostics']}
        for arm in ('R1_80', 'R0_80'):
            policy[arm] = [True] * 448 + [False] * 112
        comparisons = [spec['primary'], *spec['secondary'], *spec['additional']]
        interval = {'estimate': 0., 'ci95': [0., 0.], 'valid_draws': 10000, 'undefined_draws': 0}
        data = {'report_protocol': sha(protocol), 'kept': {k: sum(v) for k, v in policy.items()},
                'guards': dict.fromkeys(policy, a1['guards'][OVERRIDE]),
                'diagnostics': {k: {'returned_to_A0': v.count(False)} for k, v in policy.items()}}
        for label, counts in spec['groups'].items():
            group = data if label == 'all' else data.setdefault(label, {})
            group.update(counts)
            m = a1['groups'][label]['systems']
            group['systems'] = {k: {**m[k if k == 'A0' else OVERRIDE], 'mrstft': 1.}
                                for k in [*policy, 'A0', OVERRIDE]}
            fields = [*group['systems'][OVERRIDE], 'relative_improvement']
            group['paired_contrasts'] = {'_minus_'.join(c): dict.fromkeys(fields, interval) for c in comparisons}
        data['encoding'] = 'PCM24'
        with patch('scripts.v37.verify_followup.load',
                   side_effect=lambda p: {'keep': policy} if p.name == 'policy.json' else load(p)):
            verify_m3(R, data)
            with self.assertRaisesRegex(ValueError, 'reference mismatch'):
                verify_m3(R, {**data, 'encoding': 'PCM16'})
            with self.assertRaisesRegex(ValueError, 'coverage'):
                verify_m3(R, {**data, 'kept': {}})
            for label, key in [('all', 'R1_matched_minus_R0_matched'), ('reverb', 'R1_matched_minus_M2')]:
                changed = deepcopy(data)
                group = changed if label == 'all' else changed[label]
                del group['paired_contrasts'][key]
                with self.subTest(label=label), self.assertRaisesRegex(ValueError, 'Missing M3 contrast'):
                    verify_m3(R, changed)


class TestLongTiming(unittest.TestCase):
    def fixture(self):
        rows = []
        for track in load(R/'external/maestro_manifest.json')['rows']:
            if 'long_frames' not in track:
                continue
            n = track['long_frames']
            duration = n / 44100
            starts = list(range(0, n + 1, 4 * 44100))
            if starts[-1] != n:
                starts.append(n)
            row = {
                'id': track['source_id'], 'frames': n, 'duration': duration, 'u_chunks': [.5] * len(starts),
                'a0_seconds': 10., 'pcm16_io_seconds': 1., 'v5_compute_seconds': 4., 'pcm24_io_seconds': 1.,
                'seconds': 16., 'v5_including_io': 6., 'rtf': 16. / duration, 'v5_rtf': 6. / duration,
                'resident_bytes': 20, 'vram_bytes': 50,
                'lag': {'A0': {'samples': -512, 'at_limit': True}, 'candidate': {'samples': 0, 'at_limit': False}},
            }
            for sec in (4, 20):
                step = sec * 44100
                joins = set(range(step, n - 1024 + 1, step))
                if sec == 4:
                    joins.add(n - step)
                for arm in ('input', 'teacher', 'output'):
                    row[f'{arm}_{sec}s'] = {
                        'n': len(joins),
                        'at_join': {'abs_energy_db': {'n': len(joins), 'undefined': 0},
                                    'phase_distance': {'n': len(joins) - 1, 'undefined': 1}},
                    }
            rows.append(row)
        return {'device': 'fixture', 'torch_version': 'fixture', 'rows': rows,
                'build': {'stage': 'long', 'pinned_inputs': {'long_timing': sha(R/'protocol_long_timing.json')}}}

    def test_timing_and_windows(self):
        from .verify_followup import verify_long
        data = self.fixture()
        verify_long(R, data)
        for field, value in [('frames', 0), ('vram_bytes', 19), ('seconds', 20.), ('v5_compute_seconds', -1.),
                             ('v5_rtf', float('nan')), ('u_chunks', []), ('lag', {})]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                wrong = deepcopy(data)
                wrong['rows'][0][field] = value
                verify_long(R, wrong)
        wrong = deepcopy(data)
        wrong['rows'][0]['lag']['A0']['at_limit'] = False
        with self.assertRaisesRegex(ValueError, 'lag'):
            verify_long(R, wrong)
        wrong = deepcopy(data)
        wrong['rows'][0]['output_4s']['at_join']['phase_distance']['undefined'] = 0
        with self.assertRaisesRegex(ValueError, 'boundary'):
            verify_long(R, wrong)
        wrong = deepcopy(data)
        wrong['rows'][0]['input_20s']['n'] -= 1
        with self.assertRaisesRegex(ValueError, 'boundary'):
            verify_long(R, wrong)
