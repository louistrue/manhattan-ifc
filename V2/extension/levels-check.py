from pathlib import Path
import json,re
levels=json.loads(Path('extension/esbstack/levels.json').read_bytes())
for filename in ['Interiors/empire.ifc','Landmarks/Empire-Structure-and-Rooms.ifc']:
 st={};products={};contained=set()
 for line in open(filename):
  if '=IFCBUILDINGSTOREY(' in line:
   name=line.split("'")[3].split()[0]
   k=-int(name[1:]) if name.startswith('B') else int(name)
   st[line.split('=')[0]]=k
   assert abs(float(line.split(',')[-1][:-3])-next(p['z']+15.28 for p in levels if p['level']==k))<.0001
  if '=IFCBUILDINGELEMENTPROXY(' in line:products[line.split('=')[0]]=line.split("'")[-2]
  if '=IFCRELCONTAINEDINSPATIALSTRUCTURE(' in line:
   ids=re.findall(r'#\d+',line)[2:]
   k=st[ids.pop()]
   assert k not in contained and ids
   assert any(products[i].startswith(f'esb-structure-{k}-') for i in ids)
   for i in ids:assert int(re.match('esb-[a-z]+-(-?\\d+)-',products.pop(i))[1])==k
   contained.add(k)
 assert len(st)==104 and contained==set(range(1,103))|{-2,-1} and not products
 print(filename,'104 populated levels. Exact plate and containment coverage.')
