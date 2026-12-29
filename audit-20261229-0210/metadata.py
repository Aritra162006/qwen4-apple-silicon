from pathlib import Path
import math,json
s=Path('inspect_weights.py').read_text()
s=s.replace('for path in','rows=[]\nfor path in').replace('            types[(', '            rows.append([name,dims,t,off,math.prod(dims)])\n            types[(')
exec(s)
Path(__file__).with_name('tensors.json').write_text(json.dumps(rows))
print(sum(x[-1] for x in rows),len(rows))
