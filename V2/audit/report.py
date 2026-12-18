from model import *
import shutil,hashlib
src=root/'Sources';src.mkdir(exist_ok=True)
for g in ['street','harbor','civic','halls']:shutil.copyfile('audit/'+g+'/notes.md',src/(g+'.md'))
for path in ['audit/levels.json','liberty/liberty.md','../bridges-references.md','../towers-references.md']:shutil.copy(path,src)
names={**labels,'gct':'Grand Central Terminal','nypl':'Schwarzman Building','patrick':'St. Patrick’s Cathedral','met':'The Metropolitan Museum of Art','oculus':'Oculus','atrium':'180 Maiden Lane atrium','penn':'Penn Station and Moynihan Train Hall','concourse':'Fulton Center and station passages','times':'One Times Square and Duffy Square','haughwout':'E. V. Haughwout Building','memorial':'9/11 Memorial pools','liberty':'Liberty Island','bridges':'Five East and Hudson River bridges'}
del names['empire']
def gids(path):
 ids=[line.split(b"'")[1] for line in path.open('rb') if b'=IFCBUILDINGELEMENTPROXY(' in line]
 assert len(ids)==len(set(ids));return set(ids)
union=set();records=[]
html="""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>Manhattan | Landmark review</title>
<style>body{margin:4vw auto;width:92%;max-width:1300px;font:16px/1.55 system-ui;background:#101d28;color:#ecf3f4}a{color:#92e2d3}h1{font:clamp(36px,6vw,74px) Georgia;margin:14px 0}header{max-width:830px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,355px),1fr));gap:22px;margin:28px 0}article{background:#203444;border-radius:8px;overflow:hidden}section{display:flex;background:#cbdae1;gap:1px}section a{flex:1;min-width:0}img{width:100%;display:block}article p{margin:15px}small{color:#c5d4db}h2{font-weight:500}</style>
<header><small>MANHATTAN &nbsp; / &nbsp; IFC4X3 &nbsp; / &nbsp; EPSG 32618</small><h1>Landmark review</h1>
Open an individual IFC for its spatial tree. Click a view to inspect the decoded geometry. Tower views show the façade, rear and exposed levels. The shared file groups geometry at the site.
<p><a href="Landmarks.ifc">All 27 models · 309 MB</a> &nbsp; <a href="Split.html">Split by area, layer or name</a> &nbsp; <a href="README.md">Scope and checks</a></p>
<p>Use these independently. Earlier city shells overlap these buildings. Physical floors are reconstructed and can differ from advertised numbering. Detailed rooms cover selected areas. The transit plates are partial.</p>
Earlier repairs &nbsp; <a href="../Interiors/empire.ifc">Empire State Building</a> · <a href="../Interiors/guggenheim.ifc">Guggenheim</a></header><main>"""
spec=json.loads(Path('audit/levels.json').read_text())
for k,n in names.items():
 rec=json.loads((root/'Checks'/(k+'.json')).read_text());records.append(rec)
 ids=gids(root/rec['file']);assert len(ids)==rec['products'] and not union&ids;union.update(ids)
 tags=['front','rear']
 if k in spec:
  tags+=['stack']
  nlevels=db.execute("select count(distinct info) from geometry join storeys using(key) where layer=? and name like '%Structural deck'",(k,)).fetchone()[0]
  assert nlevels==rec['storeys']==spec[k]['count']+int(k in ['summit','cps220'])
  shutil.copy('audit/'+k+'.json',src)
 if k=='bridges':tags=['Brooklyn','Ed']
 if k=='concourse':tags=['Fulton']
 html+='<article><section>'+''.join(f'<a href="Views/{k}-{t}.png"><img loading="lazy" alt="{n} {t}" src="Views/{k}-{t}-review.png"></a>' for t in tags)+'</section>'
 info=f"{rec['storeys']} storeys · " if rec['storeys'] else ''
 html+=f'<p><a href="{k}.ifc"><b>{n}</b></a><br><small>{info}{rec["triangles"]:,} triangles · <a href="Checks/{k}.json">Checks</a></small></p></article>'
assert union==gids(root/'Landmarks.ifc') and len(union)==16314
assert sum(a['triangles'] for a in records)==6976762
(root/'index.html').write_text(html+'</main>Sources &nbsp; '+ ' · '.join(f'<a href="Sources/{f}">{f}</a>' for f in ['levels.json','civic.md','halls.md','street.md','harbor.md','liberty.md']))
(root/'Checks/summary.json').write_text(json.dumps(dict(uniqueProducts=len(union),triangles=6976762,disjointUnion=True,files=records),indent=2))
print('verified',len(union),sum(a['storeys'] for a in records),len(records))
for file,tag in [('TowerViews/index.html','<main>'),('Views/index.html','<nav>')]:
 p=Path(file);s=p.read_text()
 if 'Landmark-Review/index.html' not in s:s=s.replace(tag,'<p><a style="color:#137060;background:#fff;padding:10px;display:block" href="../Landmark-Review/index.html">Open the corrected landmark collection with tower floors and envelopes →</a></p>'+tag,1)
 if 'TowerViews' in file:
  for k in spec:s=s.replace('../Interiors/'+k+'.ifc','../Landmark-Review/'+k+'.ifc')
  s=s.replace('../Landmarks/432-Park-with-crystals.ifc','../Landmark-Review/park432.ifc')
 p.write_text(s)
p=Path('README.md');s=p.read_text()
if 'Landmark-Review/index.html' not in s:p.write_text(s.replace('Open **TowerViews','Start with [the revised standalone landmarks](Landmark-Review/index.html) for reconstructed tower floors, repaired envelopes and the landmark splitter. The city and earlier interior sets below retain the previous geometry. Load each version separately.\n\nOpen **TowerViews',1))
