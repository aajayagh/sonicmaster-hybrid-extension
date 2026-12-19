SR=44100
EPS=1e-12
RAW=('DSP_ADAPTIVE','E0_GENERIC','GLOBAL50_GENERIC','HERMITE','MASKED_TCN','WPE_LONG25','TAIL_NET','CLIP_LOCKED','ROOM_LOCKED','PARALLEL','SEQUENTIAL','FREQ_SELECTIVE','RESIDUAL25')
POOL=('COPY',)+RAW+tuple('SAFE_'+k for k in RAW)
ORACLES=('GLOBAL_WITH_COPY','GLOBAL_NO_COPY','GLOBAL_CONVEX_NO_INPUT','GLOBAL_CONVEX_WITH_INPUT','LOCAL_TIME_NO_INPUT','LOCAL_TIME_WITH_INPUT','TF_NO_INPUT','TF_WITH_INPUT','MID_SIDE_ORACLE','OPERATOR_PRIOR','RECOVERABILITY_ORACLE','TRACE_CONSTRAINED_ORACLE','TRACE_PRIVILEGED_ORACLE')
METHODS=POOL+('GT','E0_SPECIFIC','VAE_RECON')+ORACLES
POLICY={'schema':'TRACE_A_FEASIBILITY_V1','pool':list(POOL),'methods':list(METHODS),'seconds':10,'n_fft':1024,'hop':256,'time_block_frames':32,'freq_block_bins':32,'time_wave_block':11025,'convex_iterations':120,'min_artifact_reduction':.05,'min_nmse_reduction':.01,'max_component_harm':.05,'effective_change_min':1e-5,'known_operator_regularization':.01,'dynamics_inverse_iterations':8,'reverb_inverse':'full30s regularized FFT, synthetic known IR; extension gain fitted from prior','mode':'GT-assisted diagnostic; not inference'}

