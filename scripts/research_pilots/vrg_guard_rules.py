"""Locked point-estimate guards. Confidence intervals are descriptive, not replacements."""
THRESHOLDS = dict(ssim_gain=.01, mean_deterioration=.02, attribute_deterioration=.05,
                  pq_decrease=.05, out_of_range_increase=.001, denominator_floor=1e-6,
                  min_attribute_samples=10, min_attribute_sources=5)

def cpu_guards(ssim_gain, out_of_range_increase, attributes):
    observed = [a for a in attributes if a['attribute'] != 'clip' and a['n'] > 0]
    unresolved = [a['attribute'] for a in observed if a['input_mean_error'] <= THRESHOLDS['denominator_floor']]
    values = []
    failed = []
    for a in observed:
        eligible = a['n'] >= 10 and a['sources'] >= 5
        den = a['input_mean_error']
        deterioration = None if den <= THRESHOLDS['denominator_floor'] else max(
            0., (a['candidate_mean_error']-a['baseline_mean_error'])/den)
        a.update(eligible=eligible, normalized_deterioration=deterioration,
                 normalization_status='unresolved' if deterioration is None else 'resolved')
        if deterioration is not None:
            values.append(deterioration)
            if eligible and deterioration > .05:
                failed.append(a['attribute'])
    average = sum(values)/len(values) if values and not unresolved else None
    flags = dict(ssim=ssim_gain >= .01, out_of_range=out_of_range_increase <= .001,
                 normalization=bool(observed) and not unresolved,
                 average_target=None if average is None else average <= .02,
                 represented_attributes=not failed)
    return dict(cpu_pass=all(v is True for v in flags.values()), flags=flags,
                average_nonclip_deterioration=average, unresolved_attributes=unresolved,
                failed_represented_attributes=failed,
                represented_attributes=[a['attribute'] for a in observed if a['eligible']],
                underrepresented_attributes=[a['attribute'] for a in observed if not a['eligible']],
                attributes=attributes, PQ='not_measured', accepted=False)
