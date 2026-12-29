import sys,json,hashlib,subprocess,pathlib,concurrent.futures
def fetch(n):
 d=json.load(open('logs/'+n+'latest.json'))
 a=next(a for a in d['assets'] if 'arm64' in a['name'] and any(x in a['name'] for x in ['macos','darwin']) and a['name'].endswith('tar.gz'))
 p=pathlib.Path('work/'+n+'.tgz')
 assert a['digest'].startswith('sha256:')
 subprocess.run(['curl','--retry','2','-fsSL',a['browser_download_url'],'-o',p],check=True)
 assert hashlib.sha256(p.read_bytes()).hexdigest()==a['digest'][7:]
 print(n,a['size'])
with concurrent.futures.ThreadPoolExecutor(2) as ex:list(ex.map(fetch,sys.argv[1:]))
