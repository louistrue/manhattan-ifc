from base import *
import shutil,html
from extension.catalog import labels
for path in [*Path('References').glob('*.md'),*Path('extension').glob('*/*.md'),Path('rail/rail.md'),Path('util/util.md'),Path('References/empire.md'),Path('References/guggenheim.md'),Path('References/base.md'),Path('scanbank/scans.md'),Path('flight/flight.md'),Path('harbor/ships.md'),Path('street/street.md'),*Path('Landmark-Review/Sources').glob('*.md'),Path('audit/levels.json')]:
 if path.is_file():shutil.copy(path,out/'Sources')
a=j.loads((out/'Checks/readback.json').read_bytes())
names={'Grand-Central':'Grand Central and One Vanderbilt','Penn-Moynihan':'Penn Station and Moynihan','Oculus-Fulton':'Brookfield, Oculus and Fulton','Times-Square':'Times Square transit and pipes','Street-to-station':'Street entrances at Grand Central','Hudson-1549':'Flight 1549 · historical vignette','Utilities':'West 42nd Street utilities'}
art={'Grand-Central':'Vanderbilt','Penn-Moynihan':'Penn','Oculus-Fulton':'Dey-Street','Times-Square':'Transfers','Utilities':'Utilities'}
guide=f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Manhattan • Connected</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f6f4ed;color:#11323c;font:16px/1.55 system-ui}}main{{margin:auto;max-width:1280px;padding:3vw}}header{{background:#12323c;color:white;padding:4vw}}h1{{font:clamp(42px,6vw,86px) Georgia;margin:12px 0;letter-spacing:-2px}}a{{color:#006761}}header a{{color:#abf1de}}h2{{font:34px Georgia;margin:32px 0 14px}}p{{max-width:850px}}section{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));gap:18px}}article{{background:white;padding:16px;border-radius:8px}}img{{width:100%;display:block}}article a{{font-weight:600}}small{{display:block;opacity:.85;margin:6px 0}}.hero{{margin:0 -3vw 1em}}input{{width:100%;padding:14px;font:inherit;border:1px solid #adbbb9}}#list{{columns:3 265px;margin-top:20px}}#list div{{break-inside:avoid;padding:6px 0;border-bottom:1px solid #d2deda}}.cta{{display:inline-block;background:#b3f2dc;color:#12323c;padding:10px 15px;border-radius:6px;margin-right:15px}}</style>
<header><small>NEW YORK &nbsp; / &nbsp; IFC4X3 &nbsp; / &nbsp; EPSG 32618</small><h1>Manhattan · Connected</h1>
<p>{a['products']:,} products · {a['triangles']:,} triangles · {a['levels']:,} storeys across {a['levelledBuildings']} buildings</p>
<a class=cta href="Manhattan-Connected.ifc">Full city · {a['bytes']/1e9:.2f} GB</a><a href="Split.html">Split the IFC offline →</a></header><main>
<section><a href="Views/Lower-Manhattan.png"><img src="Views/Lower-Manhattan-review.png"></a><a href="Views/Midtown.png"><img src="Views/Midtown-review.png"></a></section>
<p>Open the master alone, or federate individual parts. The scenes are overlapping selections. Use a section plane through the street or open a study below. For a contemporary view, exclude the 2009 aircraft using the Present day preset. The people and vessels are staged.</p>
<h2>Follow the connections</h2><p>Each image shows a filtered view of the model. Select the title to open an IFC study. Mesh batches can extend outside each district.</p><section>"""
for k,n in names.items():
 guide+='<article>'
 if k in art:guide+=f'<a href="Views/{art[k]}.png"><img src="Views/{art[k]}-review.png"></a>'
 guide+=f'<a href="Scenes/{k}.ifc">{n}</a></article>'
guide+='</section><h2>Detail views</h2><section>'+''.join(f'<article><a href="Views/{k}.png"><img src="Views/{k}-review.png">{label}</a></article>' for k,label in [('Access','Port Authority · estimated platform access'),('Branch','West 42nd Street · schematic hydrant lead'),('Oculus','Oculus · filtered ground view')] if (out/'Views'/(k+'.png')).exists())+'</section><h2>Independent parts</h2><input id=q placeholder="Filter by building or layer"><div id=list>'
for f in a['files']:
 if f['path'].startswith('Scenes'):continue
 key=Path(f['path']).stem;title={**labels,'gct':'Grand Central Terminal','nypl':'Schwarzman Building','patrick':'St Patrick’s Cathedral','met':'The Met','penn':'Penn and Moynihan','thresholds':'Tower entrance approaches','access':'Subway connections','downtown':'Downtown links','midtown':'Midtown links','utility':'Utility branches'}.get(key,key.capitalize())
 guide+=f'<div><a href="{f["path"]}">{title}</a><small>{key} · {f["products"]:,} products</small></div>'
guide+='''</div><h2>Evidence and limits</h2><p>Elevations, floor layouts and route connections include estimates. The utility example is confined to a published project corridor. Use these reconstructions for visualization only. Public plans and maps do not establish continuous accessible routes, private interiors or operational clearances.</p><a href="Checks/Access-review.csv">124 access points to review</a> · <a href="Checks/readback.json">IFC checks</a> · <a href="README.md">Model scope</a><p>'''+ ' · '.join(f'<a href="Sources/{p.name}">{p.stem}</a>' for p in sorted((out/'Sources').glob('*')))+'''</p><script>document.querySelector('#q').oninput=e=>document.querySelectorAll('#list div').forEach(d=>d.hidden=!d.textContent.toLowerCase().includes(e.target.value.toLowerCase()))</script></main></html>'''
for href in re.findall('(?:href|src)="([^"]+)"',guide):assert (out/href).is_file(),href
(out/'index.html').write_text(guide)
