"""Render the first qualifying example in each south-to-north inventory strip."""
from pathlib import Path
import sqlite3,sys,orjson,numpy as np
from build import Batch
from finish import Finish
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import study_render as render

db=sqlite3.connect('file:city.sqlite?mode=ro',uri=True)
sheet=Image.new('RGB',(1600,8*480))
for i in range(8):
    for line in Path(f'walls-{i}.jsonl').open('rb'):
        row=orjson.loads(line)
        if not row['roof'] or not 120<row['roof']['area']<850 or not 11<row['top']-row['base']<37:continue
        if any(w[6] for w in row['walls']):continue
        g=Batch(row);parts=g.build()
        if g.count['windows']>=20 and g.count['doors']:break
    else:raise ValueError(i)
    parts+=Finish(row).build()
    p=orjson.loads(db.execute('select packet from geometry where key=?',(row['key'],)).fetchone()[0])
    v=np.array(p[4]);center=(v.min(0)+v.max(0))/2
    x,y,X,Y,*_=max((w for w in row['walls'] if not w[6] and w[4]<row['base']+.16),
                  key=lambda w:np.hypot(w[0]-w[2],w[1]-w[3]))
    eye=np.array([Y-y+.45*(X-x),x-X+.45*(Y-y),.36*np.hypot(X-x,Y-y)])
    render.sun=render.unit(eye+np.array([0.,0.,np.linalg.norm(eye)*.8]))
    print(row['key'],row['name'],g.count)
    render.db.execute('delete from geometry')
    for j,packets in enumerate([[p],parts]):
        for a in packets:
            render.db.execute('insert into geometry(east,west,north,south,packet) values(?,?,?,?,?)',(center[0]+200,center[0]-200,center[1]+200,center[1]-200,orjson.dumps(a)))
        render.render('sample',center,eye,np.linalg.norm(np.ptp(v,axis=0))*1.42,5/3,1600)
        sheet.paste(Image.open('sample.png').resize((800,480),Image.Resampling.LANCZOS),(j*800,i*480))
sheet.save('pairs.jpg',quality=94)
sheet.resize((600,1440),Image.Resampling.LANCZOS).save('small.jpg',quality=92)
