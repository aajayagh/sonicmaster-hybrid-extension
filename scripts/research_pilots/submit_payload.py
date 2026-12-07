from pathlib import Path
import argparse,json,datetime
import requests
p=argparse.ArgumentParser();p.add_argument('payload');p.add_argument('receipt');a=p.parse_args()
d=json.loads(Path(a.payload).read_text(encoding='utf-8'))
headers={'Authorization':'Bearer '+Path(r'C:\Users\ADMIN\.kaggle\access_token.txt').read_text().strip()}
r=requests.post('https://www.kaggle.com/api/v1/kernels/push',headers=headers,json=d,timeout=90);r.raise_for_status();result=r.json()
Path(a.receipt).write_text(json.dumps(result,indent=2));print(json.dumps(result))
if result.get('error') or result.get('hasError'):raise RuntimeError('Kaggle submission rejected; see saved receipt')
