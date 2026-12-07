import os
token = open(r'C:\Users\ADMIN\.kaggle\access_token.txt').read().strip()
os.environ['KAGGLE_API_TOKEN'] = token
from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi()
api.authenticate()

# Call list_kernel_session_output
from kagglesdk.kernels.types.kernels_api_service import ApiListKernelSessionOutputRequest
req = ApiListKernelSessionOutputRequest()
req.user_name = "aajayagh"
req.kernel_slug = "sonicmaster-04-pilot-audit"
import kaggle
resp = kaggle.kernels.kernels_api_client.list_kernel_session_output(req)
print("Files in kernel output:")
for f in resp.files:
    print(f"  {f.file_name} ({f.total_bytes:,} bytes)")
