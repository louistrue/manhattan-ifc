"""Registered stone relief based on Acediscovery's 2014 photograph (CC BY 4.0).
The silhouette is traced. Surface depth is indicative, including the unseen back.
"""
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter
import numpy as np
from shapely import Polygon,contains_xy

def sculpture(t):
    rgb=np.asarray(Image.open('../docs/reality/architecture/commerce.jpg')).astype(float)
    outline=Polygon([(222,687),(245,598),(275,560),(318,489),(369,448),(389,441),(361,416),(361,397),(387,376),(412,392),(423,418),(417,427),(473,420),(485,406),(478,391),(461,397),(453,389),(432,392),(424,381),(402,380),(398,369),(374,368),(375,360),(355,357),(344,338),(456,305),(445,284),(454,257),(469,249),(488,260),(501,246),(505,214),(462,182),(446,181),(431,170),(443,171),(449,159),(470,167),(512,198),(535,184),(585,185),(574,178),(558,183),(563,151),(575,160),(590,145),(613,148),(616,138),(639,161),(626,164),(624,183),(616,195),(668,208),(696,230),(722,201),(718,192),(726,176),(729,162),(743,164),(743,176),(754,160),(761,164),(759,176),(767,184),(754,195),(746,212),(729,215),(708,249),(711,264),(690,302),(772,306),(853,341),(831,349),(827,356),(791,365),(784,374),(774,373),(767,383),(751,379),(747,393),(738,389),(732,395),(719,393),(716,408),(731,414),(743,399),(768,401),(778,422),(819,428),(817,398),(840,377),(863,386),(879,406),(897,419),(918,478),(959,490),(959,690)])
    yy,xx=np.mgrid[140:694:2,222:1112:2]
    # Mirror only the unphotographed end of the pediment, below the right figure.
    u=np.where(xx>958,1294-xx,xx)
    v=yy
    mask=contains_xy(outline,u,v)
    x=(xx-647+(575-yy)*.096)/48
    h=(575-yy)/39.7
    mask &= x*x+h*h>2.54**2
    mask &= (np.abs(x)<7.55)
    mask &= ~((xx>958)&(yy<535+(xx-958)*.50))
    shade=rgb[v,u]@[.28,.56,.16]
    # Reject background windows caught between the arms and the drapery.
    inside=mask & (shade<204) & ((rgb[v,u,2]-rgb[v,u,0])<10)
    def filtered(sigma):
        weight=gaussian_filter(inside.astype(float),sigma)
        return np.where(weight>.025,gaussian_filter(shade*inside,sigma)/np.maximum(.025,weight),100)
    soft=filtered(2.6)
    shade=np.where(inside,shade,soft)
    depth=.15+gaussian_filter(np.minimum(.55,distance_transform_edt(mask)*.029),2)+.0015*(soft-100)
    # Sloping plinth, deeper mantle, forward heads and knees.
    for a,b,w,h1,d in [(592,171,25,27,.32),(595,241,47,44,.30),(405,409,32,27,.32),(842,408,26,23,.33),(599,388,15,65,.41),(667,341,18,36,.25)]:
        depth+=d*np.exp(-((xx-a)/w)**2-((yy-b)/h1)**2)
    depth=np.maximum(.14,depth)*np.clip((np.hypot(x,h)-2.55)/.48,0,1)
    z=37.8+h
    P=np.stack([x,-63.84-depth,z],axis=2)
    V=P.reshape(-1,3);N=mask.shape[1]
    ids=np.flatnonzero((mask[:-1,:-1]&mask[1:,:-1]&mask[:-1,1:]&mask[1:,1:]).ravel())
    ids+=ids//(N-1)
    triangles=(ids[:,None,None]+np.array([[[0,N,N+1],[0,N+1,1]]])).reshape(-1,3)
    val=np.clip(np.rint((shade.ravel()[triangles].mean(axis=1)-38)*.09),0,14)
    for k in range(15):
        sel=triangles[val==k]
        col=bytes([93+10*k,84+10*k,75+10*k]).hex()
        ids,f=np.unique(sel,return_inverse=True)
        t.add('#'+col,V[ids],f.reshape(-1,3))
    # Close the relief along the traced silhouette to the backing plane.
    for axis,offset in [(0,1),(1,N)]:
        cells=mask[:-1,:-1]&mask[1:,:-1]&mask[:-1,1:]&mask[1:,1:]
        pad=[(0,0),(0,0)];pad[axis]=(1,1)
        j,i=np.where(np.diff(np.pad(cells,pad),axis=axis))
        for a in j*N+i:
            A,B=V[a],V[a+offset]
            t.sheet('#968775',[A,B,(B[0],-62.82,B[2]),(A[0],-62.82,A[2])])
    t.add('#9e9281',np.column_stack((V[:,0],np.full(len(V),-62.82),V[:,2])),triangles[:,::-1])
