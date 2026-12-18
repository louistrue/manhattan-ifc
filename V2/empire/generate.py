#!/usr/bin/env python3
"""Generate public Empire State Building interior meshes from Manhattan's root."""
from collections import defaultdict
import math
from pathlib import Path
import sqlite3
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import orjson
from shapely.geometry import Polygon
import geo
import relief
import towers

NAME = 'Empire State Building'
DARK = '#514047'
ROSE = '#a28079'
CREAM = '#c7ae9b'
BLACK = '#29272d'
SILVER = '#d2cbd0'
GOLD = '#d6ae61'
BRONZE = '#9e7546'
LIGHT = '#f8e2af'
GLASS = '#70858e'
NIGHT = '#262c38'
FLOOR = '#a29284'
MESH = defaultdict(lambda: ([], []))
CAMERAS = {}


def registration():
    source = orjson.loads((ROOT / 'towers-footprints.json').read_bytes())
    tower = towers.Tower(NAME, source[NAME])
    center = tower.center - towers.ORIGIN
    relief.grid[:] = np.load(ROOT / 'grade.npy')
    with sqlite3.connect(f'file:{OUT.parent / "Manhattan.sqlite"}?mode=ro',
                         uri=True) as db:
        rows = db.execute(
            'SELECT x,y,packet FROM geometry WHERE layer=? AND name=? ORDER BY rowid',
            ('towers', NAME),
        ).fetchall()
    if not rows:
        raise ValueError('Missing Empire State Building shell')
    packets = {}
    for x, y, blob in rows:
        if np.linalg.norm(np.array([x, y]) - center) > .01:
            raise ValueError('Stored shell moved from towers.py anchor')
        _, key, _, _, vertices, _ = orjson.loads(blob)
        packets[key] = np.asarray(vertices)
    datum = round(float(relief.elev(center[None, :])[0]), 3)
    base = packets['towers-21']
    tier = base[np.isclose(base[:, 2], datum + 317, atol=.0006)]
    tier_xy = (tier[:, :2] - center) @ tower.rotation.T
    np.testing.assert_allclose(tier_xy.min(0), [-17.75, -14.35], atol=.002)
    np.testing.assert_allclose(tier_xy.max(0), [26.95, 14.55], atol=.002)
    mast = packets['towers-31']
    ring = mast[np.isclose(mast[:, 2], datum + 378, atol=.0006)]
    np.testing.assert_allclose(ring[:, :2].mean(0),
                               center + np.array([4.6, .1]) @ tower.rotation, atol=.002)
    return tower, center, datum, packets


def add(name, color, vertices, triangles):
    points, faces = MESH[name, color]
    first = len(points)
    points.extend(vertices)
    faces.extend(tuple(first + i for i in tri) for tri in triangles)


def quad(name, color, a, b, c, d):
    add(name, color, [a, b, c, d], [(0, 1, 2), (0, 2, 3)])


def prism(name, color, ring, bottom, top):
    xy, faces, _ = geo.plane(Polygon(ring))
    points = np.column_stack((xy, np.full(len(xy), top)))
    bottom_points = np.column_stack((xy, np.full(len(xy), bottom)))
    add(name, color, points, faces)
    add(name, color, bottom_points, faces[:, ::-1])
    for (x, y), (u, v) in zip(xy, np.roll(xy, -1, axis=0)):
        quad(name, color, (x, y, bottom), (u, v, bottom), (u, v, top), (x, y, top))


def rect(x1, y1, x2, y2):
    return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]


def box(name, color, x1, y1, x2, y2, z1, z2):
    prism(name, color, rect(x1, y1, x2, y2), z1, z2)


def bar(name, color, a, b, width):
    a, b = np.asarray(a), np.asarray(b)
    direction = (b - a) / np.linalg.norm(b - a)
    axis = np.eye(3)[np.argmin(np.abs(direction))]
    side = np.cross(direction, axis)
    side *= width / (2 * np.linalg.norm(side))
    up = np.cross(direction, side)
    offsets = [-side-up, side-up, side+up, -side+up]
    points = [p + o for p in (a, b) for o in offsets]
    quads = [(3, 2, 1, 0), (4, 5, 6, 7)] + [
        (i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)
    ]
    add(name, color, points, [(a, b, c) for a, b, c, d in quads] +
        [(a, c, d) for a, b, c, d in quads])


