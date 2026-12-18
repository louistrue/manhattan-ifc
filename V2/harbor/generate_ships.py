"""Build reproducible, untextured harbor vessels from measured overall dimensions."""
import math
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np
import orjson
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import MultiPoint, Point

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from geo import land, ll

WHITE = "#eeeae0"
RUBBER = "#222429"
GLASS = "#29434c"
REFLECT = "#587482"
STEEL = "#a2a8aa"
DECK = "#636764"
RED = "#b72d28"
SAFETY = "#f37325"
BLACK = "#171c22"


def xy(lon, lat):
    return ll(np.array([[lon, lat]]))[0]


class Ship:
    """Build in forward/port/up axes and place once in the UTM grid."""

    def __init__(self, name, lon, lat, heading):
        self.name = name
        self.center = xy(lon, lat)
        a = math.radians(heading)
        self.rotation = np.array([[math.sin(a), math.cos(a), 0],
                                  [-math.cos(a), math.sin(a), 0],
                                  [0, 0, 1]])
        self.parts = defaultdict(lambda: ([], []))

    def mesh(self, part, color, vertices, faces):
        v, f = self.parts[part, color]
        f.extend(tuple(i + len(v) for i in face) for face in faces)
        v.extend(vertices)

    def loft(self, part, color, lower, upper, bottom=True, top=True):
        # Rings are convex and counterclockwise when viewed from above.
        n = len(lower)
        faces = []
        for i in range(n):
            j = (i + 1) % n
            faces.extend([(i, j, n+j), (i, n+j, n+i)])
        if bottom:
            faces.extend((0, i+1, i) for i in range(1, n-1))
        if top:
            faces.extend((n, n+i, n+i+1) for i in range(1, n-1))
        self.mesh(part, color, [*lower, *upper], faces)

    def prism(self, part, color, outline, lo, hi, upper=None):
        self.loft(part, color, [(x, y, lo) for x, y in outline],
                  [(x, y, hi) for x, y in (outline if upper is None else upper)])

    def box(self, part, color, x, y, z, length, width, height):
        self.prism(part, color, rect(x-length/2, x+length/2, width/2, 0, y),
                   z-height/2, z+height/2)

    def tube(self, part, color, start, end, radius, sides=10, end_radius=None):
        start, end = np.array(start, dtype=float), np.array(end, dtype=float)
        axis = end-start
        axis /= np.linalg.norm(axis)
        ref = np.array([0., 0., 1.]) if abs(axis[2]) < .9 else np.array([1., 0., 0.])
        u = np.cross(ref, axis)
        u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        theta = np.arange(sides)*2*np.pi/sides
        radial = np.outer(np.cos(theta), u) + np.outer(np.sin(theta), v)
        self.loft(part, color, start+radius*radial,
                  end+(radius if end_radius is None else end_radius)*radial)

    def ring(self, part, color, center, major, minor, axis="y", segments=24):
        vertices, faces = [], []
        for i in range(segments):
            a = 2*math.pi*i/segments
            for j in range(8):
                b = 2*math.pi*j/8
                radius = major + minor*math.cos(b)
                offsets = (radius*math.cos(a), minor*math.sin(b), radius*math.sin(a))
                if axis == "x":
                    offsets = (offsets[1], -offsets[0], offsets[2])
                vertices.append(tuple(c+d for c, d in zip(center, offsets)))
                k, nxt = i*8, ((i+1) % segments)*8
                q = (j+1) % 8
                faces.extend([(k+j, nxt+q, nxt+j), (k+j, k+q, nxt+q)])
        self.mesh(part, color, vertices, faces)

    def rail(self, path, z, color=STEEL, height=1.07, spacing=1.45, bars=3):
        part = "Guardrails"
        for a, b in zip(path, path[1:]):
            count = max(1, math.ceil(math.dist(a, b)/spacing))
            for i in range(count):
                p = tuple(x+(y-x)*i/count for x, y in zip(a, b))
                self.tube(part, color, (*p, z), (*p, z+height), .032, 8)
            for level in np.linspace(.31, height, bars):
                self.tube(part, color, (*a, z+level), (*b, z+level), .028, 8)
        if path[0] != path[-1]:
            self.tube(part, color, (*path[-1], z), (*path[-1], z+height), .032, 8)

    def quad(self, part, color, vertices):
        self.mesh(part, color, vertices, [(0, 1, 2), (0, 2, 3)])

    def stripe(self, part, color, x0, x1, y, z0, z1):
        vertices = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        self.quad(part, color, vertices if y < 0 else vertices[::-1])

    def label(self, text, x, y, z, height, color):
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 56)
        left, top, right, bottom = font.getbbox(text)
        mask = Image.new("1", (right-left, bottom-top))
        ImageDraw.Draw(mask).text((-left, -top), text, fill=1, font=font)
        step = height / mask.height
        direction = 1 if y < 0 else -1
        for row, pixels in enumerate(np.asarray(mask)):
            edges = np.flatnonzero(np.diff(np.r_[False, pixels, False]))
            for a, b in zip(edges[::2], edges[1::2]):
                start, end = sorted((x+direction*(a-mask.width/2)*step,
                                     x+direction*(b-mask.width/2)*step))
                lower = z+(mask.height-row-1)*step
                self.stripe("Lettering", color, start, end, y, lower, lower+step)

    def export(self):
        groups = []
        footprint = []
        part_numbers = defaultdict(int)
        for (part, color), (vertices, faces) in self.parts.items():
            points = np.array(vertices) @ self.rotation
            points[:, :2] += self.center
            points = np.round(points, 3)
            footprint.extend(points[:, :2])
            faces = np.asarray(faces)
            a, b, c = points[faces].transpose(1, 0, 2)
            faces = faces[np.linalg.norm(np.cross(b-a, c-a), axis=1) > 1e-8]
            for offset in range(0, len(faces), 9000):
                used, indices = np.unique(faces[offset:offset+9000], return_inverse=True)
                part_numbers[part] += 1
                groups.append([f"{self.name} | {part} {part_numbers[part]}", color,
                               points[used], indices.reshape(-1, 3)])
        clearance = MultiPoint(footprint).convex_hull
        assert land.distance(clearance) > 35, (self.name, land.distance(clearance))
        for lon, lat, radius in [(-74.0445, 40.6892, 1000), (-74.004444, 40.769444, 1500)]:
            assert clearance.distance(Point(xy(lon, lat))) > radius
        print(f"{self.name}: {sum(len(g[3]) for g in groups):,} triangles; "
              f"{clearance.distance(land):.0f} m to project land mask")
        return groups


