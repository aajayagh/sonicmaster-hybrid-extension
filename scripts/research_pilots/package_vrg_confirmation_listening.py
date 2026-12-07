"""Twelve preselected listening trials; preserve exact scored PCM and keep identities separate."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,io
import numpy as np,soundfile as sf
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';A=O/'confirmation_analysis';L=O/'listening_confirmation'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(data):return hashlib.sha256(data).hexdigest()
def pcm(raw):
    b=io.BytesIO();sf.write(b,np.clip(raw,-1,1),44100,format='WAV',subtype='PCM_16');return b.getvalue()
def main():
    lock=read(O/'confirmation_cache/confirmation_lock.json')
    assert read(A/'cpu_verification.json')['status']=='passed'
    ids=lock['listening_sample_ids'];assert len(ids)==len(set(ids))==12
    records={r['id']:r for r in lock['records']};index=read(A/'cache_index.json')
    scores={(r['sample_id'],r['branch'],r['coefficient']):r for r in read(A/'scores.json')}
    L.mkdir(exist_ok=True);audio=L/'audio';audio.mkdir(exist_ok=True)
    mapping=[];trials=[];files=[]
    hints={'clarity':'độ rõ của tiếng nhạc','boom':'âm trầm','airy':'độ thoáng của dải cao',
        'bright':'độ sáng của màu âm','dark':'độ sáng/tối của màu âm','mud':'âm bị ù hoặc đục',
        'warm':'độ ấm của màu âm','vocal':'độ rõ và nổi bật của giọng hát',
        'mic':'cân bằng các dải tần','xband':'cân bằng các dải tần',
        'comp':'chênh lệch giữa tiếng nhẹ và mạnh','punch':'lực và độ rõ của tiếng gõ',
        'small':'tiếng vang','big':'tiếng vang','mix':'tiếng vang','real':'tiếng vang',
        'clip':'âm rè/vỡ khi tín hiệu quá lớn','volume':'âm lượng','stereo':'độ rộng trái–phải'}
    for n,sid in enumerate(ids,1):
        order=['sonicmaster','blend']
        if int(sha(('vrg-listen-order-v1:'+sid).encode())[-1],16)%2:order.reverse()
        paths={};rec=records[sid]
        with np.load(index[sid]['cache_path']) as z:
            data={b:z[b] for b in ['clean','input','vae','sonicmaster']}
            data['blend']=.9*z['sonicmaster']+.1*z['input']
            for label,branch in [('A',order[0]),('B',order[1]),('clean','clean'),('input','input'),('vae','vae')]:
                encoded=pcm(data[branch]);digest=sha(encoded)
                if branch!='clean':
                    coefficient={'sonicmaster':0,'blend':.1}.get(branch)
                    assert digest==scores[(sid,branch,coefficient)]['pcm_sha256']
                dest=audio/f'trial{n:02d}_{label}.wav'
                if dest.exists():assert sha(dest.read_bytes())==digest
                else:dest.write_bytes(encoded)
                info=sf.info(dest);assert info.frames==len(z['clean']) and info.samplerate==44100 and info.channels==2 and info.subtype=='PCM_16'
                paths[label]='audio/'+dest.name
                files.append(dict(trial=n,label=label,path=str(dest),sha256=digest,frames=info.frames))
        mapping.append(dict(trial=n,sample_id=sid,A=order[0],B=order[1],coefficient=.1))
        trials.append(dict(trial=n,sample_id=sid,prompt=rec['prompt'],attributes=rec['degradations_specifics'],
            hints=list(dict.fromkeys(hints[a] for a in rec['degradations_specifics'])),paths=paths))
    (L/'private_mapping.json').write_text(json.dumps(mapping,indent=2))
    text=r'''<!doctype html>
<html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nghe xác nhận — SonicMaster và bản trộn input</title>
<style>
body{font:17px/1.6 system-ui,sans-serif;margin:0;background:#f4f6fa;color:#182334}
main{max-width:1050px;margin:auto;padding:28px}h1{font-size:27px;line-height:1.3}
.intro,article{background:white;border:1px solid #d9dfeb;border-radius:12px;padding:22px;margin:20px 0}
.players{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
audio{width:100%;margin:8px 0}button{border:0;border-radius:7px;background:#245daf;color:white;padding:11px 16px;font-size:16px;cursor:pointer}
fieldset{border:1px solid #d9dfeb;border-radius:7px;margin:16px 0}label{display:inline-block;margin:6px 16px 6px 0}
textarea{width:97%;min-height:70px;font:inherit;padding:8px}small,.muted{color:#506078}
details{margin:14px 0}summary{cursor:pointer}select{font:inherit;padding:5px}
footer{position:sticky;bottom:0;background:#e9eff8;padding:12px;border:1px solid #d9dfeb;border-radius:8px}
@media(max-width:650px){.players{grid-template-columns:1fr}main{padding:14px}}
</style><main>
<h1>Nghe thử 12 mẫu A/B</h1>
<section class="intro">
<p><b>Mục đích:</b> xem bạn có nhận ra khác biệt giữa hai cách xử lý cùng một đoạn nhạc không. Không cần biết nhạc lý.</p>
<ol><li>Chọn mức âm lượng nghe vừa phải rồi giữ nguyên. Nghe A và B ở cùng một đoạn; nút chuyển sẽ giữ vị trí phát.</li>
<li>Chú ý giọng hát có mượt không, tiếng gõ có rõ không, âm ngân có tự nhiên không. “Không nhận ra” là câu trả lời hợp lệ.</li>
<li>Nếu chỉ thấy khác âm lượng hoặc không nghe rõ, ghi đúng điều đó. Không cần cố chọn bản tốt hơn.</li></ol>
<p>Bản sạch, input và VAE nằm trong phần tham chiếu. Các file dài bằng nhau, giữ mức âm lượng như khi đo; không tự cân bằng âm lượng từng file.</p>
<p class="muted">Đây là nghe thăm dò, chưa phải nghiên cứu MOS. Đáp án A/B được để riêng. Câu trả lời được giữ trong trình duyệt; bấm “Lưu nhận xét” để tải file JSON và gửi lại.</p>
</section><div id="trials"></div>
<footer><button id="export">Lưu nhận xét (JSON)</button> <span id="progress"></span></footer>
</main><script>
const trials=__TRIALS__;
const storageKey='vrg-confirm-listen-v1';
let responses={};try{responses=JSON.parse(localStorage.getItem(storageKey)||'{}')}catch(e){}
function update(){try{localStorage.setItem(storageKey,JSON.stringify(responses))}catch(e){}
document.getElementById('progress').textContent=Object.values(responses).filter(r=>r.preference).length+' / 12 mẫu có nhận xét ưu tiên';}
function player(path){const a=document.createElement('audio');a.controls=true;a.preload='metadata';a.src=path;
a.addEventListener('play',()=>document.querySelectorAll('audio').forEach(other=>{if(other!==a)other.pause()}));return a}
function radioGroup(trial,title,key,options){const f=document.createElement('fieldset'),legend=document.createElement('legend');legend.textContent=title;f.append(legend);
for(const [value,text] of options){const label=document.createElement('label'),input=document.createElement('input');input.type='radio';input.name=key+'_'+trial.trial;input.value=value;
input.checked=responses[trial.trial]?.[key]===value;input.addEventListener('change',()=>{responses[trial.trial]={...(responses[trial.trial]||{}),trial:trial.trial,sample_id:trial.sample_id,[key]:value};update()});
label.append(input,document.createTextNode(' '+text));f.append(label)}return f}
for(const t of trials){const card=document.createElement('article'),h=document.createElement('h2');h.textContent='Mẫu '+t.trial+' / 12';card.append(h);
const instruction=document.createElement('p');instruction.className='muted';instruction.textContent='Nội dung cần chú ý: '+t.hints.join('; ')+'.';card.append(instruction);
const grid=document.createElement('div');grid.className='players';const pair={};
for(const label of ['A','B']){const box=document.createElement('div'),heading=document.createElement('b');heading.textContent='Bản '+label;pair[label]=player(t.paths[label]);box.append(heading,pair[label]);grid.append(box)}card.append(grid);
const swap=document.createElement('button');swap.textContent='Chuyển A ↔ B tại cùng vị trí';
swap.onclick=()=>{const from=!pair.A.paused?pair.A:(!pair.B.paused?pair.B:(pair.A.currentTime>=pair.B.currentTime?pair.A:pair.B));const to=from===pair.A?pair.B:pair.A;to.currentTime=from.currentTime;to.volume=from.volume;from.pause();to.play().catch(()=>{})};card.append(swap);
const pause=document.createElement('button');pause.textContent='Tạm dừng';pause.style.marginLeft='8px';pause.onclick=()=>document.querySelectorAll('audio').forEach(a=>a.pause());card.append(pause);
const details=document.createElement('details'),summary=document.createElement('summary');summary.textContent='Mở tham chiếu: bản sạch / input / VAE';details.append(summary);
for(const [key,name] of [['clean','Bản sạch: mốc tham khảo'],['input','Input: âm thanh đã bị tác động'],['vae','VAE: chỉ qua bộ mã hóa/giải mã']]){const p=document.createElement('p');p.textContent=name;details.append(p,player(t.paths[key]))}card.append(details);
card.append(radioGroup(t,'Bạn thích bản nào hơn?','preference',[['A','A'],['B','B'],['no_preference','Không khác đáng kể'],['cannot_judge','Chưa đánh giá được']]));
card.append(radioGroup(t,'Chênh lệch âm lượng có cản trở việc so sánh không?','loudness_confound',[['no','Không'],['yes','Có'],['unsure','Không chắc']]));
card.append(radioGroup(t,'Mức chắc chắn của bạn','confidence',[['low','Thấp'],['medium','Vừa'],['high','Cao']]));
const note=document.createElement('textarea');note.placeholder='Nhận xét tự do: chỉ khác âm lượng, giọng bị vỡ, âm ngân mượt hơn, không nhận ra khác biệt…';note.value=responses[t.trial]?.note||'';
note.oninput=()=>{responses[t.trial]={...(responses[t.trial]||{}),trial:t.trial,sample_id:t.sample_id,note:note.value};update()};card.append(note);document.getElementById('trials').append(card)}
document.getElementById('export').onclick=()=>{const data={study:'vrg_confirmation_listening_v1',saved_at:new Date().toISOString(),responses:Object.values(responses)};
const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download='vrg_nhan_xet_nghe.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};update();
</script></html>'''
    html=text.replace('__TRIALS__',json.dumps(trials,ensure_ascii=False).replace('<','\\u003c'))
    assert '__TRIALS__' not in html
    (L/'LISTEN.html').write_text(html,encoding='utf-8')
    result=dict(status='ready_not_rated',recorded_utc=datetime.now(timezone.utc).isoformat(),trials=12,WAVs=60,
        selection='prelocked12 samples; no outcome-based choice',audio='exact scored PCM16 common prefix, no gain adjustment',
        confirmation_lock_sha256=sha((O/'confirmation_cache/confirmation_lock.json').read_bytes()),files=files)
    (L/'verification.json').write_text(json.dumps(result,indent=2))
    responses=L/'human_observations.json'
    if not responses.exists():responses.write_text(json.dumps(dict(status='pending',observations=[],note='No inherited joins feedback; no automatic ratings'),indent=2))
    print('LISTENING READY',str(L/'LISTEN.html'),'12 trials / 60 WAVs; no ratings')
if __name__=='__main__':main()