def wall(name, a, b, z, h):
    a, b = np.asarray(a), np.asarray(b)
    for color, lo, hi, thickness in [
        (BLACK, 0, .16, .22), (DARK, .16, 2.15, .18),
        (SILVER, 2.15, 2.20, .20), (ROSE, 2.20, h, .16),
    ]:
        if hi > lo:
            x, y = a
            u, v = b
            offset = np.array([y - v, u - x]) * (thickness / (2 * np.linalg.norm(b - a)))
            prism(name, color, [a-offset, b-offset, b+offset, a+offset], z+lo, z+hi)


def disk_yz(name, color, x, y, z, radius, n=32):
    boundary = [(x, y + radius * math.cos(i*math.tau/n),
                 z + radius * math.sin(i*math.tau/n)) for i in range(n)]
    add(name, color, [(x, y, z), *boundary],
        [(0, 1+i, 1+(i+1) % n) for i in range(n)])


def axial_chevrons(name, x0, x1, center_y, halfspan, z, step=2):
    for x in np.arange(x0, x1, step):
        for sign in (-1, 1):
            quad(name, DARK, (x, center_y, z), (x+.15, center_y, z),
                 (x+.85, center_y+sign*halfspan, z),
                 (x+.70, center_y+sign*halfspan, z))


def fifth_avenue():
    lm = 'G Fifth Avenue lobby'
    z, front, back, y, w, h = .30, 68.1, 46.7, .5, 3.65, 10.65
    ring = [(back,y-2.8),(49,y-w),(front,y-w),(front,y+w),(49,y+w),(back,y+2.8)]
    prism(lm, FLOOR, ring, z-.18, z)
    axial_chevrons(lm, 47.4, 67.3, y, 2.65, z+.003, 1.75)
    for sign in (-1, 1):
        side_y = y + sign*w
        for a, b in [(49, 51.5), (54, 56), (56, 60.5), (60.5, front)]:
            wall(lm, (a, side_y), (b, side_y), z, h)
        wall(lm, (back, y+sign*2.8), (49, side_y), z, h)
        for x in (49.1, 51.5, 54, 56, 60.5, 62.8, 67.7):
            for rib in range(5):
                box(lm, CREAM if rib % 2 else ROSE,
                    x-.30+rib*.12, side_y-.19, x-.22+rib*.12, side_y+.19, z, z+h-.22)
        for a, b in [(56.5,60.1),(61,62.5),(63.1,67.1)]:
            uy = side_y-sign*.13
            box(lm, BLACK, a, uy-.04, b, uy+.04, z+.55,z+3.02)
            box(lm, GLASS, a+.08, uy-.06, b-.08, uy+.06, z+.66,z+2.91)
            for x in np.linspace(a,b,4):
                bar(lm, SILVER, (x,uy,z+.57),(x,uy,z+3),.045)
        bar(lm, LIGHT, (back+.4, side_y-sign*.12,z+h-.15),
            (front-.15,side_y-sign*.12,z+h-.15),.09)
    # Entrance monuments and drum doors, with upper transoms.
    for dy in (-2.35, 0, 2.35):
        mid = y+dy
        for edge in (-1,1):
            box(lm, ROSE, front-.25, mid+edge*.91-.10,
                front+.19, mid+edge*.91+.10, z, z+6.8)
        box(lm, GLASS, front-.04, mid-.82, front+.03, mid+.82, z+3.4,z+8.75)
        disk_yz(lm, BRONZE, front-.075, mid, z+3.83, .25)
        if dy:
            ring = [(front-.58+.76*math.cos(a),mid+.76*math.sin(a))
                    for a in np.arange(16)*math.tau/16]
            prism(lm, SILVER, ring, z+2.58,z+2.7)
            for x, yy in ring[::2]:
                bar(lm, SILVER, (x,yy,z),(x,yy,z+2.59),.03)
        else:
            for edge in (-.8, 0, .8):
                bar(lm, SILVER, (front,mid+edge,z),(front,mid+edge,z+2.75),.045)
            bar(lm,SILVER,(front,mid-.8,z+2.75),(front,mid+.8,z+2.75),.06)
    mural(lm, back, y, z)
    box(lm,ROSE,back-.19,y-2.81,back,y+2.81,z+8.8,z+h)
    for side in (-1,1):
        yy=y+side*w
        box(lm,ROSE,51.48,yy-.08,54.02,yy+.08,z+3.88,z+h)
        box(lm,SILVER,51.48,yy-.097,54.02,yy+.097,z+3.83,z+3.93)
    # Reinterpreted restored celestial ceiling. Face the decorative surface down.
    lm = 'G Lobby celestial ceiling'
    ceiling = z+h
    prism(lm, '#554252', [(back,y-2.8),(49,y-w),(front,y-w),
                           (front,y+w),(49,y+w),(back,y+2.8)], ceiling, ceiling+.12)
    for x in (50.2, 55.1, 60, 65):
        for i in range(20):
            angle = math.tau*i/20
            r = 1.65 if i % 2 == 0 else .82
            bar(lm, GOLD if i % 2 == 0 else SILVER,
                (x+.18*math.cos(angle), y+.18*math.sin(angle), ceiling-.03),
                (x+r*math.cos(angle), y+r*math.sin(angle), ceiling-.03), .033)
        for dy in (-2.65,-1.97,1.97,2.65):
            for dx in (-.85, .48, 1.78):
                a, b = x+dx, y+dy
                quad(lm,LIGHT,(a-.09,b,ceiling-.01),(a,b+.055,ceiling-.01),
                     (a+.09,b,ceiling-.01),(a,b-.055,ceiling-.01))
    for x in (52.5, 58.5, 64.5):
        lower = ceiling-.85
        bar(lm,BRONZE,(x,y,lower),(x,y,ceiling),.085)
        star = [(x+(.66 if i%2 == 0 else .29)*math.cos(i*math.tau/16),
                 y+(.66 if i%2 == 0 else .29)*math.sin(i*math.tau/16))
                for i in range(16)]
        prism(lm,BRONZE,star,lower-.09,lower+.065)
        prism(lm,LIGHT,[(x+.88*(a-x),y+.88*(b-y)) for a,b in star],
              lower-.12,lower-.09)
    for x in (49,53,57.5,62.5,67.8):
        bar(lm,GOLD,(x,y-w,z+h-.06),(x,y+w,z+h-.06),.065)
    CAMERAS['Fifth Avenue toward aluminum relief'] = ((65,.5,z+1.65),(46.7,.5,z+4.4))
    CAMERAS['Fifth Avenue restored ceiling'] = ((63,.5,z+1.65),(53,.5,z+h))