def rect(a, b, half, cut, y=0):
    if cut == 0:
        return [(a, y-half), (b, y-half), (b, y+half), (a, y+half)]
    return [(a, y-half+cut), (a+cut, y-half), (b-cut, y-half), (b, y-half+cut),
            (b, y+half-cut), (b-cut, y+half), (a+cut, y+half), (a, y+half-cut)]


def oval_hull(length, width, bow_power, stern_power, n=96):
    outline = []
    for theta in np.linspace(-np.pi, np.pi, n, endpoint=False):
        x, y = math.cos(theta), math.sin(theta)
        power = bow_power if x >= 0 else stern_power
        outline.append((length/2*x, width/2*math.copysign(abs(y)**power, y)))
    return outline


def hull(ship, outline, layers, y_center=0, sheer=lambda x: 0):
    """Loft color bands from keel to deck. Apply sheer at the upper levels."""
    def section(z, xscale, yscale):
        return [(x*xscale, y_center+y*yscale, z+max(0, min(1, z/1.8))*sheer(x))
                for x, y in outline]

    for i, (lower, upper) in enumerate(zip(layers, layers[1:])):
        ship.loft("Hull", upper[3], section(*lower[:3]), section(*upper[:3]),
                  bottom=i == 0, top=False)
    z, xs, ys, _ = layers[-1]
    top = section(z, xs, ys)
    ship.mesh("Weather deck", DECK, [*top, (0, y_center, z)],
              [(len(top), i, (i+1) % len(top)) for i in range(len(top))])
    return [(x, y) for x, y, _ in top]


