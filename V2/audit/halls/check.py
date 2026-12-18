"""Lightweight readback of the published packets and critical repair interfaces."""
from contextlib import closing
import re

from build import OUT, Mesh, j, load, np, projection, s, sqlite3


def read(slug):
    records = []
    for i, line in enumerate((OUT / f'{slug}.jsonl').open('rb'), 1):
        row = j.loads(line)
        assert len(row) == 4, (slug, i)
        n, c, v, f = row
        v, f = np.array(v), np.array(f)
        assert n.strip() and re.fullmatch(r'#[0-9a-fA-F]{6}',c), (slug,i)
        assert v.ndim == 2 and v.shape[1] == 3 and 0 < len(v) <= 25_000
        assert f.ndim == 2 and f.shape[1] == 3 and np.issubdtype(f.dtype,np.integer)
        assert f.min() == 0 and f.max() == len(v)-1 and np.isfinite(v).all()
        a,b,c = v[f].transpose(1,0,2)
        assert (np.linalg.norm(np.cross(b-a,c-a),axis=1)>1.0e-5).all(), (slug,i)
        records.append((n,v,f))
    print(slug, len(records), sum(len(f) for _,_,f in records),
          max((len(v) for _,v,_ in records),default=0))
    return records


def area(records, match, z=None):
    regions = []
    for n,v,f in records:
        if match in n:
            if z is not None:
                f = f[(abs(v[f,2]-z)<.0015).all(axis=1)]
            if len(f):
                regions.append(projection(v,f))
    return s.union_all(regions)


met = read('met')
addition = read('oculus')
replacement = read('oculus-replace')
atrium = read('atrium')
penn = read('penn')
concourse = read('concourse')
assert read('visitors') == []

with closing(sqlite3.connect('file:Landmarks.sqlite?mode=ro',uri=True)) as db:
    floor = area(addition,'concourse slab and passage thresholds',-7.263)
    paving = area(replacement,'Piazza | paving',-7.253)
    assert paving.difference(floor.buffer(.002)).area < .01
    visitors = list(load(db,'visitors'))
    for i in range(0,len(visitors),32):
        v = np.vstack([v for _,_,_,v,_ in visitors[i:i+32]])
        soles = v[v[:,2] <= v[:,2].min()+.002]
        assert floor.covers(s.MultiPoint(soles[:,:2]))
        assert 0 < soles[:,2].min() + 7.263 <= .012
    frame = Mesh((-1496.38858,-7793.02654,3.1),(.794,-.608))
    deck = area(addition+replacement,'landing',-2.06).union(area(replacement,'Upper gallery',-2.06))
    for side in [-1,1]:
        centerline = np.array([(side*x,0,0) for x in np.linspace(37.11,44,80)])
        assert s.covers(deck.buffer(.004),s.points((centerline @ frame.axis+frame.origin)[:,:2])).all()
    assert not any(n == 'Concourse | white marble' for n,_,_ in replacement)
    assert area(atrium,'glazed roof').area > 2000
    assert area(penn,'main train hall floor').area > 1000
    assert area(penn,'vaulted skylight glazing').area > 3000
    assert area(concourse,'Fulton Center | skylight glazing').area > 60
    assert area(met,'Dendur pavilion roof').area > 1600
print('Repair interface checks passed')
