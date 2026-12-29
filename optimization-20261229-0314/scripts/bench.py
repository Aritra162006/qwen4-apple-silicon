# Run from project root, reuse audit monitor and prompt verbatim.
import sys,os,json,subprocess,time
from pathlib import Path
A=Path('audit-20261229-0210')
D=Path(__file__).resolve().parents[1]/'benchmarks'
build=sys.argv.pop(1)
batch=int(sys.argv.pop(1))
assert build in ('B1','B2','B3','B4','B5','B6') and len(sys.argv)==2
assert sys.argv[1].split('-')[4]=='off'
os.environ['Q_BATCH']=str(batch)
exe=D.parent/'builds'/build/'llama-server'
assert exe.exists()
def snapshot(stage):
 with open(D/'system.jsonl','a') as f:
  print(json.dumps(dict(stage=stage,time=time.time(),build=build,batch=batch,stats=subprocess.check_output(['sysctl','vm.swapusage','kern.memorystatus_vm_pressure_level'],text=True),vm=subprocess.check_output(['vm_stat'],text=True),thermal=subprocess.check_output(['pmset','-g','therm'],text=True))),file=f)
if build in ('B5','B6') and batch==0:os.environ.update(Q_DIRECT='1',Q_PROF='1')
qenv={k:v for k,v in os.environ.items() if k in ('Q_DIRECT','Q_PROF','Q_POLICY','Q_BATCH','Q_HALF_LIFE','Q_OOO','Q_DEDUP','Q_PREFLUSH','Q_SLOTS','Q_READERS','Q_COALESCE')}
snapshot('before')
src=(A/'run.py').read_text().replace('D=Path(__file__).parent','').replace('(D/"build/bin/llama-server").resolve()','exe').replace('dict(rep=rep','dict(build=build,batch=batch,qenv=qenv,rep=rep').replace('ok = safe()\n                record','ok = safe()\n                record')
if 'quality' in sys.argv[1]:
 src=src.replace(' import live\n',' import quality\n return quality.check(proc,folder,record,profile)\n',1)
if 'harness' in sys.argv[1]:
 src=src.replace(' import live\n', ''' import live,measure
 print("native",measure.test(tool=True,process=proc,logfile=folder/"tool"),flush=True)
 if proc.poll() is None:
  subprocess.run(["bash",str(D.parent/"scripts/project.sh"),"live"],check=True,timeout=480)
 return
''',1)
src=src.replace('    record("configs.jsonl"',"""    if "large" in profile:
        args[args.index("-b")+1]="512"
        args[args.index("-ub")+1]="512"
    if "tb8" in profile: args[args.index("-tb")+1]="8"
    if "diagnostic" in profile: args+=["-lv","4"]
    record("configs.jsonl" """.rstrip())
try:exec(compile(src,'audit-wrapper','exec'))
finally:snapshot('after')