def saloon(ship, a, b, half, z, height, paint, bays, *, top=None, sill=.62,
           glazing=1.18, band=False):
    outline = rect(a, b, half, .36)
    ship.prism("Deckhouse", paint, outline, z, z+height)
    ship.prism("Deck edges and roofs", paint if top is None else top,
               rect(a-.15, b+.15, half+.14, .42), z+height, z+height+.14)
    pitch = (b-a-1.06)/bays
    for side in (-1, 1):
        if band:
            low, high = z+sill-.045, z+sill+glazing+.045
            y = side*(half+.043)
            corners = [(a+.39,y,(low+high)*.5),(a+.83,y,low),(b-.85,y,low),
                       (b-.39,y,(low+high)*.5),(b-.85,y,high),(a+.83,y,high)]
            if side == 1:
                corners.reverse()
            ship.mesh("Glazing band", BLACK, corners, [(0,i,i+1) for i in range(1,5)])
        for i in range(bays):
            x = a+.53+(i+.5)*pitch
            ship.box("Window frames", RUBBER, x, side*(half+.019), z+sill+glazing/2,
                     pitch*.88, .05, glazing+.09)
            ship.box("Glazing", GLASS, x, side*(half+.049), z+sill+glazing/2,
                     pitch*.80, .023, glazing)
            ship.stripe("Glazing highlights", REFLECT, x-pitch*.37, x+pitch*.37,
                        side*(half+.062), z+sill+glazing-.11, z+sill+glazing-.045)
        for x in (a+.28, b-.28):
            ship.box("Doors and fittings", STEEL, x, side*(half+.045), z+.97,
                     .27, .07, 1.85)
    for x, sign in [(a, -1), (b, 1)]:
        for y in np.linspace(-half+.75, half-.75, max(2, round(half*1.3))):
            ship.box("Window frames", RUBBER, x+.025*sign, y, z+sill+glazing/2,
                     .06, .82, glazing+.06)
            ship.box("Glazing", GLASS, x+.061*sign, y, z+sill+glazing/2,
                     .022, .73, glazing)


def wheelhouse(ship, x, half, length, z, height, color, roof=WHITE):
    low = rect(x-length/2, x+length/2, half, .6)
    high = rect(x-length/2-.22, x+length/2+.27, half+.26, .72)
    ship.loft("Pilothouse", color, [(a, b, z) for a, b in low],
              [(a, b, z+height) for a, b in high])
    ship.prism("Pilothouse roof", roof, rect(x-length/2-.37, x+length/2+.42,
               half+.40, .77), z+height, z+height+.16)
    for i, (p, q) in enumerate(zip(low, low[1:]+low[:1])):
        p2, q2 = high[i], high[(i+1) % len(high)]
        bays = max(1, round(math.dist(p,q)/1.05))
        normal = np.array([q[1]-p[1], p[0]-q[0]])
        normal *= .021/np.linalg.norm(normal)
        for j in range(bays):
            def vertex(t, h, shift):
                bottom = (1-t)*np.array(p)+t*np.array(q)
                top = (1-t)*np.array(p2)+t*np.array(q2)
                a, b = (1-h)*bottom+h*top + normal*shift
                return (a, b, z+h*height)
            for part, color, margin, lo, hi, shift in [
                ("Window frames", BLACK, .055, .29, .91, 1),
                ("Glazing", GLASS, .095, .32, .88, 2),
                ("Glazing highlights", REFLECT, .115, .82, .86, 3)]:
                a, b = (j+margin)/bays, (j+1-margin)/bays
                ship.quad(part, color, [vertex(a,lo,shift), vertex(b,lo,shift),
                                        vertex(b,hi,shift), vertex(a,hi,shift)])


