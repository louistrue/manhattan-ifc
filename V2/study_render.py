import os,orjson as j,numpy as np
import sqlite3,moderngl as gl,sys
from PIL import Image
ctx=gl.create_standalone_context(backend='egl')
db=sqlite3.connect(':memory:')
db.execute('create table geometry(east real,west real,north real,south real,packet blob,key text primary key)')
def put(layer,key,name,color,v,t):
 a=np.asarray(v).round(3)
 b=np.asarray(t)
 x,y,_=a.min(axis=0)
 X,Y,_=a.max(axis=0)
 i,k,m=a[b].transpose(1,0,2)
 normals=np.cross(k-i,m-i)
 b=b[(normals*normals).sum(axis=1)>1e-11]
 data=j.dumps([layer,key,name,color,a,b],option=j.OPT_SERIALIZE_NUMPY)
 db.execute('insert into geometry values(?,?,?,?,?,?)',(X,x,Y,y,data,key))
def perspective(c,eye,fov,aspect):
 forward=-unit(eye);side=unit(np.cross(forward,[0,0,1]));up=np.cross(side,forward)
 rot=np.eye(4);rot[:3,:3]=[side,up,-forward];rot[:3,3]=-rot[:3,:3]@c
 roll=np.radians(float(os.getenv("ROLL","0")))
 rot[:2]=np.array([[np.cos(roll),np.sin(roll)],[-np.sin(roll),np.cos(roll)]])@rot[:2]
 rot[:3,3]=-rot[:3,:3]@c
 t=1/np.tan(np.radians(fov)*.5);mat=np.array([[t,0,0,0],[0,t*aspect,0,0],[0,0,-1.0001,-.24],[0,0,-1,0]])
 mat[0,2]=-float(os.getenv("SHIFT_X","0"))
 mat[1,2]=-float(os.getenv('SHIFT_UP','0'))
 return (mat@rot).T.astype('f4').tobytes()

def unit(x):return x/np.linalg.norm(x)
sun=unit(np.array([.54,-.83,.83]))
def camera(c,view,width,aspect):
 look=unit(np.array(view));right=unit(np.cross(look,[0,0,1]));up=unit(np.cross(right,look))
 m=np.eye(4);m[:3,:3]=np.array([right*2/width,up*2*aspect/width,look/22000]);m[:3,3]=-m[:3,:3]@c
 return m.T.astype('f4').tobytes()
prog=ctx.program(vertex_shader="""#version 330
in vec3 pos;in vec3 color;out vec3 p;out vec3 col;uniform mat4 mvp;
void main(){p=pos;col=color;gl_Position=mvp*vec4(pos,1.);}
""",fragment_shader="""#version 330
in vec3 p;in vec3 col;out vec4 frag;uniform mat4 light;uniform sampler2DShadow shadowMap;
uniform vec3 sun;uniform vec3 eye;uniform vec3 ctr;uniform float scale;uniform float bias;
void main(){
 vec3 n=normalize(cross(dFdx(p),dFdy(p)));
 float ds=dot(n,sun);
 vec3 q=(light*vec4(p+n*bias,1.)).xyz*.5+.5;
 float sh=0.;
 for (int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)
 sh+=texture(shadowMap,vec3(q.xy+vec2(i,j)/4096.,q.z-bias/68000.))/9.;
 vec3 ambient=vec3(.62,.675,.735)+.165*n.z;
 vec3 diffuse=vec3(.68,.56,.456)*max(ds,0.)*sh;
 vec3 rgb=col*(ambient+diffuse);
 float glass=step(col.r+.04,col.b);
 rgb+=glass*vec3(.085,.115,.15)*(.32+.68*max(0.,n.z+0.6))*smoothstep(0.,220.,p.z);
 rgb*=.96+.04*smoothstep(0.,48.,p.z);
 if(false)rgb=vec3(.182,.342,.401)*(.89+.11*sh + .038*sin(1.7*p.x+3.*p.y+sin(p.x*3.))+ .05*sin(6.*p.x+11.*p.y+sin(p.y*4.)));
 if(min(col.r,min(col.g,col.b))>.952 || (col.r>.99 && col.g>.90 && col.b>.7)) rgb=col*1.18;
 float haze=clamp(.025-dot(p-ctr,eye)/scale*.071,0.,.39);
 frag=vec4(mix(rgb,vec3(.79,.85,.884),haze),1.);
}""")
depth=ctx.program(vertex_shader="""#version 330
in vec3 pos;uniform mat4 light;void main(){gl_Position=light*vec4(pos,1.);}
""",fragment_shader="""#version 330
void main(){}
""")
ctx.enable(gl.DEPTH_TEST)
def render(name,center,eye,width,aspect=1.6,res=2400,fov=0,include=[],exclude=[]):
 print(name,flush=True)
 x,y,z=center;r=width*1.28+420 if name not in ("Spire","Crown") else 2650
 data=[];idx=[];count=0
 if fov:r=float(os.getenv("VIEW_RADIUS","240"))
 tab='(select * from main.geometry union all select * from ext.geometry)' if 'pilot' in sys.argv else 'main.geometry'
 
 for row, in db.execute('select packet from '+tab+' where east>? and west<? and north>? and south<?',(x-r,x+r,y-r,y+r)):
  layer,key,n,color,v,t=j.loads(row)
  if layer in exclude or include and layer not in include:continue
  v=(np.array(v,dtype='f8')-center).astype('f4')
  rgb=np.array(list(bytes.fromhex(color[1:])),dtype='f4')/255
  data.append(np.column_stack([v,np.broadcast_to(rgb,v.shape)]));idx.append(np.asarray(t,dtype='i4')+count);count+=len(v)
 vb=ctx.buffer(np.concatenate(data));ib=ctx.buffer(np.concatenate(idx));del data,idx
 shadow=ctx.depth_texture((4096,4096));shadow.repeat_x=shadow.repeat_y=False
 fb=ctx.framebuffer(depth_attachment=shadow);fb.use();fb.clear(depth=1)
 center=(0.,0.,0.)
 light=camera(center,-sun,(width*1.52+75),1)
 depth['light'].write(light);dv=ctx.vertex_array(depth,[(vb,'3f 12x','pos')],ib);dv.render()
 w=res;h=round(w/aspect);out=ctx.simple_framebuffer((w,h),components=4);out.use();out.clear(.795,.858,.89,1,depth=1)
 prog['mvp'].write(perspective(center,eye,fov,aspect) if fov else camera(center,-unit(eye),width,aspect));prog['light'].write(light)
 prog['eye'].value=tuple(unit(eye));prog['sun'].value=tuple(sun);prog['ctr'].value=center;prog['scale'].value=width;prog['bias'].value=((width*1.52+75))/4096*2.7
 shadow.use(0);prog['shadowMap'].value=0
 vao=ctx.vertex_array(prog,[(vb,'3f 3f','pos','color')],ib);vao.render()
 img=Image.frombytes('RGB',(w,h),out.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 if fov:
  from lighting import daylight
  img=daylight(out,w,h,fov,img)
 img.save(name+'.png');img.thumbnail((960,750));img.save(name+'-review.png')
 for obj in (dv,vao,vb,ib,out,fb,shadow):obj.release()
