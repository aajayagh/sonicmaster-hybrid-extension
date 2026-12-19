"""Frozen C1 constants and panel plans; no model dependencies."""
SCHEMA='TRACE-C1-v1'
FAMILIES=('gain','spectral','echo','clip','dynamics','stereo','bandwidth','room')
JOBS={0:(31,()),1:(59,()),2:(83,()),3:(83,('echo','room')),4:(83,('clip','dynamics'))}
ARMS=('DIRECT','OPERATOR','DISTORTION','LRR')
EVAL=('COPY44',*ARMS,'LRR_NEUTRAL','LRR_PERMUTE')
PANEL_METHODS=(*EVAL,'LRR_DONOR','LRR_MISMATCH')
PAIRS_TRAIN=(('gain','spectral'),('echo','gain'),('clip','stereo'),('dynamics','spectral'),('bandwidth','gain'),('room','stereo'))
EDGES=(0,.015,.055,.15,.32,.60,1.00001); C=12; Z=36

def op_spec(f,p,q,seed=0,impl=0):return dict(family=f,p=float(p),q=float(q),seed=int(seed),impl=int(impl))

BASE={'gain':(-9,0),'spectral':(7,.22),'echo':(.30,.08),'clip':(.16,1.0),'dynamics':(2.5,.12),'stereo':(.50,0),'bandwidth':(.48,4),'room':(.45,.33)}
PARAM={'gain':(9,0),'spectral':(7,.78),'echo':(.30,.32),'clip':(.16,.55),'dynamics':(2.5,.30),'stereo':(.50,.25),'bandwidth':(.48,10),'room':(1.2,.33)}
SEVERE={'gain':(-27,0),'spectral':(18,.22),'echo':(.85,.08),'clip':(.035,1.0),'dynamics':(9,.12),'stereo':(0,0),'bandwidth':(.08,4),'room':(.45,.85)}
COMPOS=(('gain','spectral'),('echo','gain'),('spectral','stereo'),('clip','room'))
def operator_panel():
    specs=[dict(op_id='identity',regime='identity',family='identity',chain=[])]
    for i,f in enumerate(FAMILIES):
        seed=66130+i
        for regime,params in [('id',BASE[f]),('parameter',PARAM[f]),('severity',SEVERE[f])]+([('implementation',BASE[f])] if f not in ('gain','stereo') else []):
            specs.append(dict(op_id=f+'_'+regime,regime=regime,family=f,chain=[op_spec(f,*params,seed,int(regime=='implementation'))]))
    for i,fs in enumerate(COMPOS):
        chain=[op_spec(f,*BASE[f],66130+FAMILIES.index(f)) for f in fs];rg='seen_composition' if fs in PAIRS_TRAIN else 'novel_composition';specs.extend([dict(op_id=f'compose{i}_forward',regime=rg,family='+'.join(fs),chain=chain),dict(op_id=f'compose{i}_reverse',regime='reverse_order',family='+'.join(fs),chain=chain[::-1])])
    return specs

def panel_plan(keys,mode):
    specs=operator_panel()
    if mode=='SYNTHETIC':keys=keys[:2];specs=[s for s in specs if s['op_id'] in ('identity','gain_id','stereo_severity','echo_id','clip_id','compose2_forward','compose2_reverse')]
    return [dict(case_id='P_'+s['op_id']+'_'+k,track=k,**s,seed=90000+i*1009+j) for i,s in enumerate(specs) for j,k in enumerate(keys)]

