import sys,os,random,time,concurrent.futures as cf,statistics as st,fcntl,json
from pathlib import Path
sys.path.insert(0,'.')
from runtime import stats,health
from resources import counters
import shutil
locks=[open(f'data/{k}.lock','a') for k in ['agent','runtime']]
for f in locks:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
assert not health()
base=stats()[1]
def safe():
 p,s=stats()
 assert p==1 and s-base<384 and shutil.disk_usage('.').free>9*2**30
safe()
fd=os.open(next(Path('models').glob('*00001*.gguf')),os.O_RDONLY)
fcntl.fcntl(fd,fcntl.F_NOCACHE,1)
def read(i):
 a=time.monotonic_ns();b=os.pread(fd,262144,i*262144);assert len(b)==262144
 return (time.monotonic_ns()-a)/1e6
for n in [1,4,6,8,10,10,8,6,4,1]:
 safe()
 with cf.ThreadPoolExecutor(n) as pool:
  tasks=random.Random(135+n).sample(range(3000,38000),640)
  x=counters(os.getpid())[1];a=time.monotonic();r=list(pool.map(read,tasks));dt=time.monotonic()-a
  print(json.dumps(dict(n=n,MiBs=160/dt,p50=st.median(r),p95=sorted(r)[607],charged=(counters(os.getpid())[1]-x)/2**20)))
