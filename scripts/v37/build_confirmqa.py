"""Make one private CPU-only integration check. No datasets or external access."""
from .build_recovery import stats
from .package import pack
from scripts.extension.v5_c3_jobs import MODELS


def main():
    files=[*MODELS,'scripts/v36/inference.py','scripts/v36/summarize_scores.py']
    files+=['scripts/extension/'+k+'.py' for k in ('v5_c3_jobs','v5_c3_validation','v5_b6_jobs')]
    files+=['scripts/v37/'+k+'.py' for k in ('worker','summary','export','paired','transfer','confirm','roster','independent','confirmqa')]
    pack('sc203-v37-confirmqa-r1','scripts.v37.confirmqa',files,
         {**stats(),'A1.json':b'{}','env.json':b'{}','build.json':b'{}'})


if __name__=='__main__':
    main()