def mural(lm, x, y, z):
    lm += ' relief and desk'
    box(lm, BLACK, x-.19, y-2.80, x, y+2.80, z,z+8.80)
    box(lm, '#655057', x, y-2.54, x+.04, y+2.54, z+.75,z+8.55)
    # Render the map as an emblematic outline, with a small NYC marker.
    outline = [(-2.16,3.8),(-2,4.3),(-1.35,4.32),(-.93,4.71),(-.48,4.7),
               (-.27,5.04),(.17,4.94),(.64,5.69),(1.10,5.69),(1.40,4.40),
               (1.56,4.01),(2.22,4.07),(1.49,3.60),(1.03,3.82),(.44,4.13),
               (-.12,4.16),(-.51,3.8),(-2.16,3.8)]
    for (u,v),(a,b) in zip(outline,outline[1:]):
        bar(lm, SILVER, (x+.065,y+u,z+v),(x+.065,y+a,z+b),.028)
    disk_yz(lm,GOLD,x+.08,y+1.47,z+3.8,.075)
    for i in range(29):
        a = math.radians(7+i*166/28)
        p = (x+.09,y+.33*math.cos(a),z+4.85+.20*math.sin(a))
        q = (x+.09,y+2.25*math.cos(a),z+4.85+2.65*math.sin(a))
        bar(lm,GOLD if i%4 == 0 else SILVER,p,q,.029)
    for i in range(11):
        a = math.radians(15+i*15)
        bar(lm,SILVER,(x+.10,y,z+7.53),
            (x+.10,y+1.82*math.cos(a),z+7.53+.72*math.sin(a)),.018)
    for width, lo, hi in [(1.22,2.55,3.55),(1.04,3.55,4.17),(.82,4.17,5.52),
                          (.61,5.52,6.07),(.41,6.07,6.53),(.23,6.53,7.03),(.06,7.03,7.55)]:
        box(lm,SILVER,x+.11,y-width/2,x+.19,y+width/2,z+lo,z+hi)
        if width > .3:
            for dy in np.linspace(-width*.37,width*.37,7):
                bar(lm, '#8b8c93',(x+.193,y+dy,z+lo+.025),
                    (x+.193,y+dy,z+hi-.025),.012)
    for dy in (-1.78, 1.78):
        disk_yz(lm,GOLD,x+.11,y+dy,z+2.13,.41)
        disk_yz(lm,BLACK,x+.12,y+dy,z+2.13,.34)
        for i in range(12):
            a=i*math.tau/12
            bar(lm,SILVER,(x+.13,y+dy+.26*math.cos(a),z+2.13+.26*math.sin(a)),
                (x+.13,y+dy+.31*math.cos(a),z+2.13+.31*math.sin(a)),.02)
        bar(lm,SILVER,(x+.135,y+dy,z+2.13),(x+.135,y+dy+.21,z+2.25),.028)
    box(lm,BRONZE,x+.08,y+1.30,x+.11,y+2.22,z+1.04,z+1.65)
    box(lm,BLACK,x+1.48,y-1.35,x+2.28,y+1.35,z,z+.18)
    box(lm,CREAM,x+1.46,y-1.37,x+2.30,y+1.37,z+.18,z+1.01)
    box(lm,SILVER,x+1.40,y-1.43,x+2.37,y+1.43,z+1.01,z+1.09)


