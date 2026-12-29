import live,json,tempfile,time,shutil
from pathlib import Path
def run(D,record,profile):
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp)
  for file in ['agent.py','budget.py','runtime.py','resources.py','local.yml','speed.py']:
   shutil.copyfile(file,root/file)
  tasks=[
   ('Which two Python modules define fit and import it? Return defining file first.', 'budget.py agent.py', [('budget.py','def fit('),('agent.py','from budget import fit')]),
   ('What port receives localmac requests and which port serves llama?','19371 19372',[('local.yml','baseURL'),('runtime.py','--host')]),
   ('What is the maximum traced LOCAL_CHECK step count?','5',[('agent.py','self.server.steps >')]),
   ('What is the minimum reserved margin subtracted from WINDOW and the minimum desired output floor in fit, in tokens?','128 256',[('budget.py','room =')]),
   ('Name the Python file that implements process counters and give the rusage version integer.','resources.py 2',[('resources.py','def counters'),('speed.py','from resources')]),
   ('Rename def counters to def audit_counters and update its import in speed.py using an alias to retain the old local name. Return just the two new lines separated by a newline.', 'def audit_counters(pid):\nfrom resources import audit_counters as counters',[('resources.py','def counters'),('speed.py','from resources')])]
  for task,expected,files in tasks:
   prompt=task+' Output only the answer, separated by single spaces unless specified. No Markdown.\n'
   for f,needle in files:
    s=(root/f).read_text();i=s.index(needle);prompt+=f+'\n'+s[max(0,i-65):i+240]+'\n'
   t=time.monotonic()
   out=json.load(live.request(dict(model='qwen4',messages=[dict(role='user',content=prompt)],temperature=0,max_tokens=90,cache_prompt=False,chat_template_kwargs={'enable_thinking':False})))
   answer=out['choices'][0]['message']['content'].strip()
   ok=answer==expected
   if ok and task.startswith('Rename'):
    for (f,needle),line in zip(files,answer.splitlines()):
     p=root/f;old=p.read_text();before=next(x for x in old.splitlines() if needle in x);new=old.replace(before,line,1);compile(new,f,'exec');p.write_text(new)
   record('project.jsonl',dict(profile=profile,task=task,correct=ok,seconds=time.monotonic()-t,usage=out['usage']))
