from base import *
import subprocess,json
from extension.catalog import labels
names={**labels,'gct':'Grand Central Terminal','patrick':"St Patrick's Cathedral",'nypl':'Schwarzman Building','met':'Met Fifth Avenue','times':'One Times Square','haughwout':'Haughwout Building'}
levels={k:j.loads(info) for k,info in d.execute('select key,info from storeys')}
def write(filename,where='1',args=(),index=False):
 query='select key,layer,packet from geometry where '+where+' order by rowid'
 primary=d.execute('select layer from geometry where ('+where+') and key in (select key from storeys) order by rowid limit 1',args).fetchone()
 env={**os.environ,'PRIMARY':names[primary[0]] if primary else 'City context'}
 if index:env['INDEX']='1'
 with subprocess.Popen(['node','--max-old-space-size=5700','fusion/city.mjs',out/filename],stdin=subprocess.PIPE,env=env) as proc:
  for k,l,p in d.execute(query,args):
   if k in levels:
    info={**levels[k],'building':names[l]}
    p=p[:-1]+b','+j.dumps(info)+b']'
   proc.stdin.write(p+b'\n')
  proc.stdin.close();assert proc.wait()==0
if 'main' in sys.argv:write('Manhattan-Connected.ifc',index=True)
layers=[l for l, in d.execute('select distinct layer from geometry order by layer')]
if 'parts' in sys.argv:
 for l in layers:
  if l=='frontage':
   for i,(a,b) in enumerate(zip([-15000,-8050,-5750,-4000,-2420,-500,3000],[-8050,-5750,-4000,-2420,-500,3000,15000])):
    write(f'Parts/frontage-{i+1}.ifc','layer=? and y>=? and y<?',(l,a,b))
  else:write('Parts/'+l+'.ifc','layer=?',(l,))
if 'scenes' in sys.argv:
 rail='metro stations portals access midtown downtown concourse penn oculus visitors'.split()
 for title,ls,xy in [
 ('Grand-Central',rail+['summit','gct','thresholds'],(1310,-3170,165)),
 ('Penn-Moynihan',rail,(0,-3440,286)),
 ('Oculus-Fulton',rail,(-1495,-7800,333)),
 ('Times-Square',rail+['water-cutaway','sewer-cutaway','utility','waterworks','drainage'],(550,-2820,214)),
 ('Street-to-station',rail+['streets','sidewalks','markings','furniture','life','people','thresholds'],(1320,-3150,90)),
 ('Hudson-1549',['flight','water','ships'],(-1100,-1170,170)),
 ('Utilities',['water-cutaway','sewer-cutaway','utility','waterworks','drainage'],(550,-2820,265))]:
  x,y,r=xy
  write('Scenes/'+title+'.ifc','layer in ('+','.join('?'*len(ls))+') and east>? and west<? and north>? and south<?',(*ls,x-r,x+r,y-r,y+r))
