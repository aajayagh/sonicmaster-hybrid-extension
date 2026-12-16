"""Describe the complete R31 study before any access. Does not inspect pending outcome tables."""
from scripts.v37.remote import now
from . import round31 as trial
from .common import check,read,save,digest


def definition():
    spec=trial.identity()
    spec.update(
        stage='development',
        hypothesis=('A gain obtained from both predicted clean levels and signed adjacent level differences '
                    'passes all absolute gates and improves mean Mel-SSIM over the matched frontier of all '
                    '198 earlier systems and three same-network controls at its own mean PQ.'),
        prior=('Exploratory after 40 adjudicated candidates, including the two positive R16 matched '
               'comparisons that fail absolute criteria. R23 and R29 are not adjudicated at design time. '
               'Use their registrations and the technical X reference addendum. Neither aggregate result was collected at design freeze. Do not use any of their scores for tuning.'),
        inputs_allowed=('Use the registered SonicMaster training crops only. The five-second clean target '
                        'and both observations are paired by recording. The two observations are '
                        'the degraded input X and the prompt-conditioned teacher S. No degradation tags, '
                        'perceptual score, artist identity or source ID as features. ID checks are for integrity '
                        'and ordering only. Do not call the full pipeline label-free. The 80 development recordings '
                        'are previously seen and include all seven versions. No external training or test data.'),
        architecture=('R16 fitboth features and 24-channel trunk with five dilated residual convolutions. '
                      'Nine 1x1 outputs with zero initial weight and bias, grouped into three triples. Predict '
                      'the short clean level, forward band difference and forward time difference. '
                      'Assign each edge to its lower-index endpoint and remove the last row or column. '
                      'Each median is its corresponding field of the average short input level plus 24 tanh(m/4). '
                      'Subtract 3 softplus(l) and add 3 softplus(r) to obtain ordered quartiles.'),
        training=('One seed. Equally weight the three mean pinball losses, each averaged over the batch, '
                  'all its valid sites and the three quantiles. Never use PQ or optimize any evaluation metric. '
                  'Train exactly 10 epochs with all 2940 examples once per epoch, 2100 updates total. '
                  'AdamW with default betas and weight decay 0.0001, cosine schedule from 0.001 to 0.0001, '
                  'norm clip 1. Deterministic float32 PyTorch without TF32. CPU randperm with seed 42. '
                  'Match R16 permutation digest. Save only the final network and verify an exact reload.'),
        synthesis=('From the paired R13 waveform regenerated from M0 and envelope 0.5, compute R16 short '
                   'levels on 64 bands and 2581 centered frames. Project each level and each signed difference '
                   'independently into its predicted interquartile interval. Subtract the baseline value. '
                   'Bound the level request b to +/-4 dB and the two difference requests f,t to +/-8 dB. '
                   'Use forward differences by one band and one frame with no wrap, padding or boundary edges. '
                   'For joint31 minimize ||u-b||^2 + ||Df u-f||^2 + ||Dt u-t||^2 with coefficient one. '
                   'Solve in float64 by orthonormal DCT-II on both axes with divisor 1 plus the sum of the '
                   'two path Laplacian eigenvalues 4 sin^2(pi k/(2n)). Convert to float32, clip to +/-4 dB, '
                   'smooth with the same three-frame reflected mean, and interpolate as R16. Apply the same '
                   'positive real gain to both channels, invert and match teacher RMS when both exceed 1e-6. '
                   'Write PCM24 FLAC with the existing export routine before any score.'),
        arms=dict(local31='Return b directly.',
                  damp31='Set f and t to zero, keep b and solve.',
                  edge31='Set b to zero, keep f and t and solve.',
                  joint31='Use all three fields. Sole eligible candidate.'),
        importance=('Fixed ablations use the same model and observations. Contrast joint31 with local31 to '
                    'test integration, with damp31 to test learned edge requests at fixed smoothing and with '
                    'edge31 to test the level request. Report direct paired differences in all four metrics '
                    'and comparisons with previous systems at matched PQ. Do not infer the effect of training '
                    'multiple heads, an optimal coefficient, tuning across seeds or an exact property of the '
                    'exported spectrum from this design. Do not sweep weights or gains.'),
        matched=('Use every registered R30 system, in lexicographic order, including A0, M0-PCM24, X, '
                 'R23 and R29, followed by local31, damp31 and edge31. Include controls that fail gates. '
                 'Maximize SSIM over randomized mixtures of two controls at the candidate mean PQ. Include '
                 'endpoints, optimize again in every paired draw and omission, never extrapolate. Require '
                 'a point match, at least 9500 supported draws and a strictly positive 0.025 quantile after '
                 'assigning -2 to unsupported draws. One selectable method. Also report conditional 95% '
                 'intervals, the historical-only comparison and the fixed M1 comparison for all four outputs.'),
        contrasts=('For each new output report paired differences against A0, M0, b100k5, h100k5 and the '
                   'three nonselectable new controls except itself. Use all 80 recordings. Preserve undefined '
                   'guard counts and leave-one-source-out decisions. For each arm report solver error, '
                   'maximum request magnitude, count and denominator over the limit and average per-clip request RMS. '
                   'Report pre-solve cycle inconsistency of the common clipped edge requests as the mean '
                   'per-clip RMS of the signed difference between the band-then-time and time-then-band '
                   'increments across each elementary cell. The maximum per-clip RMS discrepancy between '
                   'render workers must be at most 1e-5 dB. This is a parity check, not evidence of audible benefit. '
                   'For the descriptive reverb subset, 214 clips of 79 sources, report PQ and SSIM vs A0.'),
        selection=('All absolute gates and the matched gate are necessary. Only joint31 may proceed to a '
                   'separate critical review. No switching arms or thresholds after observing outcomes. '
                   'Preserve the priority R20, R21, R23, R26, R28, R29 then R31. Earlier eligibility '
                   'takes priority for fresh confirmation. No R3 access authorized. If unsuccessful, '
                   'close this method. Do not remove influential sources from any primary estimate.'),
        technical=dict(dense=1e-10,normal=1e-9,mean=1e-10,identity=1e-5,
            before_scores=('Verify every input, evaluator, parity record and all 560 paired anchor digests '
                           'before scoring either member of each pair. Run three small dense least-squares '
                           'comparisons, consistent-field recovery, superposition, transpose and offset checks '
                           'on each private render CPU. Eight fixed zero-command and interval-identity checks '
                           'per render. Require finite values, ordered quantiles and verified output hashes.'),
            history=('Check R29 x_reference.json and the R25 FAD of X after checking the original history SHA. Verify all original means in PQ and SSIM. Verify KL, pooled FAD and guards at all '
                     'available historical anchors. Reproduce the shared R25 weights. Failure is a '
                     'technical hold. Do not replace a missing or technically failed arm.')),
        execution=('Commit this protocol, code and design review and verify origin before granting the single '
                   'temporary reader. Submit one GPU fit independently. Revoke immediately after collection or '
                   'terminal failure. Verify owner ACL and HTTP 403. Keep the R23 summary first on the source '
                   'account. Two CPU render jobs may overlap only within observed capacity. No more grants. '
                   'Before assembly require R30 bindings committed on origin, including validated results, '
                   'receipts and reviews of R23 and R29. No dependency on the R30 diagnostic outcome. '
                   'One CPU reduction on the existing R25 owner. Keep data and weights private. Check live '
                   'sessions, GPU quota and LEASE before each dispatch. No automatic retries.'),
        accounting=('GPU worker time below two hours, sum of three CPU worker times below 18 hours. '
                    'Report actual wall times, excluding queue and local verification. Record failures separately.'),
        counting=dict(prior_registered=207,registered=211,study_ids=26,new_candidates=1,
                      new_controls=3,new_variants=4,new_rendered_clips=2240,prior_adjudicated_candidates=40))
    return spec


if __name__=='__main__':
    check()
    assert not trial.RUN.exists() and not trial.LOCAL.exists()
    for parent in (trial.shape,trial.spatial):
        assert not (parent.RUN/'result.json').exists() and not (parent.LOCAL/'collected/summary/result.json').exists()
    config=definition()
    save(trial.RUN/'protocol.json',dict(config,registered_vn=now()))
    print(digest(trial.RUN/'protocol.json'))
