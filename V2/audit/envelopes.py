import os
if os.getenv("SKY_INPUT"):from snapshot import *
else:from inspect_model import *
from towers import rect,Facade,ART,GLASS,MIRROR,GRID,STEINWAY,WHITE,VANDERBILT
import shapely as sh
from shapely import Polygon,box
class Profile(towers.Tower):
 def __init__(self,slug):
  self.__dict__.update(get(slug).__dict__);self.slug=slug;self.bands=[];self.decor=[];self.segments=[]
  towers.DESIGNS[self.name](self)
  if slug=='aspire':
   h=45.72/math.sqrt(2)
   self.section(MIRROR,rect(56.7,61,61,cut=.035),rect(416.97,2*h,2*h,cut=h-.035))
  if slug=='summit':
   self.bands=[b for b in self.bands if b[1]<=250]
   self.prism(VANDERBILT,[(250,48,43,0,-1),(319.4,40,40,0,-1),(332.03,40,40,0,-1)])
   contour=[(-13,-11),(-1.2,-11),(-1.2,-16.5),(19.3,-16.5),(19.3,10),(-13,10)]
   self.section(VANDERBILT,[(x,y,332.03) for x,y in contour],[(x,y,336.6) for x,y in contour])
   self.prism(VANDERBILT,[(336.6,22,20,8,-6),(373,22,20,8,-6),(396,17,16,9,-9)])
  if slug=='steinway':
   self.prism(STEINWAY,[(11,19,29,0,.5),(21,19,29,0,.5)])
  if slug=='park432':
   for lo,hi in [(86,95.5),(152,161.5),(217,226.5),(281,290.5),(347,356.5)]:
    for i in (-1,1):
     for k in (-1,1):
      u=-11.9+i*13.45;v=16.7+k*13.45
      self.prism(GRID,[(lo,2.05,2.05,u,v),(hi,2.05,2.05,u,v)])
  if os.getenv("SKY_INPUT"):
   from profiles import refine
   refine(self)
 def section(self,mat,a,b):
  self.bands.append((a[0][2],b[0][2],np.array(a,float),np.array(b,float),mat))
 def ground(self,mat,h):
  if self.slug=='steinway':h=11
  if self.slug=='cps220':bottom=-7.65
  elif self.slug=='summit':bottom=-6.2
  else:bottom=-1.05
  if self.slug=='wtc3':
   a=np.vstack([local(self,v)[:,:2] for _,_,_,_,v,f in records(self.slug)])
   self.footprint=sh.orient_polygons(self.footprint.union(sh.MultiPoint(a).convex_hull.buffer(.09,join_style='mitre')))
  for p in sh.get_parts(self.footprint):
   xy=list(p.exterior.coords)[:-1]
   self.section(mat,[(x,y,bottom) for x,y in xy],[(x,y,h) for x,y in xy])
 def prism(self,mat,levels,**kwargs):
  if self.slug=='steinway' and levels[0][0]==9:levels=[(11,*levels[0][1:]),*levels[1:]]
  if self.slug=='rainbow' and levels[0][0]==251 and levels[-1][0]==252.5:return
  if self.slug=='one57' and levels[0][0]==221:levels=[(223,*levels[0][1:]),*levels[1:]]
  for a,b in zip(levels,levels[1:]):self.section(mat,rect(*a),rect(*b))
 def loft(self,c,rings,caps=True):
  if self.slug=='chrysler' and rings[0][0][2] in (225,237,247,256,264,272,278):
   h=rings[0][0][2];start=max(h,231);stop={225:237,237:247,247:256,256:264,264:272,272:278,278:288}[h]
   a,b=np.array(rings[0]),np.array(rings[1])
   def cut(z):return a+(b-a)*((z-h)/(b[0,2]-h))
   self.section(Facade(c,(c,),c,5,6,.6,.65),cut(start),cut(stop))
   return
  if self.slug in ['edge','park432']:return
  if self.slug=='steinway':
   rings[0]=rect(75,16,14,-.5,-18)
   for a,b in zip(rings,rings[1:]):self.section(ART,a,b)
   return
  if self.slug=='woolworth' and rings[0][0][2]==213:
   for a,b in zip(rings,rings[1:]):self.section(Facade(c,(c,),c,3,5,.36,.47),a,b)
   return
  towers.Tower.loft(self,c,rings,caps)
 def sheet(self,c,points):
  if not hasattr(self,'id') and (self.slug=='edge' or self.slug=='aspire' and len(points)==4 and points[0][2]==56.7):return
  towers.Tower.sheet(self,c,points)
 def clad(self,*args,**kwargs):pass
 def ring(self,b,z):
  lo,hi,a,d,mat=b
  return a+(d-a)*((z-lo)/(hi-lo))
 def rings(self,z):
  return [self.ring(b,z) for b in self.bands if b[0]<=z<b[1]]
 def area(self,z):
  return sh.union_all([Polygon(p[:,:2]) for p in self.rings(z)])