def mast(ship, x, y, z, height, color=WHITE):
    part = "Radar and antennas"
    ship.tube(part, color, (x, y, z), (x, y, z+height), .105, 12, .047)
    for scale, span in ((.62, 1.40), (.82, .90)):
        level = z+height*scale
        ship.box(part, color, x, y, level, .17, span, .13)
        ship.tube(part, WHITE, (x, y, level+.05), (x, y, level+.18), .12, 16)
    ship.box(part, WHITE, x, y, z+height+.08, .26, 1.85, .14)
    for delta in (-.68, .52):
        ship.tube(part, STEEL, (x+delta, y+.55, z), (x+delta, y+.55, z+height+.46),
                  .023, 8, .009)


def nav(ship, x, width, z):
    for y, color in [(-width, "#198452"), (width, "#c72623")]:
        ship.box("Navigation lights", BLACK, x, y, z, .32, .28, .32)
        ship.tube("Navigation lights", color, (x, y, z+.18), (x, y, z+.34), .10, 12)


def life(ship, x, y, z, length=.98):
    part = "Life raft canisters"
    ship.tube(part, WHITE, (x-length*.5, y, z), (x+length*.5, y, z), .25, 16)
    for d in (-.31, .31):
        ship.tube(part, STEEL, (x+length*d-.026, y, z), (x+length*d+.026, y, z), .266, 16)
        ship.box(part, STEEL, x+length*d, y, z-.24, .11, .63, .12)


def bollard(ship, x, y, z):
    ship.box("Mooring fittings", RUBBER, x, y, z+.06, .53, .41, .12)
    for dx in (-.14, .14):
        ship.tube("Mooring fittings", BLACK, (x+dx,y,z+.1), (x+dx,y,z+.39), .079)
        ship.tube("Mooring fittings", BLACK, (x+dx,y,z+.36), (x+dx,y,z+.43), .109)


def stair(ship, x, y, z, rise, run, width, color=STEEL):
    for i in range(12):
        ship.box("External stairs", color, x+(i+.5)*run/12, y, z+(i+1)*rise/12,
                 abs(run)/12+.012, width, .10)
    for side in (-1, 1):
        edge = y+side*width/2
        ship.tube("External stairs", color, (x,edge,z+1), (x+run,edge,z+rise+1), .03)
        for i in (0, 4, 8, 12):
            t = i/12
            ship.tube("External stairs", color, (x+t*run,edge,z+t*rise),
                      (x+t*run,edge,z+t*rise+1), .031)


