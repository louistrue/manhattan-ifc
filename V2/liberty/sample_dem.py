import ctypes as C
from pathlib import Path
import numpy as np
from PIL import Image
from pyproj import Transformer
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import geo
from shapely.ops import polygonize
import shapely as s
import generate as g
p=Path(sys.argv[1])
Image.MAX_IMAGE_PIXELS=450000000
m=Image.open(p)
size=m.tag_v2[322]
_,_,_, sx,sy,_=m.tag_v2[33922]
f=Transformer.from_crs(32618,2263,always_xy=True)
lib=C.CDLL('libtiff.so.6')
lib.TIFFOpen.argtypes=[C.c_char_p,C.c_char_p]
lib.TIFFOpen.restype=C.c_void_p
lib.TIFFReadTile.argtypes=[C.c_void_p,C.c_void_p,C.c_uint32,C.c_uint32,C.c_uint32,C.c_uint16]
lib.TIFFReadTile.restype=C.c_ssize_t
lib.TIFFClose.argtypes=[C.c_void_p]
tiff=lib.TIFFOpen(bytes(p),b'r')
ways,_=g.load_map()
island=max(polygonize([line for t,line,_ in ways.values() if t.get("natural")=="coastline"]),key=lambda p:p.area)
fort=ways[32965412][2]
xs=np.arange(-4510,-4160,2); ys=np.arange(-10390,-10080,2)
a,b=np.meshgrid(xs,ys)
xx,yy=f.transform(a.ravel()+585000,b.ravel()+4515000)
x=np.floor(xx-sx).astype(int)
y=np.floor(sy-yy).astype(int)
z=np.zeros(len(x))
for u,v in set(zip(x//size,y//size)):
 t=np.empty((size,size),np.float32)
 bits=lib.TIFFReadTile(tiff,t.ctypes.data,int(u*size),int(v*size),0,0)
 assert bits>0
 keep=(x//size==u)&(y//size==v)
 z[keep]=t[y[keep]%size,x[keep]%size]*.304800609601219
lib.TIFFClose(tiff)
for title,mask in [('island',s.contains_xy(island.buffer(-3),a.ravel(),b.ravel())),('fort apron',s.contains_xy(fort.buffer(14).difference(fort.buffer(3)),a.ravel(),b.ravel()) & s.contains_xy(island.buffer(-3),a.ravel(),b.ravel())),('shore edge',s.contains_xy(island.buffer(-1).difference(island.buffer(-4)),a.ravel(),b.ravel()))]:
 print(title,np.percentile(z[mask],[5,25,50,75,95]),mask.sum())
np.savez_compressed('V2/liberty/terrain.npz',x=xs,y=ys,z=z.reshape(a.shape))
