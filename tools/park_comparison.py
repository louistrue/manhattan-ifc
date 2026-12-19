"""Draw both tree layers in a common frame. Run with the directory containing parks.jsonl and canopy.jsonl."""
from pathlib import Path
import math
import sys
import json

source = Path(sys.argv[1]).resolve()
groups = {}
for layer in ['parks','canopy']:
    for line in (source / (layer + '.jsonl')).open():
        name, color, vertices, faces = json.loads(line)
        if not name.startswith('Central Park') or not name.endswith('tree trunks'):
            continue
        assert len(vertices) % 8 == 0
        for i in range(0, len(vertices), 8):
            x, y = [(vertices[i][j]+vertices[i+2][j])/2 for j in (0,1)]
            angle = math.radians(29.5)
            s, c = math.sin(angle), math.cos(angle)
            groups.setdefault(layer, []).append((x*s+y*c, x*c-y*s))
print({k:len(v) for k,v in groups.items()})
pts = groups['parks'] + groups['canopy']
lo, top = map(min, zip(*pts))
hi, bottom = map(max, zip(*pts))
scale = 1480/(hi-lo)
h = round((bottom-top)*scale)+46
def dots(group, radius, color):
    d = ''.join(f'M{(x-lo)*scale+20:.1f} {(y-top)*scale+22:.1f}h.01' for x,y in groups[group])
    return f'<path stroke="{color}" stroke-width="{radius*2}" stroke-linecap="round" d="{d}"/>'
for key in ['inventory','combined']:
    graphic = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1520 {h}"><rect width="100%" height="100%" fill="#f3f1e7"/>'
    if key=='combined':
        graphic+=dots('canopy',1.87,'#699181')
    graphic+=dots('parks',2.53,'#ac3d12')
    path = Path(__file__).resolve().parents[1]/'docs'/'reality'/f'park-{key}.svg'
    path.write_text(graphic+'</svg>\n')
