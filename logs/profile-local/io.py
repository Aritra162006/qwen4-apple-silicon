import os,fcntl,glob,random,concurrent.futures,time,statistics,sys
sys.path.insert(0,'.')
from resources import counters
fd=os.open(sorted(glob.glob('models/*.gguf'))[0],os.O_RDONLY)
fcntl.fcntl(fd,fcntl.F_NOCACHE,1)
size=2**18
rng=random.Random(88)
offsets=iter(rng.sample(range(3000,38000),12000))
def read(i):
 return len(os.pread(fd,size,i*size))
for n in [1,4,6,8,10,10,8,6,4,1,4,10,6,8,1]:
 with concurrent.futures.ThreadPoolExecutor(n) as pool:
  list(pool.map(read,[next(offsets) for _ in range(n)]))
  tasks=[next(offsets) for _ in range(640)]
  start=counters(os.getpid())[1]
  t=time.perf_counter()
  assert sum(pool.map(read,tasks))==640*size
  dt=time.perf_counter()-t
  print(n,round(160/dt,1),(counters(os.getpid())[1]-start)/2**20,flush=True)
