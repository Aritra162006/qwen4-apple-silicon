"""Isolated checkpoint protocol. Single writer. Never reissue ambiguous tools."""
import os,tempfile,json,copy,sys,difflib
from pathlib import Path
D=Path(__file__).parent
def commit(p,state,interrupt=False):
 with tempfile.NamedTemporaryFile(dir=p.parent,delete=False,mode='w') as f:
  json.dump(state,f);f.flush();os.fsync(f.fileno())
 if interrupt:raise InterruptedError
 os.replace(f.name,p)
def resume(p,session):
 s=json.loads(p.read_text())
 if s['session']!=session:raise ValueError
 return s
def compact(p,s,reply,interrupt=False):
 if s['pending'] or not isinstance(reply,dict) or reply.get('session')!=s['session'] or not isinstance(reply.get('summary'),str) or not reply['summary'].strip() or len(reply['summary'])>2048:raise ValueError
 commit(p,dict(s,summary=reply['summary'],epoch=s['epoch']+1),interrupt)
def apply(p,s,key,fn):
 if key in s['done']:return s['done'][key]
 if s['pending']:raise ValueError
 commit(p,dict(s,pending=key))
 result=fn()
 commit(p,dict(s,done={**s['done'],key:result}))
 return result
def test():
 sys.path.insert(0,'.')
 src=Path('budget.py').read_text()
 fix=src.replace('measure=count):','measure=count, *, window=WINDOW):\n    if not 512 <= window <= WINDOW:\n        raise ValueError("Invalid window")')
 i=fix.index('    msgs =');fix=fix[:i]+fix[i:].replace('WINDOW','window')
 agent=Path('agent.py').read_text()
 changed=agent.replace('from budget import fit','from budget import fit, active_window').replace('high water mark"))','high water mark"), window=active_window())')
 fix+='''
def active_window():
    c = http.client.HTTPConnection("127.0.0.1", 19372, timeout=5)
    try:
        c.request("GET", "/props")
        r = c.getresponse()
        if r.status != 200:
            raise ValueError("Server context unavailable")
        return min(WINDOW, int(json.loads(r.read())["default_generation_settings"]["n_ctx"]))
    finally:
        c.close()
'''
 changes=''
 for path,a,b in [('budget.py',src,fix),('agent.py',agent,changed)]:
  compile(b,path,'exec')
  changes+=''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'a/'+path,'b/'+path))
 (D/'window.patch').write_text(changes)
 import budget
 ns={};exec(fix,ns)
 def call(fn,n,**kw):return fn(dict(messages=[],max_tokens=1536),lambda:None,lambda b:n,**kw)['output']
 assert call(budget.fit,7700)==1536 and call(ns['fit'],7700,window=8192)==364
 try:call(ns['fit'],7900,window=8192)
 except ValueError:pass
 else:raise AssertionError
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/'state';s=dict(session='A',epoch=0,pending=None,done={},instructions=['preserve API'],tasks=['test'],decisions=['local'],files=['budget.py'],issues=['window'])
  commit(p,s);reply=dict(session='A',summary='pending test')
  for item in [None,{},dict(reply,summary=' '),dict(reply,session='B'),reply]:
   try:compact(p,s,item,True)
   except (InterruptedError,ValueError):pass
   else:raise AssertionError
   assert resume(p,'A')==s
  hits=[]
  for i in range(3):
   apply(p,resume(p,'A'),'edit',lambda:hits.append(1) or 'verified')
   compact(p,resume(p,'A'),reply)
  r=resume(p,'A');assert hits==[1] and r['epoch']==3 and all(r[k]==v for k,v in s.items() if k not in ('epoch','done'))
  try:apply(p,r,'write',lambda:(_ for _ in ()).throw(MemoryError()))
  except MemoryError:pass
  pending=resume(p,'A')
  for fn in [lambda:compact(p,pending,reply),lambda:apply(p,pending,'write',lambda:hits.append(2))]:
   try:fn()
   except ValueError:pass
   else:raise AssertionError
  assert hits==[1]
 print('PASS budget 1536 -> 364, near-full denied, abort prior to rename, empty/invalid rejected, 3 epochs, reload, duplicate suppressed, simulated pressure pending blocked')
if __name__=='__main__':test()