def concourse():
    z = .30
    name = 'G Landmark concourse and street halls'
    # LP-2001 ground plan reduced to its public corridor envelope.
    left, right, south, north = -27.4, 46.9, -13.0, 14.35
    box(name,FLOOR,left,south,right,north,z-.16,z)
    for y in (south+2.46,north-2.46):
        axial_chevrons(name,left+1,right-1,y,2.24,z+.003,2.9)
    for sign, outer, end in [(-1,south,-27.95),(1,north,29.65)]:
        for x in (-20.2, 29.15):
            lo, hi = sorted((outer,end))
            box(name,FLOOR,x-2.61,lo,x+2.61,hi,z-.16,z)
            for edge in (-2.61,2.61):
                wall(name,(x+edge,lo),(x+edge,hi),z,3.85)
                bar(name,LIGHT,(x+edge,lo,z+3.64),(x+edge,hi,z+3.64),.12)
            for y in np.arange(lo+.3,hi-.3,.65):
                bar(name,SILVER,(x-2.52,y,z+3.75),(x,y+.22,z+3.88),.075)
                bar(name,SILVER,(x,y+.22,z+3.88),(x+2.52,y,z+3.75),.075)
            box(name,CREAM,x-2.68,lo,x+2.68,hi,z+3.94,z+4.06)
        for a,b in [(left,-22.81),(-17.59,26.54),(31.76,right)]:
            wall(name,(a,outer),(b,outer),z,8.20)
            for x in np.arange(a+.7,b-.65,2.9):
                box(name,DARK,x-.7,outer-.12,x+.7,outer+.12,z+.53,z+2.86)
                box(name,GLASS,x-.61,outer-.15,x+.61,outer+.15,z+.66,z+2.73)
                box(name,CREAM,x-.93,outer-.23,x-.77,outer+.23,z,z+3.25)
        ceiling_center = outer-sign*2.46
        box(name,CREAM,left,ceiling_center-2.46,right,ceiling_center+2.46,z+8.2,z+8.34)
        for dy in (-2.23,2.23):
            bar(name,LIGHT,(left,ceiling_center+dy,z+8.04),
                (right,ceiling_center+dy,z+8.04),.10)
    wall(name,(left,south),(left,north),z,8.2)
    for c,d in [(-7.05,-3.15),(4.15,8.05)]:
        box(name,FLOOR,right,c,54,d,z-.16,z)
        box(name,CREAM,right,c,54,d,z+3.89,z+4.01)
        edge = c if c < 0 else d
        wall(name,(right,edge),(54,edge),z,3.88)
    for a,b in [(south,-7.05),(-3.15,-2.3),(3.3,4.15),(8.05,north)]:
        wall(name,(right,a),(right,b),z,8.2)
    for x in np.arange(-23,42,5.2):
        for y in (south+.15,north-.15):
            for j in range(5):
                box(name,CREAM,x+j*.075,y-.12,x+.043+j*.075,y+.12,z,z+7.97)
    name = 'G Art Deco elevator banks'
    # Banks are blocked from the published plan. Public passageways lie between them.
    banks = [(35.4,39.6,-7.3,8.2), (25.1,31.5,-7.3,8.2), (-23.6,-17.2,-7.3,8.2)]
    for a,b in [(-13.6,1.7),(6.5,21.6)]:
        banks.extend([(a,b,-7.3,-4.8),(a,b,-2.1,2.9),(a,b,5.6,8.2)])
    for a,b,c,d in banks:
        for p,q in [((a,c),(b,c)),((b,c),(b,d)),((b,d),(a,d)),((a,d),(a,c))]:
            wall(name,p,q,z,4.0)
        box(name,CREAM,a,c,b,d,z+3.99,z+4.10)
        if (b-a) > (d-c):
            for y in (c-.12,d+.12):
                for x in np.linspace(a+1.85,b-1.85,5):
                    elevator(name,x,y,z,False)
        else:
            for x in (a-.12,b+.12):
                for y in np.linspace(c+1.65,d-1.65,5):
                    elevator(name,x,y,z,True)
    for y in (-3.42,4.26):
        box(name,CREAM,-17.10,y-1.22,35.2,y+1.22,z+3.91,z+4.01)
        for x in np.arange(-16.7,34.6,.76):
            bar(name,SILVER,(x,y-1.18,z+3.79),(x+.18,y,z+3.91),.056)
            bar(name,SILVER,(x+.18,y,z+3.91),(x,y+1.18,z+3.79),.056)
    name = '02 Landmark aluminum mezzanine bridges'
    for c,d in [(south+.04,-8.08),(8.02,north-.04)]:
        mid = 3.65
        box(name,SILVER,mid-1.10,c,mid+1.10,d,4.24,4.50)
        box(name,FLOOR,mid-1.05,c,mid+1.05,d,4.50,4.55)
        box(name,CREAM,mid-2.7,c-1.5,mid+2.7,c,4.37,4.55)
        box(name,CREAM,mid-2.7,d,mid+2.7,d+1.5,4.37,4.55)
        for sign in (-1,1):
            x = mid+sign*1.06
            for lo in (4.55,4.71,5.03,5.47):
                bar(name,SILVER,(x,c,lo),(x,d,lo),.057)
            for y in np.linspace(c,d,7):
                bar(name,SILVER,(x,y,4.33),(x,y,5.47),.049)
            for y,dy in [(c,-1),(d,1)]:
                for i in range(3):
                    bar(name,SILVER,(x+sign*i*.048,y-dy*.23,4.53-i*.07),
                        (x+sign*i*.048,y+dy*.40,4.20-i*.07),.049)
    CAMERAS['34th Street concourse beneath bridge'] = ((12.5,11.6,2.02),(1,11.6,4.65))
    CAMERAS['Landmarked elevator doors'] = ((17,4.2,2.03),(11,5.60,1.85))


