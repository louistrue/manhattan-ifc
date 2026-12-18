from pathlib import Path
import sys
sys.path.insert(0,str(Path.cwd()))
from geo import np,j,write
root=Path(__file__).parent
name='furniture.jsonl'
source=root/name
tmp=root/'furniture.compact'
skip={'Citi Bike dock foot','Streetlamp foot','Traffic signal base','Bench back supports','Waste basket rim'}
with source.open('rb') as src,tmp.open('wb') as out:
 for line in src:
    n,c,v,t,a=j.loads(line)
    area,kind=n.split(' · ',1)
    kind=kind.rsplit(' ',1)[0]
    if area=='Manhattan' and kind in skip:continue
    if kind=='Citi Bike dock foot':continue
    if kind=='Citi Bike dock latch' and area=='Manhattan':
        continue
    if kind=='Citi Bike dock pedestal' and area=='Manhattan':
        c='#34678b'
    if area=='Manhattan' and kind in {'Bench seat slats','Bench back slats','Signal lenses','Streetlamp diffuser'}:
        t=np.asarray(t).reshape(-1,12,3)
        keep=[2,3] if kind in ('Bench seat slats','Streetlamp diffuser') else [4,5,8,9]
        if kind=='Streetlamp diffuser':keep=[0,1]
        t=t[:,keep,:].reshape(-1,3)
        used,inv=np.unique(t,return_inverse=True)
        write(out,n,c,np.asarray(v)[used],inv.reshape(-1,3),a)
    else:
        out.write(j.dumps([n,c,v,t,a])+b'\n')
tmp.replace(source)