def ollis():
    ship = Ship("Staff Sgt. Michael H. Ollis", -74.0208, 40.6965, 32)
    orange, buff, pale = "#e87123", "#ff8f39", "#ffb066"
    outline = oval_hull(320*.3048, 70*.3048, .36, .36)
    hull(ship, outline, [
        (-3.96, .88, .63, None), (-2.65, .96, .82, "#7d352b"),
        (-.2, .994, .98, "#8c402e"), (.35, .999, 1, BLACK),
        (1.75, 1, 1, "#4c4d49"), (2.70, .999, .996, "#484c4c"),
    ], sheer=lambda x: .38*(abs(x)/48.8)**6)
    for side in (-1, 1):
        y = side*10.49
        ship.box("Main deck fascia", orange, 0, y, 3.00, 70, .22, .52)
    saloon(ship, -38.3, 38.3, 9.76, 2.72, 2.66, orange, 37, sill=.66)
    saloon(ship, -33.7, 33.7, 9.75, 5.53, 2.69, orange, 31, sill=.63, glazing=1.03)
    saloon(ship, -31.9, 31.9, 9.80, 8.36, 2.81, orange, 30, sill=.80, glazing=1.51)
    ship.prism("Top deck", buff, rect(-36.5, 36.5, 10.13, 1.15), 11.17, 11.40)
    ship.prism("Top deck", DECK, rect(-36.4, 36.4, 10.02, 1.13), 11.39, 11.43)
    ship.rail(rect(-36.28,36.28,9.94,1.12)+[rect(-36.28,36.28,9.94,1.12)[0]],
              11.43, orange)
    saloon(ship, -11.6, 11.6, 4.6, 11.43, 2.39, orange, 9, top=buff)
    ship.prism("Central exhaust housing", "#303a3d", rect(-4.1, 4.1, 3.22, .43),
               13.94, 16.24, rect(-3.8, 3.8, 2.93, .45))
    for x in (-2.75, -.95, .95, 2.75):
        for y in (-1.45, 1.45):
            ship.tube("Exhaust outlets", BLACK, (x,y,16.21), (x,y,16.47), .33, 18)
    for sign in (-1, 1):
        x = sign*30.0
        wheelhouse(ship, x, 6.5, 7.7, 11.43, 2.57, orange, pale)
        mast(ship, x, 0, 14.16, 4.15, pale)
        nav(ship, x, 6.25, 14.08)
        for level, edge, inner, half in [(2.93,46,38.35,6.5),
                                         (5.67,42.6,33.8,7.0),
                                         (8.37,39.0,32.0,7.48)]:
            outline = rect(*sorted((sign*(inner-.24),sign*edge)), half, .82)
            ship.prism("End loading and promenade decks", orange, outline, level-.18, level)
            ship.prism("End loading and promenade decks", DECK, outline, level-.015, level+.026)
            ship.rail([(sign*inner,-half+.13),(sign*(edge-.9),-half+.13),
                       (sign*(edge-.12),-half+.87),(sign*(edge-.12),half-.87),
                       (sign*(edge-.9),half-.13),(sign*inner,half-.13)], level+.026, orange)
        ship.box("Loading gates", orange, sign*46.1, 0, 3.58, .18, 7.3, 1.40)
        for y in (-5.25, 5.25):
            stair(ship, sign*41.7, y, 2.96, 2.74, -sign*4.30, 1.12, orange)
            bollard(ship, sign*44.8, y, 3.03)
        for y in (-10.17, 10.17):
            ship.box("Side loading doors", orange, sign*20.7, y, 4.09, 3.35, .33, 2.45)
            for dx in (-1.52, 0, 1.52):
                ship.box("Side loading doors", "#ad4d23", sign*20.7+dx, y*1.019,
                         4.10, .068, .06, 2.28)
    for side in (-1, 1):
        y = side*9.84
        ship.box("Livery fascia", orange, 0, y, 7.95, 54, .18, .94)
        ship.label("Staten Island Ferry", 0, side*9.941, 7.54, .69, "#17252b")
        ship.label("STAFF SGT. MICHAEL H. OLLIS", 0, side*9.813, 9.02, .25, BLACK)
        for x in (-23,-20,-17,17,20,23):
            life(ship, x, side*8.57, 11.77, 1.55)
        for x in (-16, 16):
            ship.ring("Lifebuoys", SAFETY, (x,side*10.05,11.97), .30, .067)
        # An enclosed rescue craft with two lifting davits on each side.
        x, y = -13.2, side*7.85
        craft = oval_hull(4.6,.145*12,.58,.32,40)
        ship.loft("Rescue craft", SAFETY, [(x+a*.82,y+b*.68,11.55) for a,b in craft],
                  [(x+a,y+b,12.02) for a,b in craft])
        ship.prism("Rescue craft", "#f99536", rect(x-1.32,x+1.22,.62,.30,y),
                   12.02, 12.48, rect(x-1.14,x+.98,.51,.27,y))
        ship.box("Rescue craft glazing", GLASS, x+.52, y, 12.39, 1.37, 1.08, .14)
        for dx in (-1.66, 1.58):
            ship.tube("Rescue davits", WHITE, (x+dx,y-side*.91,11.43),
                      (x+dx,y,12.94), .12)
            ship.tube("Rescue davits", STEEL, (x+dx,y,12.22), (x+dx,y,12.94), .024)
    return ship


