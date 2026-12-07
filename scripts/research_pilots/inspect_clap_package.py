from pathlib import Path
import requests,hashlib,json,zipfile
out=Path('D:/SonicMaster_Reproducing/artifacts/10_vrg_pilot/fad_preparation')
out.mkdir(exist_ok=True)
r=requests.get('https://pypi.org/pypi/laion-clap/1.1.7/json',timeout=30)
r.raise_for_status()
f=next(x for x in r.json()['urls'] if x['packagetype']=='bdist_wheel')
p=out/f['filename']
if not p.exists():
    r=requests.get(f['url'],timeout=45)
    r.raise_for_status()
    p.write_bytes(r.content)
assert hashlib.sha256(p.read_bytes()).hexdigest()==f['digests']['sha256']
(out/'package_lock.json').write_text(json.dumps({'wheel':f['filename'],'url':f['url'],'sha256':f['digests']['sha256']},indent=2))
with zipfile.ZipFile(p) as archive:
    for name in ['laion_clap/hook.py','laion_clap/training/data.py']:
        text=archive.read(name).decode()
        (out/Path(name).name).write_text(text,encoding='utf-8')
        print(name,len(text))
