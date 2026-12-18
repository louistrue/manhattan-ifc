from catalog import *
from library import *
import hashlib,shutil
db=database('Landmarks.sqlite')
db.execute("attach database 'Interiors.sqlite' as prev")
db.execute('delete from geometry')
db.execute("insert into geometry select * from prev.geometry where layer not in ('empire','guggenheim')")
db.commit()
Path('Landmarks').mkdir(exist_ok=True)
Path('LandmarkSources').mkdir(exist_ok=True)
for slug in new:
 src=mesh(slug)
 assert hashlib.sha256(src.read_bytes()).hexdigest()==Path('TowerViews/'+slug+'.sha').read_text(),slug
 for i,line in enumerate(open(src,'rb')):
  n,c,v,t,*more=j.loads(line)
  layer='crystals' if slug=='park432' and n=='Lasvit | faceted crystal' else slug
  put(db,layer,f'{slug}-l3-{i}',labels[slug]+' | '+n if labels[slug] not in n else n,c,v,t)
 shutil.copyfile(src.with_suffix('.md'),'LandmarkSources/'+slug+'.md')
 shutil.copyfile(src.with_name('cameras.json'),'LandmarkSources/'+slug+'-cameras.json')
db.commit()
summary(db)
assert db.execute("select sum(faces) from geometry where layer='crystals'").fetchone()[0]==111400*8
# Supplemental city slices share product GUIDs with the master. Do not overlay on those same parts.
import subprocess
city=database()
for name,cond in [('Skyline',"layer='blocks' and height>60 and key!='blocks-21543'"),('Tower-Shells',"layer='towers' and name!='Empire State Building' and key not in ('towers-125','towers-126')")]:
 with subprocess.Popen(['node','writer.mjs','Landmarks/'+name+'.ifc'],stdin=subprocess.PIPE) as proc:
  for p, in city.execute('select packet from geometry where '+cond):proc.stdin.write(p+b'\n')
  proc.stdin.close();assert proc.wait()==0