def elevator(name,x,y,z,turn,height_scale=1):
    def p(u,v,w):
        height = z + w*height_scale
        return (x+v,y+u,height) if turn else (x+u,y+v,height)

    for a,b,h in [(-.76,.76,.05),(-.74,-.69,2.70),(.69,.74,2.70)]:
        aa,bb = p(a,-.065,.04),p(b,.065,h)
        box(name,SILVER,min(aa[0],bb[0]),min(aa[1],bb[1]),
            max(aa[0],bb[0]),max(aa[1],bb[1]),aa[2],bb[2])
    for side in (-1,1):
        corners = [p(-.69,side*.043,.07),p(.69,side*.043,.07),
                   p(.69,side*.043,2.70),p(-.69,side*.043,2.70)]
        quad(name,BRONZE,*(corners if (side == -1) != turn else corners[::-1]))
        for i in range(9):
            u = (i-4)*.145
            top = 1.54 + (4-abs(i-4))*.21
            bar(name,SILVER,p(u,side*.051,.37),p(u,side*.051,top),.046)
        bar(name,BLACK,p(0,side*.074,.06),p(0,side*.074,2.72),.026)
        bar(name,SILVER,p(-.72,side*.065,2.73),p(.72,side*.065,2.73),.10)


def exhibit_room(name, bounds, z, h, n, street_entry=False):
    x1,y1,x2,y2 = bounds
    box(name,NIGHT,x1,y1,x2,y2,z-.15,z)
    box(name,'#333746',x1,y1,x2,y2,z+h,z+h+.15)
    wall(name,(x1,y1),(x2,y1),z,h)
    if street_entry:
        wall(name,(x1+5,y2),(x2,y2),z,h)
    else:
        wall(name,(x1,y2),(x2,y2),z,h)
    for x in (x1,x2):
        wall(name,(x,y1),(x,y1+2.5),z,h)
        wall(name,(x,y1+5.3),(x,y2),z,h)
    for x in np.linspace(x1+1.6,x2-1.6,n):
        bar(name,LIGHT,(x,y1+.18,z+h-.13),(x,y2-.18,z+h-.13),.065)
        for y,sign in [(y1,+1),(y2,-1)]:
            if street_entry and y == y2 and x < x1+5.9:
                continue
            a,b = sorted((y,y+sign*.27))
            box(name,BLACK,x-.81,a,x+.81,b,z+.65,z+2.48)
            front = y+sign*.31
            for j in range(5):
                bar(name,GLASS,(x-.62,front,z+.92+j*.22),
                    (x+.44-.074*j,front,z+.92+j*.22),.052)


