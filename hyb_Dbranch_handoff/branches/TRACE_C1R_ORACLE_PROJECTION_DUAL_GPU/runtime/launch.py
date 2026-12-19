"""Fresh-process dependency preflight, two-GPU orchestration, CPU math and merge."""
import os,sys,json,subprocess,time,importlib,importlib.metadata as md
from pathlib import Path

def preflight(cfg):
    required={'numpy':'numpy','scipy':'scipy','soundfile':'soundfile','pandas':'pandas','torch':'torch'}
    if cfg.get('ENABLE_HF_BACKUP'):required['huggingface-hub']='huggingface_hub'
    missing=[]
    for pkg,mod in required.items():
        try:md.version(pkg)
        except md.PackageNotFoundError:missing.append(pkg)
    if 'torch' in missing:raise RuntimeError('Use Kaggle PyTorch image; do not automatically replace Torch/CUDA')
    if missing:
        if not cfg.get('AUTO_INSTALL_MISSING'):raise RuntimeError('Missing '+str(missing))
        subprocess.run([sys.executable,'-m','pip','install','--disable-pip-version-check','--retries','2','--timeout','30',*missing],check=True,timeout=600);importlib.invalidate_caches()
    for pkg,mod in required.items():importlib.import_module(mod);print('[IMPORT PASS]',mod,md.version(pkg),flush=True)
    if cfg.get('ENABLE_HF_BACKUP'):
        if not cfg.get('HF_REPO'):raise RuntimeError('Set a private HF dataset repository first')
        token=os.getenv('HF_CHECKPOINT_TOKEN')
        if not token:
            from kaggle_secrets import UserSecretsClient
            token=UserSecretsClient().get_secret('HF_CHECKPOINT_TOKEN')
        if not token:raise RuntimeError('Missing HF secret')
        from huggingface_hub import HfApi
        api=HfApi(token=token);api.create_repo(repo_id=cfg['HF_REPO'],repo_type='dataset',private=True,exist_ok=True)
        if not api.repo_info(repo_id=cfg['HF_REPO'],repo_type='dataset').private:raise RuntimeError('Private repository required')
    import numpy as np, torch,soundfile as sf
    from scipy.signal import resample_poly
    x=np.ones((2,800),np.float32);assert np.isfinite(resample_poly(x,1,1)).all() and torch.isfinite(torch.fft.rfft(torch.from_numpy(x))).all();assert hasattr(sf,'read');print('[PREFLIGHT PASS]',flush=True)
def query_gpu():
    try:return subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,name,utilization.gpu,memory.used,memory.total','--format=csv,noheader,nounits'],text=True,timeout=5).strip().splitlines()
    except Exception:return []
