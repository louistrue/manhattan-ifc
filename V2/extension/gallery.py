from catalog import *
from html import escape
import json
def gallery():
 html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Manhattan • Landmark studies</title><style>body{background:#131a20;color:#f5f3eb;margin:3vw;font:16px/1.5 system-ui}a{color:#afe6dc}section{margin:35px auto;border-top:1px solid #536474}main{max-width:1430px;margin:auto}div{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr))}figure{margin:0}img{background:#20282f;display:block;width:100%;height:clamp(225px,21vw,420px);object-fit:contain}figcaption{margin:8px 0 20px;color:#c6cdd3}h1,h2{letter-spacing:-.035em;font-weight:550}nav a{display:inline-block;padding:4px 12px 4px 0}</style><main><h1>Manhattan / Landmark studies</h1><p>Open a view at full resolution or select an IFC. The first two buildings were rendered from IFC-Lite readback. The remaining studies use the export meshes. Lighting is illustrative. Room dimensions and finishes include estimates.</p>"""
 sections=[('empire',[('Empire','Envelope'),('Stack','104 levels without façade'),('Terrace','86th floor and mast landings'),('Office','Floor 42 with the ceiling hidden'),('Suite','Suite 4205')]),('guggenheim',[('Museum-East','Eastern junction'),('Museum-Roof','Roof and oculus'),('Museum-Fifth','Fifth Avenue'),('Museum-0','Rotunda'),('Museum-1','Middle ramp')])]
 labels['guggenheim']='Solomon R. Guggenheim Museum'
 for slug in new:
  cams=json.loads((folder(slug)/'cameras.json').read_bytes())
  pics=[(slug+'-'+str(i),a[0]) for i,a in enumerate(cams[:4])]
  if Path('TowerViews/'+slug+'-sky.png').exists():pics.insert(0,(slug+'-sky','With surrounding towers'))
  sections.append((slug,pics))
 html+='<nav>'+''.join(f'<a href="#{slug}">{labels[slug]}</a>' for slug,_ in sections)+'</nav>'
 for slug,pics in sections:
  file='Landmarks/432-Park-with-crystals' if slug=='park432' else 'Interiors/'+slug
  html+=f'<section id="{slug}"><h2>{labels[slug]} · <a href="../{file}.ifc">IFC</a></h2><div>'
  for name,title in pics:
   assert Path('TowerViews/'+name+'.png').exists()
   html+=f'<figure><a href="{name}.png"><img loading="lazy" alt="{escape(title)}" src="{name}-review.png"></a><figcaption>{escape(title)}</figcaption></figure>'
  html+='</div></section>'
 Path('TowerViews/index.html').write_text(html+'</main></html>')
gallery()
