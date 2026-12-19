TRACE C0/B3 FULL post-analysis, 2026-12-15
Original reports and released MERGE source used without changing evaluation metrics.
Bootstrap: 10000 resamples of 12 source tracks, B3 average across two seeds per case before track averaging. Descriptive validation only; intervals are not adjusted for multiple comparisons or seed uncertainty.
FAD from pooled 512-dimensional CLAP embeddings; 264 cases (252 degraded severity 2 + 12 clean), only 12 unique reference embeddings, not independent sources; no B3 FAD/PQ.
C0C SM_SPECIFIC NMSE exactly matches C0A/B across all 44 shared cases.
Per-degradation target error undefined for mixed2/mixed3; real room not evaluated. VAE_CLEAN is privileged reference reconstruction.
No new model inference, listening test, weights rehash or independent evaluation performed.
