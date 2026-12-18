"""Check exported mesh records and the five camera center rays."""
from pathlib import Path
import re

import numpy as np
import orjson

out = Path(__file__).resolve().parent
triangles = []
points = []
with (out / 'steinway.jsonl').open('rb') as stream:
    for line in stream:
        name, color, vertices, indices = orjson.loads(line)
        assert name.startswith('Steinway Hall | ') and re.fullmatch('#[0-9a-f]{6}', color)
        xyz, faces = np.asarray(vertices), np.asarray(indices)
        assert xyz.ndim == 2 and xyz.shape[1] == 3 and 0 < len(xyz) <= 24000
        assert faces.ndim == 2 and faces.shape[1] == 3 and len(faces)
        assert np.isfinite(xyz).all() and faces.dtype.kind in 'iu'
        assert faces.min() >= 0 and faces.max() < len(xyz)
        tri = xyz[faces]
        a, b, c = tri.transpose(1, 0, 2)
        assert np.all(np.linalg.norm(np.cross(b-a, c-a), axis=1) > 1e-9)
        triangles.append(tri)
        points.append(xyz)
print(f'{len(triangles)} records, {sum(map(len, points)):,} vertices, '
      f'{sum(map(len, triangles)):,} triangles, {max(map(len, points)):,} vertices/record max')
xyz = np.concatenate(points)
print('Bounds:', xyz.min(0).tolist(), xyz.max(0).tolist())
a, b, c = np.concatenate(triangles).transpose(1, 0, 2)
edge1, edge2 = b-a, c-a
assert 30000 <= len(a) <= 220000
cameras = orjson.loads((out / 'cameras.json').read_bytes())
assert len(cameras) >= 3
for name, eye, target, fov in cameras:
    assert 0 < fov < 180
    eye, target = np.asarray(eye), np.asarray(target)
    assert np.all(eye > xyz.min(0)) and np.all(eye < xyz.max(0))
    direction = target-eye
    p = np.cross(direction, edge2)
    det = np.einsum('ij,ij->i', edge1, p)
    nonparallel = abs(det) > 1e-10
    inv = np.divide(1., det, out=np.zeros_like(det), where=nonparallel)
    delta = eye-a
    u = inv * np.einsum('ij,ij->i', delta, p)
    q = np.cross(delta, edge1)
    v = inv * (q @ direction)
    distance = inv * np.einsum('ij,ij->i', edge2, q)
    hits = distance[nonparallel & (u >= 0) & (v >= 0) & (u+v <= 1) & (distance > 1e-5)]
    assert len(hits) and hits.min() * np.linalg.norm(direction) > 1.0, (name, hits.min() if len(hits) else None)
    print(f'{name}: first center-ray hit {min(hits)*np.linalg.norm(direction):.2f} m')
