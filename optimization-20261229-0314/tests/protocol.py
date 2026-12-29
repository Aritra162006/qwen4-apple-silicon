"""Real Harness, fixture provider. No model inference or model performance measurements."""
from pathlib import Path
import json,subprocess,threading,os,sys
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
h=Path(__file__).resolve().parents[1]/'harness'
os.chdir(h)
base=h/'data/checks/repo'
def manifest():
 import hashlib
 return {x:hashlib.sha256(x.read_bytes()).digest() for x in (base/'src').rglob('*') if x.is_file()}
before=manifest()
events=[]
class Fixture(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def response(self,d):
  self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(json.dumps(d).encode())
 def do_GET(self):
  assert self.path=='/props'
  self.response(dict(default_generation_settings=dict(n_ctx=16384)))
 def do_POST(self):
  d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
  if self.path=='/apply-template':return self.response(dict(prompt=json.dumps(d)))
  if self.path=='/tokenize':return self.response(dict(tokens=[1]*2048))
  assert self.path=='/v1/chat/completions'
  summary='CONTEXT CHECKPOINT COMPACTION' in str(d['messages'][-1])
  tool=bool(d.get('tools'))
  if summary:
   assert not tool and "J32" in str(d["messages"][-1])
   delta=dict(content='Preserve the request. The file is budget.py. No modifications permitted. Continue reading only. '*30)
   kind='summary'
  elif tool and events.count('read')<3:
   delta=dict(tool_calls=[dict(index=0,id='call_'+str(len(events)),type='function',function=dict(name='read',arguments=json.dumps(dict(file_path=['budget.py','agent.py','resources.py'][events.count('read')]))))])
   kind='read'
  else:
   delta=dict(content='FIXTURE_OK')
   kind='final' if tool else 'recall'
  events.append(kind);print(events,flush=True)
  self.send_response(200);self.send_header('Content-Type','text/event-stream');self.end_headers()
  for diff,end in [({'role':'assistant'},None),(delta,None),({},'tool_calls' if kind=='read' else 'stop')]:
   obj=dict(id='chatcmpl-local',created=1,object='chat.completion.chunk',model='qwen4',choices=[dict(index=0,delta=diff,finish_reason=end)])
   if end:
    n=14000 if kind=='read' else 2048
    obj['usage']=dict(prompt_tokens=n,completion_tokens=20,total_tokens=n+20)
   self.wfile.write(('data: '+json.dumps(obj)+'\n\n').encode())
  self.wfile.write(b'data: [DONE]\n\n')
server=ThreadingHTTPServer(('127.0.0.1',19372),Fixture)
threading.Thread(target=server.serve_forever,daemon=True).start()
def turn(action,prompt):
 p=subprocess.run(['bash','-c','source env.sh; export PATH="$(dirname "$(cat ../../node.path)"):$PATH" LOCAL_TRACE=1 LOCAL_CHECK=1 LOCAL_TOOLS=edit; exec python3 -B agent.py "$@"','test',action,'repo',prompt],timeout=90)
 assert p.returncode==0
 sid=(base/'state-src/session').read_text()
 state=json.loads((base/(sid+'.json')).read_text())
 print('epochs',state['epoch'],'completed',len(state['done']),flush=True)
 assert len(state['done'])==3 and not state['pending']
 return sid
try:
 sid=turn('ask','Read files to locate fit. Do not edit. Marker J32.')
 assert turn('resume','Recall marker. Do not use tools.')==sid
 assert events[-1]=='recall'
 assert manifest()==before
 assert events.count('summary')==3
finally:server.shutdown()
