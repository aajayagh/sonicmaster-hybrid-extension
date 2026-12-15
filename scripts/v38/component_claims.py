"""Check preregistered component claims from audited intervals. No new measurements."""
from .eligibility import evaluate, require
from .interpret17 import supports


# Exact directed contrasts in the "importance" paragraphs of the registered protocols.
# Other ablations remain descriptive even when their point estimates are positive.
RULES = {
    'r18': ('f100k5', {'phase_rotation': 'real18', 'cross_features': 'level18'}),
    'r20': ('time20', {'energy_constraint': 'free20', 'learned_allocation': 'mean20'}),
    'r21': ('balance21', {'frequency_given_frame': 'frame21', 'frame_given_frequency': 'band21',
                          'two_constraints': 'n100k5', 'learning': 'mean21'}),
    'r23': ('shape23', {'geometric_given_sum': 'sum23', 'sum_given_geometric': 'log23',
                        'joint': 'h100k5', 'interval': 'median23', 'learning': 'plain23',
                        'carrier': 'paired', 'two_marginals': 'balance21', 'frame_only': 'frame21'}),
}


def positive_ssim(item):
    row = item['ssim']
    require(row['valid_draws'] == 10000, 'Incomplete recording contrasts')
    return supports(row, 'positive')


def components(spec, data, first):
    name = spec['run_id']
    arm, rules = RULES[name]
    require(data['version'] == name and spec['alternatives'] == [arm], 'Wrong candidate')
    require(first in (None, arm) and data['decision']['proposed'] == first, 'Wrong proposal')
    passed = first == arm
    direct = {}
    for label, control in rules.items():
        pair = [arm, control]
        require(spec['importance']['effects'][label] == data['importance'][label]['arms'] == pair,
                'Wrong directed contrast')
        entry = data['paired_contrasts'][arm + '_minus_' + control]
        positive = positive_ssim(entry)
        direct[label] = dict(control=control, positive=positive, supported=passed and positive)
    checks = dict(primary=passed, direct=direct)
    if name in ('r21', 'r23'):
        # The interaction has its own sign test. It does not enter the decision.
        checks['positive_ssim_interaction'] = positive_ssim(data['interaction'])
    return checks


def append_review(lines, spec, data):
    """Report sign and claim eligibility separately. Never set or change a proposal."""
    _, first = evaluate(spec['run_id'], spec, data)
    checks = components(spec, data, first)
    lines.extend(['', '### Điều kiện diễn giải SSIM', '',
                  'Cần đồng thời qua phép kiểm chính trên toàn bộ đối chứng và có cận dưới '
                  'dương của khoảng ghép trực tiếp. Các khoảng danh nghĩa chỉ dùng để diễn giải '
                  'trên tập phát triển. Không chọn lại theo các cặp này.', '',
                  '| Thành phần | Đối chứng | Qua phép chính | Cận trực tiếp > 0 | Đủ cả hai |',
                  '|---|---|---|---|---|'])
    def flag(value):
        return 'có' if value else 'không'
    for label, record in checks['direct'].items():
        cells = [label, record['control'], flag(checks['primary']),
                 flag(record['positive']), flag(record['supported'])]
        lines.append('| ' + ' | '.join(cells) + ' |')
    if 'positive_ssim_interaction' in checks:
        direction = 'nằm' if checks['positive_ssim_interaction'] else 'không nằm'
        lines.extend(['', f'Khoảng danh nghĩa của tương tác SSIM {direction} hoàn toàn trên 0.'])
