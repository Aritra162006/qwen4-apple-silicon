import json,statistics as st,math
from pathlib import Path
def rows(f):return [json.loads(l) for l in Path(f+'.jsonl').read_text().splitlines()]
r=rows('results/blit')
for b in sorted(set(x['batch'] for x in r)):
 x=[y['ms'] for y in r if y['batch']==b]
 print(b,round(st.median(x),3),x)
m=rows('benchmarks/monitor')
runs=rows('benchmarks/runs')
with open('results/comparison.jsonl','w') as f:
 for c in rows('benchmarks/configs'):
  name=c['id']
  samples=[x for x in m if x['id']==name]
  u=next((x for x in runs if x['id']==name),None)
  if not samples:continue
  r=dict(build=c['build'],batch=c['batch'],id=name,pressure=max(x['stats'][0] for x in samples),swap=max(x['stats'][1] for x in samples)-samples[0]['stats'][1],footprint=max(x['counters'][0] for x in samples if x['counters'])/2**20,rss=max(int(x['ps'].split()[0]) for x in samples if x['ps'])/1024)
  if u:
   t=u['timings']
   baseline=next((x for x in runs if x['usage']['prompt_tokens']==u['usage']['prompt_tokens']),None)
   r.update(tps=u['tps'],ttft=u['ttft'],read=u['read_mib'],prefill=t['prompt_per_second'],same=u['output']==baseline['output'],recall=u['recall'],accepted=t.get('draft_n_accepted'),draft=t.get('draft_n'),p50=st.median(u['gaps']),p95=sorted(u['gaps'])[math.ceil(.95*len(u['gaps']))-1])
  print(json.dumps(r),file=f)
  print(r)
