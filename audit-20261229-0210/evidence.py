from pathlib import Path
import json,hashlib,math,statistics as st,re,collections as co
D=Path(__file__).parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files=[*Path('.').glob('*.py'),*Path('.').glob('*.md'),*Path('docs').glob('*.md'),Path('local.yml'),Path('mac'),Path('runtime.path'),Path(Path('runtime.path').read_text().strip()),*Path('logs').glob('*.cpp')]
(D/'hashes.json').write_text(json.dumps({x.name:digest(x) for x in files},indent=1))
with (D/'historical.jsonl').open('w') as f:
 for p in sorted(Path('logs').glob('speed-*/results')):
  rows=list(map(json.loads,p.read_text().splitlines()))
  if len(rows)!=3:continue
  eng=(p.parent/'engine').read_text()
  print(json.dumps(dict(run=p.parent.name,mtp='creating MTP' in eng,drafts=re.findall('draft acceptance = ([0-9.]+)',eng),rows=[{k:r.get(k) for k in ('tag','ttft','n','decode','read_mib','passed','total')} for r in rows])),file=f)
with (D/'events.txt').open('w') as f:
 for i in (3384,3514):print('health',i,Path('logs/health').read_text().splitlines()[i-1],file=f)
 for name in ['context-32768','context-65536','kv-disk-64k','speed-1536-run','history-dcbf609b5c/initial-engine','history-a6a3001fb7/resume-engine','history-a13957f582/implementation','speed-cache512-1798485935/engine']:
  text=Path('logs',name).read_text()
  print(name,file=f)
  for line in text.splitlines():
   if re.search(r'eval time =|n_tokens = +(12589|4522),|Resource gate|^\{"step":|INVALID_REQUEST: 400|direct I/O,|Flash Attention over K/V rows not supported|flash_attn =|n_threads = 4 \(n_threads_batch|MTL0 (KV|RS|model|compute) buffer size|MTL0 MoE cache size',line) and len(line)<245 and '/'+'Users' not in line:print(line,file=f)
