"""Repack Empire State storeys with IFC-Lite, preserving georeferencing and stable product IDs."""
import subprocess,sqlite3,argparse,re,json
from pathlib import Path
arg=argparse.ArgumentParser()
arg.add_argument('out',type=Path)
arg.add_argument('--levels',nargs='+',type=int)
arg.add_argument('--rooms',action='store_true',help='omit exterior')
arg.add_argument('--split',action='store_true')
args=arg.parse_args()
base=Path(__file__).resolve().parent
heights={p['level']:p['z'] for p in json.loads((base/'extension/esbstack/levels.json').read_bytes())}
db=sqlite3.connect((base/'Landmarks.sqlite').as_uri()+'?mode=ro',uri=True)
levels=sorted(set(args.levels or heights))
if not set(levels)<=set(heights):arg.error('Choose -2, -1, or 1 through 102')
records={k:[] for k in levels}
for key,blob in db.execute("select key,packet from geometry where layer='empire' order by rowid"):
 k=int(re.match(r'esb-[a-z]+-(-?\d+)-',key)[1])
 if k in records and not (args.rooms and '-shell-' in key):records[k].append(blob)
def write(path,subset,omit=False):
 with subprocess.Popen(['node',base/'levels-writer.mjs',path],stdin=subprocess.PIPE) as proc:
  for k in subset:
   category={1:'Lobby',2:'Visitor galleries',42:'Suite 4205',80:'Exhibits',86:'Main observatory',102:'Mast observatory'}.get(k,'Estimated mast landing' if k>=87 else 'Structure')
   info=dict(label=(f'B{-k}' if k<0 else f'{k:03}')+' | '+category,z=round(15.28+heights[k],3),description='Published deck datum' if k in [86,102] else 'Reconstructed level, estimated elevation')
   for p in records[k]:
    proc.stdin.write(p[:-1]+b','+json.dumps(info).encode()+b']\n')
  proc.stdin.close();assert proc.wait()==0
if args.split:
 args.out.mkdir(exist_ok=True,parents=True)
 for k in levels:write(args.out/(('B'+str(-k) if k<0 else f'L{k:03}')+'.ifc'),[k])
else:write(args.out,levels)
