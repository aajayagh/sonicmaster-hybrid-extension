import os
import requests
import json

token = open(r'C:\Users\ADMIN\.kaggle\access_token.txt').read().strip()
os.environ['KAGGLE_API_TOKEN'] = token

from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi()
api.authenticate()

client = api.build_kaggle_client()
from kagglesdk.kernels.services.kernels_api_service import ApiListKernelSessionOutputRequest, ApiListKernelSessionOutputResponse
req = ApiListKernelSessionOutputRequest()
req.user_name = "aajayagh"
req.kernel_slug = "sonicmaster-04-pilot-audit"

resp = client.call("kernels.KernelsApiService", "ListKernelSessionOutput", req, ApiListKernelSessionOutputResponse)

print(f"Total files in kernel output: {len(resp.files)}")
out_dir = r"artifacts\04_pilot\audit_output"
os.makedirs(out_dir, exist_ok=True)

for f in resp.files:
    fname = f.file_name
    furl = f.url
    fsize = f.total_bytes
    print(f"File: {fname} ({fsize:,} bytes)")
    
    # download file
    dest = os.path.join(out_dir, fname)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    
    # If already downloaded and size matches, skip
    if os.path.exists(dest) and os.path.getsize(dest) == fsize and fsize > 0:
        print(f"  Already downloaded, skipping.")
        continue
        
    print(f"  Downloading from {furl[:60]}... to {dest}")
    r = requests.get(furl, stream=True, timeout=60)
    with open(dest, "wb") as out_f:
        for chunk in r.iter_content(chunk_size=1024*1024):
            if chunk:
                out_f.write(chunk)
    print(f"  Saved ({os.path.getsize(dest):,} bytes).")

print("All files downloaded successfully!")
