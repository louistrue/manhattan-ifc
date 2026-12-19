import moderngl as gl
import ctypes as ct
import signal
import time as clock
import os as env
def deadline(*_):
 raise SystemExit('GPU window ended')
signal.signal(signal.SIGALRM, deadline)
signal.setitimer(signal.ITIMER_REAL, max(.001, float(env.environ['RENDER_DEADLINE'])-clock.time()))
cgl=ct.CDLL('/System/Library/Frameworks/OpenGL.framework/OpenGL')
fmt=ct.c_void_p()
n=ct.c_int()
handle=ct.c_void_p()
attrs=(ct.c_int*3)(99,0x4100,0)
assert cgl.CGLChoosePixelFormat(attrs,ct.byref(fmt),ct.byref(n))==0 and fmt.value
assert cgl.CGLCreateContext(fmt,None,ct.byref(handle))==0 and handle.value
assert cgl.CGLSetCurrentContext(handle)==0
ctx=gl.create_context(require=330)
renderer=ctx.info['GL_RENDERER']
print(renderer,flush=True)
assert 'Apple M' in renderer and 'software' not in renderer.lower(), renderer
import numpy as np, sqlite3, orjson as j, time, os, subprocess as sp, sys
from PIL import Image
from pathlib import Path
db=sqlite3.connect('file:city.sqlite?immutable=1',uri=True)
import imageio_ffmpeg
FF=imageio_ffmpeg.get_ffmpeg_exe()
def log(*a):
 with open('render.log','a') as f:print(*a,file=f)
 print(*a,flush=True)
log(ctx.info['GL_RENDERER'])
def perspective(c,eye,fov,aspect,near,far):
 forward=-unit(eye);side=unit(np.cross(forward,[0,0,1]));up=np.cross(side,forward)
 rot=np.eye(4);rot[:3,:3]=[side,up,-forward];rot[:3,3]=-rot[:3,:3]@c
 t=1/np.tan(np.radians(fov)*.5)
 mat=np.array([[t,0,0,0],[0,t*aspect,0,0],[0,0,-(far+near)/(far-near),-2*far*near/(far-near)],[0,0,-1,0]])
 return (mat@rot).T.astype('f4').tobytes()

def unit(x):return x/np.linalg.norm(x)
sun=unit(np.array([.54,-.83,.83]))
def camera(c,view,width,aspect,near,far):
 look=unit(np.array(view));right=unit(np.cross(look,[0,0,1]));up=unit(np.cross(right,look))
 m=np.eye(4);m[:3,:3]=np.array([right*2/width,up*2*aspect/width,look*2/(far-near)]);m[:3,3]=-m[:3,:3]@c
 m[2,3]-=(far+near)/(far-near)
 return m.T.astype('f4').tobytes()
