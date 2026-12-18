from library import *
db=database();db.execute("attach 'detail.sqlite' as fac")
db.execute('delete from geometry where layer in (select distinct layer from fac.geometry)')
db.execute('insert into geometry select * from fac.geometry');db.commit()
