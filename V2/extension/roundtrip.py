from library import *
import render
from pathlib import Path
src=database('Landmarks.sqlite')
for slug in sys.argv[1:]:
 render.db=database(':memory:')
 err=0;count=0
 with open('extension/'+slug+'.ifc.bin','rb') as f:
  while line:=f.readline():
   key,n,k=j.loads(line)
   v=np.frombuffer(f.read(n*4),dtype='f4').reshape(-1,3)[:,[0,2,1]].copy();v[:,1]*=-1
   t=np.frombuffer(f.read(k*4),dtype='u4').reshape(-1,3)
   l,_,name,c,V,T=j.loads(src.execute('select packet from geometry where key=?',(key,)).fetchone()[0])
   assert len(T)==len(t)
   if max(abs(v.min(0)-np.min(V,axis=0)).max(),abs(v.max(0)-np.max(V,axis=0)).max())>.0006:print(key,v.min(0),np.min(V,axis=0),v.max(0),np.max(V,axis=0))
   err=max(err,abs(v.min(0)-np.min(V,axis=0)).max(),abs(v.max(0)-np.max(V,axis=0)).max())
   count+=1
   layer='shell' if '-shell-' in key else l
   put(render.db,layer,key,name,c,v,t)
 print('Roundtrip local bounds',slug,count,err,flush=True)
 assert err<.0006
 def shot(label,p,view,w,asp=1.55):
  render.render('TowerViews/'+label,tuple(p),np.array(view),w,asp,1550)
 if slug=='empire':
  shot('Empire',[630,-3674,226],[.45,-1,.22],220,.44)
  render.db.execute("delete from geometry where layer='shell'")
  shot('Stack',[630,-3674,194],[.065,-1,.087],201,.47)
  shot('Terrace',[630,-3674,324],[.25,-1,.21],95,1.12)
  render.db.execute("delete from geometry where key not like 'esb-%-42-%'")
  render.db.execute("delete from geometry where name like '%ceiling%' or name like '%pendants%'")
  shot('Office',[630,-3674,175],[-.50,-.865,2.6],68,1.42)
  for key,p in src.execute("select key,packet from geometry where key like 'esb-%-42-%' and (name like '%ceiling%' or name like '%pendants%' or key like 'esb-shell-%')"):
   put(render.db,*j.loads(p))
  label,eye,target,fov=j.loads(Path('extension/suite/cameras.json').read_bytes())[0]
  render.render('TowerViews/Suite',tuple(eye),np.subtract(eye,target),32,1.62,1536,fov)
 else:
  shot('Museum-East',[2848,190,52],[.74,-.68,.38],102,1.36)
  shot('Museum-Roof',[2848,190,52],[.74,-.68,1.1],102,1.36)
  shot('Museum-Fifth',[2848,190,52],[-1,.2,.3],100,1.35)
  for i,(name,eye,target,a) in enumerate(j.loads(Path('extension/gugfix/cameras.json').read_bytes())[3:]):
   render.render('TowerViews/Museum-'+str(i),tuple(eye),np.subtract(eye,target),54,1.55,1550,a)
