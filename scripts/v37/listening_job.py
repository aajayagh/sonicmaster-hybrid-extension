"""Package a development-only listening set from A1 cached floats. No model or test accesses."""
from scripts.v37.worker import *
from scripts.v37.export import gates,float_wave,envelope,ZipFile
from scripts.v37.listening import sample,build
from contextlib import ExitStack
def main():
    gates()
    subprocess.run([sys.executable,'-m','pip','install','-q','--disable-pip-version-check','pyloudnorm==0.1.1'],check=True)
    rows,ref,a0,_,_=verify()
    chosen=read(Path('candidate.json'))
    candidate=chosen['arm']
    k=chosen['kappa']
    source=0 if candidate in (M0,c3.LEARNED) else 1
    target={.5:'k05',1:'k1'}.get(k,candidate)
    prior=read(reference()/'spectral.json')
    measure=single('panel'+str(2 if k else source)+'/spectral.json')
    transformed=read(measure)
    entries=[dict(id=row['sample_id'],source_id=row['source_id'],tags=row['degradations'],
        ssim_delta=transformed[row['sample_id']][target]['ssim']-prior[row['sample_id']]['A0']['ssim']) for row in rows]
    selected={r['id'] for group,mode,r in sample(entries)}
    with ExitStack() as ctx:
        archives={i:ctx.enter_context(ZipFile(single(f'float{i}.zip'))) for i in [0,1]}
        records={i:read(single(f'parity{i}.json'))['records'] for i in [0,1]}
        for row,entry in zip(rows,entries,strict=True):
            sid=row['sample_id']
            if sid not in selected:continue
            x=ref/(sid+'_input.flac')
            s=a0/row['a0_path']
            _,aligned=read_pair(x,s,row['input_sha256'],row['a0_sha256'])
            y=float_wave(archives[source],records[source],candidate,sid)
            b=float_wave(archives[1],records[1],BASE,sid)
            path={'input':x,'A0':s,'base_ctf':TMP/'base_ctf'/(sid+'.flac'),'candidate':TMP/'candidate'/(sid+'.flac'),
                'clean':ref/(row['source_id']+'_clean.flac')}
            wave24(path['candidate'],envelope(y,aligned.T,k))
            wave24(path['base_ctf'],b)
            entry.update(paths={key:str(v) for key,v in path.items()},sha256={key:sha(v) for key,v in path.items()})
    packet=Path('packet.json')
    save(packet,dict(cohort='development',frozen_candidate=chosen,rows=entries))
    audit=build(packet,'SC203P01')
    save(OUT/'receipt.json',dict(cohort='development',selected=len(selected),candidate=chosen,
         submitted_ballots=0,audit=audit,build=read(Path('build.json')),no_external_distribution=True))
if __name__=='__main__':main()
