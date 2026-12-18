import sqlite3,hashlib,json
from pathlib import Path
db=sqlite3.connect('Interiors.sqlite')
logs=[json.loads(l) for l in open('interiors.log') if l.startswith('{"file"')]
checks=open('Interiors.sha256','w')
def read(p):
 p=Path(p)
 ids=set()
 for line in open(p,'rb'):
  if b'=IFCBUILDINGELEMENTPROXY(' in line:ids.add(line.split(b"'",2)[1])
 d=next(d for d in logs if d['file']==str(p))
 assert d['products']==len(ids)==d['meshes']
 print(hashlib.sha256(p.read_bytes()).hexdigest(),p,file=checks)
 print(p,len(ids),d['triangles'])
 return ids,d['triangles']
allids=set()
for p in sorted(Path('Interiors').glob('*.ifc')):
 ids,n=read(p)
 assert not allids.intersection(ids)
 allids.update(ids)
 assert (len(ids),n)==db.execute('select count(*),sum(faces) from geometry where layer=?',(p.stem,)).fetchone()
assert read('Public-Interiors.ifc')==(allids,db.execute('select sum(faces) from geometry').fetchone()[0])
assert read('InteriorDetail/Skylight.ifc')[0]<=allids
print('Exact interior union, triangle counts and splitter subset passed')
