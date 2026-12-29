"""Check portable snapshot content and relative documentation links."""
import json,re,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sensitive=re.compile(r'(?i)/Users/[a-z0-9._-]+/|/private/var/folders/[\w]+/|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk-|hf_)[\w-]{20,}|AKIA[A-Z0-9]{16}|Bearer [\w.-]{16,}|(?:password|api_key|auth_token|access_token|cookie)\s*[:=]\s*["\x27]?[\w+/-]{12,}|[\w.+-]+@[\w.-]+\.(?:com|net|org|in)\b|https?://[^ /\n]+:[^ /\n]+@')
count=links=0
for p in root.rglob('*'):
 rel=p.relative_to(root)
 if '.git' in rel.parts or not p.is_file():continue
 assert not p.is_symlink() and p.stat().st_size<2**20,rel
 assert p.suffix not in '.gguf .bin .pt .mct .safetensors .pack .sqlite .db .o .a .dylib .tgz .zip .pyc .pem .env .path'.split(),rel
 assert not {'data','node_modules','models','builds','sessions'}.intersection(rel.parts),rel
 s=p.read_text()
 assert '\x00' not in s and not sensitive.search(s),rel
 if p.suffix=='.py':compile(s,str(p),'exec')
 if p.suffix in ['.sh','.command'] or p.name=='mac':subprocess.run(['bash','-n',p],check=True)
 if p.suffix=='.json':json.loads(s)
 if p.suffix=='.jsonl':
  for l in s.splitlines():json.loads(l)
 if p.suffix=='.svg':ET.parse(p)
 if p.suffix=='.md':
  for url in re.findall(r'\]\(([^)]+)\)',s):
   if not url.startswith(('http','#')):
    assert (p.parent/url.split('#')[0]).exists(),(rel,url)
    links+=1
 count+=1
print(count,'text files checked,',links,'local links resolved')
