"""Read-only overview of committed R2 outcomes, including studies completed out of sequence."""
import json
from .eligibility import ROUNDS,require,trace
from .make_tables import DATA,SOURCES,committed,git

ORDER=('r20','r21','r23','r26','r28','r29','r31')
CURRENT_ORDER=ORDER+('r32',)
LOCAL_ORDER=CURRENT_ORDER+('r34',)
BALANCE_ORDER=LOCAL_ORDER+('r35',)
AGREEMENT_ORDER=BALANCE_ORDER+('r36',)
CANDIDATES=dict(r20='time20',r21='balance21',r23='shape23',r26='blend26',r28='rise28',r29='project29',r31='joint31',r32='common32',r34='lapped34',r35='share35',r36='agree36')


def classify(rows):
    """Use the declared priority. Missing measurements cannot be treated as a failed study."""
    require(tuple(rows) in (ORDER,CURRENT_ORDER,LOCAL_ORDER,BALANCE_ORDER,AGREEMENT_ORDER),'priority order')
    result=[]
    open_studies=[]
    for name,row in rows.items():
        require(type(row['complete']) is bool and type(row['review_record']) is bool,'record indicators')
        first=row['proposed']
        require(first in (None,CANDIDATES[name]),'unregistered proposal')
        if not row['complete']:
            require(first is None and row['failures'] is None,'partial result cannot select')
            outcome='pending'
        elif first is None:
            require(bool(row['failures']),'unexplained rejection')
            outcome='failed_checks'
        else:
            require(row['failures']==[],'contradictory gates')
            outcome='passed_checks'
        result.append(dict(study=name,candidate=CANDIDATES[name],status=outcome,
                           earlier_unresolved=list(open_studies),**row))
        if outcome!='failed_checks' or not row['review_record']:
            open_studies.append(name)
    return result


def overview():
    paths=set(git('ls-tree','-r','--name-only','HEAD','--',str(DATA),'docs/v38').decode().splitlines())
    for name in ROUNDS:
        if name=='r20':
            break
        require(trace(name)[1] is None,'earlier proposal requires review before this group')
    states={}
    order=CURRENT_ORDER if str(DATA/'r32/protocol.json') in paths else ORDER
    if str(DATA/'r34/protocol.json') in paths:
        order=LOCAL_ORDER
    if str(DATA/'r35/protocol.json') in paths:
        order=BALANCE_ORDER
    if str(DATA/'r36/protocol.json') in paths:
        order=AGREEMENT_ORDER
    for name in order:
        p=committed(name,'protocol')
        require(p['alternatives']==[CANDIDATES[name]],'candidate registration')
        readiness=[str(DATA/name/(f+'.json')) in paths for f in ('result','receipts')]
        require(all(readiness) or not any(readiness),'incomplete pair of Git artifacts')
        proposed=failures=None
        if all(readiness):
            reasons,proposed=trace(name)
            failures=reasons[CANDIDATES[name]]
        states[name]=dict(complete=all(readiness),review_record='docs/v38/SELF_REVIEW_'+name.upper()+'.md' in paths,
                          proposed=proposed,failures=failures,registration=SOURCES[name,'protocol'][1])
    return dict(head=git('rev-parse','HEAD').decode().strip(),rows=classify(states),
                scope='Git evidence only. Review file presence is not scientific approval. No automatic nomination or R3 access.')


if __name__=='__main__':
    print(json.dumps(overview(),indent=2))
