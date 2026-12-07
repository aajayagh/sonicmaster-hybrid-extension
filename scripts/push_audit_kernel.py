import os
import sys

token_path = r"C:\Users\ADMIN\.kaggle\access_token.txt"
if os.path.exists(token_path):
    with open(token_path, "r", encoding="utf-8") as f:
        token = f.read().strip()
    os.environ["KAGGLE_API_TOKEN"] = token
    print("Loaded Kaggle API token from", token_path)
else:
    print("Warning: access_token.txt not found at", token_path)

from kaggle.api.kaggle_api_extended import KaggleApi
api = KaggleApi()
api.authenticate()
print("Authenticated successfully as:", api.get_config_value("username"))

notebook_dir = r"artifacts\04_pilot\audit_notebook"
print("Pushing kernel from:", notebook_dir)
api.kernels_push(notebook_dir)
print("Kernel pushed successfully to aajayagh/sonicmaster-04-pilot-audit!")