def cat_hulls(ship, length, beam, draft, deck_z, blue):
    hull_width = beam*.36
    leg = (beam-hull_width)/2
    shape = oval_hull(length, hull_width, .72, .20, 88)
    for side in (-1, 1):
        hull(ship, shape, [
            (-draft,.84,.48,None), (-draft*.79,.90,.66,"#4b4043"),
            (-.12,.965,.91,"#4b4043"), (.12,.983,.97,BLACK), (deck_z,1,1,blue),
        ], y_center=side*leg, sheer=lambda x: .44*max(0, 2*x/length)**5)
    ship.prism("Catamaran bridge deck", blue, rect(-length*.47,length*.435,beam*.494,.62),
               deck_z-.63, deck_z+.16)
    for side in (-1,1):
        # Narrow rub strake following the sheer and the turns at the stems.
        outline = [(x*.99, y*.998+side*leg) for x,y in shape]
        for a,b in zip(outline, outline[1:]+outline[:1]):
            # The deck bridge hides the inboard sides.
            if side*(a[1]-side*leg) < 0 or side*(b[1]-side*leg) < 0:
                continue
            z1 = deck_z-.14+.44*max(0, 2*a[0]/length)**5
            z2 = deck_z-.14+.44*max(0, 2*b[0]/length)**5
            ship.tube("Rub strakes", RUBBER, (*a,z1), (*b,z2), .075, 8)


def ferry_deck(ship, a, b, half, z, rows, color):
    outline = rect(a,b,half,.50)
    ship.prism("Passenger weather deck", DECK, outline, z-.13, z)
    ship.rail(outline+[outline[0]], z, color)
    for x in np.linspace(a+.9,b-.8,rows):
        for side in (-1,1):
            y = side*half*.51
            width = half*.64
            ship.box("Passenger seating", "#adb2b0",x,y,z+.46,.40,width,.10)
            ship.box("Passenger seating", "#adb2b0",x-.19,y,z+.71,.075,width,.47)
            for end in (-.4,.4):
                ship.box("Passenger seating", STEEL,x,y+width*end,z+.22,.10,.09,.43)


def lunchbox():
    ship = Ship("Lunch Box", -73.9715, 40.7162, 48)
    blue, accent = "#182f4b", "#007aaf"
    cat_hulls(ship,26,8,1.9,1.27,blue)
    ship.prism("Passenger deck fascia", WHITE, rect(-12.10,11.7,3.92,.67),1.38,1.81)
    saloon(ship,-9.95,8.75,3.45,1.81,2.26,WHITE,12,sill=.60,glazing=1.26,band=True)
    ferry_deck(ship,-10.05,3.6,3.34,4.28,8,WHITE)
    wheelhouse(ship,6.75,2.71,4.7,4.22,1.72,WHITE)
    mast(ship,6.2,0,6.10,1.65)
    nav(ship,6.85,2.72,6.09)
    for side in (-1,1):
        ship.rail([(-10,-3.78*side),(-11.55,-3.78*side),(-11.92,-2.9*side),
                   (-11.92,-1.0*side)],1.81,WHITE)
        ship.rail([(8.98,3.75*side),(10.78,3.63*side),(11.47,2.84*side),
                   (11.54,1.0*side)],1.81,WHITE)
        ship.stripe("Livery fascia",accent,-9.80,8.60,side*3.47,2.05,2.19)
        ship.label("LUNCH BOX",6.4,side*3.94,1.54,.155,BLACK)
        ship.label("NYC FERRY",-7.2,side*3.94,1.51,.24,accent)
        for x in (-7.9,-6.75,-5.60):
            life(ship,x,side*2.78,4.63)
        bollard(ship,10.75,side*1.41,1.83)
        ship.ring("Lifebuoys",SAFETY,(-3.4,side*3.40,4.92),.28,.055)
    stair(ship,-11.48,-2.78,1.81,2.47,3.13,.85)
    return ship


