import re

with open('SonicMaster/index.html', 'r', encoding='utf-8') as f:
    text = f.read()

rows = re.findall(r'<tr>(.*?)</tr>', text, re.DOTALL)
print(f'Total rows: {len(rows)}')
for i, r in enumerate(rows):
    prompt_m = re.search(r'<td[^>]*>(.*?)</td>', r, re.DOTALL)
    audio_m = re.findall(r'src=["\']\./samples/([^"\']+)["\']', r)
    if prompt_m and audio_m:
        p = prompt_m.group(1).strip()
        print(f"Row {i:2d}: prompt='{p}' | audio={audio_m}")
