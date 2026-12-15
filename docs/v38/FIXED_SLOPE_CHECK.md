# A fixed-slope check for a future independent cohort

**Design note only.** No comparison in the current study used this check for selection. It supplies a possible corroboration of a positive matched result. It leaves the registered control envelope, engineering criteria, bootstrap and leave-source-out analysis intact.

## A sufficient condition

Let $p_i$ and $s_i$ be mean predicted production quality and mean reference SSIM for system $i$ under a common sampling law. Fix a candidate $c$, a nonempty finite set of controls $J$ and a real slope $b$. For every control define

$$d_j(b)=(s_c-s_j)-b(p_c-p_j).$$

First require that $p_c$ lies within the control PQ range. For weights $w_j$ summing to one, all nonnegative and satisfying $\sum_j w_j p_j=p_c$,

$$s_c-\sum_j w_j s_j=\sum_j w_j d_j(b)\geq \min_{j\in J}d_j(b).$$

This follows because the PQ terms cancel. It includes a single matching endpoint and mixtures with tied PQ values. Maximizing the control SSIM under the constraints gives the usual envelope $H(p_c)$. Thus $\min_j d_j(b)>0$ suffices for a strict advantage over the entire envelope. A nonpositive minimum is inconclusive. A slope that is valid for one control subset may fail for a larger one.

A slope can be fixed from a development chord with two different PQ coordinates. For an upper-hull segment containing the target, its slope makes the inequality tight **on development**. This need not hold on a new cohort. A nearly vertical chord can produce an unstable contrast. The slope, tie handling, two controls bracketing the target and a rule for missing support would all have to be registered before confirmation. A degenerate chord gives no slope by division. No extrapolation is allowed.

## What can be tested

One conservative plan would freeze a lower and upper control $L,R$ and test $p_c-p_L>0$, $p_R-p_c>0$ and $d_j(b)>0$ for every $j$. These strict support checks exclude an endpoint case that the descriptive envelope can handle. The same fixed control need not remain an optimal endpoint. Keep every degradation of a source together. For each scalar contrast, average within a source and use paired source resampling. A contrast with unresolved inference cannot pass. Do not fit a new slope or choose new brackets on the independent sample.

Under the null that at least one required inequality fails, pick one true component null. A global positive claim requires rejecting that particular null as well. Its error probability bounds the chance of making the global claim, regardless of dependence between component tests. This is an intersection–union argument. It assumes the individual tests control error at the stated level and the complete family and slope were fixed independently. It gives no joint coverage guarantee for a list of intervals, no protection against trying several slopes on the same data and no exact finite-sample calibration of a bootstrap. Correlated artists and repeated use of development recordings remain concerns.

The check concerns expected PQ and SSIM of signal-independent randomization. It establishes no result about the FAD of a mixture, a realized assignment, listener preference or the engineering criteria. Preserve and report the original verdict even when the secondary check disagrees.

[References and applicability](../../learn/v38_15_dual.md)
