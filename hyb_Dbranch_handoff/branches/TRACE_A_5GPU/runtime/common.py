"""Shared execution helpers for the SonicMaster A2 parallel suite."""
from pathlib import Path
import contextlib
import hashlib
import importlib
import importlib.metadata as metadata
import json
import math
import os
import platform
import shutil
import sys
import threading
import time
import traceback
import zipfile

SCHEMA = 'SonicMaster-A2P-v1'
SR = 44100
EPS = 1e-12


def plain(value):
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    if hasattr(value, 'tolist'):
        return plain(value.tolist())
    if hasattr(value, 'item'):
        return plain(value.item())
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, Path):
        return str(value)
    return value


def json_bytes(value):
    return json.dumps(plain(value), ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(json_bytes(value)).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(8 << 20), b''):
            h.update(block)
    return h.hexdigest()


def atomic_bytes(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Preserve immutable backup stat identity when publishing the same bytes on resume.
    if path.is_file() and path.stat().st_size == len(data):
        if path.read_bytes() == data:
            return
    temp = path.with_name(path.name + '.partial')
    with open(temp, 'wb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)


def write_json(path, value):
    atomic_bytes(path, json_bytes(value))


def read_json(path):
    return json.loads(Path(path).read_text())


def atomic_csv(frame, path):
    atomic_bytes(path, frame.to_csv(index=False).encode())


def runtime_versions():
    result = {'python': platform.python_version(), 'platform': platform.machine()}
    for name in ('numpy', 'scipy', 'pandas', 'soundfile', 'scikit-learn',
                 'torch', 'torchaudio', 'diffusers', 'transformers',
                 'huggingface_hub', 'pyloudnorm'):
        try:
            result[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            pass
    return result


def ensure_free(path, bytes_needed, reserve=1_500_000_000):
    free = shutil.disk_usage(path).free
    if free < int(bytes_needed) + reserve:
        raise RuntimeError(f'INSUFFICIENT_DISK: free={free/1e9:.2f} GB; '
                           f'next={bytes_needed/1e9:.2f} GB + reserve={reserve/1e9:.2f} GB. '
                           'Existing checkpoints are preserved.')


def fmt_time(seconds):
    if seconds is None:
        return 'đang đo'
    seconds = max(0, int(seconds))
    return f'{seconds//3600:02d}:{seconds%3600//60:02d}:{seconds%60:02d}'


class Progress:
    def __init__(self, out, label, total, backup=None):
        self.out, self.label, self.total = Path(out), label, total
        self.backup = backup
        self.started = time.monotonic()
        self.timings = []

    def show(self, done, resumed=0, case='', duration=None, status='RUNNING'):
        if duration is not None:
            self.timings.append(float(duration))
        # Recent completed new cases; restored cases do not inflate throughput.
        recent = self.timings[-20:]
        per_case = sum(recent)/len(recent) if recent else None
        eta = (self.total-done)*per_case if per_case is not None else None
        state = self.backup.state() if self.backup else {}
        obj = dict(stage=self.label, status=status, done=done, total=self.total,
                   resumed=resumed, newly_computed=len(self.timings), case=case,
                   elapsed_s=time.monotonic()-self.started, eta_compute_s=eta,
                   eta_note='Compute only; setup/final backup are shown separately.',
                   backup=state)
        write_json(self.out/'CURRENT_STATUS.json', obj)
        fill=int(20*done/max(1,self.total))
        bar='█'*fill+'░'*(20-fill)
        print(f'[{self.label}] {bar} {done}/{self.total} '
              f'({100*done/max(1,self.total):.1f}%) | resume={resumed} '
              f'| ETA tính={fmt_time(eta)} | {case}', flush=True)
        if self.backup:
            print('  Backup:', {k:state.get(k) for k in
                                  ('local','cloud','pending','queued','error')}, flush=True)
        return obj


@contextlib.contextmanager
def heartbeat(label, seconds=20):
    print('[STAGE]', label, flush=True)
    stop=threading.Event(); start=time.monotonic()
    def pulse():
        while not stop.wait(seconds):
            print(f'[RUNNING] {label} | {fmt_time(time.monotonic()-start)}',flush=True)
    thread=threading.Thread(target=pulse,daemon=True);thread.start()
    try:
        yield
    except BaseException:
        print('[STAGE ERROR]',label,flush=True)
        raise
    else:
        print('[STAGE DONE]',label,fmt_time(time.monotonic()-start),flush=True)
    finally:
        stop.set();thread.join(timeout=1)


def authorized_hf(config):
    from huggingface_hub import HfApi
    token=os.environ.get('HF_CHECKPOINT_TOKEN','').strip()
    if not token:
        try:
            from kaggle_secrets import UserSecretsClient
            token=(UserSecretsClient().get_secret('HF_CHECKPOINT_TOKEN') or '').strip()
        except Exception as ex:
            raise RuntimeError('Add and enable Kaggle Secret HF_CHECKPOINT_TOKEN '
                               '(write access to your private HF Dataset).') from ex
    if not token:
        raise RuntimeError('HF_CHECKPOINT_TOKEN is empty.')
    api=HfApi(token=token)
    user=api.whoami(token=token)
    owner=user.get('name')
    if not owner:
        raise RuntimeError('HF whoami did not return an account name.')
    repo=config.get('HF_REPO') or f'{owner}/sonicmaster-a2p-v1'
    api.create_repo(repo,repo_type='dataset',private=True,exist_ok=True,token=token)
    if not api.repo_info(repo,repo_type='dataset',token=token).private:
        raise RuntimeError('Choose a PRIVATE HF Dataset for checkpoints: '+repo)
    print('[HF AUTH] private dataset',repo,flush=True)
    from backup_engine import HFProvider
    return repo, HFProvider(repo,token,api=api)


def make_backup(out, identity, namespace, config):
    from backup_engine import AsyncBackup
    with heartbeat('HF authorization and checkpoint restore'):
        repo,provider=authorized_hf(config)
        backup=AsyncBackup(out,plain(identity),namespace,provider,
                           batch_units=int(config.get('HF_BATCH_UNITS',8)),
                           spacing_seconds=float(config.get('HF_SPACING_SECONDS',120)),
                           max_spool_bytes=int(config.get('MAX_BACKUP_SPOOL_GB',1.0)*1e9))
        try:
            if config.get('RESUME',True):
                backup.restore()
            backup.verify_roundtrip()
        except BaseException:
            try:
                backup.flush(timeout=10,close=True)
            except Exception:
                print('[BACKUP INIT FAILED] Close/restart kernel if a worker is still stopping.',flush=True)
            raise
        print('[HF WRITE + READBACK VERIFIED]',namespace,flush=True)
    return backup,repo


def record_failure(out, exc, backup=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    info={'status':'ERROR_PARTIAL','error_type':type(exc).__name__,
          'error':str(exc),'traceback':traceback.format_exc(),
          'meaning':'Notebook execution can finish so Kaggle saves outputs; benchmark is NOT complete.',
          'backup':backup.state() if backup else None}
    write_json(out/'ERROR_REPORT.json',info)
    write_json(out/'CURRENT_STATUS.json',info)
    print('\n[BENCHMARK ERROR — PARTIAL OUTPUTS PRESERVED]',type(exc).__name__,str(exc),flush=True)
    print('Read ERROR_REPORT.json. ERROR_PARTIAL is not a durable successful finish; '
          'any local COMPLETE marker must be checked against the final status.',flush=True)
    if backup:
        try:
            backup.flush(timeout=300,close=True)
        except Exception as ex:
            print('[BACKUP STILL INCOMPLETE]',type(ex).__name__,
                  'Preserve this Kaggle version/output before ending the session.',flush=True)
    return info


def inventory_files(out, relatives):
    return {str(r):{'bytes':(Path(out)/r).stat().st_size,'sha256':sha(Path(out)/r)}
            for r in relatives}


def checked_inventory_file(root, rel, inventory):
    rel=Path(rel)
    if rel.is_absolute() or '..' in rel.parts:
        raise RuntimeError('Unsafe inventory path.')
    path=Path(root)/rel; item=inventory.get(rel.as_posix())
    if not item or not path.is_file() or path.stat().st_size!=item['bytes'] or sha(path)!=item['sha256']:
        raise RuntimeError('Artifact missing/corrupt: '+str(path))
    return path


def export_small_zip(root, relatives, dest):
    root=Path(root);dest=Path(dest);temp=dest.with_suffix('.partial')
    with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
        for rel in relatives:
            path=root/rel
            if not path.is_file():raise FileNotFoundError(path)
            z.write(path,rel)
    with zipfile.ZipFile(temp) as z:
        if z.testzip():raise RuntimeError('ZIP CRC failed')
    os.replace(temp,dest)
