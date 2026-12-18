import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
def daylight(out,w,h,fov,im):
 rgb=np.array(im,dtype='f')/255
 depth=np.frombuffer(out.read(attachment=-1,components=1,dtype='f4'),dtype='f').reshape(h,w)[::-1]
 dist=.24/(2.0001-2*depth)
 sky=depth>.999993
 # Compare opposite samples to suppress self-shadowing on flat walls
 ao=np.zeros_like(depth)
 for x,y in [(1,0),(0,1),(1,1),(1,-1)]:
  for s in [3,9,21,44]:
   a=np.roll(dist,(x*s,y*s),axis=(0,1));b=np.roll(dist,(-x*s,-y*s),axis=(0,1))
   r=np.maximum(.016,dist*s*.00097)
   occl=np.clip((dist-a)/r,-1,1)+np.clip((dist-b)/r,-1,1)
   ao+=np.maximum(occl,0)*np.clip(1-np.minimum(abs(dist-a),abs(dist-b))/4,0,1)
 ao=gaussian_filter(ao/16,1.65)
 rgb*=np.clip(1-.72*ao,.58,1)[:,:,None]
 rgb=np.maximum(0,(rgb-.32)*1.09+.315)
 grad=np.linspace(0,1,h,dtype='f')[:,None,None]
 skycol=np.array([.4,.63,.84],dtype='f')+np.minimum(1,grad*1.88)*np.array([.51,.3,.116],dtype='f')
 rgb=np.where(sky[:,:,None],skycol,rgb)
 return Image.fromarray((np.clip(rgb,0,1)*255+.5).astype('uint8'))
