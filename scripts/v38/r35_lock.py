"""Freeze R35 before fitting any coefficient or inspecting a validation result."""
from scripts.v37.remote import now
from . import round35 as trial
from .common import check, digest, read, save


def definition():
    cfg=trial.identity()
    ref=read(trial.round34.RUN/'protocol.json')
    cfg.update(stage='development',
        hypothesis=('On the 80-source SonicMaster development split, supervised prediction of clean mid/side '
                    'balance with level interactions at fixed cell energy meets every point gate and '
                    'has a strictly positive adjusted lower matched SSIM bound against 210 controls.'),
        prior=('Adaptive development after 45 adjudicated candidates. Earlier total-level predictions did '
               'not directly predict the clean mid/side partition. R34 reduced distance to a fixed base '
               'but increased the clean distance. Test a new supervised target instead of preserving the base.'),
        inputs_allowed=('Fit on the 420 SonicMaster training sources only, all seven fixed 5-second crops '
                        'per source. Verify split, IDs, order and each file hash. The official validation '
                        'partition provides the 420/80 split. No other sources. Clean data only provide '
                        'the fit target or post-seal evaluation. No evaluation scores, PQ loss, degradation '
                        'labels, artist, source identity or per-recording tuning in the method. A0 uses prompts.'),
        features=('R16 64 disjoint bands on 2048-sample periodic Hann spectra, hop 512. Sum orthonormal '
                  'mid and side powers separately. Divide 3 and 43 frame reflected means of both by '
                  'the 87 frame broadband mean total power floored at 1e-16. For normalized m,s, balance '
                  'is 10 log10((m+1e-8)/(s+1e-8)) clipped to +/-24 dB divided by 24. Level is '
                  '(clip(10 log10(m+s+1e-8),-80,10)+30)/50. For X and aligned teacher, use the two '
                  'short balances followed by both longer balances, then four levels in the same order.'),
        fitting=('Center = mean of short X and teacher balances. Regress clean short balance minus center '
                 'on an intercept and the eight features per band. The full model adds every balance times '
                 'level product, in balance-major order. Accumulate float64 normal equations on all 431 '
                 'frames of each crop with equal weights. Minimize MSE plus 0.001 times sum of squared slopes. '
                 'Do not penalize intercept. No sweep, early stopping, validation scoring, or random draw. '
                 'Both regressors share the same sufficient statistics. Clip predictions to [-1,1].'),
        arms=dict(free29='Reproduce and hash all 560 unchanged outputs. Use the stored scores.',
                  mean35='Midpoint of observed balances. Same synthesis without fitted correction.',
                  linear35='Ridge model with nine coefficients including intercept per band.',
                  share35='Only eligible candidate. Same ridge plus the sixteen interactions per band.'),
        synthesis=('Use the exact complex free29 target before synthesis. Subtract its short balance from '
                   'the predicted clean balance, multiply by 24, clip at +/-4 dB, take reflected three-frame '
                   'mean and interpolate on the R16 log-frequency axis. For cell command d multiply mid by '
                   '10^(d/20), leave side unchanged then scale both to restore their initial combined power. '
                   'Keep zero cells zero. Convert to LR, cast complex64, use the common inverse transform, '
                   'teacher RMS matching and PCM24 export. No extra correction, routing or phase fitting.'),
        matched=('All 208 historical systems up to and including R34, plus mean35 and linear35. '
                 'Include A0, M0-PCM24, X and every system in the historical comparison, irrespective of point gates. Every draw'+
                 ref['matched'].split('Every draw')[1]),
        contrasts=ref['contrasts'].replace('energy34 and direct34','mean35 and linear35'),
        diagnostics=('After sealing all exports, measure clip mean absolute error in short balance dB against '
                     'clean over all 64 bands and 2581 frames, absolute width error using R17, peak waveform '
                     'movement from free29 before export, clipped sample counts and controller saturation. '
                     'Compare share35 with free29, mean35 and linear35 on the three continuous measures. '
                     'Call interactions helpful for balance only when the paired upper endpoint vs linear35 '
                     'is negative. Do not infer listener preference. Independently reconstruct both upper '
                     'hulls on the full sample, all 80 omissions and all paired draws. Report draws supported by both, added '
                     'and neither. Among shared draws count increases above 1e-9 and reversals from gap >1e-9 '
                     'to <-1e-9. Record proximity to zero separately. No diagnostic enters selection.'),
        selection=('Only share35, following earlier adjudicated R20 R21 R23 R26 R28 R29 R31 R32 R34. '
                   'Require all unchanged gates and the registered matched criterion, then a separate review. '
                   'Otherwise close this direction without substitution, tuning or exclusions. A new independent '
                   'preregistration and untouched authorized sources are required for R3. No locked evaluations.'),
        technical=dict(fit=('Verify crop manifest, split, source and sample membership, every SHA, probes, '
                            'feature and target order, nesting, finite weights, normal equation residual <=1e-9 and exact reload.'),
                    render=('Eight constructed checks, eight identity gaps <=1e-5, 560 b100k5 and 560 free29 '
                            'file hashes per worker before scoring. Complex128 normalized per-cell power and '
                            'cross-multiplied ratio residuals <=1e-10 before casting. Peak command <=4.000001.'),
                    reduction=('Verify the R34 decision in Git, three historical and three new renders, '
                               'all draw weights, frozen manifests and hashes. Match earlier PQ/SSIM and anchor '
                               'metrics to inherited tolerances. Diagnostic agreement <=1e-6. Independent '
                               'hull comparisons, intervals and lower quantiles must agree within 1e-9.')),
        execution=('Publish protocol, code, design and rationale on the authorized branch before fitting. '
                   'Primary owner alone. One private CPU fit, three parallel private CPU renders after the '
                   'fit proof, then one private CPU reduction. Reuse the private R25 and R32 numerical stores '
                   'and the three R34 render outputs. No new readers or datasets. Check inventory, quota, '
                   'unassigned job and write lease before each submission. No automatic retry.'),
        accounting=('Five private CPUs, each less than 12 hours, combined at most 24 worker hours. No GPU. '
                    'Report failed attempts separately. Host and queues excluded. Separate model fit, '
                    'incremental render, evaluation and reduction times.'),
        counting=dict(prior_registered=217,registered=220,study_ids=30,new_candidates=1,
                      new_controls=2,new_variants=3,new_rendered_clips=1680,prior_adjudicated_candidates=45))
    assert '9500' in cfg['matched'] and '210' in cfg['hypothesis']
    return cfg


if __name__=='__main__':
    check()
    assert trial.PROOF=='DRAFT_PENDING_REGISTRATION'
    assert not trial.RUN.exists() and not trial.LOCAL.exists()
    save(trial.RUN/'protocol.json',dict(definition(),registered_vn=now()))
    print(digest(trial.RUN/'protocol.json'))
