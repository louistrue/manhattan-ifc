from pathlib import Path
import hashlib,orjson as j,sqlite3,itertools
db=sqlite3.connect('Manhattan.sqlite')
data={}
for path in ('base.log','vbase.log','phase.log','pilotcheck.log','final.log'):
 for line in open(path,'rb'):
  if line.startswith((b'{"file"',b'{"path"')):
   d=j.loads(line);k=d.get('path',d.get('file'))
   item=data.setdefault(k,{})
   if 'stats' in d:item['write']=d
   elif 'counts' in d:item['parse']=d
   else:item['decode']=d
parts=sorted(Path('Parts').rglob('*.ifc'));scenes=sorted(Path('Scenes').glob('*.ifc'))
m=Path('Manhattan-V2.ifc')
assert len(parts)==44 and len(scenes)>=11
tot=0;tri=0
for p in parts+scenes:
 r=data[str(p)];dec=r['decode'];read=r['parse']
 if 'write' in r:
  d=r['write'];assert d['entityCount']==read['entities'] and d['fileSize']==p.stat().st_size,p
  assert sum(v['triangles'] for v in d['stats'].values())==dec['triangles'],(p,dec,d)
 assert read['counts'][:4]==[dec['products']]*4 and read['counts'][4]==1,p
 if p in parts:
  tot+=dec['products'];tri+=dec['triangles']
print('IFC-Lite parser + WASM',len(parts),'parts and',len(scenes),'scenes',flush=True)
assert (tot,tri)==db.execute("select count(*),sum(faces) from geometry where layer!='flight'").fetchone()
print('Parts sum',tot,'products',tri,'triangles',flush=True)
master=data[str(m)]['write']
assert master['products']==tot and sum(v['triangles'] for v in master['stats'].values())==tri
assert master['fileSize']==m.stat().st_size
dbrows={layer:(count,n) for layer,count,n in db.execute("select layer,count(*),sum(faces) from geometry where layer!='flight' group by layer")}
for l,v in master['stats'].items():assert dbrows[l]==(v['products'],v['triangles'])
print('Combined IFC-Lite export matches all',len(dbrows),'layers',flush=True)
sums=open('SHA256SUMS','w')
def inspect(p):
 h=hashlib.sha256();ids=set();cnt=0;maps=0
 with open(p,'rb',buffering=4194304) as f:
  for line in f:
   h.update(line)
   if b'=IFCBUILDINGELEMENTPROXY(' in line:ids.add(line.split(b"'",2)[1])
   elif b'=IFCTRIANGULATEDFACESET(' in line:cnt+=1
   elif b'=IFCMAPCONVERSION(' in line:maps+=1
  assert line.strip()==b'END-ISO-10303-21;' and len(ids)==cnt and maps==1,(p,len(ids),cnt,maps)
 print(h.hexdigest(),str(p),file=sums)
 return ids
full=inspect(m);acc=set()
for p in parts:
 ids=inspect(p);assert not ids&acc,p
 acc.update(ids)
assert len(full)==tot and full==acc
print('Exact disjoint product GlobalId union confirmed',len(full),flush=True)
extra=set()
for p in scenes:
 ids=inspect(p)
 if p.stem.startswith('Flight'):extra.update(ids-full)
 else:assert ids<=full,p
assert len(extra)==db.execute("select count(*) from geometry where layer='flight'").fetchone()[0]
print('Every scene ID belongs to the master or the separate Flight 1549 overlay',len(extra))
p=Path('Split-Manhattan.html');print(hashlib.sha256(p.read_bytes()).hexdigest(),p,file=sums)
Path('IFC-readback.json').write_bytes(j.dumps(data,option=j.OPT_INDENT_2))
