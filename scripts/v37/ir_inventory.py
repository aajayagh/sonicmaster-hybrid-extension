"""Check licensed IR archive contents before choosing any corruption implementation."""
from scripts.v37.external import RangeFile,OUT
import zipfile,requests,json,hashlib,io
from collections import Counter
from pathlib import Path
def main():
    summary={}
    for key,name,size,digest in [(13903412,'POLIPHONE.zip',25385529879,'49e576d241c57c0e4bcd6e6bf8fc0760'),
              (4116247,'DetmoldSRIR_v01.zip',985710535,'dce94799dbab211b72f537395b3b4e47')]:
        record=requests.get('https://zenodo.org/api/records/'+str(key),timeout=40).json()
        source,=[f for f in record['files'] if f['key']==name]
        assert source['size']==size and source['checksum']=='md5:'+digest and record['metadata']['license']['id']=='cc-by-4.0'
        info=summary[name]=dict(record=key,md5=digest,bytes=size,license='CC BY 4.0')
        try:
            handle=RangeFile(source['links']['self'],size)
            with zipfile.ZipFile(handle) as z:
                names=z.namelist()
                info.update(count=len(names),extensions=dict(Counter(Path(n).suffix.lower() for n in names)),
                    examples=[n for n in names if n.lower().endswith(('.npy','.wav','.sofa','.mat','.flac','.h5'))][:12],
                    impulse=[n for n in names if 'impulse' in n.lower() or '/ir' in n.lower()][:12])
        except Exception as e:info.update(error=type(e).__name__)
    (OUT/'audit.json').write_text(json.dumps(summary,indent=2))
if __name__=='__main__':main()
