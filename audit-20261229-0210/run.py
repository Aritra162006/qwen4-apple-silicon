import sys,os,json,time,statistics as st,re,subprocess as sp
from pathlib import Path
sys.path.insert(0,'.')
D=Path(__file__).parent
from long_probe import sample as snap
def record(f,row):
 with open(D/f,'a') as out: print(json.dumps(row),file=out)
def test(proc,folder,profile):
 import live
 if profile.startswith('suite'):return
 k,t,c,w,rep=profile.split('-')[:5]
 if 'coding' in profile or 'soak' in profile:
  import addons
  return addons.qualify(proc,folder,D,record,profile)
 if rep=='repo':
  import project,measure
  project.run(D,record,profile)
  print("tool",measure.test(tool=True,process=proc,logfile=folder/"tool"),flush=True)
  return
 target=int(k)*1024
 labels=['AX21987','BZ73952','CT98472']
 start='Retain the three record codes in order.\n'
 end='\nStart with the three codes separated by spaces. Then give 100 numbered Python programming tips with code examples.'
 def prompt(n):
  return start+''.join(('Record code '+labels[[0,n//2,n-1].index(i)]+'.\n' if i in (0,n//2,n-1) else '')+f'Invoice {i} uses tax band {i%7}. def cost_{i}(qty): return qty * {i%83}\n{{"id":{i},"paid":{str(i%3==0).lower()}}}\n' for i in range(n))+end
 n=3
 if target:
  n=target//40
  for _ in range(6):
   size=len(json.load(live.request(dict(content=prompt(n)), '/tokenize'))['tokens'])
   if target<=size<target+180:break
   n+=round((target+80-size)*n/size)
 body=dict(model='qwen4',messages=[dict(role='user',content=prompt(n))],temperature=0,max_tokens=257,stream=True,stream_options={'include_usage':True},cache_prompt=False,chat_template_kwargs={'enable_thinking':False})
 for trial in range(2 if rep=='warm' else 1):
  wall=time.time_ns();a=snap(proc.pid);times=[];answer='';timings={};usage={}
  for line in live.request(body):
   if not line.startswith(b'data: ') or b'[DONE]' in line:continue
   obj=json.loads(line[6:])
   if obj.get('usage'): usage=obj['usage']
   if obj.get('timings'):timings=obj['timings']
   for item in obj.get('choices',[]):
    part=item['delta'].get('content') or ''
    if part:
     if not times:b=snap(proc.pid)
     times.append(time.monotonic_ns());answer+=part
  if not usage or not times:raise RuntimeError('Stream ended before usage. Check monitor and engine.')
  z=snap(proc.pid);count=usage['completion_tokens']-1
  gaps=[round((j-i)/1e6,3) for i,j in zip(times,times[1:])]
  row=dict(wall=wall,first=round(b[0]*1e9),last=round(z[0]*1e9),id=folder.name,trial=trial,usage=usage,ttft=b[0]-a[0],tps=count/(z[0]-b[0]),cpu_ms=(z[2]-b[2])/count,read_mib=(z[1]-b[1])/count,recall=answer.strip().startswith(' '.join(labels)),timings=timings)
  print(row,flush=True);record('runs.jsonl',dict(**row,gaps=gaps,output=answer))
  body['cache_prompt']=True
s=Path('speed.py').read_text()
s=s.replace('extra = profiles[profile]', '''k,t,c,w,rep=profile.split('-')[:5] if not profile.startswith("suite") else ("0","4","1024","4","suite")
        extra=["--moe-cache-mib",c,"-tb","4","--perf"] if c!="0" else ["-tb","4","--perf"]
        if w!="0": extra+=profiles["mtp"][:-1]+[w,"--spec-draft-p-min","0.65"]
        if int(k)>=16:
            (D/"kv").mkdir(exist_ok=True)
            extra+=["--kv-offload-dir",str((D/"kv").resolve())]
        if "small" in profile:extra+=["-b","128","-ub","64"]''').replace('Path("logs") / f"speed-', 'D / f"speed-').replace('if probe else "4",','if probe else t,').replace('if probe else "16384"', 'if probe else str((int(k)*1024+1024 if int(k) else 16384))').replace('if profile in ("buffered"', 'if "trace" in profile or profile in ("buffered"').replace('    proc = sp.Popen(','''    if rep in ("prof","off"):
        args[3]=str((D/"build/bin/llama-server").resolve())
        if rep=="prof":env["AUDIT_NS"]="1"
    if "micro" in profile:args[args.index("-c")+1]="4096"
    if "tiny" in profile:args[args.index("-c")+1]="8192"
    if "small" in profile:
        args=args[:-4]
        args[args.index("-b")+1]="128"
        args[args.index("-ub")+1]="64"
    if "verbose" in profile:args+=["-lv","4"]
    record("configs.jsonl",dict(rep=rep,id=folder.name,args=[Path(x).name if x.startswith("/") else x for x in args],trace="LLAMA_MOE_CACHE_TRACE" in env))
    proc = sp.Popen(''').replace('                ok = safe()', '''                ok = safe()
                record("monitor.jsonl",dict(id=folder.name,time=time.time(),stats=stats(),counters=sample,ps=sp.getoutput(f"ps -o rss=,%cpu= -p {proc.pid}")))''').replace('        def infer(','''        if not profile.startswith("suite"):
            return test(proc,folder,profile)
        def infer(''')
exec(compile(s,'speed.py','exec'))
