from pathlib import Path
import tarfile,tempfile,subprocess as sp,sys,os,json
d=Path.cwd()
a=d.parent/'audit-20261229-0210'
s=d/'source/llama.cpp-b13759'
files=['src/llama-moe-cache.cpp','src/llama-context.cpp','tools/server/server-context.cpp']+['ggml/src/ggml-metal/ggml-metal'+x for x in ['.cpp','-context.h','-context.m']]
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp)
 with tarfile.open(a/'source.tgz') as tar:
  for file in files:
   (t/file).parent.mkdir(exist_ok=True,parents=True)
   (t/file).write_bytes(tar.extractfile(s.name+'/'+file).read())
 def patch(file,*args):sp.run(['git','apply',*args,d/'patches'/file],cwd=t,check=True)
 patch('audit.diff','-p3')
 assert all((t/f).read_bytes()==(a/s.name/f).read_bytes() for f in files)
 patch('audit.diff','-R','-p3')
 (t/'ggml/include').mkdir(exist_ok=True)
 patch('B6.patch')
 assert all((t/f).read_bytes()==(s/f).read_bytes() for f in files+['ggml/include/qpool.h'])
 print('Audit and B6 patch replay exact')
os.chdir(d.parent)
p=d/'scripts/bench.py'
for profile in ['0-4-512-4-off-tiny','0-4-512-4-off-harness','0-4-512-4-off-quality','4-8-512-4-off-tb8-large']:
 sys.argv=[str(p),'B6','0',profile]
 text=p.read_text().split('try:exec')[0].replace("snapshot('before')",'')
 env={'__file__':str(p)}
 exec(text,env)
 src=env['src']
 assert 'if "large" in profile' in src
 compile(src,'wrapper','exec')
 # Evaluate only the audit runner's in-memory source transformations.
 ctx={'Path':Path}
 exec(src[src.index("s=Path('speed.py')"):src.index("exec(compile(s,")],ctx)
 compile(ctx['s'],'speed.py','exec')
 assert 'if "large" in profile' in ctx['s']
 print(profile,'compiled')
