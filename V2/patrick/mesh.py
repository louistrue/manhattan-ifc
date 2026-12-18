"""Small indexed-mesh helpers in cathedral coordinates, metres."""
from collections import defaultdict
from math import cos, pi, sin, sqrt

import numpy as np

STONE = '#d4c9b2'
PALE = '#ede2cc'
RIB = '#ddd0b6'
WALL = '#bdb098'
WOOD = '#542e20'
WOOD_EDGE = '#784531'
BRONZE = '#88704b'
GOLD = '#b59758'

parts = defaultdict(lambda: ([], []))


def mesh(name, color, points, faces):
    vertices, triangles = parts[name, color]
    offset = len(vertices)
    vertices.extend(points)
    triangles.extend(tuple(offset + i for i in face) for face in faces)


def quad(name, color, a, b, c, d, double=False):
    faces = [(0, 1, 2), (0, 2, 3)]
    if double:
        faces += [(0, 2, 1), (0, 3, 2)]
    mesh(name, color, [a, b, c, d], faces)


def box(name, color, x0, x1, y0, y1, z0, z1):
    points = [(x, y, z) for z in (z0, z1) for x, y in
              ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    quads = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh(name, color, points, [(a, b, c) for i, j, k, l in quads
                               for a, b, c in ((i, j, k), (i, k, l))])


def rings(name, color, x, y, profile, n=12, phase=0):
    points = [(x + r*cos(i*2*pi/n + phase), y + r*sin(i*2*pi/n + phase), z)
              for z, r in profile for i in range(n)]
    faces = []
    for j in range(len(profile) - 1):
        for i in range(n):
            a, b = j*n+i, j*n+(i+1)%n
            faces.extend(((a, b, b+n), (a, b+n, a+n)))
    top = len(points)-n
    for i in range(1, n-1):
        faces.extend(((0, i+1, i), (top, top+i, top+i+1)))
    mesh(name, color, points, faces)


def tube(name, color, path, radius, n=8):
    path = np.asarray(path)
    points = []
    for j, point in enumerate(path):
        tangent = path[min(j+1, len(path)-1)] - path[max(0, j-1)]
        tangent = tangent / np.linalg.norm(tangent)
        ref = np.array((0, 0, 1) if abs(tangent[2]) < .89 else (1, 0, 0))
        # Parallel transport prevents visible twists along a rib.
        if j:
            ref = u
        u = ref - (ref @ tangent)*tangent
        if np.linalg.norm(u) < 1e-8:
            ref = np.eye(3)[np.argmin(abs(tangent))]
            u = ref - (ref @ tangent)*tangent
        u /= np.linalg.norm(u)
        v = np.cross(tangent, u)
        points.extend(point + radius*(cos(i*2*pi/n)*u + sin(i*2*pi/n)*v)
                      for i in range(n))
    faces = []
    for j in range(len(path)-1):
        for i in range(n):
            a, b = j*n+i, j*n+(i+1)%n
            faces.extend(((a, b, b+n), (a, b+n, a+n)))
    mesh(name, color, points, faces)


def arch_height(u):
    """Normalized two-centred pointed arch, u from -1 to +1."""
    return sqrt(max(0, 4 - (1 + abs(u))**2))/sqrt(3)


def arch(frame, width, spring, rise, n=28):
    return [frame(width/2*i/n, spring+rise*arch_height(i/n))
            for i in range(-n, n+1)]


def band(name, color, frame, width, spring, rise, size, n=24):
    inner = arch(frame, width, spring, rise, n)
    outer = arch(frame, width+2*size, spring, rise+size, n)
    for a, b, c, d in zip(inner, inner[1:], outer[1:], outer):
        quad(name, color, a, b, c, d, double=True)


def wall(name, frame, low, high, z0, z1):
    quad(name, WALL, frame(low, z0), frame(high, z0), frame(high, z1),
         frame(low, z1), double=True)
