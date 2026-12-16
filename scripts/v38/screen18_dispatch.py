"""Register one offline phase check. Bind the previous synthetic inputs byte for byte."""
import sys

from . import screen_offline as common, screen16_dispatch as prior
from .common import LOCAL as CACHE, ROOT, R, digest, read
from .dispatch import encode, sha


NAME = 'screen18'
OWNER = prior.OWNER
PROOF = '465298583424ed826b6c1404dcee2cf571934ba14b23da7ce588fb930fe7cbc8'
RUN = R.parent/NAME
LOCAL = CACHE.parent/NAME
SLUG = 'sc203-v38-screen18-r1'
REF = OWNER+'/'+SLUG
PKG = LOCAL/'packages'/SLUG
OUT = LOCAL/'collected'
PIN = LOCAL/'pins.json'
TICKET = LOCAL/'intent.json'
ACK = LOCAL/'ack.json'
CODE = prior.CODE + ('scripts/v38/phase_step.py', 'scripts/v38/screen18_worker.py')
PLANS = prior.PLANS
MODES = ['fixed', 'joint', 'mirror', 'independent']


def dependency_files():
    files = {'plans.json': encode(PLANS)}
    for path in CODE:
        files[path] = (ROOT/path).read_bytes()
        compile(files[path], path, 'exec')
    return files


def definition():
    earlier = read(prior.RUN/'protocol.json')
    result = read(prior.RUN/'result.json')
    receipt = read(prior.RUN/'receipt.json')
    parent = {k: digest(prior.RUN/(k+'.json')) for k in ('protocol', 'receipt', 'result')}
    assert receipt['proof']['payload'] == parent['result'] and result['passed'] is True
    assert prior.PROOF == parent['protocol'] == result['protocol'] == receipt['proof']['protocol']
    hashes = {k: sha(v) for k, v in dependency_files().items()}
    assert earlier['payload'] == {k: hashes[k] for k in ('plans.json', *prior.CODE)}
    assert earlier['plans'] == PLANS and earlier['seed'] == 42
    return dict(id=NAME, stage='shared_phase', split='constructed', seed=42, plans=PLANS, modes=MODES,
                parent=parent, payload=hashes, clean_manifest=hashes['plans.json'],
                pre=1.e-6, wave=1.e-5, pcm=2.**-22,
                hypothesis='Plain synthesis after reanalysis leaves the waveform unchanged. A shared unit phase minimizes stereo squared distance to the fixed replay under a common rotation and preserves the requested complex cross term before inversion.',
                design='Use the exact screen16 stereo fixtures and dB proposal on the left and right spectra. Analyze with periodic Hann, FFT 2048 and hop 512. Invert once, analyze once, then synthesize each of four outputs. No rotation, joint phase from the complex inner product, its conjugate, and separate phases. At zero correlation keep phase. Restore source RMS, clip, round trip FLAC PCM24 in memory. No iteration or learning.',
                tests='Check four exact probe vectors of five bins covering a quarter turn, cancellation, negative correlation, zero target and zero replay. For every cell check the objective by a separate real-coordinate formula. Use per-bin summed target and replay power as denominator for the objective and ordering. Use summed target power for the channel powers and complex cross term. Floor powers at 1e-30 and chord amplitude at 1e-15.',
                decision='Require all probes and all 48 cells. Normalized objective error, minima ordering error, power errors and mirror chord mismatch <= 1e-6. Same bound on cross terms except independent. Pure replay, fixed waveform, channel exchange and identity including silence <= 1e-5. PCM error vs clipped <= 2^-22. Silence unchanged, deliberate overload clips in every mode. Report post-inverse and decoded covariance drift relative to the target, waveform movement and residuals descriptively. No selection. Hold on failure.',
                scope='Technical only. No recording, data attachment, model, label, performance score, candidate, deployment, confirmation or change to existing experiments.',
                compute=dict(owners=[OWNER], ref=REF, jobs=1, cpu_hours_max=1, gpu_hours_max=0,
                             private=True, internet=False, kernel_sources=[], dataset_sources=[]))


def verify_sources(spec):
    assert spec == dict(**definition(), registered_vn=spec['registered_vn'])


if __name__ == '__main__':
    common.main(sys.modules[__name__])
