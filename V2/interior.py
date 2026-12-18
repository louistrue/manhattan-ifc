from library import *
class Draw:
 def __init__(self,path,center,u=(1,0),z=0):
  self.o=np.r_[center,z];u=np.array(u)/np.linalg.norm(u)
  self.M=np.array([[*u,0],[-u[1],u[0],0],[0,0,1]])
  self.groups=defaultdict(lambda:([],[]));self.file=open(path,'wb')
 def add(self,n,c,v,t):
  a,b=self.groups[n,c]
  if len(a)+len(v)>18500:self.flush(n,c);a,b=self.groups[n,c]
  b.extend(np.asarray(t)+len(a));a.extend(v)
 def flush(self,n,c):
  v,t=self.groups.pop((n,c));write(self.file,n,c,self.o+np.array(v)@self.M,t)
 def close(self):
  for n,c in list(self.groups):self.flush(n,c)
  self.file.close()
 def box(self,n,c,A,B):
  a,b,z=A;x,y,h=B
  self.add(n,c,[(i,k,l) for l in (z,h) for i,k in [(a,b),(x,b),(x,y),(a,y)]],[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
 def quad(self,n,c,a,b,d,e):self.add(n,c,[a,b,d,e],[[0,1,2],[0,2,3]])
 def tube(self,n,c,P,Q,r,R=None,m=6):
  p=np.array(P,float);q=np.array(Q,float);axis=q-p;axis/=float(np.linalg.norm(axis)) if axis.dtype.kind=='f' else 1.
  a=np.cross(axis,[0.,0.,1.] if abs(axis[2])<.92 else [1.,0.,0.]);a/=np.linalg.norm(a);b=np.cross(axis,a)
  u=np.arange(m)*math.tau/m;ring=np.cos(u[:,None])*a+np.sin(u[:,None])*b
  t=[]
  for i in range(m):
   j1=(i+1)%m;t.extend([(i,j1,m+j1),(i,m+j1,m+i)])
  self.add(n,c,np.vstack([p+r*ring,q+(R if R!=None else r)*ring]),t)
