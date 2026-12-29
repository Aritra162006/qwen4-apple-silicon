import json,zipfile,re
from pathlib import Path
D=Path(__file__).parent
rows=lambda n:list(map(json.loads,(D/n).read_text().splitlines()))
bad=[x for x in rows('monitor.jsonl') if x['stats'][0]!=1]
(D/'failures.json').write_text(json.dumps(bad,indent=2))
docs=sorted(p for p in D.glob('[0-9][0-9]-*.md'))
assert len(docs)==17
(D/'MASTER-AUDIT.md').write_text('# Local Qwen4 audit\n\n32K measured 8.38 t/s. 64K and endurance stopped under pressure. Production unchanged. [Handoff](HANDOFF.md) · [Runs](matrix.md) · [Checkpoint](AUDIT-STATE.md)\n\n'+'\n'.join('- ['+p.stem.replace('-',' ').title()+']('+p.name+')' for p in docs)+'\n')
files=[p for p in D.iterdir() if p.is_file() and (p.suffix in ('.md','.json','.jsonl','.py','.patch','.c','.txt')) and p.name not in ['pack.py','extend.py','sample-local.txt']]
with zipfile.ZipFile(D/'Qwen4-audit.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in files:
  s=p.read_text()
  assert not re.search('/Users/|BEGIN PRIVATE KEY|sk-[a-zA-Z0-9]{20,}',s,re.I),p
  if p.suffix=='.jsonl':rows(p.name)
  if p.suffix=='.json':json.loads(s)
  if p.suffix=='.py':compile(s,p.name,'exec')
  if p.suffix=='.md':
   for link in re.findall(r'\]\(([^)]+)\)',s):
    assert link.startswith('https://') or (D/link) in files,link
  z.write(p,p.name)
with zipfile.ZipFile(D/'Qwen4-audit.zip') as z:print(len(files),len(bad),len(rows('runs.jsonl')),z.testzip())
