"""Export standalone georeferenced IFC files with IFC-Lite. Run from this folder."""
import argparse,sqlite3,pathlib,subprocess,sys,math,json,os
from collections import defaultdict
root=pathlib.Path(__file__).resolve().parent

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('output',type=pathlib.Path,help='file.ifc for single, output directory for splits')
p.add_argument('--layers',help='comma-separated names')
p.add_argument('--name',help='case-insensitive substring of product name')
p.add_argument('--split',choices=['single','layer','district','grid','size'],default='single')
p.add_argument('--metres',type=float,default=1000,help='grid size')
p.add_argument('--mb',type=float,default=30,help='target packet MB before IFC formatting, soft limit')
p.add_argument('--bbox',nargs=4,type=float,metavar=('WEST','SOUTH','EAST','NORTH'),help='WGS84 degrees, select overlapping product bounds')
p.add_argument('--polygon',type=pathlib.Path,help='WGS84 GeoJSON Polygon or FeatureCollection, selects product anchors')
p.add_argument('--dry-run',action='store_true')
p.add_argument('--database',default='Manhattan.sqlite')
p.add_argument('--with-history',action='store_true')
args=p.parse_args()
db=sqlite3.connect((root/args.database).as_uri()+'?mode=ro',uri=True)
clauses=[];params=[]
if not args.layers and not args.with_history:clauses.append("layer!='flight'")
if args.layers:
 layers=args.layers.split(',');clauses.append('layer IN ('+','.join('?'*len(layers))+')');params.extend(layers)
if args.name:clauses.append('instr(lower(name),lower(?))>0');params.append(args.name)
if args.bbox or args.polygon:
 from geo import ll,project,s,np
 if args.bbox:
  w,b,e,n=args.bbox;xy=ll(np.array([[w,b],[w,n],[e,b],[e,n]]))
  clauses.append('east>=? AND north>=? AND west<=? AND south<=?');params.extend([*xy.min(0),*xy.max(0)])
 if args.polygon:
  g=json.loads(args.polygon.read_text())
  mask=s.union_all([project(f.get('geometry',f)) for f in g.get('features',[g])]);s.prepare(mask)
parts=defaultdict(list);size=defaultdict(int);idx=1
query='SELECT rowid,layer,x,y,length(packet) FROM geometry'+(' WHERE '+' AND '.join(clauses) if clauses else '')+' ORDER BY y,x,rowid'
for row,layer,x,y,nb in db.execute(query,params):
 if args.polygon and not s.contains_xy(mask,x,y):continue
 if args.split=='single':file=args.output
 else:
  if args.split=='layer':label=layer
  if args.split=='district':
   along=.475*x+.88*y
   label=('01-Downtown' if along<-4850 else '02-Midtown' if along<-895 else '03-Central-Park-and-sides' if along<3460 else '04-Uptown')
  if args.split=='grid':label='Tile_%+04d_%+04d'%(math.floor(x/args.metres),math.floor(y/args.metres))
  if args.split=='size':
   if size[args.output/f'Part-{idx:03}.ifc']>=args.mb*1e6:idx+=1
   label=f'Part-{idx:03}'
  file=args.output/(label+'.ifc')
 parts[file].append(row);size[file]+=nb
if not parts:sys.exit('No products selected')
for file,rows in sorted(parts.items()):
 if args.dry_run:print(file,len(rows),round(size[file]/1e6,2),'MB of packets');continue
 file.parent.mkdir(parents=True,exist_ok=True)
 with subprocess.Popen(['node','--max-old-space-size=6500',root/'writer.mjs',file,'relief'],stdin=subprocess.PIPE) as proc:
  for i in sorted(rows):
   proc.stdin.write(db.execute('SELECT packet FROM geometry WHERE rowid=?',(i,)).fetchone()[0]+b'\n')
  proc.stdin.close()
  if proc.wait():sys.exit('IFC export failed')
