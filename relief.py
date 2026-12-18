from geo import *
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
import sqlite3
step=60
def make():
 points=[];heights=[]
 for f in features('buildings'):
  p=f['properties'];h=float(p['ground_elevation'] or 0)*.3048
  if 0<h<90:
   c=project(f['geometry']).centroid;points.append([c.x,c.y]);heights.append(h)
 for p in polys(land):
  a=s.get_coordinates(p.exterior.segmentize(23));points.extend(a);heights.extend([1.6]*len(a))
 x,y=np.mgrid[-7200:9601:60,-13200:13201:60]
 xy=np.column_stack([x.ravel(),y.ravel()])
 d,i=cKDTree(points).query(xy,14)
 weights=1/(400+d**2)
 z=(np.sum(np.array(heights)[i]*weights,axis=1)/weights.sum(1)).reshape(x.shape)
 z=gaussian_filter(z,1.15)
 z[~s.contains_xy(land.buffer(120),x,y)]=1.5
 # Flat datum for the reservoir, lake and smaller basins.
 db=sqlite3.connect('Flat.sqlite')
 for item, in db.execute("select packet from geometry where name='Central Park lakes and ponds'"):
  v=np.array(j.loads(item)[4]);coords=np.round(v[:,:2]/60).astype(int)+[120,220]
  for a,b in coords:z[a-1:a+2,b-1:b+2]=31 if (a-120)*.475+(b-220)*.88>22 else 19
 z=gaussian_filter(z,.82)
 np.save('heights.npy',z)
 print(z.min(),z.max(),z.shape)
if __name__=='__main__':make()
else:
 grid=np.load('heights.npy')
 def elev(xy):
  uv=np.asarray(xy)/step+[120,220]
  i,k=np.floor(uv).astype(int).T
  u,w=uv.T-[i,k]
  return (1-np.maximum(u,w))*grid[i,k]+np.minimum(u,w)*grid[i+1,k+1]+np.maximum(0,u-w)*grid[i+1,k]+np.maximum(0,w-u)*grid[i,k+1]
