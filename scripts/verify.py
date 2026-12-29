"""Offline replay of evidence. No model, network, compiler or server required."""
import hashlib,json,struct,statistics as st,sys,re,subprocess,tempfile,tarfile
from pathlib import Path as P
root=P(__file__).resolve().parents[1]
a=root/'audit-20261229-0210'
o=root/'optimization-20261229-0314'
def rows(p):
 return list(map(json.loads,p.read_text().splitlines()))
def check():
 live=rows(root/'logs/live.jsonl')
 code=[r for r in live if r['tag'] in ('runs','merge','balanced')][-3:]
 assert round(sum(r['usage']['completion_tokens']-1 for r in code)/sum(r['seconds']-r['ttft'] for r in code),2)==5.81
 old=next(r for r in live if r['tag']=='context65536')
 assert old['usage']['completion_tokens']==19 and round(old['tps'],2)==3.34
 for name,want in [('adaptive',17.38),('cache1024-mtp4',17.01),('cache1024-mtp8',12.51)]:
  rs=rows(next(root.glob('logs/speed-'+name+'-*/results')))
  assert round(sum(r['n'] for r in rs)/sum(r['decode'] for r in rs),2)==want
 runs=rows(a/'runs.jsonl')
 assert round(st.mean(r['tps'] for r in runs if re.search('1024-4-[abc]-tiny',r['id'])),2)==12.78
 ladder=[r for r in runs if re.match('speed-(4|8|16|32)-',r['id'])]
 assert [round(r['tps'],2) for r in ladder]==[9.68,9.76,8.69,8.38]
 assert [round(r['ttft'],2) for r in ladder]==[89.32,166.54,342.28,691.31]
 assert round(ladder[-1]['timings']['prompt_per_second'],1)==47.6
 assert round(1000/ladder[-1]['tps'],3)==119.339
 prof=json.loads(next(a.glob('speed-32*.json')).read_text())
 sums=list(map(sum,zip(*prof)))
 assert [round(sums[i]/256e6,3) for i in (2,7,6)]==[74.493,34.242,8.21]
 assert sums[9:11]==[15083,42547]
 p=rows(o/'results/prefill.jsonl')[-1]
 assert p['k']==32 and p['calls']==2000323 and round(p['GiB'],2)==1088.85
 m=rows(o/'results/matched.jsonl')
 assert len(m)==16 and all(r['exact']==512 for r in m)
 for t in range(4):
  batch=[r for r in m if r['trial']==t]
  assert sorted(r['mode'] for r in batch)==[-1,0,1,16] and len(set(r['bytes'] for r in batch))==1
 times=[st.median(r['ms'] for r in m if r['mode']==i) for i in [0,1,16,-1]]
 assert [round(x,2) for x in times]==[128.11,92.68,84.41,54.03]
 assert round(100*(1-times[-1]/times[0]),1)==57.8
 enc=rows(o/'experiments/compression.jsonl')
 assert len(enc)==180
 best=min(sum(r['stored'] for r in enc if r['codec']==k)/sum(r['n'] for r in enc if r['codec']==k) for k in {r['codec'] for r in enc})
 assert round(best,5)==0.99803
 assert 'epochs 3 completed 3' in (o/'results/protocol3.log').read_text()
 print('Verified historical, audit, transfer and protocol records')
 return ladder,runs,times,sums
def routing(write):
 h,*events=rows(root/'archive/routing.jsonl')
 def pack(fmt,x):return struct.pack('<'+fmt,*x)
 b=bytearray(b'MCT1'+pack('III',h['header']))
 for dev,ids,meta,sz in h['groups']:
  b+=pack('III',dev)+pack('I'*len(ids),ids)+pack('ddQQQI',meta)+pack('Q'*len(sz),sz)
 for e in events:b+=pack('i'*len(e),e)
 assert hashlib.sha256(b).hexdigest()==h['sha256']
 if write:
  with (root/h['file']).open('xb') as f:f.write(b)
def patches(archive):
 assert hashlib.sha256(archive.read_bytes()).hexdigest()=='4922a3461dc483466ccba950cdf961457a45e0c960b95571c36643ed0278b321'
 for name,files in json.loads((root/'archive/source-hashes.json').read_text()).items():
  with tempfile.TemporaryDirectory() as tmp,tarfile.open(archive) as tar:
   s=P(tmp)/'llama.cpp-b13759'
   tar.extractall(tmp,filter='data')
   opts=['-p3','audit.diff'] if name=='audit' else ['B6.patch']
   subprocess.run(['patch','-s','-p3' if name=='audit' else '-p1','-i',str(o/'patches'/opts[-1])],cwd=s,check=True)
   for path,sha in files.items():assert hashlib.sha256((s/path).read_bytes()).hexdigest()==sha,path
   print(name,'source hashes verified')
if __name__=='__main__':
 check();routing('--trace' in sys.argv)
 if '--source' in sys.argv:patches(P(sys.argv[sys.argv.index('--source')+1]))