prog=ctx.program(vertex_shader="""#version 330
in vec3 pos;in vec3 color;out vec3 p;out vec3 col;uniform mat4 mvp;
void main(){p=pos;col=color;gl_Position=mvp*vec4(pos,1.);}
""",fragment_shader="""#version 330
in vec3 p;in vec3 col;out vec4 frag;uniform mat4 light;uniform sampler2DShadow shadowMap;
uniform vec3 sun;uniform vec3 eye;uniform vec3 ctr;uniform float scale;uniform float bias;uniform float lightRange;uniform float shadows;uniform vec3 origin;
void main(){
 vec3 n=normalize(cross(dFdx(p),dFdy(p)));
 float ds=dot(n,sun);
 float sh=1.;
 if(shadows>.5 && ds>0.){
  vec3 q=(light*vec4(p+n*bias,1.)).xyz*.5+.5;
  if(all(greaterThan(q,vec3(.001))) && all(lessThan(q,vec3(.999)))){
   float slope=sqrt(max(0.,1.-ds*ds))/max(ds,.18);
   float receiverBias=bias*(.55+1.55*slope)/lightRange;
   sh=0.;
   for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)
    sh+=texture(shadowMap,vec3(q.xy+vec2(i,j)/4096.,q.z-receiverBias))/9.;
  }
 }
 float height=p.z+origin.z;
 vec3 ambient=vec3(.62,.675,.735)+.165*n.z;
 vec3 diffuse=vec3(.68,.56,.456)*max(ds,0.)*sh;
 vec3 rgb=col*(ambient+diffuse);
 float glass=step(col.r+.04,col.b);
 rgb+=glass*vec3(.085,.115,.15)*(.32+.68*max(0.,n.z+0.6))*smoothstep(0.,220.,height);
 rgb*=.96+.04*smoothstep(0.,48.,height);
 if(abs(height)<.002&&abs(n.z)>.99){
  vec2 w=p.xy+origin.xy;
  float footprint=max(length(dFdx(p.xy)),length(dFdy(p.xy)));
  float ripple=1.-smoothstep(.12,.8,footprint);
  rgb=vec3(.182,.342,.401)*(.96+.04*sh+ripple*(.022*sin(.77*w.x+1.1*w.y+sin(w.x*.81))+.009*sin(2.*w.x+2.*w.y+sin(w.y*1.4))));
 }
 float haze=clamp(.025-dot(p-ctr,eye)/scale*.071,0.,.39);
 frag=vec4(mix(rgb,vec3(.79,.85,.884),haze),1.);
}""")
depth=ctx.program(vertex_shader="""#version 330
in vec3 pos;uniform mat4 light;void main(){gl_Position=light*vec4(pos,1.);}
""",fragment_shader="""#version 330
void main(){}
""")
ctx.enable(gl.DEPTH_TEST)
W,H=1920,1080
size=W*2,H*2
rgb=ctx.texture(size,4);zbuf=ctx.depth_texture(size);zbuf.compare_func='';zbuf.filter=(gl.NEAREST,gl.NEAREST)
fb=ctx.framebuffer([rgb],zbuf)
screen=ctx.simple_framebuffer((W,H))
post=ctx.program(vertex_shader="""#version 330
out vec2 uv;
void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0.,1.);}
""",fragment_shader="""#version 330
in vec2 uv;out vec4 frag;uniform sampler2D col; uniform sampler2D depth;uniform float wide,indoor,fade,nearClip,farClip;
float dist(vec2 q){float z=texture(depth,q).r;return wide>0.?z*(farClip-nearClip):nearClip/(1.-z*(1.-nearClip/farClip));}
void main(){
 vec2 q=vec2(uv.x,1.-uv.y);vec3 c=texture(col,q).rgb;
 bool sky=texture(depth,q).r==1.;
 float d=dist(q);float ao=0.;
 for(int i=0;i<4;i++){
 vec2 offset=vec2(cos(.785398*i),sin(.785398*i))/vec2(1920.,1080.);
 for(int j=0;j<4;j++){
 float s=2.*pow(2.,j);vec2 v=offset*s;
 float a=d-dist(q-v),b=d-dist(q+v);
 float r=max(.019,(wide>0.?wide:d)*s*.00095);
 ao+=max(0.,clamp(a/r,-1.,1.)+clamp(b/r,-1.,1.))*(1.-smoothstep(r*2.,r*14.,min(abs(a),abs(b))));}}
 c*=max(.54,1.-ao*.043);
 if(indoor>0.) c*=vec3(1.28,1.18,1.085);
 if(sky)c=mix(vec3(.95,.905,.81),vec3(.48,.69,.835),q.y);
 else if(wide<0. && indoor<.5)c=mix(c,vec3(.81,.851,.87),smoothstep(45.,2800.,d)*.53);
 c=(c-.34)*1.09+.329;
 c=mix(vec3(dot(c,vec3(.21,.715,.075))),c,1.11);
 c*=vec3(1.046,1.007,.973)*(1.03-.33*dot(q-.5,q-.5));
 frag=vec4(c*fade,1.);
}""")
post['col']=1;post['depth']=2
quad=ctx.vertex_array(post,[])
def build(shot,index,test):
 name,layers,r,A,B,F,C,D,G=shot
 A,B,C,D=(np.asarray(v,dtype=np.float64) for v in (A,B,C,D))
 mid=(B+D)*.5;x,y,_=mid
 B-=mid;D-=mid
 if F>0:A-=mid;C-=mid
 indoor=layers in ('nypl','rainbow','patrick','gct','guggenheim','oculus visitors','chrysler','empire')
 log('loading',name)
 data=[];idx=[];count=0;vaos=[]
 def flush():
  nonlocal count
  vb=ctx.buffer(np.concatenate(data));ib=ctx.buffer(np.concatenate(idx))
  vaos.append((ctx.vertex_array(depth,[(vb,'3f 12x','pos')],ib),ctx.vertex_array(prog,[(vb,'3f 3f','pos','color')],ib),vb,ib))
  data.clear();idx.clear();count=0
 for layer,packet in db.execute('select layer,packet from geometry where east>? and west<? and north>? and south<? order by rowid',(x-r,x+r,y-r,y+r)):
  if layers!='city' and layer not in layers.split():continue
  if r>1000 and layer not in 'water shore streets facade facades trees blocks parks neighbors banks bridges upper towers times gct patrick nypl guggenheim met empire wtc3 wtc4 woolworth aspire chrysler summit edge rainbow one57 west53 steinway centralpark park432 cps220 oculus memorial ships'.split():continue
  _,_,_,col,v,t=j.loads(packet)
  z=np.empty((len(v),6),dtype='f4');z[:,:3]=np.asarray(v,dtype=np.float64)-mid;z[:,3:]=np.array(list(bytes.fromhex(col[1:])))/255
  data.append(z);idx.append(np.asarray(t,dtype='i4')+count);count+=len(v)
  if count>1000000:flush()
 if count:flush()
 assert vaos,name
 shadow=ctx.depth_texture((4096,4096));shadow.repeat_x=shadow.repeat_y=False
 sf=ctx.framebuffer(depth_attachment=shadow);sf.use();sf.clear(depth=1)
 width=6700 if name=='Ascent' else abs(F) if F<0 else r*.57
 span=width*1.65+45
 shadows=name not in ('Ascent','Broadway','Passers')
 lightRange=2*max(125.,r*1.65)
 light=camera(np.zeros(3),-sun,span,1,-lightRange/2,lightRange/2)
 if shadows:
  depth['light'].write(light)
  for dv,*_ in vaos:dv.render()
 prog['light'].write(light);prog['sun'].value=tuple(sun);prog['ctr'].value=(0.,0.,0.)
 prog['scale'].value=width;prog['bias'].value=span/4096
 prog['lightRange'].value=lightRange;prog['shadows'].value=float(shadows)
 prog['origin'].value=tuple(mid)
 shadow.use(0);prog['shadowMap']=0
 post['indoor'].value=float(indoor)
 if not test:
  enc=sp.Popen([FF,'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-','-c:v','h264_videotoolbox','-b:v','30M','-pix_fmt','yuv420p','-g','114','stable/'+name+'.part.mp4'],stdin=sp.PIPE)
 for i in ([0,49,92,130,162,198,234,265,284] if test else range(285)):
  s=i/284;t=s*s*(3.-2.*s)
  f=-42.*(6250./42.)**t
  factor=(-f-42.)/6208.
  p=A+(C-A)*(t**2.65);q=B+(D-B)*factor**1.3
  ctx.enable(gl.DEPTH_TEST);fb.use();fb.clear(.8,.87,.91,1)
  if f>0:
   near={'Harbor':100.,'Cables':15.}.get(name,.4)
   far=max(180.,2.1*r+max(np.linalg.norm(A-B),np.linalg.norm(C-D)))
   mvp=perspective(p,p-q,f,W/H,near,far)
   eye=unit(p-q)
  else:
   extent=max(145.,min(r*1.65,-f*1.55+85.))
   near,far=-extent,extent
   mvp=camera(q,-p,-f,W/H,near,far)
   eye=unit(p)
  prog['mvp'].write(mvp);prog['eye'].value=tuple(eye)
  post['nearClip'].value=near;post['farClip'].value=far
  for _,vao,*_ in vaos:vao.render()
  ctx.disable(gl.DEPTH_TEST);screen.use();rgb.use(1);zbuf.use(2)
  post['wide'].value=-f;post['fade'].value=1. if test else min(1.,(i+1)/14 if index==0 else (284-i)/32 if index==14 else 1.)
  quad.render(vertices=3)
  pixels=screen.read(components=3)
  if i in [0,49,92,130,162,198,234,265,284]:
   im=Image.frombytes('RGB',(W,H),pixels);im.thumbnail((512,288));im.save('stable/'+name+str(i)+'.jpg',quality=93)
  if not test:enc.stdin.write(pixels)
 if not test:
  enc.stdin.close();assert enc.wait()==0
  os.replace('stable/'+name+'.part.mp4','stable/'+name+'.mp4')
 for group in vaos:
  for o in group:o.release()
 shadow.release();sf.release();log(name,'done')

shot=('Ascent','city',6600,[.012,.021,1.0],[2842,182,61],-42,[.47,.88,.50],[530,-3750,95],-6250)
if not Path('stable/Ascent.mp4').exists() or 'test' in sys.argv:
 build(shot,14,'test' in sys.argv)


