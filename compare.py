from geo import *
b={a['properties']['doitt_id']:a for a in features('buildings')}
samples=[]
for row in open('blocks.jsonl','rb'):
 n,c,v,t,a=j.loads(row)
 if not n.endswith('survey'):continue
 k=n.split(' | ')[-2];p=project(b[k]['geometry'])
 v=np.array(v);d=np.r_[v[:,:2].min(0),v[:,:2].max(0)]-p.bounds
 samples.append([*a,*d,v[:,2].max()-float(b[k]['properties']['height_roof'] or 0)*.3048])
a=np.array(samples)
for g in np.array_split(a[a[:,1].argsort()],5):
 print(len(g),np.median(g,0),np.median(abs(g[:,2:]),0))
print(np.percentile(abs(a[:,2:]),[50,90,99],axis=0))
np.save('comparison.npy',a)
