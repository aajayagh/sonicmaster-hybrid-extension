"""An immutable list of constructed checks. No recordings, IDs or previous measurements."""
from .common import ROOT
from .dispatch import encode

CODE = ('scripts/v38/frame_contrast.py', 'scripts/v38/screen12_worker.py')
PLANS = ['silence', 'singleton', 'uniform', 'collapsed', 'unchanged', 'large_shift',
         'two_bins', 'mixed', 'sparse', 'tonal', 'correlated', 'full_width']


def payload():
    files = {'plans.json': encode(PLANS)}
    for name in CODE:
        files[name] = (ROOT / name).read_bytes()
        compile(files[name], name, 'exec')
    return files
