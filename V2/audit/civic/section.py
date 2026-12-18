from probe import *

def ray_roof(v,t,p):
    top=np.full(len(p),-np.inf)
    for tri in v[t]:
        a,b,c=tri
        mat=np.stack([b[:2]-a[:2],c[:2]-a[:2]],axis=1)
        if abs(np.linalg.det(mat))<.002: continue
        uv=(p-a[:2])@np.linalg.inv(mat).T
        hit=(uv>=-.0001).all(axis=1)&(uv.sum(1)<=1.0001)
        top[hit]=np.maximum(top[hit],a[2]+uv[hit]@(tri[1:,2]-a[2]))
    return top

if __name__=='__main__':
 for slug in F:
    _,_,v,t=load(slug)
    print(slug)
    pts=[(x,y) for y in ([-60,-50,-40,-30,-20,-10,0,10,20] if slug=='gct' else [-55,-40,-25,-10,0,10,25,40,55] if slug=='nypl' else [-20,-14,-7,0,7,14,20]) for x in ([-42,-35,-25,-15,0,15,25,35,42] if slug!='patrick' else [1,10,30,50,60,73,88,96,104,114])]
    zs=ray_roof(v,t,np.array(pts))
    for row in range(0,len(pts),10 if slug=='patrick' else 9):
       n=10 if slug=='patrick' else 9
       print(pts[row][1],np.round(zs[row:row+n],1))
    p=np.concatenate([v for _,_,v,_ in interior(slug)])
    above=p[:,2]>ray_roof(v,t,p[:,:2])+.15
    print('above or outside',sum(above),'of',len(p),'extent',p.min(0),p.max(0))
    if np.any(above):
       top=ray_roof(v,t,p[above,:2])
       b=p[above][np.isfinite(top)]
       print('above alone',len(b), (b.min(0),b.max(0)) if len(b) else '')
