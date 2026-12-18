from library import *
from lxml import etree
from scipy.spatial import cKDTree
stores=[]
for path in ['soho.osm','../wtc.osm','../times.osm']:
 for node in etree.parse(path).iter('node'):
  a={t.get('k'):t.get('v') for t in node}
  if 'name' in a and ('shop' in a or a.get('amenity') in ['bar','pub','restaurant','fast_food','cafe','bank','pharmacy']):
   x,y=ll(np.array([[float(node.get('lon')),float(node.get('lat'))]]))[0]
   stores.append((x,y,a['name']))
   if math.hypot(x+518,y+6643)<44:print(round(x),round(y),a['name'])
print(len(stores))
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
class Pen(BasePen):
 def _moveTo(self,p):self.xy=[p]
 def _lineTo(self,p):self.xy.append(p)
 def _qCurveToOne(self,c,p):
  a=self.xy[-1]
  for t in (.25,.5,.75,1):self.xy.append(tuple((1-t)**2*i+2*t*(1-t)*j+t*t*k for i,j,k in zip(a,c,p)))
 def _closePath(self):
  if len(self.xy)>2:self.poly=self.poly.symmetric_difference(s.Polygon(self.xy).buffer(0))
font=TTFont('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf');gs=font.getGlyphSet();cmap=font.getBestCmap()
from functools import lru_cache
@lru_cache(None)
def glyph(c):
 g=gs[cmap.get(ord(c),'space')];pen=Pen(gs);pen.poly=s.Polygon();g.draw(pen)
 return list(polys(pen.poly.simplify(9))),g.width+120
tree=cKDTree(np.array(stores,dtype=object)[:,:2].astype(float));walls=[]
for row in open('walls.jsonl','rb'):
 d,q,f,_=j.loads(row)
 if not f:continue
 code,bid,year,retail,office,levels,g,base,height,cx,cy,stone=d
 x,y,u,v,w,L,H=q
 if L>base+1.25 or w<4 or not (retail or office) or not any((cx-X)**2+(cy-Y)**2<R*R for X,Y,R in [(-519,-6643,232),(635,-2610,195),(-1610,-7620,185)]):continue
 for i in tree.query_ball_point([x+w*u/2,y+w*v/2],w/2+9):
  X,Y,name=stores[i];t=(X-x)*u+(Y-y)*v;off=(X-x)*v-(Y-y)*u
  if not -.45<t<w+.45 or not -8<off<2:continue
  n=min(90,max(1,round((H-base)/(height/levels))))
  start=base+min((H-base)*.75,(H-base)/(n+.24)*1.24) if n>1 else H-.22
  walls.append((abs(off),i,code,t,w,start,x,y,u,v,bid))
out=open('signs.jsonl','wb');used=set();slots=set()
for dist,i,code,t,w,start,x,y,u,v,bid in sorted(walls):
 if i in used or (x,y) in slots:continue
 slots.add((x,y));used.add(i)
 name=stores[i][2];word=name.upper()[:26]
 letters=[glyph(c) for c in word];length=sum(r[1] for r in letters)
 scale=min(.000393,(w-.72)/length)
 m=max(.35+length*scale/2,min(t,w-.35-length*scale/2));a=m-length*scale/2
 z=start-.515
 def pt(h,k,d):return (x+u*h+v*d,y+v*h-u*d,k)
 vs=[];ts=[]
 for rings,advance in letters:
  for p in rings:
   xy,tri,ends=plane(p);ts.extend(tri+len(vs));vs.extend(pt(a+dx*scale,z+(dy-740)*scale,.292) for dx,dy in xy)
  a+=advance*scale
 label=f'{name} | OSM vicinity | inferred sign on BIN {bid}'
 if not vs:continue
 write(out,label,'#ffefd0',vs,ts)
 width=length*scale*.5+.134
 write(out,label+' fascia','#b73336' if name=='Miniso' else ['#423c36','#282e33','#4a3028','#283a33'][i%4],[pt(m+h,z+k,.271) for h,k in [(-width,-.228),(width,-.228),(width,.228),(-width,.228)]],[[0,1,2],[0,2,3]])
print('signs',len(used))
