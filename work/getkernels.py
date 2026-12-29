import json,concurrent.futures,hashlib,subprocess
from pathlib import Path
def get(a):
 p=Path('work/strata')/a['path']
 p.parent.mkdir(parents=True,exist_ok=True)
 b=p.read_bytes() if p.exists() else subprocess.check_output(['curl','--retry','3','-fsSL','https://raw.githubusercontent.com/qoder3/Strata/metal-v0.2.1/'+a['path']])
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==a['sha']
 p.write_bytes(b)
with concurrent.futures.ThreadPoolExecutor(4) as pool:list(pool.map(get,json.load(open('logs/kernel-manifest.json'))))
