# Citation checks for the working draft

Verified on 2026-12-15 and 2026-12-16 using the linked records and the local [source ledger](../source_checks.csv). Preprint citations use the version inspected. Numerical comparisons in the paper use our own measurements.

| Key | Record and scope |
|---|---|
| sonic | [ICML poster record](https://icml.cc/virtual/2026/poster/63870) confirms the title, four authors and venue. [arXiv 2508.03448v5](https://arxiv.org/abs/2508.03448v5) provides the description of text conditioning, Sec. 3.1 and evaluation tables. No unverified proceedings pagination or DOI. |
| restore | [arXiv 2609.28683v1](https://arxiv.org/abs/2609.28683v1) · Component control via source disentanglement. Different task and evaluation. Abstract and method. |
| mpasc | [arXiv 2610.16416v1](https://arxiv.org/abs/2610.16416v1) · Compressed-music restoration only. Abstract. |
| pq | [arXiv 2502.05139v1](https://arxiv.org/abs/2502.05139v1) · Audiobox defines production quality separately from enjoyment. Sec. 2.1. |
| fadadapt | [arXiv 2311.01616v2](https://arxiv.org/abs/2311.01616v2) · Embedding choice, sample-size bias and reference choice. Secs. 3.2 and 3.3. |
| selective | [International Conference on Machine Learning 2019](https://proceedings.mlr.press/v97/geifman19a.html) · Selective prediction and the option to reject. ICML proceedings. |
| defer | [International Conference on Machine Learning 2020](https://proceedings.mlr.press/v119/mozannar20b.html) · Routing to a second decision maker. ICML proceedings. |
| fad | [Proc. Interspeech 2019](https://www.isca-archive.org/interspeech_2019/kilgour19_interspeech.html) · Distribution-level audio distance. Interspeech proceedings. |
| ssim | [10.1109/tip.2003.819861](https://doi.org/10.1109/tip.2003.819861) · The original image similarity index. The Mel implementation is a local adaptation. |
| bca | [10.1080/01621459.1987.10478410](https://doi.org/10.1080/01621459.1987.10478410) · Bias-corrected and accelerated bootstrap intervals. The envelope uses a different percentile calculation. |
| nonSpeech | [Santos, Peters and Falk, JASA meeting abstract](https://doi.org/10.1121/1.4805886) · Temporal modulation on non-speech signals. Only the abstract is used. The Crossref author field gives João F. Santos. We checked that BibTeX abbreviates the given names as J. F. |
| falk | [Falk, Zheng and Chan, IEEE TASL](https://doi.org/10.1109/TASL.2010.2052247) · Non-intrusive quality measures for reverberant and dereverberated speech. |
| agarwal | [ICML 2018, PMLR 80, pp. 60–69](https://proceedings.mlr.press/v80/agarwal18a.html) · The abstract describes randomized classification under constraints. Prior work only. All five names and both pages verified against the proceedings metadata. See lp14-agarwal in the source ledger. |
| roclottery | [Provost and Fawcett, Sec. 3.1](https://arxiv.org/abs/cs/0009007v1) · Prior convex-hull comparisons in classification. Application-specific metrics differ here. |
| many | [Chernozhukov, Chetverikov and Kato, arXiv 1312.7614v6](https://arxiv.org/abs/1312.7614v6) · Checked authors, title, revision of 18 October 2018 and abstract. Precedent for an empirical bootstrap maximum of standardized coordinates. The paper does not establish coverage for our adaptive panels. |
| fang | [Fang and Santos, Sec. 3 and Theorem 3.1](https://arxiv.org/abs/1404.3763v2) · Limits of the standard bootstrap at nondifferentiable functionals under the conditions of their theorem. No assertion that our particular data meet those conditions. |
| stacking | [Breiman, Stacked regressions](https://doi.org/10.1007/BF00117832) · Combining outputs of prior regression models. No performance attributed here. |
| wolpert | [Wolpert, Stacked generalization](https://doi.org/10.1016/S0893-6080(05)80023-1) · Precedent for the two-stage approach. |
| style | [arXiv 2207.08759v1](https://arxiv.org/abs/2207.08759v1) · Title and authors from the first page. Sections 3.1 and 3.3 establish reference effects transfer, including EQ and dynamics. No claim about performance on this cohort. |
| stft | [Yamamoto, Song and Kim](https://arxiv.org/abs/1910.11480v2) · Precedent for multi-resolution STFT terms. This study uses its own stereo implementation. |
| frame | [Puny et al., arXiv 2110.03336v4](https://arxiv.org/abs/2110.03336v4) · The abstract motivates averaging under transformations. The inspected v4 is dated 15 March 2022. No audio experiment attributed to this source. |
| msr | [IEEE DOI](https://doi.org/10.1109/MMSP64401.2025.11324269) · [Zang et al., v1, Sec. 5](https://arxiv.org/abs/2505.21827v1) discusses the difference between waveform fidelity and Mel-SSIM on source restoration. No transfer of scores to the mix. |
| spatialmask | [Hendel, Rafaely and Kolossa, v1, Secs. 3 and 6](https://arxiv.org/abs/2611.32910v1) · The 24 November 2026 preprint compares common and channel-specific masking in spatial speech enhancement. It does not study SonicMaster. |
| quantiles | [Koenker and Bassett, Regression Quantiles](https://doi.org/10.2307/1913643) · Title, year and venue checked in the DOI record. Used for the statistical method only. |
| influence | [Efron, DOI and publisher abstract](https://doi.org/10.1111/j.2517-6161.1992.tb01866.x) · Volume, issue, pages and date checked against the Crossref record. Background on assessing influence from bootstrap replicates. The multiplicity groups in the supplement describe this sample. |

The source manifest also records the [dataset card](https://huggingface.co/datasets/amaai-lab/SonicMasterDataset/raw/main/README.md) and [SSIM implementation reference](https://scikit-image.org/docs/stable/api/skimage.metrics.html#skimage.metrics.structural_similarity). The class used for the local layout check came from a versioned copy and is kept outside the distribution. No comparison to a published system is inferred from scores on other corpora.

## Disclosure and anonymity

The [IEEE PSPB Operations Manual](https://pspb.ieee.org/images/files/files/opsmanual.pdf) amended 25 June 2026, §8.2.1.B.10, printed page 106, and the [IEEE Author Center](https://journals.ieeeauthorcenter.ieee.org/become-an-ieee-journal-author/publishing-ethics/guidelines-and-policies/submission-and-peer-review-policies/) describe disclosure of generated material. The acknowledgment identifies the system, sections and contributions. The [ICME initial instructions](https://2027.ieeeicme.org/authors/initial-author-instructions) require anonymous acknowledgments. The draft names no author or institution. These policy sources are separate from the research references. Prospective authors must check the content, attribution, scope of assistance and applicable policy before any submission.
