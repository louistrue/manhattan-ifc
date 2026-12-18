from pathlib import Path
from PIL import Image
import json,os
views={'Rose':'Reading Room','Nave':'St. Patrick’s','Clock':'Grand Central','Rotunda':'Guggenheim','Museum':'The Met','Dendur':'Dendur','Empire':'Empire State','Oculus':'Oculus','Aspire':'One WTC','AtGrade':'Broadway','Display':'Pedestrians','Lady':'Liberty','Ferry':'Ferry','Hudson':'Flight 1549','Subway':'Subway'}
src=Path('../gallery.html').read_text()
src=src[:src.index('<figure>')]+'''<figure><img alt="Rose Main Reading Room" src="URLRose.jpg"><figcaption>Model renders · NYC Open Data · © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> · Modified scans by Digital Reality Lab and Metron3D, CC BY 4.0</figcaption></figure><div hidden>'''+''.join('<img src="URL'+name+'.jpg">' for name in list(views)[1:])+'</div>\n'+src[src.index('<script>'):src.index("['Midtown'")]+json.dumps(list(views.values()))+src[src.index('.forEach((title,i)'):]
src=src.replace('"1.9"','"1.62"')
for n in views:
 Image.open(n+'-review.png').convert('RGB').save('Views/'+n+'.jpg',quality=88)
for n in [*views,'Concourse','Vault','Organ','Celestial','Ramp','Broome','Arcade','Island','Crossing','Astor']:
 p=Path('Views/'+n+'.png')
 if p.exists() and not p.samefile(n+'.png'):p.unlink()
 if not p.exists():os.link(n+'.png',p)
Path('gallery.html').write_text(src.replace('URL',str(Path('Views').absolute())+'/'))
Path('Views/index.html').write_text(src.replace('URL','').replace('body{','body{max-width:1140px;margin:auto!important;padding:20px;--foreground:#232f3c;--border:#bcc6c9;--muted-foreground:#586777;--primary:#1a5360;--primary-foreground:white;'))
