"""Run beside delta.sqlite. Creates city.sqlite from an untouched V2 base."""
import sqlite3,sys
from pathlib import Path
src=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro',uri=True)
with Path('city.sqlite').open('xb'):pass
db=sqlite3.connect('city.sqlite')
src.backup(db)
db.execute("attach database 'delta.sqlite' as changes")
with db:
    assert db.execute('select count(*) from geometry').fetchone()==(244350,)
    for layer,n in db.execute('select layer,count(*) from changes.geometry group by layer').fetchall():
        db.execute('delete from storeys where key in (select key from geometry where layer=?)',(layer,))
        db.execute('delete from geometry where layer=?',(layer,))
        db.execute('insert into geometry select * from changes.geometry where layer=?',(layer,))
        assert db.execute('select changes()').fetchone()==(n,)
    db.execute('insert into storeys select * from changes.storeys')
    assert not db.execute('select key from storeys except select key from geometry').fetchone()
    print(db.execute('select count(*),sum(faces) from geometry').fetchone())
db.close()
