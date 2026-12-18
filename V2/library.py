from geo import *
import sqlite3,os,sys,math
from collections import Counter,defaultdict
import relief
relief.grid[:]=np.load('grade.npy')
elev=relief.elev
old=sqlite3.connect('file:../Manhattan.sqlite?mode=ro',uri=True)
def database(name='Manhattan.sqlite'):
 db=sqlite3.connect(name,timeout=120)
 db.execute('create table if not exists geometry(key text primary key,layer text,name text,x real,y real,west real,south real,east real,north real,height real,faces integer,packet blob)')
 return db
def put(db,layer,key,n,col,v,t,a=None):
 v=np.ascontiguousarray(v,dtype=float).round(3);t=np.ascontiguousarray(t,dtype=np.int32)
 if not len(t):return
 assert np.isfinite(v).all() and t.min()>=0 and t.max()<len(v) and col[0]=='#' and len(col)==7,key
 l,r,u=v[t].transpose(1,0,2);cross=np.cross(r-l,u-l)
 t=t[(cross*cross).sum(1)>1e-11]
 if not len(t):return
 x,y,z=v.min(0);X,Y,Z=v.max(0)
 if a is None:a=[(x+X)/2,(y+Y)/2]
 packet=j.dumps([layer,key,n,col,v,t],option=j.OPT_SERIALIZE_NUMPY)
 db.execute('insert into geometry values(?,?,?,?,?,?,?,?,?,?,?,?)',(key,layer,n,*a,x,y,X,Y,Z,len(t),packet))
def summary(db):
 for row in db.execute('select layer,count(*),sum(faces),round(sum(length(packet))/1000000.,1) from geometry group by layer'):print(*row,flush=True)
class Batch:
 def __init__(self,db):
  self.db=db;self.groups=defaultdict(lambda:[[],[]]);self.count=Counter();self.faces=0
 def add(self,layer,xy,col,v,t,desc=''):
  if not len(t):return
  key=layer,int(xy[0]//125),int(xy[1]//125),col,desc
  a,b=self.groups[key]
  if len(a)+len(v)>20000:self.flush(key);a,b=self.groups[key]
  o=len(a);a.extend(v);b.extend(np.asarray(t)+o);self.faces+=len(t)
 def flush(self,k):
  l,x,y,c,desc=k;a,b=self.groups.pop(k);i=self.count[l];self.count[l]+=1
  put(self.db,l,f'{l}-v2-{i}',f'{desc or l} | {x}/{y}',c,a,b)
 def finish(self):
  for k in list(self.groups):self.flush(k)
  self.db.commit()
if __name__=='__main__':
 db=database(os.environ.get('CITY_DB','Manhattan.sqlite'))
 for path in sys.argv[1:]:
  layer=os.path.basename(path).split('.')[0]
  db.execute('delete from geometry where layer=?',(layer,))
  for i,line in enumerate(open(path,'rb')):
   n,c,v,t,*extra=j.loads(line)
   put(db,layer,f'{layer}-v2-{i}',n,c,v,t,extra[0] if extra else None)
  db.commit()
 summary(db)
