"""Convert HSRD-100 textured OBJ scans into Manhattan palette records."""
import json
from pathlib import Path
import sys

import fast_simplification
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
import trimesh

ROOT = Path(__file__).resolve().parent
PALETTE_SIZE = 32
TARGET_FACES = 18000
SAMPLES = np.array([[1/3, 1/3, 1/3], [.65, .175, .175], [.175, .65, .175], [.175, .175, .65]])


def load_scan(pose):
    directory = ROOT / 'source' / pose
    obj = next(directory.glob('*_LOD1.obj'))
    points, texture_coords, faces, face_uvs = [], [], [], []
    with obj.open() as stream:
        for line in stream:
            tokens = line.split()
            if not tokens:
                continue
            if tokens[0] == 'v':
                points.append([float(x) for x in tokens[1:4]])
            elif tokens[0] == 'vt':
                texture_coords.append([float(x) for x in tokens[1:3]])
            elif tokens[0] == 'f':
                if len(tokens) != 4:
                    raise ValueError(f'{pose}: expected triangular OBJ faces')
                indices = [token.split('/') for token in tokens[1:]]
                faces.append([int(index[0]) - 1 for index in indices])
                face_uvs.append([int(index[1]) - 1 for index in indices])
    texture = np.asarray(Image.open(next(directory.glob('*_LOD1*diffuse.png'))).convert('RGB'))
    return np.array(points), np.array(faces), np.array(texture_coords)[face_uvs], texture


def bake_colors(points, faces, face_uvs, texture, reduced_points, reduced_faces):
    # Match each sample on a reduced face to nearby source triangles with similar
    # normals, then project onto the closest one and interpolate its UV.
    source = points[faces]
    reduced = reduced_points[reduced_faces]
    cross = np.cross(source[:, 1] - source[:, 0], source[:, 2] - source[:, 0])
    valid = np.linalg.norm(cross, axis=1) > 1e-10
    source, face_uvs = source[valid], face_uvs[valid]
    source_normals = trimesh.unitize(cross[valid])
    reduced_normals = trimesh.unitize(np.cross(reduced[:, 1] - reduced[:, 0], reduced[:, 2] - reduced[:, 0]))
    tree = cKDTree(source.mean(axis=1))
    samples = []
    for weights in SAMPLES:
        locations = np.einsum('i,fij->fj', weights, reduced)
        _, nearby = tree.query(locations, k=8, workers=1)
        candidates = source[nearby].reshape(-1, 3, 3)
        repeated = np.repeat(locations, 8, axis=0)
        closest = trimesh.triangles.closest_point(candidates, repeated)
        distances = np.linalg.norm(closest - repeated, axis=1).reshape(-1, 8)
        agreement = np.einsum('fki,fi->fk', source_normals[nearby], reduced_normals)
        best = np.argmin(distances + .005 * (1 - agreement), axis=1)
        flat = np.arange(len(best)) * 8 + best
        bary = trimesh.triangles.points_to_barycentric(candidates[flat], closest[flat])
        bary = np.nan_to_num(bary, nan=1/3)
        uv = np.einsum('fi,fij->fj', bary, face_uvs[nearby[np.arange(len(best)), best]])
        h, w = texture.shape[:2]
        x = np.clip(np.rint(uv[:, 0] * (w - 1)), 0, w - 1).astype(int)
        y = np.clip(np.rint((1 - uv[:, 1]) * (h - 1)), 0, h - 1).astype(int)
        samples.append(texture[y, x].astype(np.float32) / 255)
    # Average in linear light before quantizing to an sRGB face palette.
    values = np.array(samples)
    linear = np.where(values <= .04045, values / 12.92, ((values + .055) / 1.055)**2.4)
    average = linear.mean(axis=0)
    srgb = np.where(average <= .0031308, average * 12.92, 1.055 * average**(1/2.4) - .055)
    rgb = np.rint(np.clip(srgb, 0, 1) * 255).astype(np.uint8)
    image = Image.fromarray(rgb.reshape(1, -1, 3))
    indexed = image.quantize(colors=PALETTE_SIZE, method=Image.Quantize.MEDIANCUT,
                             dither=Image.Dither.NONE, kmeans=2)
    return np.asarray(indexed).ravel(), np.array(indexed.getpalette()).reshape(-1, 3)


def generate(pose, height, yaw):
    points, faces, face_uvs, texture = load_scan(pose)
    reduced, triangles = fast_simplification.simplify(points, faces, target_count=TARGET_FACES)
    labels, palette = bake_colors(points, faces, face_uvs, texture, reduced, triangles)
    angle = np.radians(yaw)
    rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    reduced[:, :2] = reduced[:, :2] @ rotation.T
    reduced[:, 2] -= reduced[:, 2].min()
    reduced *= height / reduced[:, 2].max()
    feet = reduced[reduced[:, 2] <= .08, :2]
    reduced[:, :2] -= (feet.min(axis=0) + feet.max(axis=0)) / 2
    reduced = np.round(reduced, 6)
    face_points = reduced[triangles]
    valid = np.linalg.norm(np.cross(face_points[:, 1] - face_points[:, 0],
                                    face_points[:, 2] - face_points[:, 0]), axis=1) > 0
    triangles, labels = triangles[valid], labels[valid]
    records = []
    for label in np.unique(labels):
        selected = triangles[labels == label]
        used, indices = np.unique(selected, return_inverse=True)
        color = '#' + bytes(palette[label].astype(np.uint8)).hex()
        records.append([pose, color, reduced[used].tolist(), indices.reshape(-1, 3).tolist()])
    output = ROOT / f'{pose}.jsonl'
    output.write_text(''.join(json.dumps(record, separators=(',', ':')) + '\n' for record in records))
    print(f'{pose}: {len(triangles)} triangles, {len(records)} colors, {height:.2f} m', flush=True)


if __name__ == '__main__':
    config = json.loads((ROOT / 'figures.json').read_text())
    for pose, options in config.items():
        if len(sys.argv) == 1 or pose in sys.argv[1:]:
            generate(pose, options['height'], options['yaw'])
