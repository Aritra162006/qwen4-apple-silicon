from pathlib import Path
import json,hashlib,re
a=Path('../audit-20261229-0210')
with open('results/input.jsonl','w') as f:
 for p in sorted([*Path('..').glob('*.md'),*Path('../docs').glob('*.md'),*a.glob('*.md'),*a.glob('*.json*'),*a.glob('*.py'),a/'events.txt',a/'window.patch']):
  b=p.read_bytes()
  x=dict(file=p.name,sha256=hashlib.sha256(b).hexdigest(),lines=len(b.splitlines()))
  if p.suffix=='.jsonl':x['rows']=sum(bool(json.loads(l)) for l in b.splitlines())
  if p.suffix=='.json':x['type']=type(json.loads(b)).__name__
  if p.suffix=='.md':x['sections']=re.findall('^#.+',b.decode(),re.M)[:8]
  print(json.dumps(x),file=f)
with open('results/prefill.jsonl','w') as f:
 for k in (4,8,16,32):
  p=next(a.glob(f'speed-{k}-*prof*.json'))
  cycles=json.loads(p.read_text())
  raw=(p.with_suffix('')/'engine').read_text().split('QANS '+str(cycles[0][0]))[0]
  rows=[list(map(int,l.split()[1:])) for l in raw.splitlines() if re.fullmatch('QANS( [0-9]+){18}',l)]
  assert rows[0][14]==0
  rows=rows[1:]
  t=list(map(sum,zip(*rows)))
  print(json.dumps(dict(k=k,records=len(rows),bad=raw.count('QANS')-len(rows)-1,GiB=t[5]/2**30,calls=t[4],upload=t[2]/1e9,wait=t[6]/1e9,set=t[7]/1e9,residual=(t[2]-t[6]-t[7])/1e9)),file=f)
