from library import *
from catalog import *
import render
os.environ['VIEW_RADIUS']='2200'
render.db=database(':memory:')
db=render.db
db.execute("attach 'Landmarks.sqlite' as extra")
db.execute("attach 'Manhattan.sqlite' as city")
db.execute("insert into main.geometry select * from city.geometry where layer='blocks' and height>60 and key!='blocks-21543' or layer='towers' and key not in ('towers-125','towers-126')")
for slug,i in [('park432',0),('centralpark',3),('summit',2),('edge',3),('rainbow',2)]:
 db.execute("delete from main.geometry where layer not in ('towers','blocks')")
 db.execute("delete from main.geometry where name=?",(labels[slug],))
 db.execute("insert into main.geometry select * from extra.geometry where layer=? or (layer='crystals' and ?='park432')",(slug,slug))
 label,eye,target,fov=j.loads((folder(slug)/'cameras.json').read_bytes())[i]
 render.render('TowerViews/'+slug+'-sky',tuple(eye),np.subtract(eye,target),80,1.62,1690,fov)
 db.execute("insert into main.geometry select * from city.geometry where layer='towers' and key not in ('towers-125','towers-126') and name=?",(labels[slug],))
