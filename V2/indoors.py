import osmium as o,orjson as j
from collections import Counter
data=[];cnt=Counter()
src=o.FileProcessor('ny.osm.pbf',o.osm.WAY).with_filter(o.filter.KeyFilter('indoor','room','level'))
for w in src:
 tags=dict(w.tags)
 if tags.get('access') in ['private','no'] or tags.get('indoor') in ['no','level'] or tags.get('building'):continue
 if 'indoor' not in tags and 'room' not in tags and 'shop' not in tags and tags.get('highway') not in ('corridor','steps'):continue
 if tags.get('indoor') not in ('room','area','corridor','wall') and 'room' not in tags and 'shop' not in tags and tags.get('highway')!='corridor':continue
 cnt[tags.get('indoor','other')]+=1
 data.append((w.id,tags,[n.ref for n in w.nodes]))
print(cnt,len(data),flush=True)
nodes={n for _,_,ns in data for n in ns}
lookup={n.id:(n.location.lon,n.location.lat) for n in o.FileProcessor('ny.osm.pbf',o.osm.NODE).with_filter(o.filter.IdFilter(nodes)) if -74.025<n.location.lon< -73.905 and 40.698<n.location.lat<40.88}
indoor=[(i,t,[lookup[k] for k in ns]) for i,t,ns in data if len(ns)>1 and all(k in lookup for k in ns)]
print(len(indoor));open('indoor.json','wb').write(j.dumps(indoor))
