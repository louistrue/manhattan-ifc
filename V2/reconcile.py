from library import *
db=database()
for r in db.execute("select layer,count(*) from geometry where x between -4550 and -4090 and y between -10390 and -10080 group by layer"):print(r)
db.execute("delete from geometry where layer not in ('water','liberty') and x between -4550 and -4090 and y between -10390 and -10080")
db.commit()
