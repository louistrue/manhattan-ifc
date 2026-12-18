from catalog import *
from library import *
import towers,subprocess
from shapely import Polygon,constrained_delaunay_triangles,orient_polygons
base=15.28
plans=j.loads(Path('extension/esbstack/levels.json').read_bytes())
heights={p['level']:p['z'] for p in plans}
assert set(heights)==set(range(1,103))|{-2,-1} and heights[102]==381
tw=towers.Tower(labels['empire'],j.loads(Path('../towers-footprints.json').read_bytes())[labels['empire']])
center=tw.center-towers.ORIGIN
db=database('Landmarks.sqlite')
db.execute("delete from geometry where layer='empire'")
records=defaultdict(list)
def add(level,name,c,v,t,kind):
 key=f'esb-{kind}-{level}-{len(records[level])}'
 put(db,'empire',key,'Empire State Building | '+name,c,v,t)
 records[level].append(key)
for kind,path in [('structure',mesh('esbstack')),('public','empire/empire.jsonl'),('suite',mesh('suite'))]:
 for line in open(path,'rb'):
  n,c,v,t,*extra=j.loads(line);v=np.asarray(v,float)
  n=n.removeprefix('Empire State Building | ')
  level=1 if n.split()[0]=='G' else int(n.split()[0])
  if kind=='public' and level==102:v[:,2]+=2.82
  if kind=='structure' and 30<=level<=71:
   # Align south shaft bank and associated steel line throughout the straight shaft zone.
   xy=(v[:,:2]-center)@tw.rotation.T
   y=xy[:,1];mask=(y<-1)&(y>-13)
   y[mask]=np.interp(y[mask],[-13,-11.63,-1],[-9,-6.75,-1])
   v[:,:2]=xy@tw.rotation+center
  add(level,n,c,v,t,kind)
for k,hi in [(-2,-4.5),(-1,-1.04)]:
 for loop in [tw.footprint.exterior,*tw.footprint.interiors]:
  tw.ring_strip('#968c7f',[(x,y,heights[k]-.30) for x,y in list(loop.coords)[:-1]],[(x,y,hi) for x,y in list(loop.coords)[:-1]])
 for c,(v,t) in tw.parts.items():
  a=np.array(v);a[:,:2]=a[:,:2]@tw.rotation+center;a[:,2]+=base
  add(k,str(k)+' Exterior | basement retaining walls',c,a,t,'shell')
 tw.parts.clear()
# Rebuild setbacks as annular roofs. Break facade by real level so isolating a floor shows its own windows.
from towers import ART,ROCK,SILVER,rect,round_ring
def send(level):
 for color,(v,t) in tw.parts.items():
  a=np.array(v);a[:,:2]=a[:,:2]@tw.rotation+center;a[:,2]+=base
  add(level,str(level)+' Exterior | piers, spandrels and windows',color,a,t,'shell')
 tw.parts.clear()
def band(a,b,mat):
 tw.ring_strip(mat.shell,a,b)
 tw.clad(a,b,mat)
def roof(z,poly):
 for tri in orient_polygons(constrained_delaunay_triangles(poly)).geoms:
  tw.sheet('#aba392',[(x,y,z) for x,y in list(tri.exterior.coords)[:3]])
x,y=4.6,.1
tiers=[(17.2,0,0),(26,128.4,57.6),(84,93.8,49.9),(96,71.4,49.9),(117,69.7,41),(264,56.4,41),(295,52.4,36.8),(317,44.7,28.9),(326,42.1,26.5),(335,27.2,17.5)]
last=None
for top,w,d in tiers:
 shape=Polygon([p[:2] for p in rect(0,w,d,x+(3.2 if top==335 else 0),y)]) if w else tw.footprint
 low=last or -1.04
 if last:roof(last,prev.symmetric_difference(shape))
 levels=[low]+[z for k,z in heights.items() if k>1 and low+.75<z<top-.75]+[top]
 for a,b in zip(levels,levels[1:]):
  level=max([1]+[k for k,z in heights.items() if z<=a+.75])
  for loop in [shape.exterior,*shape.interiors]:
   def ring(z):return [(u,v,z) for u,v in list(loop.coords)[:-1]]
   band(ring(a),ring(b),ART)
  send(level)
 last=top;prev=shape
roof(335,prev.symmetric_difference(Polygon([p[:2] for p in rect(335,23,17,x,y)])))
tw.loft('#b2a792',[rect(335,23,17,x,y),rect(339,16,14.5,x,y),rect(342,14,13.7,x,y)],False)
for a,b in zip([(342,14,13.7,x,y,0),(351,11.7,11.3,x,y,2.3)],[(351,11.7,11.3,x,y,2.3),(359,11,11,x,y,2.1)]):
 band(rect(*a[:-1],max(.001,a[-1])),rect(*b),ROCK)
send(89)
for i in range(8):
 a=i*math.tau/8
 tw.brace('#d7cbb4',(x+6.2*math.cos(a),y+6.2*math.sin(a),347),(x+4.9*math.cos(a),y+4.9*math.sin(a),374),.7)
tw.loft(SILVER,[round_ring(h,r,x,y,8) for h,r in [(359,5.9),(372,5.5),(378,5.20),(381,5.20)]],False)
roof(359,Polygon([p[:2] for p in rect(359,11,11,x,y,2.1)]).symmetric_difference(Polygon([p[:2] for p in round_ring(359,5.9,x,y,8)])))
send(96)
tw.ring_strip('#7393a2',round_ring(381,5.20,x,y,8),round_ring(383.45,5.20,x,y,8))
tw.mast(SILVER,[(383.45,5.2),(383.74,5.2),(384.3,3.4)],x,y,n=8)
tw.mast('#b9b8b4',[(384.3,3.4),(391,2.4),(403,1.8),(415,.90),(430,.75),(443.1792,.16)],x,y)
for h,r in [(392,2.5),(405,1.32),(419,.93),(433,.63)]:tw.mast(SILVER,[(h-.45,r),(h+.45,r)],x,y)
send(102)
db.commit()
def write(path,subset,omit=False):
 with subprocess.Popen(['node','levels-writer.mjs',path],stdin=subprocess.PIPE) as proc:
  for k in subset:
   category={1:'Lobby',2:'Visitor galleries',42:'Suite 4205',80:'Exhibits',86:'Main observatory',102:'Mast observatory'}.get(k,'Estimated mast landing' if k>=87 else 'Structure')
   info=dict(label=(f'B{-k}' if k<0 else f'{k:03}')+' | '+category,z=round(base+heights[k],3),description='Published deck datum' if k in [86,102] else 'Reconstructed level, estimated elevation')
   for key in records[k]:
    if omit and '-shell-' in key:continue
    p=db.execute('select packet from geometry where key=?',(key,)).fetchone()[0]
    proc.stdin.write(p[:-1]+b','+j.dumps(info)+b']\n')
  proc.stdin.close();assert proc.wait()==0
write('Interiors/empire.ifc',heights)
write('Landmarks/Empire-Structure-and-Rooms.ifc',heights,True)
write('Landmarks/Suite-4205.ifc',[42])
