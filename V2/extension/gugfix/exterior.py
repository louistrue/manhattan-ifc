"""Exterior envelope and enclosed connections for the Guggenheim replacement."""
from math import cos, pi, sin, tau

import numpy as np
from shapely.geometry import Polygon, box as plan_box
from shapely.ops import unary_union

CONCRETE = '#eee9de'
EDGE = '#e4ded1'
ROOF = '#a59e90'
STONE = '#b9afa6'
JOINT = '#8e806f'
FRAME = '#635f52'
WINDOW = '#74898b'
DARK = '#493f34'
ROOF_Z = 24.46


def rotunda(g):
    # Shuttered exterior concrete follows the same rise as the inner easel wall.
    # Each lower lip overlaps the clerestory immediately below it.
    for turn in range(g.TURNS):
        sections = [g.spiral(t) for t in np.linspace(turn, turn + 1, 361)]
        g.strip('Rotunda exterior / swept concrete', CONCRETE, (
            [g.radial(a, r + dr, z + dz) for dr, dz in [
                (.73, s), (1.00, s + .16), (1.01, s + .39), (.69, 2.78), (.61, 2.94)
            ]] for a, _, r, z in sections
            for s in [1.90 if turn == 0 and 115 <= np.degrees(a) <= 146 else -.38]
        ))
        g.strip('Rotunda exterior / shaded sill', EDGE, (
            [g.radial(a, r + dr, z + dz) for dr, dz in
             [(.61, 2.94), (.46, 2.94), (.46, 3.00)]]
            for a, _, r, z in sections
        ))
        g.strip('Rotunda exterior / recessed continuous clerestory', WINDOW, (
            [g.radial(a, r + .53, z + dz) for dz in (2.93, g.PITCH - .04)]
            for a, _, r, z in sections
        ))
        for a, _, r, z in sections[::5]:
            g.bar('Rotunda exterior / sash bars', FRAME, g.radial(a, r + .55, z + 2.96),
                  g.radial(a, r + .55, z + 3.25), .032)
    first = [g.spiral(t) for t in np.linspace(0, 1, 361)]
    for sections in ([s for s in first if s[0] * 180 / pi < 115],
                     [s for s in first if s[0] * 180 / pi > 146]):
        g.strip('Rotunda exterior / grade-level drum', CONCRETE, (
            [g.radial(a, r + .72, z - .38), g.radial(a, r + .72, -.54)]
            for a, _, r, z in sections
        ))
    last = [g.spiral(t) for t in np.linspace(5, 6, 361)]
    g.strip('Rotunda exterior / upper crown fascia', CONCRETE, (
        [g.radial(a, r + .58, z + 3.29), g.radial(a, 19.24, z + 3.39), g.radial(a, 19.28, ROOF_Z),
         g.radial(a, 19.28, ROOF_Z + .32)]
        for a, _, r, z in last
    ))
    # The two ends of a helical wall have a vertical step at the seam.
    # This seam faces the enclosed north core.
    a, _, r0, z0 = first[0]
    _, _, r1, z1 = first[-1]
    g.quad('Rotunda exterior / grade seam', CONCRETE,
           g.radial(a, r0 + .72, -.54), g.radial(a, r1 + .72, -.54),
           g.radial(a, r1 + .72, z1 - .38), g.radial(a, r0 + .72, z0 - .38))
    g.cap_ring('Rotunda roof / standing perimeter curb', CONCRETE, (0, 0),
               18.99, 19.28, ROOF_Z + .38, .43)
    g.cap_ring('Rotunda roof / annular membrane', ROOF, (0, 0), 9.05, 19.04, ROOF_Z, .28)
    g.cap_ring('Rotunda roof / oculus flashing', EDGE, (0, 0), 8.82, 9.25, ROOF_Z + .055, 1.00)
    g.cap_ring('Rotunda roof / drainage joint', '#8b8478', (0, 0), 18.45, 18.48, ROOF_Z + .008, .013)


