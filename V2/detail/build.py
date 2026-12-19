"""Write independent, georeferenced detail overlays for each inventory shard."""
from collections import Counter, defaultdict
from pathlib import Path
from math import hypot, ceil, floor
import sys, zlib, subprocess, orjson, os
import numpy as np
from shapely import Polygon, orient_polygons
from studies import write

class Batch:
    def __init__(self,row):
        self.row=row
        self.p=row['profile']
        self.seed=zlib.crc32(row['key'].encode())
        self.mesh=defaultdict(lambda:[[],[]])
        self.parts=[]
        self.count=Counter()
    def drain(self,k):
        v,t=self.mesh.pop(k)
        if not t:return
        kind,col=k
        name=f"{self.row['name']} | inferred {kind} | {self.p['style']}"
        key=f"relief-{self.row['key']}-{len(self.parts)}"
        self.parts.append(['relief',key,name,col,v,t])
    def add(self,k,points,faces):
        if len(self.mesh[k][0])+len(points)>22000:self.drain(k)
        v,t=self.mesh[k]
        i=len(v)
        v.extend([[round(float(n),4) for n in pt] for pt in points])
        t.extend([(a+i,b+i,c+i) for a,b,c in faces])
    def wall(self,w,main):
        x,y,X,Y,b,h,covered=w
        L=hypot(X-x,Y-y)
        if L<1.25 or h-b<2.1:return
        p=self.p
        ux,uy=(X-x)/L,(Y-y)/L
        def pt(u,z,d):return x+u*ux+d*uy,y+u*uy-d*ux,z
        def panel(c,l,r,lo,hi,d,thickness=0,kind='fenestration'):
            if r-l<.01 or hi-lo<.01:return
            v=[pt(l,lo,d),pt(r,lo,d),pt(r,hi,d),pt(l,hi,d)]
            t=[(0,1,2),(0,2,3)]
            if thickness:
                v.extend([pt(l,lo,d-thickness),pt(r,lo,d-thickness),pt(r,hi,d-thickness),pt(l,hi,d-thickness)])
                for i in range(4):
                    j=(i+1)%4
                    t.extend([(i,i+4,j+4),(i,j+4,j)])
            self.add((kind,c),v,t)
        trim=p['trim'];frame=p['frame']
        if h>self.row['top']-.2 and L>2.5:
            panel(trim,.04,L-.04,h-.195,h-.056,.26,.255,'coping')
            if p['crown']:
                panel(frame,.05,L-.05,h-.32,h-.21,.16,.155,'coping')
            self.count['cornices']+=1
        if covered:return
        base=self.row['base']
        pitch=(self.row['top']-base)/max(1,round((self.row['top']-base)/p['pitch']))
        n=max(1,round((L-.38)/p['bay']))
        bay=(L-.38)/n
        for j in range(max(0,ceil((b-base-.15)/pitch)),ceil((h-base)/pitch)):
            z=base+j*pitch
            if z+pitch*.86>h-.13:continue
            street=j==0 and main
            shop=street and p['storefront']
            if street:
                panel(trim,.1,L-.1,z+pitch*.86,z+pitch*.895,.19,.18,'stringcourse')
            for i in range(n):
                mid=.19+bay*(i+.5)
                door=street and i==self.seed%n and bay>1.17
                wide=.87 if shop else p['window_ratio']
                d=min(1.55,bay*.85) if door else min(bay-.13,max(.52,wide*bay))
                a=mid-d/2;r=mid+d/2
                sill=max(b+.03,z+(.05 if door else .28 if shop else pitch*(.19 if wide>.7 else .26)))
                top=z+pitch*.805
                if top-sill<.83:continue
                c=p['glass'][(self.seed+13*i+17*j+(i*j)%7)%len(p['glass'])]
                panel(frame,a-.045,r+.045,sill-.028,top+.05,.052)
                panel(c,a+.026,r-.026,sill+.045,top-.026,.082)
                if door or d>1.7:
                    panel(frame,mid-.026,mid+.026,sill,top,.106)
                if wide<.80 or shop or door:
                    rail=sill+(top-sill)*(.78 if shop or door else .53)
                    panel(frame,a,r,rail-.027,rail+.027,.117)
                if not door:
                    panel(trim,a-.06,r+.06,sill-.08,sill,.17,.162 if j<3 else 0)
                if street or (j==1 and p['crown']):
                    panel(trim,a-.062,r+.062,top+.053,top+.15,.155,.15)
                    if street and shop and not door and d>1.1:
                        self.add(('awning',['#584541','#334442','#453f38'][self.seed%3]),
                                 [pt(a,top-.3,.63),pt(r,top-.3,.63),pt(r,top,.13),pt(a,top,.13)],
                                 [(0,1,2),(0,2,3)])
                        panel(frame,a,r,top-.42,top-.30,.63)
                self.count['doors' if door else 'windows']+=1
    def roof(self,roof):
        # Follow inward offsets of the exterior and each light well. Preserve the open courtyard.
        if not roof or roof['area']<20:return
        poly=Polygon(roof['outline'],roof['holes'])
        if not poly.is_valid:return
        z=roof['z']
        inset=orient_polygons(poly.buffer(-.18,join_style='mitre'))
        for p in getattr(inset,'geoms',[inset]):
            for ring in [p.exterior,*p.interiors]:
                for (x,y),(X,Y) in zip(ring.coords,list(ring.coords)[1:]):
                    L=hypot(X-x,Y-y)
                    if L<.08:continue
                    a,b=-(Y-y)*.10/L,(X-x)*.10/L
                    verts=[(x,y,z),(X,Y,z),(X,Y,z+.24),(x,y,z+.24),
                           (x+a,y+b,z+.24),(X+a,Y+b,z+.24),(X+a,Y+b,z),(x+a,y+b,z)]
                    self.add(('roof curb',self.p['trim']),verts,[(0,1,2),(0,2,3),(3,2,5),(3,5,4),(4,5,6),(4,6,7)])
                    self.count['curb_segments']+=1
    def build(self):
        row=self.row
        candidates=[w for w in row['walls'] if not w[6] and w[4]<row['base']+.16]
        main=max(candidates,key=lambda w:hypot(w[2]-w[0],w[3]-w[1]),default=None)
        for w in row['walls']:self.wall(w,w is main)
        self.roof(row['roof'])
        for k in list(self.mesh):self.drain(k)
        return self.parts

