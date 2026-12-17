"""Register the time-dependent correction before looking at R35 or R36 scores."""
from scripts.v37.remote import now
from . import round36 as trial
from .common import check, digest, read, save


def definition():
    cfg=trial.identity()
    ref=read(trial.round35.RUN/'protocol.json')
    cfg.update(stage='development',
        hypothesis=('On Val_V5_Clean, weighting a fixed correction over time by the agreement of four '
                    'teacher-relative predictions meets every absolute gate and has a strictly positive '
                    'conservative lower bound for matched SSIM against 212 controls, including the uniform '
                    'correction at equal pre-cast update energy.'),
        prior=('Adaptive development after 45 adjudicated candidates. R15 averaging failed the stereo guard. '
               'R17 separated mid and side aggregation but missed matched bounds. This test changes when '
               'a fixed proposal is applied. R35 has priority and is awaiting scores at registration.'),
        inputs_allowed=('Only degraded input X, aligned prompted A0 and existing frozen artifacts from '
                        'SonicMaster development. No training, PQ loss, labels, recording identifiers, '
                        'clean target, per-source controls or R35 output in the policy. Reuse R15 original '
                        'and three restored float32 predictions. These share a checkpoint. Clean reference '
                        'and evaluation labels are used for scoring or diagnostics after exports are sealed.'),
        method=('On 1320960 stereo samples, define the four residuals as original, neg, lr, neglr '
                'inverse-transformed predictions minus aligned A0. In float64, sum squared norms over both '
                'channels and views to get E on rectangular windows [j*512-1024,j*512+1024), truncated to '
                'the clip, j=0..2580. Divide the squared norm of the summed residual by E, subtract 1, '
                'divide by 3, then clip to [0,1]. At E=0 set the coefficient to zero. Interpolate linearly '
                'to sample positions with a shared coefficient w for both channels. The coefficient responds '
                'to both direction and relative energy. No fitted scale or calibrated confidence claim.'),
        arms=dict(free29='Reproduce the float32 proposal with the original fitboth and original RMS scale. '
                          'Verify 560 PCM24 hashes and use the archived scores. Let r=proposal-aligned A0.',
                  uniform36='For each clip use a constant c=sqrt(sum(w^2*r^2)/sum(r^2)) over all samples and '
                            'channels. Set c=0 for zero denominator. Return aligned A0+c*r.',
                  agree36='Only eligible candidate. Return aligned A0+w*r.'),
        synthesis=('Both arms update in float64 then cast once to float32 and export with the unchanged PCM24 '
                   'writer. No further gain, filtering, selection, second-pass fitting or renormalization. '
                   'The equality concerns the energy of the update before the cast, not the output or PQ.'),
        matched=('All 211 systems through R35 plus uniform36. Include A0, M0-PCM24, X and all controls '
                 'regardless of point gates. Every draw'+ref['matched'].split('Every draw')[1]),
        contrasts=ref['contrasts'].replace('mean35 and linear35','and uniform36').replace('free29, and','free29 and'),
        diagnostics=('For each arm and free29, measure the RMS error versus clean divided by sqrt(mean(clean^2)'
                     '+1e-12) and R17 absolute width error after PCM24 export. Record pre-export peak movement '
                     'from the fixed proposal and counts outside [-1,1]. Give paired differences and omission '
                     'ranges for the first three continuous measures. Only describe lower normalized error at '
                     'equal update energy if the paired 95% upper endpoint vs uniform36 is negative. '
                     'Report gate variation, zero nodes, both matched supports, expanded support and losses '
                     'on common draws including sign reversals at 1e-9. Diagnostics cannot promote a system.'),
        selection=('Only agree36, after the earlier registered order through share35. Require all point gates '
                   'and the full matched rule, then separate review. Failure closes this direction. '
                   'No substitution, retuning or exclusion. No method is confirmed without a new authorized '
                   'preregistration on unused R3 recordings. Locked splits remain closed.'),
        technical=dict(render=('Private worker probes for zero, identical, cancelling, partially aligned and '
                               'unequal views, invariance to reordering, polarity, channel exchange and common '
                               'scale. Verify selected window dot products to 1e-12 and eight identity gaps '
                               'to 1e-5. Verify 560 b100k5 and 560 free29 file hashes on each worker. '
                               'Actual minus target squared update norm divided by squared full correction norm '
                               'must be within 1e-10, exact at zero.'),
                       reduction=('Bind the R35 Git result, receipts and review before reduction. Verify both '
                                  'historical triples and both new workers by proof SHA, order, 560 paired energy '
                                  'comparisons within 1e-10 relative to full correction energy, fixed diagnostics '
                                  'within 1e-6, all draws and historical anchors at inherited tolerances. '
                                  'Independently verify both hulls, intervals and lower quantiles within 1e-9.')),
        execution=('Register before new measurements. Primary owner only, no ACL change. Two private CPU '
                   'renders may overlap R35, whose result is never used to modify either arm. After R35 '
                   'review and both validated renders, run one private reduction using the existing R25 and '
                   'R32 numerical stores and six R34/R35 renders. No fallback panel. Check inventory, '
                   'quota, ownership, unused slug and write lease before each submission. No automatic retry.'),
        accounting=('Three private CPU jobs, each less than 12 hours and together at most 16 worker hours. '
                    'No GPU. Report failed attempts separately. Host and queue excluded. Separate incremental '
                    'render, evaluation and reduction times.'),
        counting=dict(prior_registered=220,registered=222,study_ids=31,new_candidates=1,new_controls=1,
                      new_variants=2,new_rendered_clips=1120,prior_adjudicated_candidates=45))
    assert '9500' in cfg['matched'] and '212' in cfg['hypothesis']
    return cfg


if __name__=='__main__':
    check()
    assert trial.PROOF=='DRAFT_PENDING_REGISTRATION'
    assert not trial.RUN.exists() and not trial.LOCAL.exists()
    assert not (trial.round35.RUN/'result.json').exists()
    assert not any(trial.round35.paths(k)[-1].exists() for k in trial.round35.GROUPS)
    save(trial.RUN/'protocol.json',dict(definition(),registered_vn=now()))
    print(digest(trial.RUN/'protocol.json'))
