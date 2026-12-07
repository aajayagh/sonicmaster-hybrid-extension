import os
import sys
import time

token_path = r"C:\Users\ADMIN\.kaggle\access_token.txt"
if os.path.exists(token_path):
    with open(token_path, "r", encoding="utf-8") as f:
        token = f.read().strip()
    os.environ["KAGGLE_API_TOKEN"] = token

from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi()
api.authenticate()

kernel = "aajayagh/sonicmaster-04-pilot-audit"
print(f"Monitoring kernel: {kernel}")

status_data = api.kernels_status(kernel)
status = getattr(status_data, "status", None)
if status is None:
    status = getattr(status_data, "kernel_session_status", None)
print(f"Current Status: {status}")
print("Attributes:", [a for a in dir(status_data) if not a.startswith('_')])
if hasattr(status_data, "failure_message") and status_data.failure_message:
    print("Failure Message:", status_data.failure_message)
