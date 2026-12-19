"""Run from V2 after generating interior and exterior packets."""
import sys,sqlite3,os,orjson,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import library
def temp():
    db=sqlite3.connect(':memory:')
    db.execute('create table geometry(key text primary key,layer text,name text,x real,y real,west real,south real,east real,north real,height real,faces integer,packet blob)')
    return db
library.database=temp
import study_render as r
r.db=temp()
from detail.studies import packets
for row in packets('nypl'):library.put(r.db,*row[:6])
origin=np.array([915.959,-3142.034,40.209])
axis=np.array([.475154,.879903,0])
eye=origin-21*axis-28.71*np.array([.879903,-.475154,0])+[0,0,1.63]
os.environ['SHIFT_UP']='-.42'
r.render('Rose',eye,axis,42,1.48,1500,73)
