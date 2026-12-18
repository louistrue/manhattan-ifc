from roomview import *
import importlib.util as il
def module(layer):
 spec=il.spec_from_file_location(layer,layer+'/generate.py')
 m=il.module_from_spec(spec);sys.modules[layer]=m;spec.loader.exec_module(m);return m
def camera(p):
 return (*((np.array(p[:2])@basis)+center),p[2]+floor)
if 'gct' in sys.argv:
 m=module('gct')
 _,center,basis,floor,*_=m.registration()
 for i,n,angle in [(0,'Concourse',92),(2,'Clock',94),(3,'Vault',97)]:
  eye,target=list(m.CAMERAS.values())[i]
  look('gct',n,camera(eye),camera(target),angle,1440)
if 'guggenheim' in sys.argv:
 m=module('guggenheim')
 center,basis,floor,_=m.register()
 look('guggenheim','Rotunda',camera((-4.7,3.1,1.66)),camera((1.1,1.,13.4)),102,1620)
 look('guggenheim','Ramp',camera(m.ramp_point(2.55,1.13,1.62)),camera((1.1,3.6,13.9)),99,1580)
if 'met' in sys.argv:
 sys.path.insert(0,'met');m=module('met')
 floor=round(float(elev(m.xy(370,1085)[None])[0])+3.45,2)
 def point(x,y,level,offset):return (*m.xy(x,y),floor+6.7*(level-1)+offset)
 for i,n in [(0,'GreatHall'),(2,'Dendur'),(3,'Roman'),(6,'Museum')]:
  eye,target=list(m.CAMERAS.values())[i]
  look('met',n,point(*eye),point(*target),88 if i!=6 else 77,1440)
if 'nypl' in sys.argv:
 m=module('nypl');center,u,v,grade,_=m.registration()
 basis=np.array([u,v]);floor=grade+18.08
 look('nypl','Rose',camera((-39,-28.71,1.66)),camera((-4,-28.71,6.4)),86,1640)
 floor=grade+3.38
 look('nypl','Astor',camera((0,36.70,1.64)),camera((0,25.20,5.25)),94,1440)
if 'patrick' in sys.argv:
 sys.path.insert(0,'patrick');m=module('patrick')
 center,u,v,floor,*_=m.registration();basis=np.array([u,v])
 look('patrick','Nave',camera((11.16,0,1.66)),camera((78.8,0,17.8)),88,1610)
 look('patrick','Organ',camera((28.2,0,1.70)),camera((5.7,0,13.15)),98,1440)
