from cuts import *
from envelopes import Profile
from halls.build import Mesh
# Direction in the tower's street grid. Offset follows the lateral grid axis.
targets={'empire':(1,0,.5),'aspire':(0,-1,0),'centralpark':(0,-1,0),'chrysler':(-1,0,0),'cps220':(0,1,0),'edge':(1,0,0),'one57':(0,-1,0),'park432':(1,0,0),'rainbow':(1,0,0),'steinway':(0,-1,0),'summit':(1,0,0),'west53':(0,-1,0),'woolworth':(1,0,0),'wtc3':(-1,0,0),'wtc4':(-1,0,0)}
def threshold(slug,params):
 t=Profile(slug);x,y,h=params
 edges=[]
 for p in polys(t.area(1.5)):
  for a,b in zip(p.exterior.coords,list(p.exterior.coords)[1:]):
   a,b=np.array(a),np.array(b);L=np.linalg.norm(b-a)
   if L<4.1:continue
   u=(b-a)/L;v=np.array([u[1],-u[0]])
   if v@[x,y]<.76:continue
   mid=a+np.clip((np.array([h,h])-a)@u,1.95,L-1.95)*u
   score=mid@[x,y]-.65*abs(mid@[abs(y),abs(x)]-h)
   edges.append((score,mid,u,v))
 _,mid,u,v=max(edges,key=lambda e:e[0])
 origin=mid@t.rotation+t.o;u=u@t.rotation;v=v@t.rotation
 def at(x,y):return origin+u*x+v*y
 z=t.z+.035
 if slug=='empire':z+=.27
 if slug in ['wtc3','wtc4','woolworth','chrysler','steinway']:z+=.05
 length=2.65
 outer=at(0,length);ground=float(elev(outer[None])[0])+.135
 # Clip only the facade. Restrict vertically to the doorway and retain the spandrel.
 mask=Polygon([at(i,j) for i,j in [(-1.56,-.4),(1.56,-.4),(1.56,.4),(-1.56,.4)]])
 def rows():return d.execute("select key,packet from geometry where layer=? and (name like '%Exterior glazing%' or key like 'esb-shell-1-%') and height<? and west<? and east>? and south<? and north>?",(slug,z+22,*[mask.bounds[i] for i in (2,0,3,1)])).fetchall()
 ids=rows();changed=sum(cut(p,mask,z+2.94,z-.06) for k,p in ids)
 assert changed,(slug,origin,z,len(ids))
 # Check three horizontal rays at two heights against the finished outer wall.
 rays=0
 for _,p in rows():
  *_,V,T=j.loads(p);tri=np.array(V)[T]
  for shift in [-.85,0,.85]:
   for height in [.7,1.95]:
    A=tri[:,0];e=tri[:,1]-A;f=tri[:,2]-A;direction=np.r_[v,0]
    q=np.cross(direction,f);den=(q*e).sum(1);good=abs(den)>1e-9;den[~good]=1
    r=np.r_[at(shift,-.3),z+height]-A;U=(r*q).sum(1)/den;P=np.cross(r,e)
    W=P@direction/den;D=(P*f).sum(1)/den
    rays+=int((good&(U>=0)&(W>=0)&(U+W<=1)&(D>=0)&(D<=.6)).sum())
 assert rays==0,(slug,rays)
 m=Mesh((*origin,0),u)
 def panel(name,color,a,b):
  m.box(name,color,(a[0],-b[1],a[2]),(b[0],-a[1],b[2]))
 for side in [-1,1]:
  panel('Entry jambs','#4a5054',(side*1.57-.09,-.25,z-.34),(side*1.57+.09,.24,z+3.12))
  panel('Jamb inlays','#b9a273',(side*1.57-.035,.24,z+.04),(side*1.57+.035,.265,z+2.92))
 panel('Entrance lintel','#474c51',(-1.69,-.22,z+2.9),(1.69,.31,z+3.18))
 panel('Stone threshold','#a8a29a',(-1.6,-.82,z-.38),(1.6,.27,z))
 panel('Sill strip','#c2b394',(-1.5,.15,z),(1.5,.21,z+.01))
 if abs(ground-z)>.32:
  N=math.ceil(abs(ground-z)/.16)
  for i in range(N):
   top=z+(ground-z)*i/N
   panel('Approach treads','#b3ada4',(-1.6,.27+i*(length-.27)/N,top-.34),(1.6,.27+(i+1)*(length-.27)/N,top))
 else:
  for a,b in [(-1.6,1.6)]:
   q=[(a,-.27,z),(a,-length,ground),(b,-length,ground),(b,-.27,z)]
   m.quad('Sloped entrance apron','#b3ada4',*q)
   for i in range(4):
    A=q[i];B=q[(i+1)%4];m.quad('Apron edge','#938e88',A,(*A[:2],A[2]-.24),(*B[:2],B[2]-.24),B)
 for i,((name,col),batch) in enumerate(m.rows.items()):
  V,T=batch[0];put(d,'thresholds',f'entry-{slug}-{i}',t.name+' | inferred '+name,col,V,T)
 print(slug,origin,z,ground,changed,flush=True)
 return dict(xyz=[*origin,z],outside=[*outer,ground],trianglesCut=changed,blockedFacadeRays=rays)
d.execute("delete from geometry where layer='thresholds'")
checks={k:threshold(k,v) for k,v in targets.items()}
d.execute('delete from storeys where key not in (select key from geometry)')
d.commit()
(out/'Checks/entrances.json').write_bytes(j.dumps(checks,option=j.OPT_INDENT_2|j.OPT_SERIALIZE_NUMPY))