def galleries():
    name = 'G West 34th observatory entrance'
    z = .30
    exhibit_room(name,(-57,19.6,-36,29.63),z,4.05,5,street_entry=True)
    box(name,NIGHT,-57,29.30,-52,29.73,z-.05,z+.01)
    # Architectural model in the public visitor arrival area.
    cx,cy = -47.5,23.4
    for lo,hi,sx,sy in [(0,.58,1.65,1.18),(.58,2.78,.72,.53),(2.78,3.33,.49,.36),
                         (3.33,3.65,.28,.24),(3.65,3.95,.07,.07)]:
        box(name,GOLD,cx-sx,cy-sy,cx+sx,cy+sy,z+lo,z+hi)
    name = '02 Observatory exhibit gallery'
    exhibit_room(name,(-57,-12,-29,18),4.56,3.85,9)
    for x in (-52,-44,-36):
        box(name,'#414752',x-1.55,1.2,x+1.55,2.1,4.56,5.45)
        box(name,GOLD,x-1.22,1.33,x+1.22,1.96,5.45,5.49)
    CAMERAS['Second-floor exhibit gallery'] = ((-55,5,6.2),(-41,.6,5.8))

    name = '80 Viewing gallery and exhibits'
    z = 299.5
    box(name,'#4f4b4c',-16.9,-13.65,26.1,13.85,z-.16,z)
    box(name,'#353943',-16.9,-13.65,26.1,13.85,z+3.02,z+3.14)
    box(name,NIGHT,-9.6,-7.5,17.8,7.7,z,z+3.02)
    for y in (-13.57,13.77):
        for x in np.linspace(-16.6,25.8,17):
            bar(name,'#6c6d74',(x,y,z),(x,y,z+3.03),.13)
        bar(name,SILVER,(-16.6,y,z+.83),(25.8,y,z+.83),.085)
    for x in (-16.63,25.83):
        for y in np.linspace(-13.55,13.75,11):
            bar(name,'#6c6d74',(x,y,z),(x,y,z+3.03),.13)
        bar(name,SILVER,(x,-13.55,z+.83),(x,13.75,z+.83),.085)
    for x in np.arange(-13.5,24,4):
        for y in (-10.8,11):
            bar(name,LIGHT,(x,y-1.3,z+2.95),(x,y+1.3,z+2.95),.10)
    for x in (-12,-4,5,14,22):
        for y in (-11.85,12.05):
            viewer(name,x,y,z,0,1 if y > 0 else -1)
    CAMERAS['80th-floor viewing gallery'] = ((-12.1,9.3,301.15),(6,13.77,301.2))


