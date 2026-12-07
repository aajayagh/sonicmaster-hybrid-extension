"""Exploratory ViSQOL Audio on a selected 10-second region, not benchmark scores.

Uses the third-party visqol-python 3.8.0 port, not Google's compiled implementation.
"""
import json
import numpy as np
from scipy.signal import resample_poly
from core import OUT,load_audio,rms,save

def assess(row,start,end):
    from visqol import VisqolApi
    data={k:load_audio(row['assets'][k])[0] for k in ['clean','input','sonicmaster']}
    duration=min(len(y)/44100 for y in data.values())
    center=(start+end)/2; a=max(0,min(center-5,duration-10));b=min(duration,a+10)
    key=f"{row['sample_id']}_{a:.3f}_{b:.3f}"
    path=OUT/'visqol'/f'{key}.json'
    if path.exists(): return json.loads(path.read_text())
    mono={k:resample_poly(y[round(a*44100):round(b*44100)].mean(axis=1),160,147).astype('float64') for k,y in data.items()}
    if any(rms(x)<1e-7 for x in mono.values()):
        result={'status':'skipped_near_silent_mono','start':a,'end':b}
    else:
        api=VisqolApi();api.create(mode='audio')
        result={'status':'complete','implementation':'visqol-python 3.8.0 (third-party port)',
                'start':a,'end':b,'sample_rate':48000,'channels':'mono downmix',
                'alignment':'ViSQOL internal alignment; patch times are metric coordinates, not exact defect timestamps',
                'values':{}}
        for branch in ['input','sonicmaster']:
            v=api.measure_from_arrays(mono['clean'],mono[branch],48000)
            result['values'][branch]={'moslqo':float(v.moslqo),'vnsim':float(v.vnsim),
                'frequency_hz':v.center_freq_bands.tolist(),
                'patches':[{'similarity':float(p.similarity),'band_similarity':p.freq_band_means.tolist(),
                    'reference_start':float(p.ref_patch_start_time)+a,'reference_end':float(p.ref_patch_end_time)+a,
                    'degraded_start':float(p.deg_patch_start_time)+a,'degraded_end':float(p.deg_patch_end_time)+a} for p in v.patch_sims]}
    result['hashes']={k:v['sha256'] for k,v in row['assets'].items()}
    save(path,result);return result

if __name__=='__main__':
    rows=json.loads((OUT/'inventory.json').read_text())
    row=next(r for r in rows if r['sample_id']=='1283374_deg2')
    result=assess(row,10,16)
    print(json.dumps({k:v for k,v in result.items() if k!='values'}))
    print({k:v['moslqo'] for k,v in result.get('values',{}).items()})
