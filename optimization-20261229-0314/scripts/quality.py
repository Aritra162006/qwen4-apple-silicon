import json,hashlib
def check(proc,folder,record,profile):
 import live,measure
 def ask(messages,limit):
  res=json.load(live.request(dict(model='qwen4',messages=messages,temperature=0,max_tokens=limit,cache_prompt=False,chat_template_kwargs={'enable_thinking':False})))
  return res['choices'][0]['message']['content'].strip()
 def save(d):
  record('quality.jsonl',dict(id=folder.name,**d))
 def js(task,fn,limit):
  answer=ask([dict(role='user',content=task)],limit)
  return answer,dict(tag=fn,sha256=hashlib.sha256(answer.encode()).hexdigest())
 live.coding(js,save,folder)
 save(dict(tag='tool',passed=measure.test(tool=True,process=proc,logfile=folder/'tool')))
 for name,question,expected in [
  ('python','What does Python print? print([i*i for i in range(6) if i%2])','[1, 9, 25]'),
  ('debug','Name the Python exception from an empty list accessed with xs[-1].','IndexError'),
  ('json','Return a minified JSON object with only the key ok and boolean true.','{"ok":true}'),
  ('reason','Only one valid execution order exists. B precedes D. A follows D. C precedes B. Concatenate letters in order.','CBDA'),
  ('turn','Which marker did I supply?','BR719'),
  ('marker','X275 '+('row nine '*320)+'Y933 '+('row three '*320)+'Z311. Return the three letter-number codes separated by spaces.','X275 Y933 Z311')]:
  msgs=[dict(role='user',content='Remember BR719'),dict(role='assistant',content='OK')] if name=='turn' else []
  ans=ask(msgs+[dict(role='user',content=question+' Answer only. No markdown.')],96)
  save(dict(tag=name,answer=ans,passed=ans==expected))
