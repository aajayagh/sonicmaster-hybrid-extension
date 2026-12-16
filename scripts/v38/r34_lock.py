"""Specify a waveform-domain test while R32 has no reduction. No local signal work."""
from scripts.v37.remote import now
from . import round34 as trial
from .common import check, digest, read, save


def definition():
    spec=trial.identity()
    prev=read(trial.round32.RUN/'protocol.json')
    spec.update(stage='development',
        hypothesis=('The nearest lapped time-domain reconstruction with the block Gram matrices of '
                    'b100k5 clears the absolute criteria and improves SSIM over 207 controls at equal '
                    'mean PQ, including a lapped energy-only and a non-overlapping Gram comparator.'),
        prior=('Exploratory after 43 decisions on the same Val recordings. No score from the pending '
               'R32 was inspected. R29 reduced movement away from b100k5 in band covariance but increased '
               'clean-relative covariance distance. Screen20 tested feasibility only. Try to preserve '
               'local temporal moments after synthesis. Neither Gram nor energy implies spectral flatness.'),
        inputs_allowed=('Same 80 SonicMaster Val recordings and 560 clips. No fitting. X and the prompted '
                        'teacher with frozen transforms only. No degradation tag, selected ID, reference '
                        'signal, metric or adaptive routing in the method. No other development split or '
                        'confirmation material. Use all sources, including those that dominate a denominator.'),
        synthesis=('Use the R17 b100k5 float base Y and the continuous pre-PCM free29 waveform T '
                   'after the same teacher RMS step. Apply the fixed screen20 solver to Y and T in float64. '
                   'Blocks of 512 samples, 2580 per channel. Adjacent boundaries have 256 disjoint pairs '
                   'with angle pi/4 times (1-(d+0.5)/256) for d=0,...,255. For Gram constraints choose '
                   'the closest waveform in Frobenius norm by a thin polar factor, then invert the transform. '
                   'No second loudness rescaling. Cast to float32 and export using V37 PCM24.'),
        arms=dict(free29='Unconstrained T. Hash all exports against R29, reuse scores without rescoring.',
                  energy34='Same boundary rotation. Scale the proposed block to the base Frobenius norm.',
                  direct34='Nearest block waveform with the base Gram. No boundary rotation.',
                  lapped34='Only candidate. Same Gram constraint in the rotated coordinates.'),
        ties=('Keep silent base blocks silent. Retain the base for nonzero blocks with absent targets '
              'or insufficient target rank in the Gram solve. Rank thresholds in lapped34.py equal '
              'the frozen screen20 tolerances. Count every fallback and rank truncation.'),
        matched=('All controls of R32, common32, energy34 and direct34. '+prev['matched'].split(
                 'separate32. ')[1].replace('R29 and R31 outputs','R29, R31 and R32 outputs')),
        contrasts=prev['contrasts'].replace('mirror32 and separate32','energy34 and direct34'),
        diagnostics=('After sealing hashes, compare decoded PCM24 against clean and b100k5 separately. '
                     'Use 2048-sample Hann-weighted uncentered LR Gram matrices, symmetric Hann, hop 512, '
                     'zero padding of 1024 samples on each side. The distance sums Frobenius errors over '
                     'frames and divides by the sum of reference traces. Keep zero for a wholly silent '
                     'reference with its own count. Also report absolute clean-relative R17 width error, '
                     'peak sample movement from T pre-PCM, and over-range sample counts. Pair lapped34 with '
                     'each of free29, energy34 and direct34 for the four continuous metrics. Only describe a '
                     'clean-relative distance reduction versus free29 if the upper paired limit is negative '
                     'and no clean reference has zero energy. No endpoint here can select an arm or establish '
                     'listening quality. A decrease relative to the base alone is insufficient.'),
        selection=('Only lapped34 can advance to a separate review if both point and matched requirements '
                   'pass. Preserve the priority of R20, R21, R23, R26, R28, R29, R31, R32, then R34. '
                   'Close the local Gram direction on failure. No control substitution, source exclusion or '
                   'revised constants. R3 needs separate authorization by a new preregistration. No official test.'),
        technical=dict(pre=1e-6,wave=1e-5,worker_agreement=1e-6,
            before_scores=('Verify five algebraic probes, eight identity cases, all base and fixed reference '
                           'file hashes, worker code, model and data. Require relative block energy and '
                           'attained inner product errors <=1e-6 on all applicable blocks and local/global '
                           'Gram errors <=1e-6 for both Gram arms before float32 export. Record post-PCM effects.'),
            before_pooling=('All three complete private renders and R32 published result, receipts and review. '
                            'Keep all 205 preceding systems, including failed gates. Verify order and outputs, '
                            'R25 and R32 manifests, exact counts and fixed descriptive measures within 1e-6. '
                            'Check historical PQ and SSIM and available anchor KL, pooled FAD and guards.')),
        execution=('Publish protocol, design and code on the approved branch before any run. Primary account '
                   'only, no new datasets or readers. One private CPU per render may overlap existing R32 '
                   'jobs with verified assignments. Then use the three sealed kernel outputs, previously '
                   'verified private R25 and R32 datasets and published R32 anchors on one private CPU. '
                   'Verify inventory, quota and lease every job. No automatic resubmission.'),
        accounting=('Four private CPUs, less than 12 worker hours each, at most 18 worker hours combined. '
                    'No GPU. Report separately any failed attempts. Host validation and queues are excluded.'),
        counting=dict(prior_registered=214,registered=217,study_ids=29,new_candidates=1,
                      new_controls=2,new_variants=3,new_rendered_clips=1680,prior_adjudicated_candidates=43))
    assert '9500' in spec['matched'] and '207' in spec['hypothesis']
    return spec


if __name__=='__main__':
    check()
    assert trial.PROOF=='DRAFT_PENDING_REGISTRATION'
    assert not trial.RUN.exists() and not trial.LOCAL.exists()
    assert not (trial.round32.RUN/'result.json').exists()
    assert not trial.round32.paths('summary')[-1].exists()
    config=definition()
    save(trial.RUN/'protocol.json',dict(config,registered_vn=now()))
    print(digest(trial.RUN/'protocol.json'))
