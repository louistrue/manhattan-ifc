from base import *
import csv
from collections import Counter
counts=Counter()
with (out/'Checks/Access-review.csv').open('w',encoding='utf-8-sig') as f:
 w=csv.writer(f)
 w.writerow(['Search IFC by ID','Station','Type','Mapped stops','Longitude','Latitude','New envelope','New rail height','Existing envelope','Existing rail height'])
 for r in map(j.loads,open('fusion/access/evidence.jsonl','rb')):
  flags=[any(q.get(k+'_samples',0) for q in [r,*r['secondary']]) for k in ('new_envelope','new_rail_height','legacy_envelope','legacy_rail_height')]
  counts.update(i for i,b in enumerate(flags) if b)
  if any(flags):w.writerow([r['id'],r['station'],r['type'],r['mapped_stop'],*r['source_lonlat'],*['Review' if b else '' for b in flags]])
print(counts)
