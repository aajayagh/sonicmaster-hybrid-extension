"""Verify default DAC and compare reduced codebook counts on the Hola listening excerpt."""
import json
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
from transformers import DacModel

root = Path("outputs/codec_listen_1874206")
sr = 44100
n = 6*sr
x, rate = sf.read("artifacts/14_run7000/reused1400/sonicmaster_wav/1874206_deg3.wav",
                  frames=7*sr, dtype="float32")
assert rate == sr
torch.set_num_threads(4)
m = DacModel.from_pretrained("tmp/dac_44k", local_files_only=True).eval()
clips = {"input": x[:n]}
results = {}
with torch.inference_mode():
    for count in [9,5,3]:
        channels = []
        for ch in x.T:
            encoded = m.encode(torch.from_numpy(ch.copy())[None,None],
                               n_quantizers=None if count == 9 else count)
            codes = encoded.audio_codes
            assert codes.shape[1] == count and all(c.unique().numel()>1 for c in codes[0])
            channels.append(m.decode(quantized_representation=encoded.quantized_representation).audio_values.flatten()[:n].numpy())
        y = np.stack(channels, axis=1)
        clips[str(count)] = y
        ref = x[:n].astype(np.float64)
        ref -= ref.mean(axis=0)
        est = y.astype(np.float64)
        est -= est.mean(axis=0)
        target = ref*(np.sum(est*ref,axis=0)/np.sum(ref**2,axis=0))
        scores = 10*np.log10(np.sum(target**2,axis=0)/np.sum((est-target)**2,axis=0))
        results[count] = dict(active_codebooks=count,si_sdr_lr_db=scores.tolist(),mean_db=scores.mean())

def matched(keys):
    parts = []
    for k in keys:
        a = clips[k]
        parts.extend([np.zeros((sr//2,2)),a*(.1/np.sqrt(np.mean(a*a)))])
    mix = np.concatenate(parts[1:])
    return mix*min(1,.97/np.max(abs(mix)))

previous, rate = sf.read(root/"posthoc.wav")
assert rate == sr and np.max(abs(previous-matched(["input","9"]))) < 2e-7
audio = matched(["input","9","5","3"])
sf.write(root/"dac_9_5_3.wav",audio,sr,subtype="PCM_24")
exported, rate = sf.read(root/"dac_9_5_3.wav")
assert rate==sr and np.max(abs(exported-audio))<2e-7
(root/"codebook_results.json").write_text(json.dumps(results,indent=2))
print(results)
