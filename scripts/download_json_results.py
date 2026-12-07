import os
import requests
import json

token = open(r'C:\Users\ADMIN\.kaggle\access_token.txt').read().strip()
os.environ['KAGGLE_API_TOKEN'] = token

from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi()
api.authenticate()
client = api.build_kaggle_client()
kac = client.kernels.kernels_api_client

from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest
req = ApiListKernelSessionOutputRequest()
req.user_name = "aajayagh"
req.kernel_slug = "sonicmaster-04-pilot-audit"
resp = kac.list_kernel_session_output(req)

out_dir = r"artifacts\04_pilot\audit_output"
os.makedirs(out_dir, exist_ok=True)

for f in resp.files:
    if f.file_name == "smoke_prompt_experiment_results.json":
        print("Downloading smoke_prompt_experiment_results.json...")
        r = requests.get(f.url, timeout=30)
        dest = os.path.join(out_dir, "smoke_prompt_experiment_results.json")
        with open(dest, "w", encoding="utf-8") as out_f:
            out_f.write(r.text)
        print("Saved to:", dest)
        print("Contents:")
        print(r.text)
