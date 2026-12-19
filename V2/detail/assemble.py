"""Substitute study meshes in a fresh copy of the published snapshot. Keep every other layer."""
from studies import studies,packets
from pathlib import Path
import sys,sqlite3,orjson,numpy as np
src,dst=map(Path,sys.argv[1:])
with dst.open('xb'):pass
db=sqlite3.connect(dst)
sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True).backup(db)
with db:
    for layer in studies:
        n=db.execute('select count(*) from geometry where layer=?',(layer,)).fetchone()[0]
        assert n>0
        db.execute('delete from storeys where key in (select key from geometry where layer=?)',(layer,))
        db.execute('delete from geometry where layer=?',(layer,))
        for row in packets(layer):
            _,key,name,_,v,t=row[:6]
            a=np.array(v);x,y,_=a.min(axis=0);X,Y,Z=a.max(axis=0)
            db.execute('insert into geometry values(?,?,?,?,?,?,?,?,?,?,?,?)',
                       (key,layer,name,(x+X)/2,(y+Y)/2,x,y,X,Y,Z,len(t),orjson.dumps(row[:6])))
            if len(row)==7:db.execute('insert into storeys values(?,?)',(key,orjson.dumps(row[6]).decode()))
        print(layer,n,'replaced with',db.execute('select count(*) from geometry where layer=?',(layer,)).fetchone()[0])
    assert not db.execute('select key from storeys except select key from geometry').fetchone()
print(db.execute('select count(*),sum(faces) from geometry').fetchone())
db.close()
