from library import *
import subprocess
target='Scenes/Broadway-People.ifc'
with subprocess.Popen(['node','writer.mjs',target],stdin=subprocess.PIPE) as proc:
 d=database(':memory:')
 for i,line in enumerate(open('sample.jsonl','rb')):
  n,c,v,t,*a=j.loads(line);put(d,'people',f'people-v2-{i}',n,c,v,t)
 for p, in d.execute('select packet from geometry order by rowid'):proc.stdin.write(p+b'\n')
 proc.stdin.close()
 assert proc.wait()==0
