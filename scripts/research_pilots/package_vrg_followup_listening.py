"""Keep the same preselected trials/order, with only A/B level matched."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,re,io
import numpy as np,soundfile as sf
from vrg_followup_recipe import controlled,sha_bytes
R=Path('D:/SonicMaster_Reproducing');V=R/'artifacts/10_vrg_pilot';O=R/'artifacts/12_vrg_followup_checks';L=O/'listening_level'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def main():
    lock=read(O/'level_lock.json');index=read(V/'confirmation_analysis/cache_index.json')
    mapping=read(V/'listening_confirmation/private_mapping.json')
    L.mkdir(exist_ok=True);(L/'audio').mkdir(exist_ok=True);receipts=[]
    for m in mapping:
        sid=m['sample_id'];item=lock['samples'][sid]
        with np.load(index[sid]['cache_path']) as z:
            for label in ['A','B']:
                branch=m[label];_,pcm=controlled(z,branch,item['branches'][branch]['gain'])
                assert sha_bytes(pcm)==item['branches'][branch]['pcm_sha256']
                dest=L/'audio'/f'trial{m["trial"]:02d}_{label}.wav'
                if dest.exists():assert sha_bytes(dest.read_bytes())==sha_bytes(pcm)
                else:dest.write_bytes(pcm)
                info=sf.info(dest);assert info.frames==item['frames'] and info.channels==2 and info.samplerate==44100
                receipts.append(dict(trial=m['trial'],label=label,path=str(dest),sha256=sha_bytes(pcm),frames=info.frames))
    original=(V/'listening_confirmation/LISTEN.html').read_text(encoding='utf-8')
    text=original.replace('Nghe thử 12 mẫu A/B','Nghe bổ sung: 12 cặp A/B cùng âm lượng')
    text=text.replace('const storageKey=\'vrg-confirm-listen-v1\'','const storageKey=\'vrg-level-followup-listen-v1\'')
    text=text.replace("study:'vrg_confirmation_listening_v1'","study:'vrg_level_followup_listening_v1'")
    text=text.replace('vrg_nhan_xet_nghe.json','vrg_can_am_nhan_xet_nghe.json')
    text=text.replace('Các file dài bằng nhau, giữ mức âm lượng như khi đo; không tự cân bằng âm lượng từng file.',
        'Chỉ A và B đã được cân cùng loudness toàn đoạn bằng một gain cố định. Bản sạch/input/VAE là tham chiếu giữ mức gốc, không dùng chúng để so độ to với A/B. Cùng loudness toàn đoạn không bảo đảm mọi khoảnh khắc đều to bằng nhau.')
    text=text.replace('Đây là nghe thăm dò, chưa phải nghiên cứu MOS.',
        'Đây là bộ nghe bổ sung sau khi đã xem kết quả; cùng 12 mẫu và thứ tự A/B như bộ gốc. Không gộp phiếu hai bộ như người nghe độc lập. Chưa phải nghiên cứu MOS.')
    text=re.sub(r'"audio/(trial\d+_(?:clean|input|vae)\.wav)"',r'"../../10_vrg_pilot/listening_confirmation/audio/\1"',text)
    (L/'LISTEN.html').write_text(text,encoding='utf-8')
    for match in re.findall(r'"([^"\n]+\.wav)"',text):assert (L/match).resolve().is_file(),match
    script=text.split('<script>',1)[1].split('</script>',1)[0];(L/'player.js').write_text(script,encoding='utf-8')
    observations=L/'human_observations.json'
    if not observations.exists():observations.write_text(json.dumps(dict(status='pending',observations=[])),encoding='utf-8')
    qa=dict(status='files_verified_UI_not_verified',recorded_utc=datetime.now(timezone.utc).isoformat(),trials=12,new_WAVs=24,
        original_reference_links=36,files=receipts,level_lock_sha256=hashlib.sha256((O/'level_lock.json').read_bytes()).hexdigest(),
        browser_UI_verified=False,ratings='none',limitation='Tool browser file navigation previously blocked; no workaround')
    (L/'verification.json').write_text(json.dumps(qa,indent=2),encoding='utf-8')
    print('LEVEL LISTENING READY 12 trials /24 matched WAVs +36 original references',flush=True)
if __name__=='__main__':main()
