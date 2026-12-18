from library import *
import render
from pathlib import Path
import hashlib
for slug in sys.argv[1:]:
 folder=Path('extension')/slug
 dest=Path('TowerViews')
 dest.mkdir(exist_ok=True)
 render.db=database(':memory:')
 src=folder/(slug+'.jsonl')
 for i,line in enumerate(open(src,'rb')):
  n,c,v,t,*more=j.loads(line)
  put(render.db,slug,str(i),n,c,v,t)
 cams=j.loads((folder/'cameras.json').read_bytes())
 for i,(label,eye,target,angle) in enumerate(cams[:4]):
  render.render(str(dest/f'{slug}-{i}'),tuple(eye),np.subtract(eye,target),64,1.62,int(os.getenv('VIEW_RES','1620')),angle)
 (dest/(slug+'.sha')).write_text(hashlib.sha256(src.read_bytes()).hexdigest())
 render.db.close()
