from pathlib import Path
import heapq,statistics as st,collections as co,json,math
s=Path('logs/profile-local/replay.py').read_text()
exec(s[:s.index('for name')]+s[s.index('p=next'):s.index('for cap')])
keys=[k for b in seq for k in b]
last={};pairs=co.Counter();dist=[];layers=co.defaultdict(list);adj=[];prev=set()
for i,k in enumerate(keys):
 if k in last:dist.append(i-last[k])
 last[k]=i
for b in seq:
 if not b:continue
 l=b[0][0]; a={k[1] for k in b}
 if layers[l]:layers[l].append((a,len(a&layers[l][-1][0])/len(a)))
 else:layers[l].append((a,0))
 adj.append(len(a&prev)/len(a));prev=a
future=[0]*len(keys);last={}
for i in reversed(range(len(keys))):
 k=keys[i];future[i]=last.get(k,len(keys));last[k]=i
print(json.dumps(dict(records=len(seq),requests=len(keys),distinct=len(last),median_gap=st.median(dist),adjacent_overlap=st.mean(adj),layer_overlap={k:round(st.mean(x[1] for x in v),4) for k,v in layers.items()},hot=co.Counter(keys).most_common(5))))
for cap in (512,768,1024):
 for mode in ['LRU','LFU','hybrid','layer','hot','adaptive','prefetch','MIN']:
  budget=cap*2**20;slots=int(budget/(900*1024))
  pools=co.defaultdict(list);live=co.Counter();cache={};freq=co.Counter();miss=reads=evicts=0
  for i,k in enumerate(keys):
   l=k[0];size=sizes[l];freq[k]+=1
   pool=l if mode=='layer' else -1
   if mode=='adaptive' and i%8192==0:freq=co.Counter({a:b//2 for a,b in freq.items() if b>=2})
   def put(key,score):
    global reads,evicts
    if key not in cache:
     reads+=sizes[key[0]]
     cost=1 if mode=='MIN' else sizes[key[0]]
     limit=slots if mode=='MIN' else budget//(len(layers) if mode=='layer' else 1)
     while live[pool]+cost>limit:
      rank,j,x=heapq.heappop(pools[pool])
      if cache.get(x)!=(rank,j):continue
      del cache[x];live[pool]-=1 if mode=='MIN' else sizes[x[0]];evicts+=1
     live[pool]+=cost
    cache[key]=(score,i);heapq.heappush(pools[pool],(score,i,key))
   miss+=int(k not in cache)
   put(k,{'MIN':-future[i],'LFU':freq[k],'hybrid':i+200*math.log2(max(1,freq[k])),'hot':i+len(keys)*(freq[k]>=20),'adaptive':i+200*freq[k]}.get(mode,i))
   if mode=='prefetch':
    if k in pairs and pairs[k] not in cache:put(pairs[k],i)
    if i:pairs[keys[i-1]]=k
  print(json.dumps(dict(cap=cap,policy=mode,hit=round(1-miss/len(keys),4),GiB=round(reads/2**30,2),evictions=evicts)))
