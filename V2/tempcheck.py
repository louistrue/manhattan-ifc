import sqlite3
db=sqlite3.connect('Manhattan.sqlite')
for row in db.execute("select name,round(x,2),round(y,2),layer from geometry where layer in ('waterworks','furniture','portals','signs','trees') and west<-508 and east>-530 and south<-6634 and north>-6653 limit 16"):print(*row)
