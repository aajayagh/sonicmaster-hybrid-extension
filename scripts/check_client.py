import os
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
print(f"Total files: {len(resp.files)}")
for f in resp.files:
    print(f"  {f.file_name}")
