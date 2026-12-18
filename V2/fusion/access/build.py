"""Rebuild V2 pedestrian access meshes. Run from V2 with the project venv."""
import os
from pathlib import Path
import sys
from collections import Counter, defaultdict
from itertools import product

import numpy as np
import orjson
import shapely as s
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, mapping
from shapely.ops import substring

OUT = Path(__file__).resolve().parent
os.chdir(OUT.parents[2])
sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / 'V2/rail')]
import model as m

OPTION = orjson.OPT_SERIALIZE_NUMPY
WIDTH = 1.45


class Capture:
    def __init__(self):
        self.rows = []

    def add(self, name, color, vertices, faces, anchor):
        self.rows.append((name, color, np.asarray(vertices).reshape(-1, 3),
                          np.asarray(faces).reshape(-1, 3)))


def portal_rows(stations):
    # Use the generator's mapping, branching, numbering and deduplication.
    accesses = []
    original = m.access
    m.access = lambda batch, name, p, xy, st: accesses.append((name, p, xy, st))
    try:
        m.model_portals(None, stations)
    finally:
        m.access = original
    assert len(accesses) == 868
    return accesses


def platform_rows(stations):
    capture = Capture()
    m.model_stations(capture, stations)
    platforms = defaultdict(list)
    for name, _, vertices, _ in capture.rows:
        if name.endswith(' | inferred platform at MTA station'):
            sections = vertices.reshape(-1, 4, 3)
            center = sections[:, [2, 3]].mean(axis=1)
            widths = np.linalg.norm(sections[:, 2] - sections[:, 3], axis=1)
            platforms[name.split(' | ')[0]].append((LineString(center[:, :2]), center[0, 2], widths.min()))
    return capture, platforms


def verify_existing(filename, capture, suffixes):
    """Compare each generated vertex block in order against its serialized spatial batch."""
    actual = {}
    with open(m.ROOT / filename, 'rb') as f:
        for row in f:
            name, _, vertices, _, _ = orjson.loads(row)
            base, label = name.rsplit(' | ', 1)
            if base.endswith(suffixes):
                tile, color = label.split()
                tile, number = tile.split('.')
                actual[base, color, tuple(map(int, tile.split(','))), int(number)] = np.asarray(vertices)
    offsets = defaultdict(lambda: (1, 0))
    checked = 0
    for name, color, vertices, faces, anchor in capture:
        if not name.endswith(suffixes):
            continue
        key = name, m.COLORS.get(color, color), tuple(np.floor(np.asarray(anchor)/400).astype(int))
        number, offset = offsets[key]
        if offset + len(vertices) > len(actual[(*key, number)]):
            number, offset = number + 1, 0
        existing = actual[(*key, number)][offset:offset+len(vertices)]
        assert np.array_equal(existing, vertices.round(3)), (filename, name, key, number, offset)
        offsets[key] = number, offset + len(vertices)
        checked += 1
    return checked


class ExistingCapture(Capture):
    def add(self, name, color, vertices, faces, anchor):
        super().add(name, color, vertices, faces, anchor)
        self.rows[-1] += (anchor,)


class Rail:
    def __init__(self, tracks):
        # Interpolate the same 145 m sections and profile samples as metro.jsonl.
        pieces = []
        for track in tracks:
            for start in np.arange(0, track.line.length, 145.):
                part = substring(track.line, start, min(start+145., track.line.length))
                if part.length < .2:
                    continue
                xy = m.sample(part, 11.)
                z = m.rail_z(track.route, xy)
                dense = m.sample(LineString(xy), .8)
                d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
                pos = s.line_locate_point(LineString(xy), s.points(dense))
                pieces.append(np.column_stack((dense, np.interp(pos, d, z))))
        self.points = np.concatenate(pieces)
        self.tree = cKDTree(self.points[:, :2])

    def conflicts(self, samples, half_width=WIDTH/2, k=14):
        # Rail vehicle envelope, with a separate pedestrian headroom check below it.
        if k is None:
            neighbors = self.tree.query_ball_point(samples[:, :2], 1.7 + half_width)
            owner = np.repeat(np.arange(len(samples)), [len(row) for row in neighbors])
            idx = np.fromiter((i for row in neighbors for i in row), dtype=int)
            dz = samples[owner, 2] - self.points[idx, 2]
            collision = np.bincount(owner[(dz > -3.) & (dz < 4.85)], minlength=len(samples)) > 0
            hard = np.bincount(owner[(dz > -.65) & (dz < .35)], minlength=len(samples)) > 0
            return collision, hard
        d, idx = self.tree.query(samples[:, :2], k=k, distance_upper_bound=1.7 + half_width)
        nearby = np.isfinite(d)
        dz = samples[:, 2, None] - self.points[np.minimum(idx, len(self.points)-1), 2]
        collision = nearby & (dz > -3.0) & (dz < 4.85)
        hard = nearby & (dz > -.65) & (dz < .35)
        return collision.any(axis=1), hard.any(axis=1)


