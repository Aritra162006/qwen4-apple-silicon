from pathlib import Path
import json,statistics as st,math,re
D=Path(__file__).parent
def rows(name):return list(map(json.loads,(D/name).read_text().splitlines()))
def q(a):return st.median(a),sorted(a)[math.ceil(.95*len(a))-1]
mon=rows('monitor.jsonl')
table=['|Profile / trial|Prompt|New|Decode t/s|Fresh prefill t/s|TTFT s|SSE p50 / p95 ms|Read MiB/t|CPU ms/t|Footprint / RSS MiB|Pressure|Swap Δ MiB|Draft accepted|Recall|','|---|'+'---:|'*13]
for r in rows('runs.jsonl'):
 name=r['id'];m=[x for x in mon if x['id']==name];p=r['timings'];s=(D/name/'engine').read_text()
 draft=re.findall(r'draft acceptance = ([0-9.]+)',s)
 n=r['usage']['completion_tokens']-1
 a,b=q(r['gaps'])
 table.append('|%s / %d|%d|%d|%.2f|%.1f|%.2f|%.2f / %.2f|%.2f|%.1f|%.0f / %.0f|%d|%.1f|%s|%s|'%(name[6:-11],r['trial'],r['usage']['prompt_tokens'],n+1,r['tps'],p.get('prompt_per_second',0),r['ttft'],a,b,r['read_mib'],r['cpu_ms'],max(x['counters'][0] for x in m if x['counters'])/2**20,max(int(x['ps'].split()[0]) for x in m if x['ps'])/1024,max(x['stats'][0] for x in m),m[-1]['stats'][1]-m[0]['stats'][1],draft[r['trial']] if draft else '—',r['recall']))
 if 'QANS' not in s:continue
 s=re.sub(r"0\.41\.462\.627 I slot print_timing:.*?\n","",s)
 s=s.replace("12.03.178.263 I ","")
 s=re.sub(r"11\.53\.589\.900 I slot print_timing:.*?\n","",s)
 raw=[list(map(int,x.split()[1:])) for x in s.splitlines() if x.startswith('QANS ')]
 cycles=[x for x in raw if len(x)==18 and x[12]>0 and x[1]-x[0]>1000000]
 print(name,len(cycles),r['first'],raw[-1][1])
 if not cycles:continue
 totals=[sum(y) for y in zip(*cycles)]
 wall=1e3/r['tps']
 out=['## '+name,'','|Stage|Mean ms/t|Median*|P95*|Wall %†|Method / opportunity|','|---|---:|---:|---:|---:|---|']
 for i,label in [(-1,'Server cycle'),(11,'Pre decode'),(12,'Decode incl. speculative process'),(13,'Post decode'),(10,'Draft'),(14,'Speculative process'),(15,'Sample + accept (standard branch)'),(0,'Reader upload'),(1,'Aggregate pread'),(4,'Ready waits'),(5,'Async set host calls'),(6,'LRU plan'),(9,'Context synchronize')]:
  values=[(x[1]-x[0] if i==-1 else x[2+i])/1e6 for x in cycles]
  mean=sum(values)/n
  a,b=q([x*len(values)/n for x in values])
  out.append(f'|{label}|{mean:.4f}|{a:.4f}|{b:.4f}|{round(100*mean/wall,2) if i in (-1,11,12,13) else "nested"}|scope timer, see interpretation|')
 _,io,calls,size,_,_,_,hits,miss=totals[2:11]
 out+=['',f'{len(cycles)} cycles / {n} intervals. Hits {hits}, misses {miss}. {calls} preads, {size/2**20/n:.2f} requested/returned MiB per interval, mean pread {io/max(1,calls)/1e6:.3f} ms. Wall {wall:.3f} ms/token. Residual outside measured cycles {wall-sum(x[1]-x[0] for x in cycles)/1e6/n:.3f} ms/token.']
 (D/(name+'.md')).write_text('\n'.join(out))
 (D/(name+'.json')).write_text(json.dumps(cycles))
(D/'matrix.md').write_text('\n'.join(table))
