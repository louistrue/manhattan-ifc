from extension.catalog import *
from library import *
import towers
city=database()
rooms=database('Landmarks.sqlite')
def get(slug):
 name=labels[slug];tw=towers.Tower(name,j.loads(Path('../towers-footprints.json').read_bytes())[name])
 tw.o=tw.center-towers.ORIGIN;tw.z=round(float(elev(tw.o[None,:])[0]),3)
 return tw
def local(tw,v):
 a=np.array(v,dtype=float);a[:,:2]=(a[:,:2]-tw.o)@tw.rotation.T;a[:,2]-=tw.z;return a
def records(slug):
 for p, in rooms.execute("select packet from geometry where layer=? or (layer='crystals' and ?='park432')",(slug,slug)):yield j.loads(p)
if __name__=='__main__':
 for slug in list(labels)[1:]:
  tw=get(slug);a=np.vstack([local(tw,v) for _,_,_,_,v,t in records(slug)])
  zz=np.unique(a[:,2]);g=np.split(zz,np.where(np.diff(zz)>3.4)[0]+1)
  print(slug,tw.z,np.round(tw.footprint.bounds,1),a.min(0).round(1),a.max(0).round(1),[(round(float(x[0]),2),round(float(x[-1]),2)) for x in g])
