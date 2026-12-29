import time,json,http.client,os,subprocess as sp
def qualify(proc,folder,D,record,profile):
 import live,measure
 from resources import counters
 def request(endpoint,data):
  start=time.monotonic_ns()
  reply=json.load(live.request(data,endpoint))
  return reply,(time.monotonic_ns()-start)/1e6
 def infer(prompt,fn,limit):
  body=dict(model='qwen4',messages=[dict(role='user',content=prompt)],temperature=0,max_tokens=limit,stream=True,stream_options={'include_usage':True},cache_prompt=False,chat_template_kwargs={'enable_thinking':False})
  templ,template_ms=request('/apply-template',body)
  count,tokenize_ms=request('/tokenize',dict(content=templ['prompt'],add_special=True,parse_special=True))
  t=time.monotonic();first=None;answer='';usage={};timings={}
  for line in live.request(body):
   if not line.startswith(b'data: ') or b'[DONE]' in line:continue
   d=json.loads(line[6:]);usage=d.get('usage') or usage;timings=d.get('timings') or timings
   for choice in d['choices']:
    part=choice['delta'].get('content') or ''
    if part and first is None:first=time.monotonic();base=counters(proc.pid)
    answer+=part
  end=time.monotonic()
  return answer,dict(tag=fn,template_ms=template_ms,tokenize_ms=tokenize_ms,count=len(count['tokens']),usage=usage,timings=timings,ttft=first-t,decode=end-first,read_mib=(counters(proc.pid)[1]-base[1])/2**20,n=usage['completion_tokens']-1)
 def save(data):record('suite.jsonl',dict(id=folder.name,**data))
 start=time.monotonic()
 while True:
  live.coding(infer,save,folder)
  ok=measure.test(tool=True,process=proc,logfile=folder/'tool')
  record('cycles.jsonl',dict(id=folder.name,elapsed=time.monotonic()-start,tool=ok,fd=sp.getoutput('lsof -nP -p %d | wc -l'%proc.pid)))
  if 'soak' not in profile or time.monotonic()-start>=900 or not ok:break
  time.sleep(15)
