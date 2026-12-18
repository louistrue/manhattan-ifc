from library import *
import subprocess
d=database()
target='Scenes/Broadway-488.ifc'
with subprocess.Popen(['node','writer.mjs',target],stdin=subprocess.PIPE) as proc:
 for p, in d.execute("""select packet from geometry where (layer='blocks' and name like '%1007227%') or layer='haughwout' or (layer='signs' and name like '%1007227%')"""):
  proc.stdin.write(p+b'\n')
 for layer,path in [('atelier','atelier/atelier.jsonl'),]:
  tdb=database(':memory:')
  for i,line in enumerate(open(path,'rb')):
   n,c,v,t,*a=j.loads(line);put(tdb,layer,f'{layer}-v2-{i}',n,c,v,t,a[0] if a else None)
  for p, in tdb.execute('select packet from geometry order by rowid'):proc.stdin.write(p+b'\n')
 proc.stdin.close()
 assert proc.wait()==0
