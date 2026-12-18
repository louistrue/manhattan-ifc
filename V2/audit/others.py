from model import *
from hashlib import sha256
import re
groups={'civic':['gct','nypl','patrick'],'halls':['met','oculus','atrium','concourse','penn'],'street':['haughwout','times','memorial'],'harbor':['liberty','bridges']}
def append(group,slug):
 wipe(slug)
 folder=Path('audit')/group
 rep=folder/(slug+'-replace.jsonl');base=folder/(slug+'.jsonl')
 data=[];sha={}
 if not rep.exists():
  src=city if group in ['street','harbor'] else rooms
  for p, in src.execute('select packet from geometry where layer=?',(slug,)):
   _,key,n,c,v,f=j.loads(p);data.append((key,n,c,v,f))
 for path in [rep,base]:
  if not path.exists():continue
  sha[path.name]=sha256(path.read_bytes()).hexdigest()
  for i,line in enumerate(path.open('rb')):
   n,c,v,f=j.loads(line)
   data.append((path.stem+'-review-'+str(i),n,c,v,f))
 assert data and sha,slug
 from extra import host
 host(slug,data)
 (Path('audit')/(slug+'-sources.json')).write_text(json.dumps(sha))
 zz={'nypl':[25.509,31.829,40.209],'gct':[11.076,16.176],'patrick':[21.87],'met':[30.1,36.8]}.get(slug,[])
 if slug in ('haughwout','times'):
  zz=sorted(max(v[2] for v in a) for _,n,c,a,f in data if 'schematic floor' in n)
  assert len(zz)==(5 if slug=='haughwout' else 26)
 for key,n,c,v,f in data:
  info=None
  if zz:
   i=max(0,np.searchsorted(zz,min(a[2] for a in v)+.42,side='right')-1)
   info=dict(label=['Dining Concourse','Main Concourse'][i] if slug=='gct' else 'Level '+str(i+1),z=round(zz[i],3),description='Model datum. Multi-level products grouped at their base.')
  add(slug,key,n,c,v,f,info)
 save(slug)
for g in sys.argv[1:]:
 for slug in groups[g]:append(g,slug)
