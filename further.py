from geo import *
import sqlite3
db=sqlite3.connect('Manhattan.sqlite')
for r in db.execute("select substr(name,1,instr(name,' |')-1),min(west),min(south),max(east),max(north) from geometry where layer='bridges' group by 1"):print(r)
