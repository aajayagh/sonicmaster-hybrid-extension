"""The smoke metric recipe, reusable without executing a scoring run on import."""
import os
for name in ['OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS']:
    os.environ[name] = '1'
from pathlib import Path
import hashlib
import importlib.util
import io
import numpy as np
import librosa
import soundfile as sf

ROOT = Path(r'D:\\SonicMaster_Reproducing')
GRID = [.1, .25, .5, .75, 1]
BRANCHES = [('input', None), ('vae', None), ('sonicmaster', 0)] + [
    (branch, k) for branch in ['blend', 'residual'] for k in GRID]
METRICS = ['ssim', 'raw_ssim', 'kl_x1000', 'out_of_range_fraction',
           'SDR_unaligned', 'SI_SDR_unaligned']
spec = importlib.util.spec_from_file_location('audit_helpers', ROOT/'artifacts/05_audit_v2/run_audit.py')
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
ctrl = helper.functions(ROOT/'artifacts/05_audit_v2/evaluate_control_multiple_degs_mass.py')
mel = helper.functions(ROOT/'artifacts/05_audit_v2/extract_kl_ssim_mass.py')

def pcm_bytes(y):
    f = io.BytesIO()
    sf.write(f, np.clip(y, -1, 1), 44100, format='WAV', subtype='PCM_16')
    return f.getvalue()

def logmel(y):
    z = librosa.feature.melspectrogram(y=y.mean(1).astype('float32'), sr=44100,
                                     n_fft=2048, hop_length=512, n_mels=128)
    return librosa.power_to_db(z, ref=np.max)

def flat(y):
    z = abs(librosa.stft(y.mean(1), n_fft=2048, hop_length=512))**2
    return float(librosa.feature.spectral_flatness(S=z, power=1).mean())

def variants(z):
    x, r, s = z['input'], z['vae'], z['sonicmaster']
    yield 'input', None, x
    yield 'vae', None, r
    yield 'sonicmaster', 0, s
    for a in GRID:
        yield 'blend', a, (1-a)*s+a*x
    for k in GRID:
        yield 'residual', k, s+k*(x-r)

def score_sample(rec, cache_path):
    with np.load(cache_path) as archive:
        z = {k:archive[k] for k in ['input', 'clean', 'vae', 'sonicmaster']}
    x, c = z['input'], z['clean']
    assert all(v.shape == c.shape and v.dtype == np.float32 and np.isfinite(v).all() for v in z.values())
    cm = logmel(c)
    assert abs(mel['compute_ssim'](cm, cm)-1) < 1e-7
    rows = []
    for branch, k, raw in variants(z):
        encoded = pcm_bytes(raw)
        y, sr = sf.read(io.BytesIO(encoded), always_2d=True)
        assert sr == 44100
        ym = logmel(y)
        values = ctrl['evaluate_sample'](c.mean(1), x.mean(1), y.mean(1),
                                        rec['degradations_specifics'], c, x, y)
        row = dict(sample_id=rec['id'], source_id=rec['source_id'], branch=branch, coefficient=k,
                   ssim=float(mel['compute_ssim'](cm, ym)),
                   kl_x1000=float(mel['compute_kl'](ym, cm)*1000),
                   raw_ssim=float(mel['compute_ssim'](cm, logmel(raw))),
                   raw_peak=float(abs(raw).max()),
                   out_of_range_fraction=float(np.mean(abs(raw)>1)),
                   common_frames=len(y), pcm_sha256=hashlib.sha256(encoded).hexdigest(), target_errors={})
        for attr, v in values.items():
            key = ('cosine_abs_error_after' if attr in ['mic', 'xband'] else
                   'msd_abs_error_after' if attr in ['small', 'big', 'mix', 'real'] else 'abs_error_after')
            row['target_errors'][attr] = float(v[key])*(1000 if attr == 'clip' else 1)
        if 'clip' in rec['degradations_specifics']:
            row['clip_power1_x1000'] = abs(flat(y)-flat(c))*1000
        row['SDR_unaligned'] = float(10*np.log10((np.sum(c.astype('float64')**2)+1e-20)/(np.sum((c-y)**2)+1e-20)))
        cz, yz = c-c.mean(0), y-y.mean(0)
        factor = np.sum(cz*yz)/(np.sum(cz*cz)+1e-20)
        target = factor*cz
        row['SI_SDR_unaligned'] = float(10*np.log10((np.sum(target*target)+1e-20)/(np.sum((yz-target)**2)+1e-20)))
        assert all(np.isfinite(row[q]) for q in METRICS)
        assert all(np.isfinite(v) for v in row['target_errors'].values())
        rows.append(row)
    assert [(r['branch'], r['coefficient']) for r in rows] == BRANCHES
    endpoint = next(r for r in rows if r['branch'] == 'blend' and r['coefficient'] == 1)
    for key in METRICS+['target_errors', 'pcm_sha256']:
        assert rows[0][key] == endpoint[key], ('blend endpoint', rec['id'], key)
    return rows
