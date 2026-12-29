import os,math,time,heapq,ctypes as c,resource,hashlib
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2])
out=Path(__file__).resolve().parent
import glob,statistics,json,collections,struct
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
f.close()
def replay():
    # Identical fixed per-layer slots including admission on every miss.
    events=[x for b in seq for x in b]
    cut=len(seq)//3
    train=collections.Counter(k for b in seq[:cut] for k in b)
    keys=[k for b in seq[cut:] for k in b]
    nxt={};future={}
    for i in reversed(range(len(keys))):
        k=keys[i];future[i]=nxt.get(k,len(keys));nxt[k]=i
    with (out/'replay.jsonl').open('w') as log:
        for mb in (512,768,1024):
            slots=mb*2**20//sum(sizes.values())
            for mode in ('LRU','LFU','hybrid','prior','decay','MIN'):
                start=time.process_time()
                pools=collections.defaultdict(list);cache={};freq=collections.Counter();last={}
                misses=reads=total=0;counts=collections.Counter()
                for i,k in enumerate(keys):
                    l=k[0];total+=sizes[l]
                    if mode=='decay':
                        freq[k]*=2**((last.get(k,i)-i)/2048)
                    freq[k]+=1;last[k]=i
                    rank={'LRU':i,'LFU':freq[k],'hybrid':i+200*math.log2(freq[k]),
                          'prior':i+200*math.log2(1+train[k]),'decay':freq[k],'MIN':-future[i]}[mode]
                    pool=pools[l]
                    if k not in cache:
                        misses+=1;reads+=sizes[l]
                        if len(pool)>=slots and counts[l]>=slots:
                            while pool:
                                r,j,a=heapq.heappop(pool)
                                if cache.get(a)==(r,j):
                                    del cache[a];counts[l]-=1;break
                        counts[l]+=1
                    cache[k]=(rank,i);heapq.heappush(pool,(rank,i,k))
                print(json.dumps(dict(policy=mode,MiB=mb,slots=slots,events=len(keys),hit=1-misses/len(keys),
                    byte_hit=1-reads/total,GiB=reads/2**30,cpu_s=time.process_time()-start)),file=log)
    return train
train=replay()
rows=[]
for path in sorted(Path("models").glob("*.gguf")):
    with path.open("rb") as f:

        def read(fmt):
            return struct.unpack("<" + fmt, f.read(struct.calcsize("<" + fmt)))[0]

        def string():
            return f.read(read("Q")).decode(errors="replace")

        def value(t):
            if t == 8:
                return string()
            if t == 9:
                k, n = read("I"), read("Q")
                if k == 8:
                    for _ in range(n):
                        f.seek(read("Q"), 1)
                else:
                    f.seek(n * struct.calcsize("<" + "BbhHiIf?xxQqd"[k]), 1)
                return n
            return read("BbHhIif?xxQqd"[t])

        assert f.read(4) == b"GGUF"
        version = read("I")
        count, keys = read("Q"), read("Q")
        for _ in range(keys):
            key = string()
            # GGUF defaults to 32-byte alignment.
            v = value(read("I"))
            if key == "general.alignment": assert v == 32
            if key in [
                "general.architecture",
                "tokenizer.ggml.pre",
                "tokenizer.ggml.model",
                "tokenizer.ggml.tokens",
                "tokenizer.chat_template",
                "qwen4exp.block_count",
                "qwen4exp.context_length",
            ]:
                pass
        
        for _ in range(count):
            name = string()
            dims = [read("Q") for i in range(read("I"))]
            t = read("I")
            off = read("Q")
            if '_exps' in name: rows.append((path,name,t,off,dims))
        base=(f.tell()+31)//32*32
        rows=[(*x,base) if len(x)==5 else x for x in rows]
def entropy(b):
    return -sum((v/len(b))*math.log2(v/len(b)) for v in collections.Counter(b).values())
z=c.CDLL('/opt/homebrew/lib/libzstd.dylib')
a=c.CDLL('/opt/homebrew/lib/liblz4.dylib')
clock=time.perf_counter_ns
with (out/'compression.jsonl').open('w') as log:
    for path,name,t,off,dims,base in rows:
        layer=int(name.split('.')[1])
        if layer%5 and layer!=39:continue
        width={16:66,17:74,22:82,12:144}[t]
        n=math.prod(dims[:2])//256*width
        assert base+off+n*dims[2]<=path.stat().st_size
        ids=sorted(range(dims[2]),key=lambda e:train[layer,e])
        with path.open('rb') as f:
            for e in (ids[0],ids[-1]):
                f.seek(base+off+n*e);raw=f.read(n);assert len(raw)==n
                H=entropy(raw);scale=entropy(raw[1::width]);codes=entropy(b''.join(raw[i::width] for i in range(2,66)))
                for codec in ('lz4','zstd1','shuffle-zstd1'):
                    enc=c.create_string_buffer(n*2);dec=c.create_string_buffer(n)
                    start=clock()
                    b=b''.join(raw[i::width] for i in range(width)) if codec.startswith('shuffle') else raw
                    m=a.LZ4_compress_default(b,enc,n,2*n) if codec=='lz4' else z.ZSTD_compress(enc,2*n,b,n,1)
                    compress=clock()-start
                    assert 0<m<=2*n
                    times=[]
                    for rep in range(4):
                        start=clock()
                        size=a.LZ4_decompress_safe(enc,dec,m,n) if codec=='lz4' else z.ZSTD_decompress(dec,n,enc,m)
                        if codec.startswith('shuffle'):
                            restored=bytearray(n)
                            for j in range(width):restored[j::width]=dec[j*4096:(j+1)*4096]
                        times.append(clock()-start)
                        assert size==n and (restored if codec.startswith('shuffle') else dec.raw)==raw
                    stored=(m+4095)//4096*4096+24
                    print(json.dumps(dict(name=name,expert=e,uses=train[layer,e],type=t,H=H,H_scale_hi=scale,H_payload=codes,
                        codec=codec,n=n,m=m,stored=stored,encode_ns=compress,decode_ns=statistics.median(times),
                        saved_ns=(n-stored)*1e9/(3567.53*2**20),rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)),file=log)
