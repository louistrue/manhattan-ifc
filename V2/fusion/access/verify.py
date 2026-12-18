"""Validate serialized access and cut packets independently of generation."""
from pathlib import Path
import re

import numpy as np
import orjson as json
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parent
evidence = {row['id']: row for row in map(json.loads, (ROOT/'evidence.jsonl').open('rb'))}
assert set(evidence) == {f'MTA-{i:04d}' for i in range(1, 869)}
endpoints = {}
for key, value in evidence.items():
    routes = {value['station_stop']: value, **{
        branch['station_stop']: branch for branch in value['secondary']}}
    assert set(routes) == set(value['mapped_stop'].split('; '))
    endpoints.update({(key, stop): np.asarray(route['path_xyz'])[[0, -1]]
                      for stop, route in routes.items()})
end_gaps = dict.fromkeys(endpoints)
by_access = {}
for key, stop in endpoints:
    by_access.setdefault(key, []).append(stop)
names = set()
faces = vertices = max_vertices = 0
for raw in (ROOT/'access.jsonl').open('rb'):
    name, color, v, f = json.loads(raw)
    identifier = name.split(' | ', 1)[0]
    assert name not in names and re.fullmatch('#[0-9a-f]{6}', color)
    names.add(name)
    v, f = np.asarray(v), np.asarray(f)
    assert v.ndim == f.ndim == 2 and v.shape[1] == f.shape[1] == 3
    assert 3 <= len(v) <= 24000 and np.isfinite(v).all()
    assert np.issubdtype(f.dtype, np.integer) and f.min() >= 0 and f.max() < len(v)
    a,b,c = v[f].transpose(1,0,2)
    assert (np.linalg.norm(np.cross(b-a,c-a), axis=1) > 1e-8).all()
    destination = name.rsplit(' → ', 1)[1]
    stop, = [stop for stop in by_access[identifier] if f', {stop}) platform ' in destination]
    key = (identifier, stop)
    distances = np.linalg.norm(v[:,None,:]-endpoints[key], axis=2).min(axis=0)
    end_gaps[key] = distances if end_gaps[key] is None else np.minimum(end_gaps[key], distances)
    vertices += len(v)
    faces += len(f)
    max_vertices = max(max_vertices, len(v))
assert all(gap is not None for gap in end_gaps.values())
assert max(map(max, end_gaps.values())) < 1.0, max(map(max, end_gaps.values()))
features = json.loads((ROOT/'openings.geojson').read_bytes())['features']
cut_ids = set()
for feature in features:
    identifier = feature['properties']['access_id']
    assert identifier not in cut_ids and evidence[identifier]['opening']
    cut_ids.add(identifier)
    polygon = shape(feature['geometry'])
    assert polygon.geom_type == 'Polygon' and polygon.is_valid and not polygon.has_z
    assert polygon.exterior.is_ccw and 1 < polygon.area < 100
assert cut_ids == {key for key, value in evidence.items() if value['opening']}
print(f'{len(evidence)} access IDs, {len(endpoints)} destinations, {len(names)} objects, {vertices} vertices, {faces} triangles, '
      f'{max_vertices} vertices/object max, {len(features)} valid XY polygons.')
print(f'Worst endpoint-to-nearest mesh vertex distance {max(map(max, end_gaps.values())):.3f} m '
      '(mesh vertices are on the edges of the treads and walks).')
