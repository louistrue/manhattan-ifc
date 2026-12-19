"""Validate the replacement packet and render it in a private SQLite database."""
from hashlib import sha256
from pathlib import Path
import re
import sys

import numpy as np
import orjson

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

import study_render as render

source = HERE / 'gugfix.jsonl'
records = vertices = triangles = 0
with source.open('rb') as packets:
    for line in packets:
        name, color, vertex_data, triangle_data = orjson.loads(line)
        v = np.asarray(vertex_data)
        t = np.asarray(triangle_data)
        assert name.startswith('Guggenheim | ') and re.fullmatch('#[a-f0-9]{6}', color)
        assert v.ndim == t.ndim == 2 and v.shape[1] == t.shape[1] == 3
        assert len(v) <= 24000 and np.isfinite(v).all()
        assert np.issubdtype(t.dtype, np.integer) and 0 <= t.min() <= t.max() < len(v)
        a, b, c = v[t].transpose(1, 0, 2)
        assert (np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-10).all()
        render.put('gugfix', str(records), name, color, v, t)
        records += 1
        vertices += len(v)
        triangles += len(t)
assert 0 < triangles <= 470000
print(records, vertices, triangles, sha256(source.read_bytes()).hexdigest(), flush=True)
cameras = orjson.loads((HERE / 'cameras.json').read_bytes())
shots = ('Roof-junction', 'East-junction', 'Fifth-Avenue', 'Rotunda-interior', 'Middle-ramp', 'Entrance')
for index, (_, eye, target, fov) in enumerate(cameras):
    if len(sys.argv) > 1 and str(index) not in sys.argv[1:]:
        continue
    if index < 3:
        # Flat presentation-grade context keeps the subgrade theater out of street views.
        x, y, z = cameras[2][1]
        z += .21
        if not render.db.execute("select 1 from geometry where key = 'review-grade'").fetchone():
            render.put('grade', 'review-grade', 'Review ground', '#bdb8ab',
                        [(x-150, y-150, z-1.96), (x+150, y-150, z-1.96),
                         (x+150, y+150, z-1.96), (x-150, y+150, z-1.96)], [(0, 1, 2), (0, 2, 3)])
    import os
    os.environ["SHIFT_UP"] = "-.631" if index == 2 else (".70" if index == 3 else "0")
    os.environ.update(ROLL="119" if index == 3 else "0", SHIFT_X="-.089" if index == 3 else "0")
    render.sun = render.unit(np.array([-.8, .47, .94]) if index == 2 else np.array([.54, -.83, .83]))
    render.render(str(HERE / shots[index]), tuple(eye), np.subtract(eye, target),
                  62, 1.5, 1500, fov, exclude=['grade'] if index >= 3 else [])
if 'contact' in sys.argv:
    import os
    from PIL import Image
    sheet=Image.new('RGB',(1600,6*267))
    os.environ.update(SHIFT_UP='.70',SHIFT_X='-.089')
    for i in range(24):
        angle=np.radians([94,104,111,118,127,174][i//4])
        dist=[6.65,7.4,7.76,8.6][i%4]
        h=[1.65,1.65,1.65,1.65][i%4]
        roll=[118,119,121,123][i%4]
        os.environ['ROLL']=str(roll)
        target=np.array([2840.435,181.496,32.44+28.956])
        eye=target+[dist*np.cos(angle-.4965),dist*np.sin(angle-.4965),h-28.956]
        render.render('test',eye,eye-target,62,1.5,400,71,exclude=['grade'])
        sheet.paste(Image.open('test.png'),((i%4)*400,(i//4)*267))
    sheet.save('contact.jpg',quality=94)
