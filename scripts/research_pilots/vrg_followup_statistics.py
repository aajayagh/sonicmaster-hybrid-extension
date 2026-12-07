"""Post-observation diagnostics, without changing any locked pilot result."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,time
import numpy as np
R=Path('D:/SonicMaster_Reproducing');V=R/'artifacts/10_vrg_pilot';O=R/'artifacts/12_vrg_followup_checks'

def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,value):(O/name).write_text(json.dumps(value,indent=2,allow_nan=False),encoding='utf-8')
def ci(x):return np.quantile(x,[.025,.975]).tolist()

class WeightedFAD:
    def __init__(self,clean,output,source_indices):
        self.c=clean;self.b=output;self.src=source_indices
        self.k=len(output)//len(clean)
        assert all((source_indices==i).sum()==self.k for i in range(len(clean)))
        self.cross=clean@output.T
        self.cn=(clean*clean).sum(1);self.bn=(output*output).sum(1)
    def value(self,counts):
        wc=counts*self.k;wb=counts[self.src];n=wb.sum();assert n>1
        ma=wc@self.c/n;mb=wb@self.b/n
        centered=self.cross-(self.c@mb)[:,None]-(self.b@ma)[None,:]+ma@mb
        cross=centered*np.sqrt(wc[:,None]*wb[None,:])/(n-1)
        return float((ma-mb)@(ma-mb)+(wc@self.cn-n*(ma@ma)+wb@self.bn-n*(mb@mb))/(n-1)
                     -2*np.linalg.svd(cross,compute_uv=False).sum())
    def expanded(self,counts):
        c=np.repeat(self.c,counts*self.k,axis=0)
        b=np.repeat(self.b,counts[self.src],axis=0)
        # The order does not affect either Gaussian's moments or nuclear norm.
        ma=c.mean(0);mb=b.mean(0);aa=(c-ma)/np.sqrt(len(c)-1);bb=(b-mb)/np.sqrt(len(b)-1)
        return float((ma-mb)@(ma-mb)+(aa*aa).sum()+(bb*bb).sum()-2*np.linalg.svd(aa@bb.T,compute_uv=False).sum())

def main():
    started=time.monotonic();O.mkdir(exist_ok=True)
    fad_results=[];export=[];digests={}
    for partition in ['selection','confirmation']:
        P=V/(partition+'_fad');D=P/'download'/('vrg_'+partition+'_fad')
        verification=read(P/'verification.json');assert verification['status']=='complete_verified'
        assert verification['embeddings_sha256']==sha(D/'embeddings.npz')
        lock=read(P/'fad_lock.json');rows=read(D/'export_receipts.json')
        with np.load(D/'embeddings.npz') as z:emb={k:z[k] for k in z.files}
        lookup={(r['sample_id'],r['branch']):emb[r['embedding_key']] for r in rows}
        sources=sorted({r['source_id'] for r in lock['samples'].values()});q=len(sources)
        ix=np.random.default_rng(20261108).integers(0,q,size=(2000,q))
        counts=np.stack([np.bincount(a,minlength=q) for a in ix])
        for group in ['single','double_triple','all']:
            ids=sorted(s for s,r in lock['samples'].items() if group=='all' or (r['num_degradations']==1)==(group=='single'))
            src=np.array([sources.index(lock['samples'][s]['source_id']) for s in ids])
            clean=np.stack([lookup[(next(s for s in ids if lock['samples'][s]['source_id']==source),'clean')] for source in sources])
            assert all(np.array_equal(lookup[(s,'clean')],clean[j]) for s,j in zip(ids,src))
            models={b:WeightedFAD(clean,np.stack([lookup[(s,b)] for s in ids]),src) for b in ['sonicmaster','blend']}
            points={b:m.value(np.ones(q,dtype=int)) for b,m in models.items()}
            errors=[]
            for b,m in models.items():
                reference=next(r for r in verification['results'] if r['group']==group and r['branch']==b)
                assert abs(points[b]-reference['independent_stable_fad'])<1e-8
                errors.append(abs(m.value(counts[0])-m.expanded(counts[0])))
            assert max(errors)<1e-8
            deltas=np.array([models['blend'].value(c)-models['sonicmaster'].value(c) for c in counts])
            leave=[]
            for i,s in enumerate(sources):
                c=np.ones(q,dtype=int);c[i]=0
                leave.append(dict(omitted_source=s,delta=models['blend'].value(c)-models['sonicmaster'].value(c)))
            result=dict(partition=partition,group=group,sources=q,samples=len(ids),FAD=points,
                delta=points['blend']-points['sonicmaster'],CI95_source_bootstrap=ci(deltas),
                bootstrap_delta_median=float(np.median(deltas)),leave_one_source_out=leave,
                weighted_formula_max_error=max(errors),replicates=2000,seed=20261108)
            fad_results.append(result)
            print('FAD BOOTSTRAP',partition,group,result['delta'],result['CI95_source_bootstrap'],flush=True)
        A=V/(partition+'_analysis');file=A/('grid_scores.json' if partition=='selection' else 'scores.json')
        scores=read(file);by={(r['sample_id'],r['branch'],r['coefficient']):r for r in scores}
        source_rows=[]
        for source in sources:
            ids=sorted(s for s,r in lock['samples'].items() if r['source_id']==source);assert len(ids)==7
            raw=[];pcm=[];kl=[]
            for sid in ids:
                b=by[(sid,'blend',.1)];s=by[(sid,'sonicmaster',0)]
                raw.append(b['raw_ssim']-s['raw_ssim']);pcm.append(b['ssim']-s['ssim']);kl.append(b['kl_x1000']-s['kl_x1000'])
            source_rows.append(dict(source_id=source,delta_raw_ssim=float(np.mean(raw)),delta_pcm_ssim=float(np.mean(pcm)),
                export_effect_on_delta=float(np.mean(pcm)-np.mean(raw)),delta_kl_x1000=float(np.mean(kl))))
        sums={}
        for metric in ['delta_raw_ssim','delta_pcm_ssim','export_effect_on_delta','delta_kl_x1000']:
            a=np.array([r[metric] for r in source_rows]);sums[metric]=dict(mean=float(a.mean()),CI95=ci(a[ix].mean(1)),positive_sources=int((a>0).sum()))
        export.append(dict(partition=partition,sources=q,summary=sums,per_source=source_rows))
        digests[partition]=dict(embeddings_sha256=sha(D/'embeddings.npz'),fad_verification_sha256=sha(P/'verification.json'),scores_sha256=sha(file))
    save('statistics.json',dict(status='complete_verified',recorded_utc=datetime.now(timezone.utc).isoformat(),
        protocol_sha256=sha(O/'PROTOCOL.md'),code_sha256=sha(Path(__file__)),source_artifacts=digests,FAD=fad_results,export=export,
        interpretation='post-observation, fixed crops/embeddings; bootstrap only source composition; no retuning or decision replacement',seconds=time.monotonic()-started))
    print('FOLLOWUP STATISTICS COMPLETE',time.monotonic()-started,flush=True)
if __name__=='__main__':main()
