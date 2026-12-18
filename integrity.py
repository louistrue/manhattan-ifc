import sqlite3,orjson as j,os,glob,hashlib
db=sqlite3.connect('Manhattan.sqlite')
reports=[j.loads(l) for l in open('production.log','rb') if l.startswith(b'{"path"')]
files={r['path']:r for r in reports if 'stats' in r}
reads={r['path']:r for r in reports if 'counts' in r}
assert files.keys()==reads.keys()
for f,d in files.items():
 r=reads[f];assert d['products']==r['counts'][0] and d['entityCount']==r['entities']
wasm=[j.loads(l) for l in open('wasm.log','rb') if l.startswith(b'{"file"')]
assert len(wasm)==len(files['Manhattan.ifc']['stats'])
for row in wasm:
 f=files[row['file']]
 assert row['products']==f['products'] and row['triangles']==sum(s['triangles'] for s in f['stats'].values())
def ids(file):
 with open(file,'rb') as f:
  result=[line.split(b"'")[1] for line in f if b'=IFCBUILDINGELEMENTPROXY(' in line]
 assert len(result)==len(set(result));return set(result)
allids=ids('Manhattan.ifc')
assert len(allids)==70001
for folder in ['Districts','Layers']:
 seen=set()
 for f in glob.glob(folder+'/*.ifc'):
  group=ids(f);assert not group.intersection(seen);seen.update(group)
 assert seen==allids
for f in glob.glob('Highlights/*.ifc'):assert ids(f)<=allids
print('Distinct products',len(allids),'in the complete file and in each partition. All highlights are subsets.')
print('Readbacks',len(files),'WASM layers',len(wasm),'triangles',sum(i['triangles'] for i in wasm))
print('Terrain-aware products',db.execute('select count(*),sum(faces) from geometry').fetchone())
print('Tower tops above local base, metres')
for name,h in db.execute("select name,max(height) from geometry where layer='towers' group by name"):print(name,round(h,2))
with open('SHA256SUMS','w') as o:
 for f in sorted([*files,'Highlights/Chrysler.ifc','Split-Manhattan.html']):
  with open(f,'rb') as raw:print(hashlib.file_digest(raw,'sha256').hexdigest(),f,file=o)