def frontage(g):
    first = Polygon(g.circle((0, 0), 14.69, 160))
    monitor = Polygon(g.circle((-8.74, 33.94), 6.2, 112))
    high = plan_box(12.2, -15.8, 20.01, -3.86)
    tower = plan_box(4.41, 11.49, 15.95, 43.35)
    lobby = plan_box(-18.56, 10.4, 1.0, 28.2)
    # Separate the slab and foundation from the theater void.
    footprint = unary_union([first, monitor, high, tower, lobby, plan_box(-9.8, 12, 5.5, 33)])
    g.slab('Museum / continuous grade plinth', '#c8c0b0', footprint, -.62, -.295)
    underground = Polygon(g.circle((0, -6.8), 10.49, 112)).union(plan_box(-9.79, -.6, -7.65, 11.27))
    g.slab('Theater / foundation mat', EDGE, underground, -5.98, -5.76)
    shell = underground.difference(underground.buffer(-.23))
    g.slab('Theater / foundation enclosure', EDGE, shell, -5.78, -.31)
    g.slab('Fifth Avenue / forecourt and entrance threshold', '#b9b1a4', lobby, -.36, -.005)
    approach = []
    for angle in np.linspace(122, 138, 25):
        a, inner, outer, z = g.spiral((np.radians(angle) - g.PHASE) / tau)
        approach.append([g.radial(a, outer + 4.2, .004), g.radial(a, outer + .28, z),
                         g.radial(a, outer - .08, z + .003)])
    g.strip('Fifth Avenue / accessible transition to first coil', g.TERRAZZO, approach)
    approach = []
    for angle in np.linspace(122, 138, 25):
        a, inner, _, z = g.spiral((np.radians(angle) - g.PHASE) / tau)
        approach.append([g.radial(a, inner + .2, z + .003), g.radial(a, inner - 3.9, .009)])
    g.strip('Rotunda / first coil return to the court', g.TERRAZZO, approach)

    # The broad low ribbon wraps around the west end of the rotunda and joins the Monitor.
    # The west face of the upper drum flows directly into the front fascia.
    # Build one continuous perimeter, with the thinner internal well cut once.
    c=(-8.74,33.94)
    perimeter=unary_union([plan_box(-18.56,-11.7,-13.,16.5),
        Polygon([(-18.56,16.3),(-16.73,34.6),(-1.1,33.94),(-.6,8.5),(-13,8.5),(-13,16.3)]),
        plan_box(-16.9,-12.6,-10.7,-5.4),Polygon(g.circle(c,8.,192))]).buffer(.52).buffer(-.52)
    well=Polygon(g.circle(c,7.2,192))
    g.slab('Fifth Avenue / continuous cantilever canopy', CONCRETE,perimeter.difference(well),2.82,6.53)
    g.arc('Monitor / bell-shaped fascia',CONCRETE,c,0,tau,
          [(7.20,6.53),(8.,6.53),(8.06,7.71),(8.04,7.76),(7.15,7.76)],192)
    g.cap_ring('Monitor / coping',EDGE,c,7.17,8.07,7.8,.04)
    g.cap_ring('Monitor / shaded underside','#c9c2b6',c,6.16,7.98,2.82,.085)
    for y1, y2 in [(-12, -7.2), (-6.7, 11.9), (23.85, 28.7)]:
        g.box('Fifth Avenue / recessed ground walls', CONCRETE, -14.56, y1, -14.27, y2, -.31, 2.76)
    for y in (-9.2, -5.9, .3, 6.5, 12.05, 23.6, 27.7):
        g.cylinder('Fifth Avenue / under-canopy columns', CONCRETE, -15.27, y, .25, -.08, 2.81, 28)
    for y in (15.15, 16.54, 17.93, 19.29):
        g.box('Fifth Avenue / doorway bronze jambs', FRAME, -14.62, y - .034, -14.48, y + .034, .02, 2.67)
    for y in (15.85, 17.24, 18.6):
        for z in (.12, 2.55):
            g.box('Fifth Avenue / entrance door rails', FRAME, -14.61, y - .65, -14.48, y + .65, z, z + .058)

    # Rear infill encloses the contact between the entrance and the rotunda.
    for x1, y1, x2, y2 in [(-18.1, 23.75, -4.05, 24.0), (-18.1, 11.91, -14.0, 12.12),
                            (-4.28, 18.8, -4.05, 24.0)]:
        g.box('Entrance / enclosed side returns', CONCRETE, x1, y1, x2, y2, -.31, 2.73)

    sign(g, 'THE SOLOMON R GUGGENHEIM MUSEUM', -18.574, 20.5, 3.07, .255)
    sign(g, 'THANNHAUSER COLLECTION', -14.575, 27.55, 1.53, .128)

    # High Gallery integrates with the rotunda through an enclosed ground-level wing.
    # Open the common west boundary only at its original interior portal.
    for shape in [plan_box(12.2, -15.8, 20.01, -15.35),
                  plan_box(19.55, -15.8, 20.01, -3.86),
                  plan_box(13.8, -4.30, 20.01, -3.86)]:
        g.slab('High Gallery / exterior concrete returns', CONCRETE, shape, -.43, 10.38)
    g.slab('High Gallery / roof deck', ROOF, high, 10.20, 10.56)
    g.slab('High Gallery / roof parapets', CONCRETE, high.difference(high.buffer(-.24)), 10.52, 10.92)
    for y1, y2, base in [(-15.8, -10.05, -.43), (-10.05, -6.0, 5.87), (-6, -3.86, -.43)]:
        g.box('High Gallery / west return and connector header', CONCRETE, 12.2, y1, 12.47, y2, base, 10.2)

    g.box('Rotunda east / support wing', CONCRETE, 16.9, -4.3, 20.01, 11.65, -.43, 15.9)
    g.box('Rotunda east / support wing coping', EDGE, 17.05, -4.45, 20.08, 11.7, 15.88, 16.08)


