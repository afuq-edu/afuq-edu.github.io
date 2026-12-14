"""Generate the migration from verified lesson data at this revision, without publishing a separate answer list."""
import json,hashlib
from pathlib import Path
data=Path(__file__).resolve().parents[2]/'exams/data'
catalog={}
for path in sorted((data/'studio').glob('*.json')):
 for key,row in json.loads(path.read_bytes()).items():
  values=[v.split('⏎')[1].strip() for _,v in row['l'] if '⏎' in v]
  if key=='6-science-1':values=[v.strip() for _,v in json.loads((data/'scenes/6-science-0.json').read_bytes())['lines'][1::2]]
  assert values and all(values)
  catalog[key]=''.join(hashlib.md5(v.encode()).hexdigest()[:16] for v in values)
assert len(catalog)==1501 and sum(len(x) for x in catalog.values())==4480*16
s=Path(__file__).with_suffix('.sql.in').read_text().replace('CATALOG97',json.dumps(catalog,separators=(',',':')))
print(s,end='')
