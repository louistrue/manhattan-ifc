"""Enumerate records with no overlay using the same conservative geometric thresholds."""
import csv,orjson
from collections import Counter
from pathlib import Path
from build import Batch
from math import hypot
counts=Counter()
with open('exceptions.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['key','name','strip','height_m','visible_rectangles','reason'])
    for i in range(8):
        for line in Path(f'walls-{i}.jsonl').open('rb'):
            r=orjson.loads(line)
            if r['roof'] and r['roof']['area']>=20:continue
            if any(hypot(X-x,Y-y)>2.5 and h-b>=2.1 and h>r['top']-.2
                   for x,y,X,Y,b,h,_ in r['walls']):continue
            if Batch(r).build():continue
            reason=('no eligible exposed rectangle' if not r['walls'] else
                    'existing panels' if all(a[-1] for a in r['walls']) else
                    'no complete bay fits exposed fragment')
            counts[reason]+=1
            w.writerow([r['key'],r['name'],i,round(r['top']-r['base'],2),len(r['walls']),reason])
print(counts)
assert sum(counts.values())==290