def viewer(name,x,y,z,dx,dy):
    def p(a,b,c):
        return x+a*dx-b*dy,y+a*dy+b*dx,z+c
    bar(name,BLACK,p(0,0,.05),p(0,0,1.30),.14)
    bar(name,BRONZE,p(-.23,0,1.34),p(.21,0,1.48),.22)
    for b in (-.095,.095):
        bar(name,SILVER,p(-.32,b,1.31),p(-.19,b,1.35),.088)
        bar(name,BLACK,p(.18,b,1.47),p(.31,b,1.51),.092)
    bar(name,SILVER,p(0,0,0),p(0,0,.07),.29)


def perimeter(name, ring, z, h, rail=False):
    for a,b in zip(ring,ring[1:]+ring[:1]):
        a,b = np.array(a),np.array(b)
        divisions = max(1,round(np.linalg.norm(b-a)/1.43)) if rail else 3
        for u in np.arange(divisions)/divisions:
            x,y = a+u*(b-a)
            bar(name,BLACK,(x,y,z),(x,y,z+h),.095 if rail else .077)
        for dz in ([.21,.88,1.29,1.97] if rail else [.035,h-.04]):
            bar(name,SILVER,(*a,z+dz),(*b,z+dz),.061 if rail else .072)
        if rail:
            direction = (b-a)/np.linalg.norm(b-a)
            for u in np.arange(.13,np.linalg.norm(b-a),.17):
                x,y = a+u*direction
                bar(name,'#7c8183',(x,y,z+.21),(x,y,z+1.97),.019)


def oct_rect(cx,cy,w,d,cut):
    x,y = w/2,d/2
    return [(cx+a,cy+b) for a,b in [(-x+cut,-y),(x-cut,-y),(x,-y+cut),
             (x,y-cut),(x-cut,y),(-x+cut,y),(-x,y-cut),(-x,-y+cut)]]