def sign(g, label, x, start, z, height):
    # Simple geometric single-stroke capitals, extruded as individual metal bars.
    glyphs = {
        'A': ('001220', '0111'), 'C': ('2212020020',), 'E': ('22020020', '0111'),
        'G': ('22120200202111',), 'H': ('0002', '2022', '0121'),
        'I': ('021222', '1210', '001020'), 'L': ('020020',),
        'M': ('0002112220',), 'N': ('00022022',), 'O': ('0002222000',),
        'R': ('0002222101', '1120'), 'S': ('220201212000',),
        'T': ('0222', '1210'), 'U': ('02002022',), ' ': (),
    }
    for index, char in enumerate(label):
        for stroke in glyphs[char]:
            points = [(x, start - (index * .96 + int(u) * .34) * height,
                       z + int(v) * height * .5) for u, v in zip(stroke[::2], stroke[1::2])]
            for a, b in zip(points, points[1:]):
                g.bar('Fifth Avenue / raised museum lettering', DARK, a, b, height * .083)


def monitor_and_link(g):
    # NPS Section 7. Enclosed lower drums, faceted upper sash, projecting terrace.
    c = (-8.74, 33.94)
    g.arc('Monitor / recessed ground wall',CONCRETE,c,0,tau,
          [(6.02,-.43),(6.18,-.43),(6.18,2.74),(6.02,2.74)],192)
    g.cap_ring('Monitor / base course','#afaa9e',c,6.07,6.23,.15,.34)
    for z1,z2 in [(7.79,9.82),(10.35,13.40)]:
        for n in range(24):
            a,b=n*tau/24,(n+1)*tau/24
            p=lambda t,z:g.radial(t,7.36,z,c)
            g.quad('Monitor / polygonal sash', '#384752',p(a,z1),p(b,z1),p(b,z2),p(a,z2))
            g.bar('Monitor / vertical casings','#998f80',p(a,z1),p(a,z2),.060)
            for z in [z1+.06,z1+.37,z2-.08]:
                g.bar('Monitor / horizontal sash','#a09888',p(a,z),p(b,z),.067)
            if z1>10:continue
            for t,u in zip(np.linspace(0,1,11),np.linspace(0,1,11)[1:]):
                def cable(f):
                    v=np.array(p(a,z2))*(1-f)+np.array(p(b,z2))*f
                    v[:2]+=(v[:2]-c)*.055
                    v[2]-=.14+2.42*f*(1-f)
                    return v
                g.bar('Monitor / suspended scalloped trim',EDGE,cable(t),cable(u),.054)
            g.bar('Monitor / bracket',FRAME,p(a,z2-.14),cable(0),.045)
    def rect(half,z):
        return [(c[0]+i*half,c[1]+j*half,z) for i,j in [(1,1),(-1,1),(-1,-1),(1,-1),(1,1)]]
    apron=plan_box(c[0]-9.33,c[1]-9.33,c[0]+9.33,c[1]+9.33).difference(Polygon(g.circle(c,7.25,120)))
    g.slab('Monitor / terrace cantilever',EDGE,apron,9.66,10.16)
    g.strip('Monitor / splayed square terrace fascia',CONCRETE,zip(
        rect(9.325,9.61),rect(9.55,11.65),rect(9.53,11.67),rect(9.10,10.15)))
    g.strip('Monitor / folded coping','#bdb7ae',zip(rect(9.57,11.69),rect(9.52,11.69),rect(9.52,11.63)))
    g.cylinder('Monitor / ceiling deck',EDGE,*c,7.66,13.36,13.56,144)
    g.arc('Monitor / dark metal frieze','#363738',c,0,tau,[(7.28,13.51),(8.22,13.51),(8.22,14.50),(7.33,14.50)],192)
    for n in range(60):
        a=n*tau/60
        pts=[g.radial(t,8.24,z,c) for t,z in [(a,14.02),(a+pi/60,14.46),(a+tau/60,14.02),(a+pi/60,13.55),(a,14.02)]]
        for p,q in zip(pts,pts[1:]):
            g.bar('Monitor / lozenge relief','#69665f',p,q,.034)
    g.cap_ring('Monitor / perimeter flashing','#393a3b',c,6.38,8.26,14.55,.087)
    g.strip('Monitor / hexagonal aluminum lantern','#8d9494',
            [[g.radial(t,r,z,c) for r,z in [(7.48,14.53),(5.2,15.23),(2.53,15.60),(.01,15.74)]]
             for t in np.linspace(0,tau,7)])
    g.cylinder('Monitor / lantern cap',FRAME,*c,.13,15.70,15.76,12)
    # The west side remains glazed; a matching roof and floor stop the connector
    # bridges and core from reading as separate floating slabs.
    x1, x2, y1, y2 = -9.88, 4.56, 18.36, 26.04
    g.box('Link wing / foundation', EDGE, x1, y1, x2, y2, -.45, .0)
    g.box('Link wing / east wall', CONCRETE, x2 - .24, y1, x2, y2, -.26, 17.25)
    g.box('Link wing / solid north return', CONCRETE, x1, y2 - .21, x2, y2, -.3, 17.25)
    g.box('Link wing / upper terrace deck', ROOF, x1, y1, x2, y2, 17.06, 17.37)
    for z in (0, 3.5, 6.83, 10.18, 13.52, 16.86):
        g.box('Link wing / white slab edges', CONCRETE, x1, y1, x1 + .43, y2, z, z + .39)
    g.quad('Link wing / recessed glazed wall', WINDOW,
           (x1 + .18, y1, .31), (x1 + .18, y2, .31),
           (x1 + .18, y2, 16.97), (x1 + .18, y1, 16.97))
    for y in np.linspace(y1, y2, 29):
        g.box('Link wing / mullions', FRAME, x1 + .11, y - .028, x1 + .2, y + .028, .25, 17.07)


