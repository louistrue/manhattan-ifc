from geo import *
import sqlite3,moderngl as gl,sys
from PIL import Image
ctx=gl.create_standalone_context(backend='egl')
db=sqlite3.connect('Manhattan.sqlite')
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
 vec3 ambient=vec3(.49,.55,.63)+.165*n.z;
 vec3 diffuse=vec3(.68,.56,.456)*max(ds,0.)*sh;
 vec3 rgb=col*(ambient+diffuse);
 float glass=step(col.r+.04,col.b);
 rgb+=glass*vec3(.085,.115,.15)*(.32+.68*max(0.,n.z+0.6))*smoothstep(0.,220.,p.z);
 rgb*=.84+.16*smoothstep(0.,48.,p.z);
 if(abs(p.z)<.002)rgb=vec3(.182,.342,.401)*(.89+.11*sh);
 float haze=clamp(.08-dot(p-ctr,eye)/scale*.17,0.,.37);
 frag=vec4(mix(rgb,vec3(.79,.85,.884),haze),1.);
}""")
depth=ctx.program(vertex_shader="""#version 330
in vec3 pos;uniform mat4 light;void main(){gl_Position=light*vec4(pos,1.);}
""",fragment_shader="""#version 330
void main(){}
""")
ctx.enable(gl.DEPTH_TEST)
def render(name,center,eye,width,aspect=1.6,res=2400):
 print(name,flush=True)
 x,y,z=center;r=width*1.28+420 if name not in ("Spire","Crown") else 2650
 data=[];idx=[];count=0
 for row, in db.execute('select packet from geometry where east>? and west<? and north>? and south<?',(x-r,x+r,y-r,y+r)):
  layer,key,n,color,v,t=j.loads(row)
  v=np.array(v,dtype='f4')
  rgb=np.array(list(bytes.fromhex(color[1:])),dtype='f4')/255
  data.append(np.column_stack([v,np.broadcast_to(rgb,v.shape)]));idx.append(np.asarray(t,dtype='i4')+count);count+=len(v)
 vb=ctx.buffer(np.concatenate(data));ib=ctx.buffer(np.concatenate(idx));del data,idx
 shadow=ctx.depth_texture((4096,4096));shadow.repeat_x=shadow.repeat_y=False
 fb=ctx.framebuffer(depth_attachment=shadow);fb.use();fb.clear(depth=1)
 light=camera(center,-sun,width*1.52+500,1)
 depth['light'].write(light);dv=ctx.vertex_array(depth,[(vb,'3f 12x','pos')],ib);dv.render()
 w=res;h=round(w/aspect);out=ctx.simple_framebuffer((w,h),components=4);out.use();out.clear(.795,.858,.89,1,depth=1)
 prog['mvp'].write(camera(center,-unit(eye),width,aspect));prog['light'].write(light)
 prog['eye'].value=tuple(unit(eye));prog['sun'].value=tuple(sun);prog['ctr'].value=center;prog['scale'].value=width;prog['bias'].value=(width*1.52+500)/4096*.73
 shadow.use(0);prog['shadowMap'].value=0
 vao=ctx.vertex_array(prog,[(vb,'3f 3f','pos','color')],ib);vao.render()
 img=Image.frombytes('RGB',(w,h),out.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 img.save(name+'.png');img.thumbnail((960,750));img.save(name+'-review.png')
 for obj in (dv,vao,vb,ib,out,fb,shadow):obj.release()
views={'Downtown':((-1260,-7830,112),[-.85,-.75,.8],2200),'Midtown':((1180,-3040,155),[.85,-.95,.64],2570),'Park':((2250,100,50),[-.49,-.88,1.17],3960,1.1),'Trade':((-1600,-7770,173),[-1,-.42,.95],950,1.25),'Island':((1970,-50,50),[-.18,-.32,1.4],11200,.43),'Brooklyn':((-15,-8260,70),[.16,-1,.6],1700)}
views.update({'Heights':((3975,7700,60),[-.1,-1,.78],3200),'Spire':((630,-3675,254),[-.41,-.91,.34],640,.86),'Crown':((1590,-3350,196),[.8,-.66,.45],560,.95),'City':((1350,-2490,120),[-1,-.22,.42],3700,1.9)})
for name in sys.argv[1:]:render(name,*views[name])
