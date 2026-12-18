import sys;sys.path.insert(0,".")
from library import *
from pathlib import Path
import re
out=Path('Connected')
d=sqlite3.connect('file:fusion/city.sqlite',uri=True,timeout=120)
d.execute('create table if not exists geometry(key text primary key,layer text,name text,x real,y real,west real,south real,east real,north real,height real,faces integer,packet blob)')
for alias,path in [('v2','Manhattan.sqlite'),('repair','audit/model.sqlite'),('rooms','Landmarks.sqlite')]:
 d.execute(f"attach 'file:{path}?mode=ro' as {alias}")
hosts=['blocks-'+str(a) for a in (17558,17281,38574,40160,21543,43755,4746,12730,12917)]
def project_mesh(p):
 *_,v,t=j.loads(p);a=np.asarray(v)[t][:,:,:2];ab=a[:,1]-a[:,0];ac=a[:,2]-a[:,0];a=a[abs(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0])>1e-7]
 return s.union_all(s.polygons(a))
def replace(k,p,v,f):
 layer,key,n,c,*_=j.loads(p);assert k==key
 d.execute('delete from geometry where key=?',(k,))
 if len(f):
  ids,inv=np.unique(f,return_inverse=True);put(d,layer,key,n,c,np.asarray(v)[ids],inv.reshape(-1,3))
if __name__=='__main__':
 d.executescript('drop table if exists main.storeys; create table main.storeys(key text primary key,info text);delete from geometry;')
 d.execute("""insert into geometry select * from v2.geometry where layer not in ('places','times','haughwout','bridges','liberty','towers') and key not in ("""+','.join('?'*len(hosts))+')',hosts)
 d.execute('insert into geometry select * from repair.geometry')
 d.execute("insert into geometry select * from rooms.geometry where layer in ('empire','guggenheim','visitors')")
 d.execute('insert into storeys select * from repair.storeys')
 z={p['level']:round(15.28+p['z'],3) for p in j.loads(Path('extension/esbstack/levels.json').read_bytes())}
 for k, in d.execute("select key from geometry where layer='empire'"):
  i=int(re.match('esb-[a-z]+-(-?[0-9]+)-',k)[1]);info=dict(label=f'B{-i}' if i<0 else f'{i:03}',z=z[i],description='Empire State Building reconstructed level')
  d.execute('insert into storeys values (?,?)',(k,j.dumps(info).decode()))
 d.commit()
 masks=[]
 for k in hosts:
  a=project_mesh(d.execute("select packet from v2.geometry where key=?",(k,)).fetchone()[0]);masks.append(a.buffer(.58))
 mask=s.union_all(masks);s.prepare(mask)
 dropped=Counter();changed=Counter()
 for k,p in d.execute("select key,packet from geometry where layer in ('upper','frontage','cisterns','craft') and ("+' or '.join('west<=? and east>=? and south<=? and north>=?' for a in masks)+')',[x for a in masks for x in [a.bounds[2],a.bounds[0],a.bounds[3],a.bounds[1]]]).fetchall():
  l,_,n,c,v,t=j.loads(p);t=np.array(t);v=np.array(v);xy=v[t].mean(1)
  hit=s.contains_xy(mask,*xy[:,:2].T)
  if hit.any():
   replace(k,p,v,t[~hit]);dropped[l]+=int(hit.sum());changed[l]+=1
 d.commit()
 Path('Connected/Checks/integration.json').write_bytes(j.dumps(dict(replaced=hosts,overlayTrianglesRemoved=dropped,overlayBatchesChanged=changed),option=j.OPT_INDENT_2))
 summary(d)
 d.close()
 import subprocess
 subprocess.run(['bash','fusion/prepare'],check=True)
