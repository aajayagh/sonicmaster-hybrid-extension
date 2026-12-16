"""Preregister an isolated analysis/synthesis check, without any attached data."""
import sys

from . import screen_offline as common, screen15_dispatch as previous
from .common import LOCAL as CACHE, ROOT, R, digest, read
from .dispatch import encode, sha

NAME='screen16'
OWNER=previous.OWNER
PROOF='8c6ff8b83384b2c1740018de229ca0f164f9e63746da2c1631914d6779c5f1ba'
RUN=R.parent/NAME
LOCAL=CACHE.parent/NAME
SLUG='sc203-v38-screen16-r1'
REF=OWNER+'/'+SLUG
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'
CODE=('scripts/extension/v4_models.py','scripts/v38/covariance_gain.py',
      'scripts/v38/spatial_gain.py','scripts/v38/screen16_worker.py')
PLANS=[[k,44100] for k in ('silent','identity','left','mono','antiphase','delayed',
                           'moving','bursts','tones','noise','overload')]+[['wide',1320960]]
MODES=['free','constant','projected']


def dependency_files():
    files={'plans.json':encode(PLANS)}
    for path in CODE:
        files[path]=(ROOT/path).read_bytes()
        compile(files[path],path,'exec')
    return files


def definition():
    cfg=read(previous.RUN/'protocol.json')
    result=read(previous.RUN/'result.json')
    receipt=read(previous.RUN/'receipt.json')
    assert receipt['proof']['payload']==digest(previous.RUN/'result.json')
    assert result['passed'] and result['protocol']==previous.PROOF==receipt['proof']['protocol']==digest(previous.RUN/'protocol.json')
    hashes={k:sha(v) for k,v in dependency_files().items()}
    assert cfg['payload'][CODE[1]]==hashes[CODE[1]]
    return dict(id=NAME,stage='stereo_roundtrip',split='constructed',seed=42,plans=PLANS,modes=MODES,
                parent={k:digest(previous.RUN/(k+'.json')) for k in ('protocol','receipt','result')},
                payload=hashes,clean_manifest=hashes['plans.json'],pre=1e-6,wave=1e-5,pcm=2.**-22,
                hypothesis='The projected allocation preserves the initial complex covariance in every band before inversion. Overlap, rescaling and export can change it. Measure these changes separately.',
                design='Synthetic signals only. Use the existing 2048-point stereo transform with hop 512 and 24 fixed bands. A deterministic bounded +/-3.9 dB proposal, its power-weighted band mean and its projection share the requested band energies. Restore RMS and perform clipped PCM24 FLAC export in memory.',
                decision='Require all 36 cells. Relative band power error <=1e-6, absolute gain <=4+1e-6 dB. Maximum normalized covariance discrepancy <=1e-6 for constant and projected coefficients. Swap and identity waveform errors <=1e-5. PCM error from clipped float <=2^-22. Silence stays silent. Forced overload must clip in each mode. Hold on failure. Record weighted distances after inversion and after export for all modes without a performance test or choosing a mode.',
                scope='No recordings, real scores, trained model, deployment rule, confirmation or candidate. No effect on R23. The old transform module is used for its operators only. Discard synthetic samples after each in-memory check.',
                compute=dict(owners=[OWNER],ref=REF,jobs=1,cpu_hours_max=1,gpu_hours_max=0,
                             private=True,internet=False,kernel_sources=[],dataset_sources=[]))


def verify_sources(spec):
    assert spec==dict(**definition(),registered_vn=spec['registered_vn'])


if __name__=='__main__':
    common.main(sys.modules[__name__])
