import subprocess as sp,time,json,sys,shutil,re,os
def sample():
 s=sp.check_output(['sysctl','-n','kern.memorystatus_vm_pressure_level','vm.swapusage'],text=True)
 return [int(s.splitlines()[0]),float(re.search(r'used =\s*([0-9.]+)M',s)[1]),shutil.disk_usage('.').free]
base=sample()[1]
p=None
with open('results/guard.jsonl','a') as f:
 try:
  while True:
   pressure,swap,free=sample()
   print(json.dumps(dict(time=time.time(),binary=sys.argv[1],pressure=pressure,swap=swap,free=free)),file=f,flush=True)
   if pressure!=1 or swap-base>=384 or free<=9*2**30:sys.exit('Resource gate')
   if p is None:p=sp.Popen(sys.argv[1:])
   try:sys.exit(p.wait(.5))
   except sp.TimeoutExpired:pass
 finally:
  if p and p.poll() is None:
   p.terminate()
   try:p.wait(5)
   except sp.TimeoutExpired:p.kill();p.wait()