def molly():
    ship = Ship("Molly Pitcher", -74.0232, 40.7123, 92)
    navy, cobalt, red = "#163c83", "#245a99", "#b63032"
    cat_hulls(ship,109*.3048,32*.3048,6*.3048,1.66,navy)
    ship.prism("Passenger deck fascia", WHITE,rect(-15.56,14.41,4.83,.74),1.75,2.03)
    saloon(ship,-13.75,9.05,4.45,2.03,2.47,WHITE,14,sill=.59,glazing=1.24,band=True)
    saloon(ship,-12.95,3.47,4.04,4.64,2.34,WHITE,11,sill=.54,glazing=1.35,band=True)
    wheelhouse(ship,5.22,2.98,4.86,4.71,2.03,WHITE)
    mast(ship,4.74,0,6.90,1.15)
    nav(ship,5.75,2.88,6.88)
    ferry_deck(ship,3.67,9.43,4.27,4.66,0,WHITE)
    stern_deck = rect(-15.06,-12.7,3.94,.38)
    ship.prism("Aft weather deck",DECK,stern_deck,4.52,4.66)
    ship.rail([(-12.75,-3.84),(-14.70,-3.84),(-14.97,-3.56),(-14.97,3.56),
               (-14.70,3.84),(-12.75,3.84)],4.66,WHITE)
    for side in (-1,1):
        ship.rail([(9.04,4.65*side),(13.80,4.41*side),(14.23,3.60*side),
                   (14.23,1.04*side)],2.03,WHITE)
        ship.rail([(-13.78,4.64*side),(-14.72,4.64*side),(-15.26,3.75*side),
                   (-15.26,1.2*side)],2.03,WHITE)
        y = side*4.478
        ship.label("NY WATERWAY",-4.43,y,4.00,.42,cobalt)
        for x in (-8.23,-.62):
            ship.box("Livery emblems",red,x,y,4.20,.43,.024,.43)
        ship.label("MOLLY PITCHER",7.5,side*4.845,1.79,.17,navy)
        for x in (-9.1,-7.75,-6.40,-5.05):
            life(ship,x,side*2.92,7.33,1.17)
        ship.ring("Lifebuoys",SAFETY,(6.25,side*4.29,5.28),.29,.055)
        for x in (-14.45,13.0):
            bollard(ship,x,side*2.76,2.04)
    stair(ship,12.32,-3.55,2.04,2.62,-3.74,.78)
    return ship


