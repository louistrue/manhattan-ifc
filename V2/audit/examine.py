from envelopes import *
for slug in list(labels)[1:]:
 t=Profile(slug)
 bad=Counter();zs=Counter()
 for l,k,n,c,v,f in records(slug):
  a=local(t,v)
  for z in np.unique(np.floor(a[:,2])):
   vv=a[np.floor(a[:,2])==z]
   o=~sh.contains_xy(t.area(z+.5).buffer(.01),vv[:,0],vv[:,1])
   if o.any():bad[n[:66]]+=o.sum();zs[z]+=o.sum()
 print(slug,'bands',len(t.bands),sum(bad.values()),bad.most_common(3),[int(i) for i in zs][:12],flush=True)
