"""Validate the palette JSONL and render the actual exported triangles."""
import json
from pathlib import Path
import re
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np

ROOT = Path(__file__).resolve().parent
config = json.loads((ROOT / 'figures.json').read_text())
orient = '--orient' in sys.argv
angles = np.arange(0, 360, 45) if orient else [0, 40, 90]
fig, axes = plt.subplots(len(config), len(angles), squeeze=False,
                         figsize=(1.75 * len(angles), 1.90 * len(config)), facecolor='#eceef0')
for row, (pose, options) in enumerate(config.items()):
    faces, colors, all_vertices = [], [], []
    records = [json.loads(line) for line in (ROOT / f'{pose}.jsonl').read_text().splitlines()]
    assert 16 <= len(records) <= 34
    assert len({record[1] for record in records}) == len(records)
    for name, color, vertices, triangles in records:
        assert name == pose and re.fullmatch(r'#[0-9a-f]{6}', color)
        vertices, triangles = np.array(vertices), np.array(triangles)
        assert 3 <= len(vertices) < 30000 and np.isfinite(vertices).all()
        assert triangles.shape == (len(triangles), 3) and triangles.dtype.kind in 'iu'
        assert triangles.min() >= 0 and triangles.max() < len(vertices)
        faces.extend(vertices[triangles])
        colors.extend([bytes.fromhex(color[1:])] * len(triangles))
        all_vertices.extend(vertices)
    faces, vertices = np.array(faces), np.array(all_vertices)
    assert 10000 <= len(faces) <= 23000
    assert vertices[:, 2].min() == 0 and vertices[:, 2].max() == options['height']
    assert np.allclose(vertices[vertices[:, 2] <= .08, :2].min(axis=0)
                       + vertices[vertices[:, 2] <= .08, :2].max(axis=0), 0, atol=2e-6)
    normals = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    assert np.all(lengths > 0), f'{pose} has zero-area triangles'
    normals /= lengths[:, None]
    colors = np.array([list(rgb) for rgb in colors]) / 255
    for col, yaw in enumerate(angles):
        ax = axes[row, col]
        angle = np.radians(yaw)
        camera = np.array([np.sin(angle), np.cos(angle), 0])
        right = np.array([-np.cos(angle), np.sin(angle), 0])
        depth = faces.mean(axis=1) @ camera
        sort = np.argsort(depth)
        xy = np.stack((faces @ right, faces[:, :, 2]), axis=-1)
        light = .84 + .16 * np.maximum(0, normals @ (camera*.8 + [0, 0, .6]))
        collection = PolyCollection(xy[sort], facecolors=(colors*light[:, None])[sort],
                                     edgecolors='face', linewidths=.12)
        ax.add_collection(collection)
        ax.set(xlim=(-.72, .72), ylim=(-.025, 1.92), aspect='equal')
        ax.axis('off')
        title = f'{yaw:+d}°' if orient else ['Front', 'Three-quarter', 'Side'][col]
        ax.set_title(f'{pose} · {title}' if (row == 0 or col == 0) else '',
                     fontsize=6, pad=1)
fig.tight_layout(pad=.5)
fig.savefig(ROOT / ('source/orientation.jpg' if orient else 'scan-review.jpg'), dpi=120)
print(f'Validated {len(config)} figures')
