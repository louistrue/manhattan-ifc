from catalog import *
from library import *
import hashlib
db=database('Landmarks.sqlite')
db.execute("delete from geometry where layer='guggenheim'")
for i,line in enumerate(open(mesh('gugfix'),'rb')):
 n,c,v,t=j.loads(line)
 put(db,'guggenheim',f'gugg-new-{i}',n,c,v,t)
db.commit()
Path('TowerViews/gugfix.sha').write_text(hashlib.sha256(mesh('gugfix').read_bytes()).hexdigest())
summary(db)
