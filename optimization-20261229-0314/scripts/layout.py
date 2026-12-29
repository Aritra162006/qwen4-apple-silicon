import math,struct
from pathlib import Path
source=Path('experiments/probe.py').read_text()
exec(source[source.index('rows=[]'):source.index('def entropy')].replace('Path("models")','Path("../models")'))
with open('results/layout.tsv','w') as f:
 for path,name,t,off,dims,base in rows:
  layer=int(name.split('.')[1])
  if layer>=40:continue
  n=math.prod(dims[:2])//256*{16:66,17:74,22:82}[t]
  assert base+off+n*256<=path.stat().st_size
  print(path.name,layer,name,n,base+off,file=f)
