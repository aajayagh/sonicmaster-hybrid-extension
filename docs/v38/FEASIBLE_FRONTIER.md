# What is left of a routing advantage under simultaneous quality constraints?

Design for a development diagnostic. No candidate can be selected from this calculation. The comparison used to screen actual systems stays unchanged.

## Two distinct questions

On a finite panel, an input-independent lottery selects a policy $j$ with probabilities $\lambda_j$ fixed across clips. Each policy may itself depend on the audio. An alternative relaxation permits a separate probability $z_i$ for each clip $i$, selecting the corrected estimate instead of the teacher. The latter uses the clean reference and both per-clip production quality values. It is unattainable as a blind inference rule.

Fix the normalized source-resampling weights $w_i$, the same for all variants of a recording, with $\sum_i w_i=1$. Let $P,S,K$ denote mean production quality, Mel-SSIM and scaled spectral divergence. For the global lottery all three are linear in $\lambda$. For the clip relaxation each metric $M$ takes the affine form

$$M_0+\sum_i w_i z_i(M_{i,1}-M_{i,0}).$$

Here subscript 0 identifies the original teacher and 1 the static corrected hybrid. The arms are discrete renders. We take expectations over the choice of a render and never average waveforms. Equal total weight per source follows from the equal number of variants per source. A repeated clip in a bootstrap draw has one variable and a multiplied weight.

## Preserving the attribute criteria

Let $T_a$ denote the fixed set carrying attribute $a$. Define $D_a=\sum_{i\in T_a} w_i e_{i,X}$ for that attribute. When $D_a>0$, the expected error-difference criterion is exactly

$$\sum_{i\in T_a} w_i z_i(e_{i,1}-e_{i,0}) \leq 0.05 D_a.$$

For the global lottery replace $z_i(e_{i,1}-e_{i,0})$ by $\sum_j \lambda_j(e_{i,j}-e_{i,0})$. Eligibility uses the original count of tagged clips. A missing denominator in a resample makes the joint check undefined. Summing error differences before division is essential. The fraction of components that passed an individual check does not determine feasibility of the mixture.

At a target $p$ require $P=p$, $p\ge P_0-0.05$, $S\ge S_0+0.12$, $K\le 1.05K_0$ and the inequality above for every eligible attribute. Maximize $S$ over the simplex or over the clipwise unit box. The program has linear equalities and inequalities. The two-policy support property for an unrestricted matched comparison need not survive the additional constraints. Restricting the eligible lottery to previously passing policies could exclude feasible combinations.

## What a solution would establish

Let $H$ and $U$ be the unrestricted global and clip-specific maxima. Let $H_g$ and $U_g$ impose the constraints. Where both sets are nonempty, $H_g\le H$ and $U_g\le U$. The global family can contain other waveforms and the clip family can use unavailable information. Neither contains the other in general. Therefore

$$U_g-H_g=(U-H)-(U-U_g)+(H-H_g).$$

Constraining the control alone can make apparent headroom larger. The separate losses distinguish that effect from a loss of headroom on the clip side. For a candidate that can choose only the two indicated actions at a given average PQ, $U_g-H$ bounds its best possible gain over the original control panel under the stated criteria. A positive bound gives no achievable guarantee. An empty domain supplies no comparison.

After rewriting as minimization with objective $c$, inequalities $Gx\le h$, equalities $Ax=b$ and box $0\le x\le1$, let $u\le0$, $v$ unrestricted, $l\ge0$, $r\le0$ be multipliers satisfying $G^\top u + A^\top v+l+r=c$. Every feasible $x$ obeys $c^\top x\ge h^\top u+b^\top v+\mathbf{1}^\top r$. Comparing the reported primal and dual values checks the value of each solved program up to numerical residuals. A program declared infeasible is cross-checked separately. We do not interpret floating-point tolerance as an allowance to change a scientific threshold.

Only means of fixed per-clip scores and ratios with matched fixed denominators enter the program. The FAD of a sample of embeddings is a nonlinear functional of its distribution. FAD differences for actual systems remain paired within the original pooled resampling. There is no interpolated FAD for a hypothetical lottery, no claim about realized random assignments, and no inference about listener preference.

[Prior work and solver conventions](../../learn/v38_17_feasible.md)
