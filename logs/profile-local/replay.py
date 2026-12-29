import glob,statistics,json,collections,struct
from pathlib import Path
for name in ('gate','io'):
 d=collections.defaultdict(list)
 for line in Path('logs/profile-local/'+name+'.txt').read_text().splitlines()[int(name=='gate'):]:
  n,x,y=line.split();d[int(n)].append(float(x))
 for n,x in d.items():print(name,n,statistics.median(x),min(x),max(x))
for file in sorted(glob.glob('logs/speed-*/results')):
 rows=list(map(json.loads,open(file)));s=lambda k:sum(r[k] for r in rows)
 if len(rows)==3: print(file,s('n'),round(1000*s('decode')/s('n'),2),round(s('read_mib')/s('n'),2))
p=next(Path('logs').glob('speed-adaptive-*/trace.mct'))
f=p.open('rb')
def read(fmt):
 st=struct.Struct('<'+fmt);return st.unpack(f.read(st.size))
assert f.read(4)==b'MCT1'
layers,used,groups=read('III');sizes={}
for _ in range(groups):
 dev,n,count=read('III');ids=read(f'{count}I')
 *_,nt=read('ddQQQI');sz=sum(read(f'{nt}Q'))
 sizes.update(dict.fromkeys(ids,sz))
seq=[]
while f.tell()<p.stat().st_size:
 l,w,n=read('iii')
 seq.append([(l,i) for i in dict.fromkeys(read(f'{n}i')) if i>=0])
for cap in [512,1024,1536,2048,4096,8192]:
 cache=collections.OrderedDict();live=miss=0
 for batch in seq:
  for key in batch:
   if key in cache:cache.move_to_end(key);continue
   cache[key]=sizes[key[0]];live+=cache[key];miss+=cache[key]
   while live>cap*2**20:live-=cache.popitem(last=False)[1]
 print('LRU',cap,round(miss/2**30,2))