def main(src,dest,cls=Batch):
    output=Path(dest);output.mkdir(exist_ok=True)
    parts=[];faces=0;sequence=0
    def flush():
        nonlocal sequence,faces
        path=output/f'{src.stem}-{sequence:03d}.ifc'
        write(path,parts)
        env=dict(os.environ,IFC_WASM_DIR=str(Path('qa/node_modules/@ifc-lite/wasm/pkg').resolve()))
        subprocess.run(['node','wasm.mjs',str(path)],env=env,check=True)
        parts.clear();faces=0;sequence+=1
    with (output/(src.stem+'.jsonl')).open('wb') as log,src.open('rb') as f:
        for line in f:
            row=orjson.loads(line)
            batch=cls(row)
            new=batch.build()
            n=sum(len(a[5]) for a in new)
            if faces and faces+n>480000:flush()
            for a in new:
                v=np.asarray(a[4]);t=np.asarray(a[5])
                aa,bb,cc=v[t].transpose(1,0,2)
                assert len(v)<=22000 and np.isfinite(v).all() and (np.linalg.norm(np.cross(bb-aa,cc-aa),axis=1)>1e-9).all(),a[1]
            parts.extend(new);faces+=n
            log.write(orjson.dumps(dict(key=row['key'],name=row['name'],style=batch.p['style'],evidence=batch.p['evidence'],
                      part=sequence if n else None,triangles=n,**batch.count),option=orjson.OPT_APPEND_NEWLINE))
    if parts:flush()
if __name__=='__main__':main(Path(sys.argv[1]),sys.argv[2])
