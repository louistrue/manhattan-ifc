from library import *
from pathlib import Path
exec('from library import *\nfrom fontTools.ttLib'+Path('shop.py').read_text().split('from fontTools.ttLib')[1].split('tree=cKDTree')[0])
out=open('corner.jsonl','wb')
p=np.array([-520.374,-6648.093]);z0=elev(p[None,:])[0]+.17
metal='#6e7271';white='#efeede';brown='#733e2c';black='#1c2224'
def start(tag,axis):
 global groups,label,u,r
 groups=defaultdict(lambda:[[],[]]);label=tag;u=np.array(axis);u=u/np.linalg.norm(u);r=np.array([u[1],-u[0]])
def pt(x,y,z):return (*(p+x*u+y*r),z+z0)
def face(c,vs):
 v,t=groups[c];k=len(v)
 v.extend(vs)
 for i in range(1,len(vs)-1):t.append([k,k+i,k+i+1])
def panel(c,a,b,z,H,y):face(c,[pt(a,y,z),pt(b,y,z),pt(b,y,H),pt(a,y,H)])
def end():
 for c,(v,t) in groups.items():write(out,'Broadway and Broome | '+label,c,v,t)
def circle(c,x,y,z,R,steps=24):
 face(c,[pt(x+R*math.cos(i*math.tau/steps),y,z+R*math.sin(i*math.tau/steps)) for i in range(steps)])
def letters(word,x,y,z,w,h):
 glyphs=[glyph(g) for g in word];scale=w/sum(b for a,b in glyphs);v,t=groups[white]
 for rings,advance in glyphs:
  for poly in rings:
   xy,tri,ends=plane(poly);t.extend(tri+len(v));v.extend(pt(x+i*scale,y,z+j*h/1493) for i,j in xy)
  x+=advance*scale
for name,axis,z in [('Broadway',(-.5365,-.8439),3.28),('Broome St',(.8869,-.462),3.66)]:
 for flip in [1,-1]:
  start(name+' | historic district blade',np.array(axis)*flip)
  m=-flip*.635;w=.69
  panel(metal,m-w,m+w,z-.167,z+.167,.064)
  panel(white,m-w+.009,m+w-.009,z-.159,z+.159,.068)
  panel(brown,m-w+.02,m+w-.02,z-.149,z+.149,.072)
  letters(name,m-.61,.082,z-.076,1.114,.177)
  for a in (-.048,.048):circle(metal,a,.088,z,.014,12)
  for h in (-.09,.09):panel(metal,m+.565,m+.616,z+h,z+h+.009,.081)
  end()
start('LED stop hand and countdown',(.876,-.483))
# face normal is SW
panel(black,.101,.339,2.625,2.946,.189)
for i,line in enumerate(['0010100','0111110','0111110','0111110','0111111','1111111','1111111','0111110','0011100']):
 for k,state in enumerate(line):
  if state=='1':circle('#fe693c',.22+(k-3)*.022,.196,2.789+(.102-i*.024),.009,9)
for i,z in enumerate([4.3175,4.0875,3.8575]):
 panel(black,-.779,-.581,z-.09,z+.09,.17)
 circle('#2c3232',-.68,.177,z,.092)
 circle(['#831717','#634315','#0c422f'][i],-.68,.182,z,.078)
 for a in range(-6,7):
  for b in range(-6,7):
   if a*a+b*b<36:circle(['#ff4926','#76532a','#175343'][i],-.68+.012*a,.19,z+.012*b,.0049,7)
end()
