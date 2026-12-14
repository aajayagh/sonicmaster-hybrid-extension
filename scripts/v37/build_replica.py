"""Package exactly one predeclared replica per stage after validating its training receipt."""
import json
import sys

from .build_pool import inspect
from .build_val import R,build
from .pool_contract import VAL_REPS, READER, digest, package_file
from .remote import CACHE, OWNER, check
from .verify_panel import load


def main(part):
    check()
    assert OWNER==READER and part in (1,2,11,12)
    slug=f'sc203-v37-seedeval{part}-r2'
    assert VAL_REPS[slug]==part
    protocol=load(R/'protocol_seed_execution.json')
    seed=protocol['replicates'][part%10-1]
    route=R/package_file(slug)
    assert not route.exists()
    folder=build('seedeval',part,2)
    assert folder.name==slug
    proof=dict(candidate=digest(R/'candidate.json'),protocol=digest(R/'protocol_seed_execution.json'),
               trained=digest(R/f'seed{seed}/receipt.json'),seed=seed,
               manifest_sha256=load(CACHE/'val560-transfer/verified.json')['manifest_sha256'],
               jobs={slug:inspect(folder)})
    if part<10:
        proof['render']=digest(R/f'seedeval{10+part}/seeds_manifest.json')
    with route.open('x') as f:
        json.dump(proof,f,indent=2)
    print('Prepared private, no-internet job',slug,'seed',seed)


if __name__=='__main__':
    main(int(sys.argv[1]))
