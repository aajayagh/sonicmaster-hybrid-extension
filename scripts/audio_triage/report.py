"""Produce a self-contained local review page, plots, clips and auditable selection."""
import argparse
import csv
import hashlib
import html
import json
import os
import random
from collections import Counter
from pathlib import Path
from core import ROOT,OUT,CONFIG,load_audio,compare,technical,save,rms,db
import numpy as np
import soundfile as sf

REVIEW=ROOT/'outputs/audio_triage_7000_20261111'
LABELS={'clip_plateau':'Đỉnh sát full scale liên tiếp','gap_candidate':'Khoảng mất năng lượng',
        'essentia_click':'Click theo Essentia','negative_stereo_correlation':'Tương quan stereo âm',
        'level_change_candidate':'Thay đổi mức nhanh','spectral_regression':'Phổ xa clean hơn input',
        'transient_attenuation':'Đầu âm yếu hơn sau cân mức','excess_decay_energy':'Năng lượng đuôi dư',
        'pq_decline':'PQ cả file giảm','random_control':'Đối chứng ngẫu nhiên','known_listening':'Mẫu đã nghe'}

def load_results():
    inventory={r['sample_id']:r for r in json.loads((OUT/'inventory.json').read_text())}
    results={p.stem:json.loads(p.read_text()) for p in sorted((OUT/'samples').glob('*.json'))}
    return inventory,results

def candidates(row,result):
    events=result['events']+result['comparison']['events']
    # Raw cues remain in JSON. Selection requires stricter criteria, fixed before review.
    picked=[]
    for e in events:
        kind=e['kind']; value=e['value']
        if kind=='clip_plateau':
            ref=result['reference_technical']; inherited=max(ref[k]['clip_runs'] for k in ref)
            if result['technical']['clip_runs']<=inherited:continue
        elif kind=='essentia_click':
            if value<.15:continue
        elif kind=='level_change_candidate':continue
        elif kind=='negative_stereo_correlation':
            if e['end']-e['start']<.5:continue
        if kind in ['spectral_regression','transient_attenuation','excess_decay_energy']:
            align=result['comparison']['alignment']
            if align['confident'] and abs(align['estimated_lag_ms'])>20:continue
        picked.append(dict(e))
    pq_delta=row['pq']['sonicmaster']-row['pq']['input']
    if pq_delta<-.3:
        w=max(result['comparison']['windows'],key=lambda w:w['spectral_out_db'])
        picked.append({'kind':'pq_decline','start':w['start'],'end':w['end'],'value':-pq_delta,
                       'details':{'localization':'PQ is whole-file; region chosen by spectral distance, not local PQ'}})
    return picked

def choose(inventory,results,priority=24,controls=12):
    all_events={sid:candidates(inventory[sid],r) for sid,r in results.items()}
    pool={kind:[] for kind in LABELS}
    for sid,events in all_events.items():
        if inventory[sid]['partition']!='audit':continue
        for e in events:pool[e['kind']].append((sid,e))
    for k in pool:pool[k].sort(key=lambda x:x[1]['value'],reverse=True)
    chosen=[];sources=set();ids=set()
    kinds=['clip_plateau','gap_candidate','essentia_click','spectral_regression','transient_attenuation','excess_decay_energy','negative_stereo_correlation','pq_decline']
    while len(chosen)<priority:
        added=False
        for k in kinds:
            while pool[k] and inventory[pool[k][0][0]]['source_id'] in sources:pool[k].pop(0)
            if not pool[k]:continue
            sid,e=pool[k].pop(0);chosen.append({'sample_id':sid,'cohort':'priority','event':e})
            ids.add(sid);sources.add(inventory[sid]['source_id']);added=True
            if len(chosen)>=priority:break
        if not added:break
    # A random sample of unflagged audit sources, not an estimate of whole-population error prevalence.
    rng=random.Random(20261111)
    eligible={}
    for sid in sorted(results):
        source=inventory[sid]['source_id']
        if not all_events[sid] and inventory[sid]['partition']=='audit' and source not in sources:
            eligible.setdefault(source,[]).append(sid)
    for source in rng.sample(sorted(eligible),min(controls,len(eligible))):
        sid=rng.choice(eligible[source])
        length=results[sid]['comparison']['common_duration'];t=rng.uniform(3,max(3,length-3))
        chosen.append({'sample_id':sid,'cohort':'random_unflagged','event':{'kind':'random_control','start':t-.5,'end':t+.5,'value':0}})
        ids.add(sid);sources.add(inventory[sid]['source_id'])
        if sum(x['cohort']=='random_unflagged' for x in chosen)>=controls:break
    for sid in sorted(results):
        if inventory[sid]['known_listening'] and sid not in ids:
            r=results[sid]; ev=all_events[sid]
            if ev:e=max(ev,key=lambda e:e['value'])
            else:
                w=max(r['comparison']['windows'],key=lambda w:w['spectral_out_db'])
                e={'kind':'known_listening','start':w['start'],'end':w['end'],'value':0}
            chosen.append({'sample_id':sid,'cohort':'calibration_known','event':e})
    return chosen,all_events

