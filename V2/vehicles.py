from library import *
db=database()
db.execute("delete from geometry where layer='life' and (name like '% | Pedestrian %' or name like '% | Cyclist %')")
db.commit()
print(db.execute("select count(distinct name),count(*) from geometry where layer='life'").fetchone())