def portal_geometry(name, p, xy, st):
    ground = float(m.relief.elev(xy[None, :])[0])
    direction = st.target - xy
    forward = m.unit(direction if np.linalg.norm(direction) >= 2 else m.left(st.forward))
    kind = p['entrance_type']
    indoor = kind == 'Easement - Passage'
    top = ground - 3.2 if indoor else ground + .12
    deck = st.target_z
    if kind == 'Elevator':
        return xy, deck, xy, top, forward, 1.8
    landing = deck - .4 if st.p['structure'] == 'Elevated' else (
        max(ground - 4.4, deck+.1) if ground > deck+.1 else deck)
    end = xy + forward * max(4.6, abs(landing-top)*1.55)
    width = 3.5 if kind == 'Station House' else (2.5 if st.p['complex_id'] in ('610', '611') else 1.9)
    return end, landing, xy, top, forward, width


def candidate_paths(start, target_rows):
    """Landings on the platform axis, level concourses, and independent stairs at each end."""
    for target, tangent, span, lane in target_rows:
        delta = target[:2] - start[:2]
        direct = m.unit(delta)
        lateral = m.left(direct)
        for level in dict.fromkeys(np.round([
                target[2], start[2], target[2]+4.1, target[2]+5.2, target[2]+6.5,
                target[2]+8.5, target[2]+11, target[2]-5.2, target[2]-8.5,
                start[2]+4, start[2]-4, start[2]+7, start[2]-8], 3)):
            first_run = 1.7*abs(level-start[2]) + 0.8
            last_run = 1.7*abs(level-target[2]) + 0.8
            source_choices = [start[:2]] if abs(level-start[2]) < .06 else [
                start[:2] + first_run*m.unit(a) for a in (direct, -direct, lateral, -lateral,
                                                         direct+lateral, direct-lateral)]
            target_choices = [target[:2]] if abs(level-target[2]) < .06 else [
                target[:2] + last_run*tangent*sign for sign in (-1, 1)]
            for first, last in product(source_choices, target_choices):
                yield np.array([start, [*first, level], [*last, level], target]), span, lane


def path_samples(paths, spacing):
    delta = np.diff(paths, axis=1)
    lengths = np.linalg.norm(delta, axis=2)
    counts = np.maximum(1, np.ceil(lengths/spacing).astype(int))
    ids = np.repeat(np.arange(counts.size), (counts+1).ravel())
    starts = np.repeat(np.r_[0, np.cumsum((counts+1).ravel())[:-1]], (counts+1).ravel())
    t = (np.arange(len(ids))-starts) / counts.ravel()[ids]
    samples = paths[:, :-1].reshape(-1, 3)[ids] + delta.reshape(-1, 3)[ids]*t[:, None]
    return samples, ids // counts.shape[1]


