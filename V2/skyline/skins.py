"""Profiles for the relief of glass, fins and punched concrete openings."""
import numpy as np,math
def detail(t,a,b,d,c,mat,index,low,high):
 k=t.slug;L=np.linalg.norm(b-a);H=high-low
 if L<.005:return True
 n=np.cross(b-a,d-a);n/=max(1e-10,np.linalg.norm(n))
 if k=='aspire' and low>=415.14:
  t.sheet('#ced5d6',[a,b,c,d]);return True
 if k=='park432' and low>=13 and L<3:
  t.sheet('#d9d5cd',[a,b,c,d]);return True
 if low<-.1 or H<1.15 or L<1:return False
 def pt(x,y,h=0):return (a+(b-a)*x)*(1-y)+(d+(c-d)*x)*y+n*h
 def q(x,X,y,Y,color,h=0,g=None):
  g=h if g is None else g
  t.sheet(color,[pt(x,y,h),pt(X,y,h),pt(X,Y,g),pt(x,Y,g)])
 if k=='park432' and L>27 and low>=13:
  u=max(.055,(1-3.048/H)/2)
  q(0,1,0,u,mat.shell);q(0,1,1-u,1,mat.shell)
  for i in range(6):
   x=(i+.5)/6;l=x-1.524/L;r=x+1.524/L
   q(i/6,l,u,1-u,mat.shell);q(r,(i+1)/6,u,1-u,mat.shell)
   q(l,r,u,1-u,mat.glass[(i+int(low*.21))%3],-.24)
   for j,h in [(l,r),(r,l)]:
    t.sheet('#b5b5af',[pt(j,u),pt(j,1-u),pt(j,1-u,-.24),pt(j,u,-.24)])
   for y in (u,1-u):q(l,r,y,y,'#999b96',0,-.24)
  return True
 if k=='steinway' and abs(n[0])>.85 and low>=21:
  N=max(1,round(L/1.1))
  for i in range(N):
   f=(.5+.5*math.cos(low/16+i*.53))*.28
   x=i/N;y=(i+.58)/N;z=(i+1)/N
   q(x,y,0,1,'#805d44')
   for l,r,h,g,col in [(y,(y+z)/2,0,.15+f,'#dcc099'),((y+z)/2,z,.15+f,0,'#ac8863')]:
    t.sheet(col,[pt(l,0,h),pt(r,0,g),pt(r,1,g),pt(l,1,h)])
   t.brace('#b08855',pt(x,0,.055),pt(x,1,.055),.084)
  return True
 if k=='centralpark' and low<37 and abs(n[1])>.7:
  count=max(2,round(L/1.4)*3)
  for i in range(count):
   x=i/count;X=(i+1)/count
   h,g=[.33*math.sin(math.tau*j/12) for j in (i,i+1)]
   t.sheet('#638392' if h<g else '#92a6ad',[pt(x,0,h),pt(X,0,g),pt(X,1,g),pt(x,1,h)])
   t.brace('#bbc1c0',pt(x,0,h),pt(x,1,h),.072)
  return True
 if k not in ('summit','one57','aspire','wtc3','wtc4','rainbow','cps220','woolworth','chrysler','centralpark'):return False
 stone=k in ('rainbow','cps220','woolworth','chrysler')
 pitch={'wtc4':1.524,'wtc3':1.524,'aspire':1.524,'one57':1.52}.get(k,mat.pitch)
 if k=='aspire' and low<56.7:pitch=.76
 count=max(1,round(L/pitch))
 gap=(1-mat.fill)*.5 if stone else .019
 u=(1-mat.opening)*.5 if stone else (.135 if k=='summit' else .047)
 q(0,1,0,u,mat.shell if stone else '#66808e')
 q(0,1,1-u,1,mat.shell if stone else '#76909a')
 if k=='summit':
  q(0,1,1-u,1,'#d5cabc',.035,.32)
  q(0,1,1,1,'#a99d8c',.32,0)
 for i in range(count):
  l=(i+gap)/count;r=(i+1-gap)/count
  col=mat.glass[index%len(mat.glass)]
  if not stone and k!="one57":
   base=bytes.fromhex(col[1:])
   light=round(3*math.sin(i*4+index))
   col="#"+bytes(min(255,v+light) for v in base).hex()
  if k=='one57':
   col=mat.glass[(i*17+int(low/4)*7+i//4)%4] if abs(n[0])>.7 else ['#537a91','#6893a9','#759bb2'][i*3//count]
  if stone:col=mat.glass[(i//3+index+int(low/7))%len(mat.glass)]
  q(l,r,u,1-u,col)
  for x,X in [(i/count,l),(r,(i+1)/count)]:q(x,X,u,1-u,mat.shell if stone else mat.frame)
  if k=='aspire' and low<56.7:
   v=.61*(.68+.31*math.sin(i*.23+low*.044))
   x=(i+.5)/count
   t.sheet('#abc1c5',[pt(x,0),pt(x+.27/count,0,v),pt(x+.27/count,1,v),pt(x,1)])
  elif stone and i and (i%3==0 or k=='cps220'):
   t.brace(mat.frame,pt(i/count,0,.065),pt(i/count,1,.065),min(.26,L/count*.23))
  elif k in ('one57','centralpark') and i:
   t.sheet(mat.frame,[pt(l,0),pt(l,0,.11),pt(l,1,.11),pt(l,1)])
 return True
