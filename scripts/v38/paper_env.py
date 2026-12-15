"""Offline build locations and write guards. No Kaggle client or profile imports."""
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args],text=True).strip()


COMMON = Path(git('rev-parse','--path-format=absolute','--git-common-dir')).resolve()
PAPER = COMMON/'v38/paper'


def check():
    if (COMMON.parent/'STOP').is_file() or (ROOT/'STOP').is_file():
        raise RuntimeError('STOP')
    if min(shutil.disk_usage(p).free for p in (COMMON,ROOT)) < 50_000_000_000:
        raise RuntimeError('Insufficient free disk space')
    if Path.cwd().resolve()!=ROOT or Path(git('rev-parse','--show-toplevel')).resolve()!=ROOT:
        raise RuntimeError('Run at the repository root')
    if git('rev-parse','--abbrev-ref','HEAD')!='codex/v5-plan':
        raise RuntimeError('Expected codex/v5-plan')
    if PAPER.resolve()!=PAPER or (PAPER/'tex').resolve()!=PAPER/'tex':
        raise RuntimeError('Unexpected symlink in TeX cache')
