"""Check technical invariants and recompute the gate decision from existing R28 receipts."""
import math
import re
from . import round28 as run
from .audit import require
from .audit26 import gate,interval_bounds,matched,validate_omissions
from .common import read
from .eligibility import evaluate,switch_record
from .screen_offline import preserve


def verify_result(data,cfg):
    require(data['version']==cfg['id']=='r28' and data['protocol']==run.PROOF
            and data['parent']==cfg['parent'] and data['stage']==cfg['stage']=='modulation_switch','identity')
    require(data['new_variants']==2 and (data['sources'],data['clips'],data['draws'],data['seed'])==
            (80,560,10000,42),'study size')
    technical=data['technical']
    require(data['passed'] is technical['passed'] is technical['constructed'] is True and
            technical['manifest']==cfg['extra_manifest'] and technical['weights']==cfg['weights']==data['weights'],
            'numerical sources')
    require(set(technical['conservation'])=={'pq','ssim','kl1000','guard'} and
            all(0<=x<=1e-9 for x in technical['conservation'].values()),'complement sum')
    require(set(technical['old_point_error'])=={'pq','ssim'} and
            all(0<=x<=cfg['tolerances'][k] for k,x in technical['old_point_error'].items()),'old estimates')
    candidate,reverse=run.POLICIES
    routes=data['routing']
    require(set(routes)==set(run.POLICIES) and cfg['alternatives']==[candidate],'decisions')
    for row in routes.values():
        require(re.fullmatch(r'[0-9a-f]{64}',row['mask']) and 0<=row['split_recordings']<=80 and
                0<=row['median_clips']<=560 and row['interval_clips']==560-row['median_clips'],'coverage')
    require(routes[candidate]['mask']!=routes[reverse]['mask'] and
            routes[candidate]['median_clips']==routes[reverse]['interval_clips'] and
            routes[candidate]['split_recordings']==routes[reverse]['split_recordings'],'complement')
    scores=data['systems']
    historical=read(run.RUN.parent/'r20/result.json')
    require(set(scores)==set(data['guards'])==set(data['gates'])==set(data['leave_source_out'])==
            {'X','A0','M0',*run.FIXED,*run.POLICIES},'roster')
    for role,point in scores.items():
        table=data['guards'][role]
        require(list(table)==cfg['guard_order'] and
                all([t['n'],t['sources']]==cfg['guard_support'][k] for k,t in table.items()),'guard support')
        gate(point,scores['A0'],data['gates'][role],table)
        validate_omissions(table,data['leave_source_out'][role])
        for key,item in table.items():
            interval_bounds(item['ci95'])
            require(set(item['leave_source_out'])<={str(i) for i in range(80)} and
                    item['violated'] is (item['eligible'] and item['guard']>.05),'group decision')
            if role in ('A0','M0',*run.FIXED):
                require(abs(item['guard']-historical['guards'][role][key]['guard'])<=cfg['tolerances']['guard'],
                        'historical ratio')
        if role in ('A0','M0',*run.FIXED):
            require(data['gates'][role]==historical['gates'][role],'frozen gate')
        if role!='X':
            require(math.isfinite(point['fad_clap']) and point['fad_clap']>=0,'pooled distance')
    expected={a+'_minus_'+b for a in run.POLICIES for b in ('A0','M0',*run.FIXED,reverse) if a!=b}
    require(set(data['paired_contrasts'])==expected,'contrasts')
    for name,group in data['paired_contrasts'].items():
        a,b=name.split('_minus_')
        require(set(group)=={'pq','ssim','kl1000','fad_clap'},'paired metrics')
        for key,metric in group.items():
            require(abs(metric['estimate']-(scores[a][key]-scores[b][key]))<=1e-10
                    and metric['valid_draws']==10000 and metric['omissions']==80,'orientation and coverage')
            require(math.isfinite(metric['omit_min']) and math.isfinite(metric['omit_max']) and
                    metric['omit_min']<=metric['omit_max'],'omission extrema')
            interval_bounds(metric['ci95'])
            if key=='fad_clap':
                interval_bounds(metric['paired_percentile_ci95'],False)
    for label,subset in [('historical_comparison',cfg['control_names'][:-1]),('fixed_comparison',run.FIXED),
                         ('m1_comparison',['M0','r0.25','r0.5','r0.75','r1'])]:
        require(set(data[label])==set(run.POLICIES),'panel members')
        for name,record in data[label].items():
            matched(record,subset)
            require(record['pq']==scores[name]['pq'],'matched target')
    require(set(data['matched'])=={candidate},'selection roster')
    main=data['matched'][candidate]['simple']
    old=data['historical_comparison'][candidate]
    matched(main,cfg['control_names'])
    require(main['pq']==scores[candidate]['pq'] and main['valid_draws']>=old['valid_draws'] and
            (old['estimate'] is None or (main['estimate'] is not None and main['estimate']<=old['estimate']+1e-9)),
            'nested panels')
    stress=data['projection']
    region=stress['region']
    require(stress['coordinates']==362 and math.isfinite(stress['critical']) and stress['critical']>0 and
            0<=stress['floored']<=stress['coordinates'] and 0<=stress['lp_error']<=1e-7,'secondary projection')
    for field,bound in [('possible','lower'),('guaranteed','upper')]:
        require(type(region[field]) is bool and (math.isfinite(region[bound]) if region[field] else region[bound] is None),
                'projected support')
    require(stress['positive'] is (region['guaranteed'] and region['lower']>0),'projected sign')
    if main['estimate'] is not None:
        require(region['possible'] and region['lower']<=main['estimate']+1e-9,'lower inclusion')
    if region['guaranteed']:
        require(main['estimate'] is not None and main['estimate']<=region['upper']+1e-9,'upper inclusion')
    return evaluate(run.NAME,cfg,switch_record(cfg,data,historical))


if __name__=='__main__':
    preserve(run,verify_result)
