s=open('../render.py').read().split('views=')[0]
s=s.replace("from geo import *","from library import *").replace("db=sqlite3.connect('Manhattan.sqlite')","""db=database()
if 'pilot' in sys.argv:db.execute("attach 'pilot.sqlite' as ext")
def perspective(c,eye,fov,aspect):
 forward=-unit(eye);side=unit(np.cross(forward,[0,0,1]));up=np.cross(side,forward)
 rot=np.eye(4);rot[:3,:3]=[side,up,-forward];rot[:3,3]=-rot[:3,:3]@c
 t=1/np.tan(np.radians(fov)*.5);mat=np.array([[t,0,0,0],[0,t*aspect,0,0],[0,0,-1.0001,-.24],[0,0,-1,0]])
 return (mat@rot).T.astype('f4').tobytes()
""").replace('res=2400','res=2400,fov=0,include=[],exclude=[]').replace('data=[];idx=[];count=0',"""data=[];idx=[];count=0
 if fov:r=240
 tab='(select * from main.geometry union all select * from ext.geometry)' if 'pilot' in sys.argv else 'main.geometry'
 """).replace('from geometry where','from '+chr(39)+'+tab+'+chr(39)+' where').replace('v=np.array(v,dtype=',"""if layer in exclude or include and layer not in include:continue
  v=np.array(v,dtype=""")
s=s.replace('width*1.52+500','(width*1.52+75)').replace('camera(center,-unit(eye),width,aspect)','perspective(center,eye,fov,aspect) if fov else camera(center,-unit(eye),width,aspect)').replace('float haze=clamp(.08-dot(p-ctr,eye)/scale*.17,0.,.37);','float haze=clamp(.025-dot(p-ctr,eye)/scale*.071,0.,.39);').replace('.49,.55,.63','.62,.675,.735').replace('rgb*=.84+.16','rgb*=.96+.04').replace('vec3(.182,.342,.401)*(.89+.11*sh)','vec3(.182,.342,.401)*(.89+.11*sh + .038*sin(1.7*p.x+3.*p.y+sin(p.x*3.))+ .05*sin(6.*p.x+11.*p.y+sin(p.y*4.)))')
open('render.py','w').write(s)
