from library import *
import sqlite3,moderngl as gl,sys
from PIL import Image
ctx=gl.create_standalone_context(backend='egl')
db=database()
if 'pilot' in sys.argv:db.execute("attach 'pilot.sqlite' as ext")
def perspective(c,eye,fov,aspect):
 forward=-unit(eye);side=unit(np.cross(forward,[0,0,1]));up=np.cross(side,forward)
 rot=np.eye(4);rot[:3,:3]=[side,up,-forward];rot[:3,3]=-rot[:3,:3]@c
 t=1/np.tan(np.radians(fov)*.5);mat=np.array([[t,0,0,0],[0,t*aspect,0,0],[0,0,-1.0001,-.24],[0,0,-1,0]])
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
def walk(name,x,y,X,Y,angle=3.8,fov=85,h=1.68):
 a=np.array([x-X,y-Y]);render(name,(x,y,elev([[x,y]])[0]+h+.19),np.r_[a,-angle],55,1.54,1080 if "quick" in sys.argv else 2560,fov)
if 'soho' in sys.argv:
 walk('Broadway',-533,-6646,-503,-6644,6.2,86)
 walk('Broome',-520,-6655,-501,-6648,7,91)
 walk('Arcade',-528,-6637,-511,-6636,6,76)
 walk("Crossing",-540,-6642,-496,-6655,9,83)
 walk("District",-533,-6646,-508,-6639,10,85,3.2)
 walk('Display',-522.6,-6642.1,-514,-6635,-.43,69,1.55)
 walk('Corner',-527,-6640,-514,-6637,.75,74)
 walk('AtGrade',-525.7,-6648.6,-513,-6644,2.25,83)
 walk('Walkers',-513.5,-6648.65,-518.9,-6645.8,-.58,71,1.52)
 walk('Entrance',-521.8,-6638.8,-515.5,-6636.8,-.38,68,1.56)
 walk('Sidewalk',-519.5,-6641.95,-516.95,-6636.65,-.41,70,1.49)