def andrew():
    ship = Ship("Andrew McAllister", -74.0205, 40.727, 203)
    red, green, gold = "#a83239", "#36685a", "#d9a83b"
    outline = oval_hull(98*.3048,34*.3048,.41,.42,104)
    top = hull(ship,outline,[
        (-4.877,.57,.47,None),(-3.90,.77,.62,"#6f3835"),(-1.42,.91,.86,"#71382f"),
        (0,.98,.97,BLACK), (1.86,1,1,BLACK),(2.03,1,1,gold),(2.17,1,1,BLACK),
    ])
    ship.prism("Work deck",green,[(x*.976,y*.959) for x,y in top],2.16,2.23)
    ship.prism("Deckhouse",red,rect(-6.1,6.65,3.44,.98),2.22,4.33,
               rect(-5.75,6.54,3.29,.89))
    ship.prism("Deckhouse trim",WHITE,rect(-5.82,6.60,3.35,.92),4.31,4.53)
    saloon(ship,-3.70,4.95,2.83,4.53,1.49,red,7,sill=.36,glazing=.69)
    wheelhouse(ship,2,2.41,4.87,6.17,1.68,red)
    mast(ship,2.15,0,8.01,4.18,BLACK)
    nav(ship,2.4,2.44,7.98)
    for side in (-1,1):
        y = side*2.57
        x = -4.35
        low = rect(x-.95,x+.99,.63,.21,y)
        lip = rect(x-.88,x+.97,.59,.20,y)
        upper = rect(x-.48,x+.85,.45,.15,y)
        ship.prism("Striped exhaust stacks",red,low,3.66,5.23,lip)
        ship.prism("Striped exhaust stacks",WHITE,lip,5.23,5.60)
        ship.prism("Striped exhaust stacks",red,lip,5.60,6.42,upper)
        ship.prism("Striped exhaust stacks",WHITE,upper,6.42,6.76)
        ship.prism("Striped exhaust stacks",BLACK,upper,6.76,7.18)
        ship.tube("Exhaust outlets",BLACK,(x,y,7.15),(x-.62,y,7.66),.20,18)
        ship.rail([(-7.45,side*3.59),(-5.95,side*3.87),(-1.9,side*4.05),
                   (3.9,side*4.02),(6.7,side*3.82)],2.23,WHITE)
        ship.rail([(-3.6,side*3.11),(4.85,side*3.11),(5.8,side*2.6)],4.53,WHITE)
        ship.label("ANDREW McALLISTER",1.3,side*2.85,4.67,.205,WHITE)
        ship.ring("Lifebuoys",SAFETY,(.4,side*3.17,5.19),.29,.058)
        life(ship,-2.62,side*1.89,6.41)
        for x in np.linspace(-10.5,11.2,15):
            y = side*(5.22*math.sqrt(1-(x/15)**2)**.42)
            ship.ring("Hanging tire fenders",RUBBER,(x,y,1.43),.46,.132)
            ship.tube("Fender lashings",STEEL,(x,y-.12*side,2.16),(x,y,1.89),.027)
        for x in (-11.9,10.65):
            bollard(ship,x,side*2.19,2.22)
        x, y = 4.8, side*1.71
        # Paired firefighting monitors with elbows and tapered nozzles.
        ship.tube("Fire monitors",RED,(x,y,7.76),(x,y,8.45),.106,14)
        ship.tube("Fire monitors",RED,(x,y,8.43),(x+.27,y,8.61),.106,14)
        ship.tube("Fire monitors",RED,(x+.26,y,8.61),(x+.69,y,8.70),.132,16,.076)
        stern_y = side*2.17
        ship.tube("Azimuth drives","#4b4948",(-8.31,stern_y,-3.33),
                  (-8.31,stern_y,-4.03),.25,14)
        ship.ring("Drive nozzles","#514f4b",(-8.63,stern_y,-3.93),.74,.105,axis="x")
    for x in (-9.0,9.0):
        ship.box("Winch bases",BLACK,x,0,2.45,2.41,2.92,.41)
        ship.tube("Winch drums", "#555e61",(x,-.89,2.99),(x,.89,2.99),.50,20)
        for y in (-.92,.92):
            ship.tube("Winch drums",BLACK,(x,y-.10,2.99),(x,y+.10,2.99),.69,24)
        for y in np.linspace(-.76,.76,24):
            ship.ring("Tow cable","#83796e",(x,y,2.99),.505,.032)
    for x in (-13.47,13.47):
        ship.box("Towing chocks",BLACK,x,0,2.61,.43,2.02,.76)
        ship.box("Towing chocks",gold,x,0,2.99,.48,2.1,.10)
    for i,j in zip(top[::2],top[2::2]+top[:2]):
        ship.tube("Heavy rubber fender belt",RUBBER,(*i,1.78),(*j,1.78),.20,12)
    stair(ship,-5.98,-3.36,2.23,2.30,3.0,.81)
    return ship


def main():
    path = Path(__file__).with_name("ships.jsonl")
    ships = (ollis(), lunchbox(), molly(), andrew())
    rows = [group for ship in ships for group in ship.export()]
    triangle_count = sum(len(row[3]) for row in rows)
    assert triangle_count <= 420_000
    assert all(len(row[2]) <= 30_000 for row in rows)
    temporary = path.with_suffix(".jsonl.tmp")
    with temporary.open("wb") as output:
        for row in rows:
            output.write(orjson.dumps(row, option=orjson.OPT_SERIALIZE_NUMPY |
                                       orjson.OPT_APPEND_NEWLINE))
    temporary.replace(path)
    print(f"{path}: {len(rows)} objects, {triangle_count:,} triangles")


if __name__ == "__main__":
    main()