def render_card(item,row,result,with_visqol):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    sid=item['sample_id'];audio={k:load_audio(row['assets'][k])[0] for k in ['clean','input','sonicmaster']}
    comparison,spectra=compare(audio['clean'],audio['input'],audio['sonicmaster'])
    duration=comparison['common_duration'];e=item['event'];center=(e['start']+e['end'])/2
    start=max(0,min(center-3,duration-6));end=min(duration,start+6)
    start_frame=round(start*44100)
    end_frame=min(round(duration*44100),start_frame+6*44100)
    start,end=start_frame/44100,end_frame/44100
    clip={k:y[start_frame:end_frame] for k,y in audio.items()}
    # Fixed RMS gain across the entire clip; same sample-peak headroom across all branches.
    gains={k:10**((-23-float(db(rms(y))))/20) for k,y in audio.items()}
    peak=max(float(np.max(np.abs(clip[k])))*gains[k] for k in clip)
    common_headroom=min(1,10**(-3/20)/max(peak,1e-9));gains={k:g*common_headroom for k,g in gains.items()}
    for k in clip:
        sf.write(REVIEW/'audio'/f'{sid}_{k}_raw.wav',clip[k],44100,subtype='PCM_16')
        sf.write(REVIEW/'audio'/f'{sid}_{k}_matched.wav',clip[k]*gains[k],44100,subtype='PCM_16')
    fig,axes=plt.subplots(6,1,figsize=(13,12),constrained_layout=True)
    colors={'clean':'#235789','input':'#aa6730','sonicmaster':'#bd3654'}
    for k in audio:
        env=technical(audio[k])[2];axes[0].plot(env['time'],env['rms_db'],label=k,color=colors[k],lw=.8)
    axes[0].axvspan(start,end,color='#edc973',alpha=.3);axes[0].set(ylabel='RMS dBFS',xlim=(0,duration),title=f'{sid} | Original timeline; selected {start:.2f}–{end:.2f} s')
    axes[0].legend(ncol=3,loc='lower left')
    ix=(spectra['time']>=start)&(spectra['time']<=end)
    for ax,k in zip(axes[1:4],['clean','input','sonicmaster']):
        mesh=ax.pcolormesh(spectra['time'][ix],spectra['freq'],spectra[k][:,ix],shading='nearest',cmap='magma',vmin=-90,vmax=-15)
        ax.set(yscale='log',ylabel=f'{k}\nHz',ylim=(43,20000));fig.colorbar(mesh,ax=ax,label='STFT band power dB',pad=.01)
    mesh=axes[4].pcolormesh(spectra['time'][ix],spectra['freq'],spectra['delta_output_matched'][:,ix],shading='nearest',cmap='RdBu_r',vmin=-15,vmax=15)
    axes[4].set(yscale='log',ylabel='Output − clean\nHz',ylim=(43,20000),title='Fixed RMS gain diagnostic; red = more energy, blue = less (not an audibility verdict)')
    fig.colorbar(mesh,ax=axes[4],label='Difference dB',pad=.01)
    for ax in axes[1:5]:
        ax.set_xlim(start,end)
        ax.axvline(center,color='#8de3e6',alpha=.8,lw=.9)
    zoom_start=max(0,center-.015);zoom_end=min(duration,center+.015)
    channel=e.get('channel') if e.get('channel') in (0,1) else 0
    for k in audio:
        a,b=round(zoom_start*44100),round(zoom_end*44100)
        axes[5].plot(np.arange(a,b)/44100,audio[k][a:b,channel],color=colors[k],label=k,lw=.8)
    axes[5].set(xlabel='Time in original output WAV (s)',ylabel=f'{["Left","Right"][channel]} amplitude',title='30 ms waveform around selected event, original timing')
    image=f'images/{sid}.png';fig.savefig(REVIEW/image,dpi=115);plt.close(fig)
    v=None
    if with_visqol:
        from perceptual import assess
        try:
            v=assess(row,start,end)
        except (ValueError, RuntimeError) as exc:
            v={'status':'failed','error':str(exc),'start':start,'end':end}
        if v.get('status')=='complete':
            fig,axs=plt.subplots(2,1,figsize=(11,5),constrained_layout=True)
            for ax,k in zip(axs,['input','sonicmaster']):
                data=v['values'][k];p=data['patches'];m=np.array([x['band_similarity'] for x in p]).T
                if m.size:
                    times=[(x['reference_start']+x['reference_end'])/2 for x in p]
                    mesh=ax.pcolormesh(times,data['frequency_hz'],m,shading='nearest',vmin=0,vmax=1,cmap='viridis')
                    ax.set(yscale='log',ylabel='Band center (Hz)',title=f'{k}: ViSQOL port MOS-LQO {data["moslqo"]:.3f}')
                    fig.colorbar(mesh,ax=ax,label='Patch similarity')
            axs[-1].set_xlabel('Time in clean WAV (s)')
            fig.savefig(REVIEW/'images'/f'{sid}_visqol.png',dpi=115);plt.close(fig)
    return {**item,'start':start,'end':end,'image':image,'gain_db':{k:float(db(g)) for k,g in gains.items()},
            'pq':row['pq'],'genre':row['genre'],'source_id':row['source_id'],
            'alignment':comparison['alignment'],'visqol':v,'hashes':result['hashes']}