def limestone(g):
    # The south face jogs back around the rotunda and the four existing bridge portals.
    x1, x2, y1, y2 = 4.41, 15.95, 11.49, 43.35
    top = 45.05
    z0 = -.48
    # 2D facade coordinates are panel run and elevation; holes have recessed glazing.
    for side, run1, run2, fixed, direction in [
        ('west', y1, y2, x1, -1), ('east', y1, y2, x2, 1),
        ('north', x1, x2, y2, 1), ('south', x1, x2, y1, -1)
    ]:
        def xyz(u, z, depth=0):
            f = fixed + direction * depth
            return (f, u, z) if side in ('west', 'east') else (u, f, z)

        def pane(name, color, u, v, lo, hi, depth=0):
            g.quad('Tower / ' + side + ' ' + name, color,
                   xyz(u, lo, depth), xyz(v, lo, depth),
                   xyz(v, hi, depth), xyz(u, hi, depth))

        cuts = []
        if side == 'west':
            cuts.extend((18.3, 27.6, z, z + .70) for z in (25.65, 29.12, 32.59, 36.06))
            # Between the rotunda and the tower, exit through the existing roof approach.
            cuts.append((11.49, 18.55, 0., 24.41))
        if side == 'north':
            cuts.extend([(5.21, 8.3, 1.0, 3.56), (6.35, 12.76, 30.23, 43.4)])
        if side == 'south':
            cuts.append((4.41, 15.36, 0., 24.41))
            cuts.append((7.62, 9.63, ROOF_Z, ROOF_Z + 2.42))
        ugrid = sorted({run1, run2, *np.arange(run1 + 1.62, run2 - .28, 1.62),
                        *(v for hole in cuts for v in hole[:2])})
        zgrid = sorted({z0, top, *np.arange(.9, top - .48, 1.42),
                        *(v for hole in cuts for v in hole[2:])})
        if side == 'east':
            pane('recessed joint backing', JOINT, run1, run2, z0, top, -.10)
        shades = (STONE, '#bbb2aa', '#b6aca3', '#beb4ab', '#b9b0a6')
        for i, (u, v) in enumerate(zip(ugrid, ugrid[1:])):
            for j, (lo, hi) in enumerate(zip(zgrid, zgrid[1:])):
                if any(a <= (u + v) / 2 <= b and c <= (lo + hi) / 2 <= d
                       for a, b, c, d in cuts):
                    continue
                if side != 'east':
                    pane('limestone joint bed', JOINT, u, v, lo, hi, -.045)
                inset = .018 if i % 3 == 0 or j % 3 == 0 else .009
                pane('limestone panels', shades[(i * 23 + j * 17 + i*j) % len(shades)],
                     u + inset, v - inset, lo + inset, hi - inset, .009)
        for a, b, lo, hi in cuts:
            if lo in (0., ROOF_Z):
                continue
            pane('inset glazing', WINDOW, a, b, lo, hi, -.16)
            for u in np.linspace(a, b, max(4, round((b-a)/.31))):
                pane('glazing frame', FRAME, u - .015, u + .015, lo, hi, -.13)
            for z in np.linspace(lo, hi, max(2, round((hi-lo)/.40))):
                pane('glazing transoms', FRAME, a, b, z - .016, z + .016, -.13)

    tower = plan_box(x1, y1, x2, y2)
    g.slab('Tower / grade bearing slab', EDGE, tower, -.61, -.29)
    g.slab('Tower / roof membrane', ROOF, tower, top - .70, top - .54)
    g.slab('Tower / limestone parapet cap', STONE, tower.difference(tower.buffer(-.29)), top - .55, top)
    g.box('Tower roof / equipment screen', '#9e9383', 8.18, 25.16, 13.65, 36.2, top - .54, top - .12)
    for z in (3.5, 10.1, 13.48, 16.85, 22.57, 27.2, 31.85, 36.4, 41.1, 44.2):
        if z > 22.6:
            g.box('Tower / upper floor structure', EDGE, x1 + .16, y1 + .16, x2 - .16, y2 - .16, z - .23, z)

    # Infill the portion of the tower face that the rotunda's taper does not naturally cover.
    g.box('Tower junction / east closed return', STONE, 15.23, 11.505, x2 - .13, 16.10, -.43, 24.43)
    g.box('Tower junction / north infill', CONCRETE, x1, 18.45, x1 + .32, 23.0, -.43, 24.42)
    g.box('Tower junction / west projection', CONCRETE, 2.9, 11.45, x1 - .13, 18.72, 20.9, 29.74)
    g.box('Tower junction / west projection roof', EDGE, 2.88, 11.43, x1 + .03, 18.75, 29.74, 29.88)


