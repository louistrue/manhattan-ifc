"""Extract conservative flat roof candidates from decoded city.sqlite packets."""

import re

import numpy as np
from shapely import polygons, union_all
from shapely.errors import GEOSException
from shapely.geometry.polygon import orient

TOP_TOLERANCE = 0.005  # metres; packet coordinates are rounded to millimetres
FLAT_GRADE = 0.005
WALL_NORMAL_Z = 0.005
MIN_CLEARANCE = 1.0  # metres from outer edge and holes
TANK_NAME = re.compile(r"\b(?:water[ -]+tank|roof(?:top)?[ -]+tank|cistern)s?\b", re.I)


def roof(packet):
    """Return the largest flat top polygon and a point with edge clearance."""
    try:
        layer, _, name, _, vertices, triangles = packet
        if layer != "blocks" or not isinstance(name, str) or TANK_NAME.search(name):
            return None
        vertices = np.asarray(vertices, dtype=float)
        triangles = np.asarray(triangles)
    except (TypeError, ValueError, OverflowError):
        return None

    if (
        vertices.ndim != 2 or vertices.shape[1] != 3 or not np.isfinite(vertices).all()
        or triangles.ndim != 2 or triangles.shape[1] != 3
        or not np.issubdtype(triangles.dtype, np.integer)
        or triangles.size == 0 or triangles.min() < 0 or triangles.max() >= len(vertices)
    ):
        return None

    faces = vertices[triangles]
    normal = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    normal_z = abs(normal[:, 2])
    normal_xy = np.hypot(normal[:, 0], normal[:, 1])
    lo = faces[:, :, 2].min(axis=1)
    hi = faces[:, :, 2].max(axis=1)
    valid = np.hypot(normal_xy, normal_z) > 1e-8
    if not valid.any():
        return None

    z = float(hi[valid].max())
    bottom = float(lo[valid].min())
    top = valid & (lo >= z - TOP_TOLERANCE) & (normal_z > 0)
    top &= normal_xy <= FLAT_GRADE * normal_z
    if not top.any():
        return None

    # Ignore walls and the bottom zone, which may include terrain-adjusted bases.
    # Any other projected face could be a pitched roof, terrace or rooftop object.
    base_limit = min(bottom + (z - bottom) / 3, z - 2)
    roof_like = valid & (normal_z > WALL_NORMAL_Z * normal_xy)
    if (roof_like & ~top & (hi > base_limit)).any():
        return None

    try:
        merged = union_all(polygons(faces[top, :, :2]))
        if merged.geom_type == "Polygon":
            components = [merged]
        elif merged.geom_type == "MultiPolygon":
            components = merged.geoms
        else:
            return None
        if merged.is_empty or not merged.is_valid:
            return None

        # A low face outside the cap can be a lower wing, even if it is
        # inside the height band where a terrain-adjusted base would be.
        lower = roof_like & ~top
        if lower.any():
            base_faces = polygons(faces[lower, :, :2])
            if not merged.buffer(TOP_TOLERANCE).covers(union_all(base_faces)):
                return None

        largest = orient(max(components, key=lambda polygon: (polygon.area, polygon.bounds)))
        interior = largest.buffer(-MIN_CLEARANCE)
        if interior.is_empty:
            return None
        point = interior.representative_point()
        if not largest.contains(point) or largest.boundary.distance(point) < MIN_CLEARANCE:
            return None

        return {
            "outline": list(largest.exterior.coords)[:-1],
            "holes": [list(ring.coords)[:-1] for ring in largest.interiors],
            "z": z,
            "area": largest.area,
            "point": (point.x, point.y),
        }
    except GEOSException:
        return None
