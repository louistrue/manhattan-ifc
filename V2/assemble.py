from geo import *
import sqlite3,gzip,base64,os
db=sqlite3.connect('Manhattan.sqlite')
offsets=j.loads(open('Manhattan-V2.ifc.index','rb').read())
items=[]
with open('Manhattan-V2.ifc','rb') as src:
 header=src.read(1536).decode(errors='replace')
 for row,offset in zip(db.execute('select layer,key,name,x,y,packet from geometry where layer!="flight" order by rowid'),offsets,strict=True):
  layer,key,n,x,y,p=row
  items.append([layer,key,n,round(x,2),round(y,2),j.loads(p)[3],*offset])
coast=[np.asarray(p.exterior.simplify(6).coords).round().tolist() for p in polys(land) if p.area>1000]
catalog=base64.b64encode(gzip.compress(j.dumps([items,coast,os.stat('Manhattan-V2.ifc').st_size,header]),compresslevel=3)).decode()
open('Split-Manhattan.html','w').write(open('split.html').read().replace('__CATALOG__',catalog).replace('__SCRIPT__',open('browser.js').read()))
