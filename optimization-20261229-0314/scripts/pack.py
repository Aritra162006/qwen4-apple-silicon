from pathlib import Path
import csv,json,zipfile,re
columns='configuration,status,short_tps,8K_tps,16K_tps,32K_tps,64K_tps,32K_prefill,64K_prefill,32K_TTFT,64K_TTFT,peak_footprint_MiB,process_read_MiB_interval,lookup_hit_pct,correctness,stability,production_eligible,transfer_ms'.split(',')
with open('results/comparison.csv','w') as f:
 w=csv.writer(f);w.writerow(columns)
 def row(name,status,short='',micro='',quality='unknown',stability='untested',peak='',read=''):
  w.writerow([name,status,short,*(['']*8),peak,read,'',quality,stability,'no',micro])
 row('Historical baseline','MEASURED',5.81,quality='JS 11/11')
 row('Historical optimized','MEASURED',17.01,quality='JS 11/11')
 row('Historical single best','MEASURED',17.38)
 w.writerow(['Audit 512 MiB','MEASURED',9.43,9.76,8.69,8.38,'ABORTED',47.6,'',691.31,'',1924,141.28,26.2,'32K recall','64K pressure','no',''])
 row('B1 clean','MEASURED',7.66,128.11,'recall','single',1894,137.55)
 row('B3 v1','REJECTED',6.04,quality='failed')
 row('Reusable Metal buffers','MEASURED micro only',micro=92.68,quality='sample exact')
 row('Batched Metal transfers','MEASURED micro only',micro=84.41,quality='sample exact')
 for x in ['Completion-driven staging','Exact expert reuse','Contiguous expert reads']:row(x,'UNTESTED runtime')
 row('Request-aware caching','SIMULATED priors only')
 row('Lossless compression','REJECTED',quality='180 exact sample encodings')
 for x in ['Optimized speculative decoding','Optimized prefill']:row(x,'UNTESTED')
 row('B6 direct combined','ABORTED live',micro=54.03,quality='sample exact',stability='pressure 2')
with open('results/matrix.jsonl','w') as f:
 for l in open('results/m5_matrix.jsonl'):
  if l.startswith('{'):print(json.dumps(json.loads(l)),file=f)
with open('results/debug.jsonl','w') as f:
 for l in open('results/B6test.log'):
  if l.startswith('{'):print(json.dumps(json.loads(l)),file=f)
patterns=['*.md','reports/*.md','patches/B6.patch','patches/audit.diff','scripts/*.py','scripts/*.sh','tests/blit.cpp','tests/matched.cpp','tests/*.py','harness/*.py','harness/*.sb','harness/*.sh','harness/local.yml','experiments/*.jsonl','experiments/probe.py','benchmarks/*.jsonl','results/*.csv','results/layout.tsv','results/builds.txt','results/*.jsonl','results/protocol3.log']
skip={'join.py','metal.py','input.jsonl','m5_matrix.jsonl'}
with zipfile.ZipFile('Qwen4-evidence.zip','w',zipfile.ZIP_DEFLATED) as z:
 for glob in patterns:
  for p in sorted(Path('.').glob(glob)):
   if p.name in skip:continue
   data=p.read_bytes().replace(str(Path.home()).encode(),b'~')
   if p.suffix=='.jsonl':
    for l in data.splitlines():json.loads(l)
   assert not re.search(rb'Bearer [A-Za-z0-9_-]{12,}|sk-[A-Za-z0-9]{24,}|BEGIN [A-Z ]*PRIVATE KEY-----',data),p
   meta=zipfile.ZipInfo.from_file(p,str(p))
   z.writestr(meta,data,compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile('Qwen4-evidence.zip') as z:
 assert z.testzip() is None
 print(len(z.namelist()),Path('Qwen4-evidence.zip').stat().st_size)
