from base import *
import hashlib,subprocess
def collect(path):
 ids=set();members=set();elements=set();groups=set();storeys=set();buildings=set();children=set()
 for line in path.open('rb'):
  i,_,val=line.partition(b'=')
  if val.startswith(b'IFCBUILDINGELEMENTPROXY('):
   uid=val.split(b"'",2)[1]
   assert uid not in ids;ids.add(uid);elements.add(i)
  elif val.startswith(b'IFCBUILDINGSTOREY('):storeys.add(i)
  elif val.startswith(b'IFCBUILDING('):buildings.add(i)
  elif val.startswith(b'IFCRELCONTAINEDINSPATIALSTRUCTURE('):
   rel=re.findall(rb'#\d+',val);group=rel[-1];groups.add(group);lines=rel[1:-1]
   assert len(set(lines))==len(lines) and members.isdisjoint(lines)
   members.update(lines)
  elif val.startswith(b'IFCRELAGGREGATES('):
   rel=re.findall(rb'#\d+',val);assert children.isdisjoint(rel[2:]);children.update(rel[2:])
 assert members==elements and storeys<=groups and buildings<=children and storeys<=children,path
 return ids,len(storeys),len(buildings)
def run(script,paths):
 result=subprocess.run(['node',script,*paths],stdout=subprocess.PIPE,check=True)
 return {r.get('path',r.get('file')):r for line in result.stdout.splitlines() if line.startswith(b'{') for r in [j.loads(line)]}
parts=sorted((out/'Parts').glob('*.ifc'));scenes=sorted((out/'Scenes').glob('*.ifc'))
stats={r['path']:r for line in Path('fusion/parts.log').read_bytes().splitlines() if line.startswith(b'{') for r in [j.loads(line)]}
report=[];combined=set();triangles=0;storeys=0
for i in range(0,len(parts+scenes),6):
 group=(parts+scenes)[i:i+6]
 parsed=run('verify.mjs',group);decoded=run('wasm.mjs',group)
 for p in group:
  w=stats[str(p)];a=parsed[str(p)];b=decoded[str(p)]
  ids,n,m=collect(p)
  assert w['fileSize']==p.stat().st_size and w['entityCount']==a['entities']
  assert w['products']==len(ids)==b['products'] and a['counts'][:4]==[len(ids)]*4 and a['counts'][4]==1
  assert sum(t['triangles'] for t in w['stats'].values())==b['triangles']
  if p in parts:
   assert combined.isdisjoint(ids),p
   combined.update(ids);triangles+=b['triangles'];storeys+=n
  else:assert ids<=combined,p
  report.append(dict(path=str(p.relative_to(out)),products=len(ids),triangles=b['triangles'],storeys=n,colors=b['colors']))
  print('OK',p,len(ids),flush=True)
master=out/'Manhattan-Connected.ifc'
ids,n,m=collect(master)
expected=d.execute('select count(*),sum(faces) from geometry').fetchone()
assert ids==combined and (len(ids),triangles)==expected and n==storeys==1201 and m==21,(expected,len(ids),n,storeys,m)
w=j.loads(Path('fusion/master.log').read_bytes())
assert w['products']==len(ids) and w['fileSize']==master.stat().st_size
assert w['stats']=={l:dict(products=a,triangles=b) for l,a,b in d.execute('select layer,count(*),sum(faces) from geometry group by layer')}
assert not d.execute("select key from geometry where layer in ('places','towers')").fetchall()
r=dict(products=len(ids),triangles=triangles,levels=n,levelledBuildings=m,layers=len(w['stats']),parts=len(parts),scenes=len(scenes),bytes=master.stat().st_size,files=report)
print({**r,'files':None})
(out/'Checks/readback.json').write_bytes(j.dumps(r,option=j.OPT_INDENT_2))
