"""Freeze R32 without reading R29 or R31 outcomes. No measurements on the host."""
from scripts.v37.remote import now
from . import round32 as trial
from .common import check, digest, save


def definition():
    spec=trial.identity()
    spec.update(
        stage='development',
        hypothesis=('One common phase update on the unprojected R29 gain clears every absolute gate and '
                    'beats the SSIM frontier of 204 controls at its own mean PQ.'),
        prior=('Exploratory, after 41 adjudicated candidates on reused development data. Earlier decisions '
               'stand. R29 and R31 outcomes are unavailable at registration. The phase update is established '
               'algebra. Screen18 used synthetic signals only. No score, waveform or per-arm observation '
               'from the open studies informed the choice of gain, baseline, iterations or competitors.'),
        inputs_allowed=('Same 80 SonicMaster Val recordings and all 560 versions as R29. No training. '
                        'Reproduce the R17 b100k5 base, R13 paired residual and R16 fitboth model. Use '
                        'only degraded X and the prompted teacher and their frozen derived quantities. '
                        'No degradation tag, source identity, score or clean reference in synthesis. '
                        'Identities only for integrity and pairing. No external or locked data.'),
        synthesis=('The only unprojected local command in R29 is free29. Keep that branch fixed. '
                   'Use the h100k5 interval command and interpolation, clamp to +/-4 dB in double, '
                   'take the square root of linear power, cast to float32 and multiply each LR STFT vector. '
                   'Use Hann, FFT 2048, hop 512, centered, 1320960 samples per channel, as in R29. '
                   'For each target T, invert then analyze once to obtain W. Multiply by a unit rotation, '
                   'invert, match the RMS of the aligned teacher with the R29 rule, clip and write FLAC PCM24. '
                   'Same magnitude, input phase and one feedback pass across the three new methods. '
                   'No angle search, recurrence, conditional policy or additional network.'),
        arms=dict(free29='No rotation. Rebuild to verify the 560 file hashes and diagnostics only. '
                         'Reuse the complete R29 scores once without rescoring.',
                  common32='Only selectable method. Unit phase of the sum over channels of conj(T) times W.',
                  mirror32='Complex conjugate of the common rotation. Same coefficient displacement.',
                  separate32='Unit phase of conj(T) times W in each channel, equivalent to one magnitude '
                             'replacement with the reanalyzed phase where defined.'),
        ties='Use multiplier one wherever a relevant complex correlation is exactly zero, including cancellation.',
        matched=('Keep the entire R31 control order then joint31, mirror32 and separate32. Include A0, '
                 'M0-PCM24, X, all earlier controls including failed gates, and all R29 and R31 outputs. '
                 'Every draw and omission reoptimizes a mixture of up to two controls at the exact mean PQ '
                 'of the candidate. Endpoints are admissible, extrapolation is forbidden. Require a match at '
                 'the full sample, at least 9500 supported paired draws out of 10000, and positive 0.025 '
                 'quantile after imputing -2 to every unsupported draw. Also report the supported interval, '
                 'historical-only and M1-only comparisons. Keep all sources in the primary analysis.'),
        contrasts=('All new arms against A0, M0, b100k5, h100k5, free29, mirror32 and separate32 '
                   'except self. Paired PQ, Mel-SSIM, KL times 1000 and per-draw pooled CLAP FAD differences. '
                   'Retain all fifteen attribute ratios, their support and omission decisions. '
                   'Describe PQ and SSIM against A0 on 214 reverb clips from 79 recordings. '
                   'The principal unit is a recording, seven versions kept together. Report source omissions.'),
        diagnostics=('After every file hash is sealed, measure per-clip clean-relative interchannel cost '
                     'on decoded PCM24. Let c and d be the complex left times conjugate right coefficients '
                     'for clean and estimate. Compute 1 - sum Re(conj(c)*d/abs(d)) / sum abs(c) with '
                     'd/abs(d)=0 at zero, clipped numerically to [0,2]. Report zero with a separate count '
                     'when the entire reference weight vanishes. Keep these rows. Report the R17 covariance '
                     'distance, width error, peak movement from fixed after level matching before clipping '
                     'and normalized squared distance to W before final synthesis. For each, pair common32 '
                     'against free29, mirror32 and separate32 with recording intervals and single omissions. '
                     'Only describe decreased clean-relative interchannel cost versus free29 when the paired '
                     'upper confidence limit is negative and no clip has zero weight. Diagnostics never select '
                     'or support a listener preference claim. Report the number of scalar samples over range.'),
        selection=('Only common32 may proceed to a separate review if all point and matched gates pass. '
                   'Earlier nominations have priority in the order R20, R21, R23, R26, R28, R29, R31, R32. '
                   'If this fails, close this one-step family. No selection of a control, retuning or '
                   'redefinition of any prior outcome. No authorization for confirmation or official test.'),
        technical=dict(pre=1e-6,wave=1e-5,worker_agreement=1e-6,
            before_scores=('Verify source, evaluator, checkpoint and manifest hashes. Require all 560 '
                           'b100k5 digests per render, all output hashes, four five-bin tests, six circular '
                           'cost checks and eight waveform checks per role. Check every normalized power, '
                           'objective and ordering error, the common and mirror cross terms, and the mirror '
                           'displacement discrepancy against pre. Smoke waveform tolerance wave.'),
            before_pooling=('Require both complete render receipts and the complete R29 and R31 results, '
                            'receipts and reviews in Git verified on origin. Compare all free29 hashes on '
                            'both roles with R29. Compare fixed diagnostics across roles, exact zero-weight '
                            'and clipping counts. Check the R31 reference packet and R29 X addendum. '
                            'Check all 202 historical PQ and SSIM point estimates and available KL, FAD '
                            'and guards of named anchors under frozen tolerances. Preserve discrepancies. '
                            'Do not pool incomplete or mismatched groups.')),
        execution=('Commit and verify protocol, review and code on origin before dispatch. First verify '
                   'existing R29 and R31 render ACKs, private code hashes and live or complete state. '
                   'Two separate CPU renders may overlap those jobs after quota and inventory checks. '
                   'Only the owner of the original data renders. No reader permissions. Summarize once '
                   'on the R25 owner with anonymous arrays only after both earlier reviews. '
                   'No automatic retries. Keep the priority of earlier candidates for independent evaluation.'),
        accounting=('Two private CPU renders and one private CPU reduction. Individual worker time below '
                    '12 hours and combined worker time at most 18 hours. Exclude queue and host validation, '
                    'list any failed attempts separately. No GPU.'),
        counting=dict(prior_registered=211,registered=214,study_ids=27,new_candidates=1,
                      new_controls=2,new_variants=3,new_rendered_clips=1680,prior_adjudicated_candidates=41))
    return spec


if __name__=='__main__':
    check()
    assert not trial.RUN.exists() and not trial.LOCAL.exists()
    assert trial.PROOF=='DRAFT_PENDING_REGISTRATION'
    for parent in (trial.spatial,trial.edges):
        assert not (parent.RUN/'result.json').exists()
        assert not (parent.paths('summary')[-1]/'result.json').exists()
    config=definition()
    save(trial.RUN/'protocol.json',dict(config,registered_vn=now()))
    print(digest(trial.RUN/'protocol.json'))
