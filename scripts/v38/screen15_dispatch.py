"""Prepare only deterministic synthetic array checks on one offline Kaggle CPU."""
import sys

from . import screen_offline as common
from .common import LOCAL as CACHE, ROOT, R
from .dispatch import encode, sha

NAME='screen15'
OWNER='gianghuongtruong'
PROOF='8150d01f7f41d9236b191b34c9e25a36ea99882395574d47e877e0eec8d463d5'
RUN=R.parent/NAME
LOCAL=CACHE.parent/NAME
SLUG='sc203-v38-screen15-r1'
REF=OWNER+'/'+SLUG
PKG=LOCAL/'packages'/SLUG
OUT=LOCAL/'collected'
PIN=LOCAL/'pins.json'
TICKET=LOCAL/'intent.json'
ACK=LOCAL/'ack.json'
CODE=('scripts/v38/covariance_gain.py','scripts/v38/screen15_worker.py')
PLANS=[[k,73] for k in ('silence','singleton','mono','antiphase','quadrature','one_channel',
                        'real_pair','nearly_mono','sparse','unchanged','constant','tonal','diffuse')]
PLANS += [['saturating',4],['wide',32768]]
INVALID=['shape','length','empty','real','complex','range','nan','infinite']


def dependency_files():
    files={'plans.json':encode(PLANS)}
    for path in CODE:
        files[path]=(ROOT/path).read_bytes()
        compile(files[path],path,'exec')
    return files


def definition():
    hashes={k:sha(v) for k,v in dependency_files().items()}
    return dict(id=NAME,stage='covariance_parity',split='constructed',seed=42,
                plans=PLANS,invalid=INVALID,payload=hashes,clean_manifest=hashes['plans.json'],
                hypothesis='A common power change can match the proposed band energy and preserve the initial trace-normalized complex stereo covariance before synthesis, without forcing constant gains on nondegenerate inputs.',
                method='Energy-weighted projection in centered coordinates by thin SVD at absolute cutoff 1e-10. Contract along the ray from the desired average power gain until all gains are inside +/-4 dB. Identity on silence. No claim of optimality after contraction.',
                reference='Independent uncentered real Hermitian entries, pivoted QR via gelsy at 1e-10 and 54 bisections for the scalar bound. Check reapplication in complex coordinates and the float32 amplitude cast.',
                tolerance=1e-8,cast_tolerance=1e-6,
                decision='All 15 constructed cases at tolerance for energy, unit covariance Frobenius discrepancy, reference, exchange, level, permutation, replay and silence. Check expected gains on degenerate cases and contraction 0.75 on the four-bin case. Diffuse, wide and saturating panels require range >1e-4 and correction >1e-6. All 8 malformed fixtures must be rejected. Any failure prevents use pending review.',
                scope='No recordings, datasets, old scores, models, closed splits, candidate, training, inverse synthesis or performance claims. No change to ongoing R23. No confirmation or selection.',
                compute=dict(owners=[OWNER],ref=REF,jobs=1,cpu_hours_max=1,gpu_hours_max=0,
                             private=True,internet=False,kernel_sources=[],dataset_sources=[]))


def verify_sources(spec):
    assert spec==dict(**definition(),registered_vn=spec['registered_vn'])


if __name__=='__main__':
    common.main(sys.modules[__name__])
