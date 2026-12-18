from cuts import *
import shutil
def insert(layer,path):
 d.execute('delete from geometry where layer=?',(layer,))
 for i,line in enumerate(path.open('rb')):
  n,c,v,t,*_=j.loads(line)
  assert len(v)<25000
  put(d,layer,'connected-'+layer+'-'+str(i),n,c,v,t)
 print(layer,i+1,flush=True)
for group in sys.argv[1:]:
 folder=Path('fusion')/group
 for p in folder.glob('*-replace.jsonl'):insert(p.name.split('-replace.')[0],p)
 insert(group,folder/(group+'.jsonl'))
 shutil.copy(folder/(group+'.md'),out/'Sources')
d.commit()
if 'access' in sys.argv:
 for suffix in ['lower flight','intermediate landing','passage to platform','landing','elevator landing']:
  cur=d.execute("delete from geometry where layer='portals' and name like ?",('% inferred '+suffix+'%',))
  print('retired',suffix,cur.rowcount)
 d.commit()