def main(cfg):
    preflight(cfg);import torch,pandas as pd
    import physics as p
    from common import write_json,read_json,atomic_csv,sha
    import trace_b2 as b
    torch.set_num_threads(int(cfg['CPU_THREADS']));work=Path(cfg['WORK_ROOT']);work.mkdir(parents=True,exist_ok=True)
    # CPU-only exact restricted operator canaries, in every run before real data.
    rows,math=p.math_audit();mathroot=work/'TRACE_C1R_A_MATH';mathroot.mkdir(exist_ok=True);atomic_csv(pd.DataFrame(rows),mathroot/'math_audit.csv');write_json(mathroot/'canaries.json',math);files={f.name:f for f in mathroot.iterdir() if f.is_file() and f.name!='manifest.json'};write_json(mathroot/'manifest.json',dict(schema=p.SCHEMA,files={k:sha(v) for k,v in files.items()},scope=math['scope']));files['manifest.json']=mathroot/'manifest.json';b.zip_atomic(work/'TRACE_C1R_A_MATH_reports.zip',files);print('[MATH AUDIT]',math,flush=True)
    if cfg['MODE']=='MATH':return
    if cfg['MODE']=='CPU_R64':
        import pilot
        pilot.cpu_audit(cfg)
        return
    synthetic=cfg['MODE']=='SYNTHETIC';assert cfg['MODE'] in ('PILOT','SYNTHETIC')
    if synthetic:devices=['',''];parallel=True
    else:
        count=torch.cuda.device_count();print('[VISIBLE CUDA]',count,flush=True)
        if count<2 and not (count==1 and cfg.get('ALLOW_SINGLE_GPU')):raise RuntimeError('Select GPU T4 x2; need 2 visible CUDA devices. Explicit ALLOW_SINGLE_GPU=True permits sequential fallback only.')
        visible=os.getenv('CUDA_VISIBLE_DEVICES','');tokens=[t.strip() for t in visible.split(',') if t.strip()] if visible else [str(i) for i in range(count)];assert len(tokens)>=count
        devices=[tokens[0],tokens[1] if count>=2 else tokens[0]];parallel=count>=2
    print('[EXECUTION]', 'parallel two isolated workers' if parallel else 'explicit sequential single-GPU fallback',devices,flush=True)
    import uuid
    control=work/('C1R_control_'+uuid.uuid4().hex[:10]);control.mkdir();cfg=dict(cfg,CONTROL_DIR=str(control));path=control/'config.json';write_json(path,cfg);runtime=Path(__file__).resolve().parent;start=time.monotonic();samples=[];processes=[];offsets={}
    def launch(slot):
        env=dict(os.environ,CUDA_VISIBLE_DEVICES=devices[slot],OMP_NUM_THREADS=str(cfg['CPU_THREADS']),OPENBLAS_NUM_THREADS=str(cfg['CPU_THREADS']),MKL_NUM_THREADS=str(cfg['CPU_THREADS']),PYTHONUNBUFFERED='1');log=control/f'worker_{slot}.log'
        with open(log,'w') as f:proc=subprocess.Popen([sys.executable,'-u',str(runtime/'pilot.py'),str(path),p.ARMS[slot],str(slot)],cwd=runtime,env=env,stdout=f,stderr=subprocess.STDOUT)
        processes.append((slot,proc,log));offsets[slot]=0
    def poll(group):
        while True:
            for slot,proc,log in group:
                with log.open() as f:
                    f.seek(offsets[slot]);tail=f.read();offsets[slot]=f.tell()
                    if tail:print(f'[GPU WORKER {slot}] '+tail,end='',flush=True)
            states=[q[1].poll() for q in group]
            if not synthetic:samples.append(dict(elapsed_sec=time.monotonic()-start,nvidia_smi=query_gpu()))
            if any(v not in (None,0) for v in states):raise RuntimeError('Worker failed; inspect log and retain snapshots: '+str([(q[0],q[1].poll(),str(q[2])) for q in group]))
            if all(v==0 for v in states):break
            time.sleep(2 if synthetic else 5)
    try:
        if parallel:launch(0);launch(1);poll(processes)
        else:
            for i in range(2):launch(i);poll([processes[-1]])
    except BaseException:
        for _,proc,_ in processes:
            if proc.poll() is None:proc.terminate()
        for _,proc,_ in processes:
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill()
        write_json(control/'telemetry_partial.json',samples);raise
    telemetry=dict(parallel_workers=parallel,physical_selection=devices,mode=cfg['MODE'],wall_seconds_this_attempt=time.monotonic()-start,samples=samples,allocated_gpu_seconds_estimate=None if synthetic else (2 if parallel else 1)*(time.monotonic()-start),note='Allocated wall estimate, not Kaggle quota accounting; nvidia-smi samples include physical GPUs visible to system. Resume attempts not summed.')
    write_json(control/'telemetry.json',telemetry);results=[read_json(control/f'worker_{i}_result.json') for i in range(2)]
    import pilot
    pilot.merge(cfg,results,telemetry)
if __name__=='__main__':main(json.loads(Path(sys.argv[1]).read_text()))