def select_route(rail, start, platform, forward):
    targets = []
    for lane, (line, z, span) in enumerate(platform):
        d = line.project(Point(start[:2]))
        for at in sorted(set(np.round(np.clip(
                [d, d-8, d+8, d-18, d+18, d-32, d+32, line.length*.22, line.length*.78],
                min(3, line.length/3), max(line.length-3, line.length*.67)), 3))):
            xy = m.xy_at(line, at)
            axis = m.tangent(line, at)
            targets.append((np.r_[xy, z], axis, span, lane))
    candidates = list(candidate_paths(start, targets))
    paths = np.asarray([row[0] for row in candidates])
    length = np.linalg.norm(np.diff(paths, axis=1), axis=2).sum(axis=1)
    # Prefer fewer level changes and favor an over-track concourse when alternatives tie.
    grade = np.abs(np.diff(paths[:, :, 2], axis=1)).sum(axis=1)
    cost = length + grade*.8 + 5*(paths[:, 1, 2] < paths[:, -1, 2]-1)
    best = None
    order = np.argsort(cost, kind='stable')
    for offset in range(0, len(order), 36):
        idx = order[offset:offset+36]
        samples, owner = path_samples(paths[idx], 1.45)
        conflict, hard = rail.conflicts(samples)
        floors = m.relief.elev(samples[:, :2])
        # Exclude raised mid-air connectors where both ends are below grade.
        underground = start[2] < m.relief.elev(start[None, :2])[0]-.35
        terrain = underground & (samples[:, 2] > floors-.2)
        penalty = 100*np.bincount(owner, weights=hard, minlength=len(idx))
        penalty += 4*np.bincount(owner, weights=conflict, minlength=len(idx))
        penalty += 12*np.bincount(owner, weights=terrain, minlength=len(idx))
        for local in np.argsort(penalty*1000 + cost[idx]):
            i = idx[local]
            if best is not None and penalty[local] > best[0]+20:
                break
            pts, _ = path_samples(paths[i:i+1], .65)
            bad, hit = rail.conflicts(pts, k=24)
            above = int(np.count_nonzero(pts[:, 2] > m.relief.elev(pts[:, :2])-.2)) if underground else 0
            key = (int(hit.sum())*100 + int(bad.sum())*4 + above*12, cost[i])
            if best is None or key < best[:2]:
                best = (*key, i, int(bad.sum()), int(hit.sum()), above)
            if best[0] == 0:
                break
        if best[0] == 0:
            break
        if offset >= 288 and best[4] == 0:
            break
    _, _, i, bad, hit, above = best
    path, span, lane = candidates[i]
    if best[0]:
        # A bent concourse can skirt a turnout or follow an open corridor.
        bent = []
        for j in [i, *order[:24]]:
            a, b, c, d = paths[j]
            along = m.unit(c[:2] - b[:2])
            for shift in (-24, -14, -7, 7, 14, 24):
                center = (b+c)/2
                center[:2] += m.left(along)*shift
                bent.append(np.array([a,b,center,c,d]))
        bent = np.asarray(bent)
        samples, owner = path_samples(bent, .65)
        conflict, hard = rail.conflicts(samples, k=24)
        terrain = underground & (samples[:, 2] > m.relief.elev(samples[:, :2])-.2)
        counts = [np.bincount(owner, weights=v, minlength=len(bent))
                  for v in (conflict, hard, terrain)]
        scores = counts[0]*4 + counts[1]*100 + counts[2]*12
        lengths = np.linalg.norm(np.diff(bent, axis=1), axis=2).sum(axis=1)
        winner = np.lexsort((lengths, scores))[0]
        if scores[winner] < best[0]:
            path = bent[winner]
            bad, hit, above = (int(v[winner]) for v in counts)
            _, span, lane = candidates[[i, *order[:24]][winner//6]]
    final, _ = path_samples(path[None, :, :], .4)
    conflict, hard = rail.conflicts(final, min(WIDTH, max(.5, span-.1))/2, k=None)
    above = np.count_nonzero(final[:, 2] > m.relief.elev(final[:, :2])-.2) if underground else 0
    return path, span, lane, int(conflict.sum()), int(hard.sum()), int(above)


def opening(identifier, p, xy, start, top, z, forward, width):
    kind = p['entrance_type']
    if kind == 'Easement - Passage' or top <= z+.35:
        return None
    if kind == 'Elevator':
        footprint = LineString([xy-forward*.975, xy+forward*.975]).buffer(.765, cap_style='flat')
    else:
        run = np.linalg.norm(start-xy)
        # Cut only the portion with less than 2.25 m of cover above the stair.
        along = np.linspace(0, run, 101)
        xy_samples = xy + along[:, None]*forward
        cover = m.relief.elev(xy_samples) - np.linspace(top, z, 101)
        covered = np.flatnonzero(cover >= 2.25)
        end = along[covered[0]] if len(covered) else run
        footprint = LineString([xy, xy+forward*end]).buffer(width/2, cap_style='flat')
    assert footprint.is_valid and footprint.area > 0
    footprint = s.orient_polygons(s.set_precision(footprint, .001))
    return {'type': 'Feature', 'geometry': mapping(footprint), 'properties': {
        'access_id': identifier, 'stop_id': p['gtfs_stop_id'], 'complex_id': p['complex_id'],
        'type': kind, 'basis': 'mapped point + existing V2 portal footprint',
        'surface_z': round(top, 3)}}


def mesh_route(path, span, label):
    cap = Capture()
    width = min(WIDTH, max(.5, span-.10))
    for a, b in zip(path[:-1], path[1:]):
        length = np.linalg.norm(b[:2]-a[:2])
        if length < .08:
            continue
        if abs(a[2]-b[2]) < .06:
            m.rect(cap, label+' | transfer walk', 'floor', np.array([a[:2], b[:2]]),
                   np.array([a[2], b[2]]), -width/2, width/2, -.24, 0)
        else:
            m.stair(cap, label+' | stair flight', a[:2], b[:2], a[2], b[2], width)
    for i in range(1, len(path)-1):
        if np.linalg.norm(path[i, :2]-path[i-1, :2]) < .08 or np.linalg.norm(path[i+1, :2]-path[i, :2]) < .08:
            continue
        z = path[i, 2]
        m.boxes(cap, label+' | stair landing', 'floor', path[i, :2], np.array([1., 0.]),
                width, width, z-.24, z)
    return cap.rows


def write_mesh(f, rows):
    groups = defaultdict(list)
    for name, color, v, t in rows:
        groups[name, color].append((v, t))
    count = max_vertices = 0
    for (name, color), pieces in groups.items():
        vertices, faces, offset = [], [], 0
        for v, t in pieces:
            assert offset+len(v) <= 24000
            vertices.append(v)
            faces.append(t+offset)
            offset += len(v)
        v, t = np.concatenate(vertices).round(3), np.concatenate(faces)
        a, b, c = v[t].transpose(1, 0, 2)
        t = t[np.linalg.norm(np.cross(b-a, c-a), axis=1) > 1e-8]
        assert np.isfinite(v).all() and len(t) and t.min() >= 0 and t.max() < len(v)
        f.write(orjson.dumps([f"{name} | {color}", m.COLORS[color], v, t], option=OPTION)+b'\n')
        count += 1
        max_vertices = max(max_vertices, len(v))
    return count, max_vertices


def main():
    tracks = m.load_tracks()
    stations = m.build_stations(tracks)
    capture, platforms = platform_rows(stations)
    accesses = portal_rows(stations)
    by_stop = {st.p['gtfs_stop_id']: st for st in stations}
    existing = ExistingCapture()
    m.model_stations(existing, stations)
    matched_platforms = verify_existing('stations.jsonl', existing.rows, (' | inferred platform at MTA station',))
    existing.rows.clear()
    for name, p, xy, st in accesses:
        m.access(existing, name, p, xy, st)
    anchors = (' inferred access stair', ' elevator threshold', ' elevator shaft', ' surface threshold')
    matched_portals = verify_existing('portals.jsonl', existing.rows, anchors)
    del existing, capture
    print('Matched existing meshes', matched_platforms, matched_portals, flush=True)
    rail = Rail(tracks)
    print('Rail envelope ready', len(rail.points), flush=True)
    results = []
    footprints = []
    stats = Counter()
    with (OUT/'access.jsonl.tmp').open('wb') as f:
        for index, (name, p, xy, st) in enumerate(accesses, 1):
            identifier = f'MTA-{index:04d}'
            start, z, surface, top, forward, width = portal_geometry(name, p, xy, st)
            path, span, lane, bad, hard, above = select_route(
                rail, np.r_[start, z], platforms[st.name], forward)
            end = path[-1]
            centerline, deck, _ = platforms[st.name][lane]
            assert centerline.distance(Point(end[:2])) < 1e-6 and abs(deck-end[2]) < 1e-8
            assert np.array_equal(path[0], np.r_[start, z])
            initial, _ = path_samples(np.array([[[*surface, top], [*start, z]]]), .65)
            retained, retained_hard = rail.conflicts(initial, width/2, k=None)
            label = f'{identifier} | {name} → {st.name} platform {lane+1}'
            count, maximum = write_mesh(f, mesh_route(path, span, label))
            assert count
            secondary = []
            for stop in p['gtfs_stop_id'].split('; '):
                if stop == st.p['gtfs_stop_id'] or stop not in by_stop:
                    continue
                branch_st = by_stop[stop]
                assert branch_st.p['complex_id'] == st.p['complex_id']
                branch, branch_span, branch_lane, branch_bad, branch_hard, branch_cover = select_route(
                    rail, np.r_[start, z], platforms[branch_st.name], forward)
                branch_center, branch_z, _ = platforms[branch_st.name][branch_lane]
                assert branch_center.distance(Point(branch[-1,:2])) < 1e-6
                assert abs(branch[-1,2]-branch_z) < 1e-8
                branch_label = f'{identifier} | {name} → {branch_st.name} platform {branch_lane+1}'
                extra, extra_max = write_mesh(f, mesh_route(branch, branch_span, branch_label))
                assert extra
                count += extra
                maximum = max(maximum, extra_max)
                secondary.append({'station_stop': stop, 'platform_lane': branch_lane+1,
                                  'path_xyz': branch.round(3), 'new_envelope_samples': branch_bad,
                                  'new_rail_height_samples': branch_hard,
                                  'new_low_cover_samples': branch_cover})
            stats['objects'] += count
            stats['max_vertices'] = max(maximum, stats['max_vertices'])
            footprint = opening(identifier, p, surface, start, top, z, forward, width)
            if footprint:
                footprints.append(footprint)
            results.append({
                'id': identifier, 'type': p['entrance_type'], 'mapped_stop': p['gtfs_stop_id'],
                'station_stop': st.p['gtfs_stop_id'], 'complex': st.p['complex_id'], 'station': st.name,
                'source_lonlat': [float(p['entrance_longitude']), float(p['entrance_latitude'])],
                'platform_lane': lane+1, 'path_xyz': path.round(3), 'secondary': secondary,
                'new_envelope_samples': bad, 'new_rail_height_samples': hard,
                'new_low_cover_samples': above, 'legacy_envelope_samples': int(retained.sum()),
                'legacy_rail_height_samples': int(retained_hard.sum()), 'opening': bool(footprint),
            })
            if index % 100 == 0:
                print('Routed', index, flush=True)
    (OUT/'access.jsonl.tmp').replace(OUT/'access.jsonl')
    (OUT/'openings.geojson').write_bytes(orjson.dumps({
        'type': 'FeatureCollection', 'coordinate_space': 'Manhattan V2 local XY metres',
        'features': footprints}, option=OPTION))
    with (OUT/'evidence.jsonl').open('wb') as f:
        for row in results:
            f.write(orjson.dumps(row, option=OPTION)+b'\n')
    stats.update(accesses=len(results), openings=len(footprints),
                 matched_platforms=matched_platforms, matched_portal_blocks=matched_portals)
    for field in ('new_envelope_samples', 'new_rail_height_samples', 'new_low_cover_samples',
                  'legacy_envelope_samples', 'legacy_rail_height_samples'):
        stats[field.replace('_samples', '_accesses')] = sum(row[field] > 0 for row in results)
    print(dict(stats), flush=True)


if __name__ == '__main__':
    main()
