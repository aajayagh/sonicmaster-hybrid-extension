import os
import time

token = open(r'C:\Users\ADMIN\.kaggle\access_token.txt').read().strip()
os.environ['KAGGLE_API_TOKEN'] = token
from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi()
api.authenticate()

out_dir = r"artifacts\04_pilot\audit_output"
os.makedirs(out_dir, exist_ok=True)

for attempt in range(5):
    try:
        print(f"Attempt {attempt+1}: downloading kernel output...")
        api.kernels_output("aajayagh/sonicmaster-04-pilot-audit", path=out_dir)
        print("Downloaded audit kernel output to:", out_dir)
        break
    except Exception as e:
        print(f"Attempt {attempt+1} failed: {e}. Retrying in 5s...")
        time.sleep(5)