def roof_access(g):
    # Terminal gallery to roof promenade, contained by the north connector.
    # Two inclined runs turn between horizontal transfer landings.
    _, _, _, start_z = g.spiral(g.TURNS)
    g.box('Roof access / terminal gallery threshold', g.TERRAZZO, 2.25, 11.6, 7.1, 15.2,
          start_z - .22, start_z)
    points = [(6.32, 15.16), (6.32, 37.13), (8.62, 37.13), (8.62, 16.02)]
    legs = [(points[0], points[1], start_z, start_z + 2.20),
            (points[2], points[3], start_z + 2.20, ROOF_Z)]
    width = .92
    for (x, y), (_, yy), a, b in legs:
        left, right = x - width, x + width
        g.strip('Roof access / sloping concrete deck', g.TERRAZZO, [
            [(left, y, a), (right, y, a), (right, y, a - .22), (left, y, a - .22), (left, y, a)],
            [(left, yy, b), (right, yy, b), (right, yy, b - .22), (left, yy, b - .22), (left, yy, b)]
        ])
        for side in (left, right):
            g.bar('Roof access / bronze handrails', g.BRONZE,
                  (side, y, a + .94), (side, yy, b + .94), .045)
            for t in np.linspace(0, 1, 16):
                py, pz = y + (yy - y) * t, a + (b - a) * t
                g.bar('Roof access / guard posts', g.BRONZE,
                      (side, py, pz), (side, py, pz + .94), .035)
    z = start_z + 2.20
    g.box('Roof access / level turning landing', g.TERRAZZO, 5.40, 37.13, 9.54, 39.10, z - .22, z)
    g.box('Roof access / roof threshold', g.TERRAZZO, 7.70, 11.42, 9.54, 16.02, ROOF_Z - .22, ROOF_Z)


def build(g):
    rotunda(g)
    frontage(g)
    monitor_and_link(g)
    limestone(g)
    roof_access(g)