def observatories():
    name = '86 Indoor observatory'
    z = 320.04
    cx,cy = 4.6,.1
    core = oct_rect(cx,cy,25.6,17.2,1.04)
    prism(name,FLOOR,core,z-.13,z)
    prism(name,'#4d4953',core,z+3.05,z+3.19)
    # Window frames and clear view apertures. Opaque color is reserved for solids.
    for i,(a,b) in enumerate(zip(core,core[1:]+core[:1])):
        a,b=np.array(a),np.array(b)
        steps=max(1,round(np.linalg.norm(b-a)/2.38))
        bar(name,BLACK,(*a,z+2.97),(*b,z+2.97),.12)
        for j in range(steps):
            x,y=a+(b-a)*j/steps
            bar(name,BLACK,(x,y,z),(x,y,z+3.04),.10)
            if i % 2 == 0 and j not in (steps//2,):
                other=a+(b-a)*(j+1)/steps
                bar(name,SILVER,(x,y,z+.83),(*other,z+.83),.059)
    box(name,NIGHT,cx-5.1,cy-2.6,cx+5.1,cy+2.6,z,z+3.05)
    for i in range(24):
        a=i*math.tau/24
        r=2.42 if i % 2 == 0 else 1.28
        bar(name,GOLD,(cx+.26*math.cos(a),cy+5.7+.26*math.sin(a),z+3.025),
            (cx+r*math.cos(a),cy+5.7+r*math.sin(a),z+3.025),.043)
    for dx,dy in [(0,5.7),(-8.9,0),(8.9,0),(0,-5.7)]:
        bar(name,LIGHT,(cx+dx-1.4,cy+dy,z+2.94),(cx+dx+1.4,cy+dy,z+2.94),.064)
    viewer(name,cx,cy+5.7,z,0,1)
    elevator(name,cx+5.2,cy+.35,z,True)

    name = '86 Open-air promenade'
    # Independent annulus avoids duplicate coplanar floor beneath the room.
    outer = oct_rect(cx,cy,41.65,26.05,1.05)
    for i in range(len(outer)):
        j = (i+1) % len(outer)
        prism(name,'#9e9991',[outer[i],outer[j],core[j],core[i]],z-.22,z)
    perimeter(name,outer,z+.04,2.01,rail=True)
    for dx,dy in [(0,1),(0,-1),(1,0),(-1,0)]:
        for slide in (-6,6):
            viewer(name,cx+dx*19.3+dy*slide,cy+dy*11.7+dx*slide,z,dx,dy)
    CAMERAS['86th-floor indoor compass rose'] = ((-2,6.1,z+1.60),(4.6,5.8,z+2.98))
    CAMERAS['86th-floor promenade toward Midtown'] = ((17,10.9,z+1.60),(25,30,z+1.5))

    name = '102 Mast observatory'
    z = 378.18
    ring = [(cx+5.02*math.cos(i*math.tau/8),cy+5.02*math.sin(i*math.tau/8))
            for i in range(8)]
    prism(name,'#726565',ring,z-.16,z)
    prism(name,'#33313a',ring,z+2.47,z+2.63)
    perimeter(name,ring,z,2.4384)
    hub = [(cx+1.52*math.cos(i*math.tau/8),cy+1.52*math.sin(i*math.tau/8))
           for i in range(8)]
    prism(name,'#4d5059',hub,z,z+2.47)
    elevator(name,cx+1.57,cy,z,True,height_scale=.875)
    for a,b in zip(ring,ring[1:]+ring[:1]):
        u,v=np.array(a),np.array(b)
        aa,bb=(.73*u+.27*v),(.27*u+.73*v)
        bar(name,LIGHT,(*aa,z+2.425),(*bb,z+2.425),.036)
    CAMERAS['102nd-floor perimeter looking south'] = ((6.6,1.9,z+1.60),(9,-7.5,z+1.55))


def emit(tower, center, datum):
    total_faces = total_records = max_vertices = 0
    by_area = defaultdict(int)
    footprint = tower.footprint.buffer(.002)
    tmp = OUT / 'empire.jsonl.tmp'
    with tmp.open('wb') as f:
        for (part,color),(vertices,faces) in MESH.items():
            xyz = np.asarray(vertices)
            assert footprint.covers(Polygon(
                rect(*xyz[:,:2].min(0), *xyz[:,:2].max(0))
            )) or all(footprint.covers(Polygon(
                xyz[np.asarray(face),:2])) for face in faces), part
            xyz[:,:2] = xyz[:,:2] @ tower.rotation + center
            xyz[:,2] += datum
            xyz = xyz.round(3)
            faces = np.asarray(faces)
            # At most 30,000 unique vertices even if none weld.
            for start in range(0,len(faces),10000):
                tri = xyz[faces[start:start+10000]]
                cross = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
                tri = tri[np.einsum('ij,ij->i',cross,cross) > 1e-10]
                if not len(tri):
                    continue
                points, ids = np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
                indices = ids.reshape(-1,3)
                assert np.isfinite(points).all() and len(points) <= 30000
                assert indices.min() == 0 and indices.max() == len(points)-1
                total_faces += len(indices)
                total_records += 1
                max_vertices = max(max_vertices,len(points))
                by_area[part.split()[0]] += len(indices)
                f.write(orjson.dumps([f'{NAME} | {part}',color,points,indices],
                                     option=orjson.OPT_SERIALIZE_NUMPY)+b'\n')
    assert 0 < total_faces <= 280000
    tmp.replace(OUT / 'empire.jsonl')
    return total_records,total_faces,max_vertices,dict(by_area)


def main():
    tower, center, datum, packets = registration()
    fifth_avenue()
    concourse()
    galleries()
    observatories()
    print('Shell IDs:', ', '.join(packets))
    print('Center:', center, 'heading:', math.degrees(math.atan2(*tower.rotation[0,::-1])),
          'shell datum:', datum)
    print('Records, triangles, max vertices, triangles by level:', emit(tower,center,datum))
    for label, pair in CAMERAS.items():
        world = np.asarray(pair)
        world[:,:2] = world[:,:2] @ tower.rotation + center
        world[:,2] += datum
        print(f'| {label} | `{tuple(world[0].round(3).tolist())}` | '
              f'`{tuple(world[1].round(3).tolist())}` |')


if __name__ == '__main__':
    main()
