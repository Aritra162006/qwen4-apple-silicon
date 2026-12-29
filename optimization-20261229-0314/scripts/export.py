from pathlib import Path
import tarfile,difflib,hashlib
root=Path('source/llama.cpp-b13759')
with tarfile.open('../audit-20261229-0210/source.tgz') as tar,open('patches/B6.patch','w') as out:
 names=set()
 for m in tar:
  if not m.isfile(): continue
  f=Path(m.name).relative_to(root.name)
  names.add(f)
  data=tar.extractfile(m).read()
  changed=(root/f).read_bytes()
  if changed!=data:
   print(f)
   out.writelines(difflib.unified_diff(data.decode().splitlines(True),changed.decode().splitlines(True),'a/'+str(f),'b/'+str(f)))
 for p in root.rglob('*'):
  if p.is_file() and not p.is_symlink() and p.relative_to(root) not in names:
   f=p.relative_to(root)
   print('new',f)
   out.writelines(difflib.unified_diff([],p.read_text().splitlines(True),'/dev/null','b/'+str(f)))