def main():
    global REVIEW
    parser=argparse.ArgumentParser();parser.add_argument('--visqol',action='store_true');parser.add_argument('--preview',action='store_true');args=parser.parse_args()
    if not args.preview:
        REVIEW=REVIEW.with_name(REVIEW.name+'_final')
    for d in ['audio','images']: (REVIEW/d).mkdir(parents=True,exist_ok=True)
    inventory,results=load_results();chosen,events=choose(inventory,results,priority=8 if args.preview else 24,controls=4 if args.preview else 12)
    if not args.preview and set(inventory)!=set(results):
        raise ValueError('The final review requires a result for every inventory case')
    selection={'scanned':len(results),'expected':len(inventory),'seed':20261111,'selection':chosen,
               'protocol':'Round-robin top events by type; one audit source per card; random unflagged source controls; known listening sources calibration only.'}
    save(OUT/'selection.json',selection)
    manifest=ROOT/'artifacts/14_run7000/manifest7000.jsonl'
    metadata={r['sample_id']:r for r in map(json.loads,manifest.read_text(encoding='utf-8').splitlines())}
    cards=[]
    for item in chosen:
        sid=item['sample_id']
        card=render_card(item,inventory[sid],results[sid],args.visqol)
        meta=metadata[sid]
        tracking=meta['degradation_tracking']
        effects=[]
        for group,params in tracking.items():
            if params:
                label=f'{group} ({params[0]})'
                if params[0]=='volume':
                    label+=f' ×{params[1][0]:g} sau chuẩn hóa peak'
                effects.append(label)
        if meta.get('hidden_clipping',[False])[0]:
            effects.append(f"Clipping bổ sung ×{meta['hidden_clipping'][1]}")
        card.update(degradation_text='Input: '+', '.join(effects)+'.',degradation_tracking=tracking,prompt=meta['prompt'])
        cards.append(card)
        print('review',len(cards),'/',len(chosen),item['sample_id'],flush=True)
    save(REVIEW/'review_data.json',{'selection':selection,'cards':cards})
    template=(Path(__file__).parent/'review_template.html').read_text(encoding='utf-8')
    payload=json.dumps({'scanned':len(results),'expected':7000,'cards':cards},ensure_ascii=False).replace('</','<\\/')
    (REVIEW/'index.html').write_text(template.replace('__DATA__',payload),encoding='utf-8')
    with (OUT/'events.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=['sample_id','source_id','partition','kind','start','end','value']);w.writeheader()
        for sid,es in events.items():
            for e in es:w.writerow({'sample_id':sid,'source_id':inventory[sid]['source_id'],'partition':inventory[sid]['partition'],**{k:e[k] for k in ['kind','start','end','value']}})
    counts=Counter(e['kind'] for es in events.values() for e in es)
    save(OUT/'review_summary.json',{'scanned':len(results),'expected':7000,'cards':len(cards),'flagged_candidates':sum(bool(v) for v in events.values()),'review_path':str((REVIEW/'index.html').relative_to(ROOT)),
         'cohorts':dict(Counter(c['cohort'] for c in cards)),'event_counts':dict(counts),'listening_validation':'pending human annotations',
         'visqol_implementation':'third-party visqol-python 3.8.0' if args.visqol else 'not run',
         'visqol_status':dict(Counter((c['visqol'] or {}).get('status','not_run') for c in cards))})

if __name__=='__main__':main()
