"""Run from V2 in a copy of the study, preserving all original thresholds."""
from snapshot import *
from build import build,flush
from cuts import cut
from shapely import Polygon
import study_render as render
from PIL import Image
def door(k,t):
 def mesh(i):
  return np.asarray(j.loads(src.execute('select packet from geometry where key=?',(f'entry-{k}-{i}',)).fetchone()[0])[4])
 sill=mesh(3);lintel=mesh(1)
 n=sill.mean(0)[:2]-lintel.mean(0)[:2];n/=np.linalg.norm(n)
 u=np.array([-n[1],n[0]]);o=sill.mean(0)[:2]-.18*n
 z=sill[:,2].min()
 def P(x,h,v):return np.r_[o+u*x+n*v,z+h]
 mask=Polygon([P(x,0,y)[:2] for x,y in [(-1.56,-.85),(1.56,-.85),(1.56,.85),(-1.56,.85)]])
 def rows():return d.execute("select packet from geometry where layer=? and name like '%Exterior glazing%' and height<? and west<? and east>? and south<? and north>?",(k,z+22,*[mask.bounds[i] for i in (2,0,3,1)])).fetchall()
 if k!='empire':assert sum(cut(p,mask,z+2.94,z-.06) for p, in rows()),k
 for p, in rows():
  *_,v,f=j.loads(p)
  A,B,C=np.array(v)[f].transpose(1,0,2);E=B-A;F=C-A;D=np.r_[n,0]
  q=np.cross(D,F);det=(E*q).sum(1);ok=abs(det)>1e-9;det[~ok]=1
  for x in (-.85,0,.85):
   for h in (.7,1.95):
    r=P(x,h,-.6)-A;U=(r*q).sum(1)/det;cross=np.cross(r,E)
    W=(cross*D).sum(1)/det;T=(F*cross).sum(1)/det
    assert not (ok&(U>=0)&(W>=0)&(U+W<=1)&(T>=0)&(T<=1.2)).any(),k
 if k not in ('empire','rainbow','aspire','summit','chrysler','woolworth'):return
 def beam(x,h,X,H,w,c,g):t.brace(c,*local(t,[P(x,h,g),P(X,H,g)]),w)
 bronze='#997650';stone='#cdbfa6';dark='#48505a'
 if k in ('empire','rainbow','chrysler','woolworth'):
  span,height,side={'empire':(4.05,13.5,9.25),'rainbow':(4.27,11.28,8.23),'chrysler':(3.8,8,6),'woolworth':(3.92,8.5,7.2)}[k]
  for i in [-1,0,1]:
   x=i*(span+.58);w=span if not i else span-.31;H=side if i else height
   for row in (-1,1):
    a=x+row*w/2
    beam(a,0,a,H,.44,stone,.21)
    for offset in (-.12,0,.12):beam(a+offset,0,a+offset,H,.041,bronze,.45)
    if i:beam(x+row*.85,0,x+row*.85,3.06,.12,dark,.32)
   beam(x-w/2,H,x+w/2,H,.39,stone,.26)
   for h in np.arange(3.26,H,.61):beam(x-w/2,h,x+w/2,h,.055,bronze,.215)
   for a in np.linspace(x-w/2+.25,x+w/2-.25,9):beam(a,3.2,a,H,.083,bronze,.29)
  if k=='empire':
   for sign in (-1,1):
    for row in range(9):
     a=sign*(2.25+row*.36)
     beam(a,10.5+row*.12,a+sign*1.38,12.4+row*.055,.19,'#aaa395',.46+row*.012)
 else:
  w,h=(21.03,19.2) if k=='aspire' else (19.6,21.34)
  for x in np.linspace(-w/2,w/2,17):
   beam(x,3.25 if abs(x)<2 else 0,x,h,.09,'#adbcc0',.71)
  for y in np.linspace(3.3,h,9):beam(-w/2,y,w/2,y,.076,'#b4bec2',.72)
  if k=='summit':
   for sign in (-1,1):beam(2*sign,0,sign*w/2,h,.49,'#bcc2bf',.81)
 t.slug=k;t.id=90000
 flush(t,'Street portal and architectural metalwork',j.loads(d.execute("select info from storeys join geometry using(key) where layer=? and info like '%001%' limit 1",(k,)).fetchone()[0]))
def main():
 data=j.loads(Path('audit/levels.json').read_bytes())
 sheet=Image.new('RGB',(1500,1800))
 for i,k in enumerate(sys.argv[1:] or labels):
  print(k,flush=True)
  if k!='empire':build(k,data[k])
  t=get(k)
  door(k,t)
  d.commit()
  count=d.execute('select count(*),sum(faces) from geometry where layer=?',(k,)).fetchone()
  print(k,*count,flush=True)
  render.db.execute('delete from geometry')
  for p, in d.execute('select packet from geometry where layer=?',(k,)):render.put(*j.loads(p))
  H=d.execute('select max(height) from geometry where layer=?',(k,)).fetchone()[0]-t.z
  name='../views/'+k
  render.render(name,np.r_[t.o,t.z+H*.5],np.r_[np.array([.55,-1])@t.rotation,.28],H*.69,aspect=.625,res=500)
  sheet.paste(Image.open(name+'.png').resize((300,480)),(i%5*300,i//5*480))
  sheet.crop((0,0,1500,1440)).save('../views/skyline.jpg',quality=93)
 from civic import civic
 civic()
 assert not d.execute('select key from storeys except select key from geometry').fetchone()
if __name__=='__main__':main()
