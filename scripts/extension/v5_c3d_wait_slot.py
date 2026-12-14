
from time import sleep
from scripts.extension.v5_c3d_recover_kaggle import main
from scripts.extension.v5_c3d_collect_kaggle import RECOVERY,client
api=client()
active=("sc203-v5-c3d-r04-local100-v1","sc203-v5-c3d-r04-last280-v1")
print("Waiting for one GPU slot to run the remaining 38 clips.",flush=True)
while not (RECOVERY/"remaining_contract.json").is_file():
    states=[str(api.kernels_status(f"maitvng/{slug}").status).rsplit(".",1)[-1].upper() for slug in active]
    if all(state in {"RUNNING","QUEUED"} for state in states):
        sleep(40)
        continue
    try:
        main()
        break
    except RuntimeError as error:
        if "Maximum batch GPU session" not in str(error):
            raise
        sleep(45)
