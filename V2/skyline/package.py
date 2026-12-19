import sqlite3,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path('V2').resolve()))
from extension.catalog import labels
db=sqlite3.connect('study.sqlite')
layers=[*labels,'guggenheim','nypl','patrick','gct','oculus','haughwout']
with Path('delta.sqlite').open('xb'):pass
db.execute("attach database 'delta.sqlite' as changes")
with db:
    db.execute('create table changes.geometry as select * from main.geometry where layer in ('+','.join('?'*len(layers))+')',layers)
    db.execute('create table changes.storeys as select * from main.storeys where key in (select key from changes.geometry)')
    print(db.execute('select count(*),sum(faces) from main.geometry').fetchone())
    assert db.execute('select count(distinct layer) from changes.geometry').fetchone()==(len(layers),)
for k in layers:
    subprocess.run([sys.executable,'tools/export.py','study.sqlite','Landmarks/'+k+'.ifc','--layers',k],check=True)
