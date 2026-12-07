"""Filesystem/JS checks only; browser playback was blocked by the URL policy."""
from pathlib import Path
from datetime import datetime,timezone
import json,re,hashlib,subprocess,shutil
import soundfile as sf
R=Path('D:/SonicMaster_Reproducing');O=R/'artifacts/10_vrg_pilot';L=O/'listening_confirmation'
html=(L/'LISTEN.html').read_text(encoding='utf-8')
scripts=re.findall(r'<script>(.*?)</script>',html,flags=re.S);assert len(scripts)==1
match=re.search(r'const trials=(.*?);\s*const storageKey=',scripts[0],flags=re.S);assert match
trials=json.loads(match.group(1));assert len(trials)==12
verification=json.loads((L/'verification.json').read_text())
expected={Path(r['path']).name:r for r in verification['files']}
durations=[];paths=set()
for trial in trials:
    assert set(trial['paths'])=={'A','B','clean','input','vae'} and trial['hints']
    assert 'sonicmaster' not in trial['paths']['A'] and 'blend' not in trial['paths']['B']
    for path in trial['paths'].values():
        file=(L/path).resolve();file.relative_to(L.resolve())
        assert file.exists() and file.name in expected
        assert hashlib.sha256(file.read_bytes()).hexdigest()==expected[file.name]['sha256']
        info=sf.info(file);assert info.frames==expected[file.name]['frames'] and info.duration>29
        durations.append(info.duration);paths.add(file)
assert len(paths)==60 and len(set(durations))==1
js=L/'player_ui_checked.js';js.write_text(scripts[0],encoding='utf-8')
node=shutil.which('node');assert node
subprocess.run([node,'--check',str(js)],check=True)
result=dict(status='files_and_javascript_verified_browser_preview_blocked',
    recorded_utc=datetime.now(timezone.utc).isoformat(),WAVs=60,trials=12,all_local_audio_links_exist=True,
    all_export_hashes_rechecked=True,all_WAV_durations_seconds=durations[0],JS_syntax='passed',
    browser_UI_verified=False,browser_playback_verified=False,
    browser_limit='In-app browser security policy blocks file:// URLs; no alternate browser/HTTP workaround attempted.',
    listening_ratings='none; file validation is not a listening assessment')
(L/'file_qa.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
