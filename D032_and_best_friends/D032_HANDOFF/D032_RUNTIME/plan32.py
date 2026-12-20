from plan31 import *
STEPS=3000
LR=2e-4
WARM_SHA='5371601132cc1586cea1fa59f56dcd428d8e2b179b92b257d9ca6c9e0009c186'
def schedule(fit,teacher_ids,steps=STEPS):
    # Same fixed quota and crop geometry for all five arms, exactly 1 teacher-cohort slot
    # per global 4-item step (other slots may also sample the cohort).
    from plan31 import sampler
    rng=np.random.default_rng(seed('D032','quota'))
    ids=set(teacher_ids)
    pools={k:[i for i,r in enumerate(fit) if r['cache_id'] in ids and r['kind']==k] for k in PAPER19+['mixed3','clean']}
    assert sum(map(len,pools.values()))==300
    for si,items in enumerate(sampler(fit,steps)):
        k=list(pools)[si%len(pools)]
        items[si%4]=(int(rng.choice(pools[k])),SR*int(rng.integers(3,6)))
        yield [(i,SR*max(3,min(5,round(c/SR)))) for i,c in items]
