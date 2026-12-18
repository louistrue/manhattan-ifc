"""Pointed windows with aperture walls, shaped lights and wheel tracery."""
from math import cos, pi, sin
from random import Random

from mesh import PALE, RIB, arch, arch_height, band, quad, tube, wall

GLASS = (
    ('#274585', '#315bb2', '#4e76b9', '#7596bc', '#533578'),
    ('#7e263d', '#a4334a', '#bd5356', '#5b3263', '#bc7a65'),
    ('#306d65', '#3c8c79', '#73a792', '#226783', '#4893a9'),
    ('#9c6636', '#ce9b53', '#dbb877', '#c19767', '#daaf85'),
    ('#5990ad', '#80a8bd', '#b1c6c4', '#709f96', '#b39b89'),
)
LEAD = '#38323a'


def leaded_lancet(name, frame, width, base, spring, rise, seed, hue):
    rng = Random(seed)
    cols = 4
    rows = 12
    for j in range(rows):
        for i in range(cols):
            u0 = -1 + 2*(i+.044)/cols
            u1 = -1 + 2*(i+.956)/cols
            points = []
            for u, k in ((u0, j+.075), (u1, j+.075), (u1, j+.925), (u0, j+.925)):
                zmax = spring+rise*arch_height(u)
                points.append(frame(u*width/2, base+(zmax-base)*k/rows))
            alt = hue
            if i in (0, cols-1) or j % 6 in (0, 5):
                alt = (1 if hue == 0 else 0) if j % 3 == 0 else 3
            elif i == 2 and j % 6 in (2, 3):
                alt = 4
            quad(name, rng.choice(GLASS[alt]), *points, double=True)


def wheel(name, frame, z, radius, count, seed=1, stone=RIB):
    rng = Random(seed)

    def at(theta, r):
        return frame(r*cos(theta), z+r*sin(theta))

    for i in range(count):
        t0, t1 = 2*pi*i/count, 2*pi*(i+1)/count
        for k, (inner, outer) in enumerate(zip((.03,.24,.57,.82), (.23,.56,.81,.99))):
            for j in range(2):
                a = t0+(t1-t0)*(j+.04)/2
                b = t0+(t1-t0)*(j+.96)/2
                quad(name+' · glass', rng.choice(GLASS[(i+k+seed)%5]),
                     at(a, radius*inner), at(a, radius*outer),
                     at(b, radius*outer), at(b, radius*inner), double=True)
        theta = (t0+t1)/2
        tube(name+' · spokes', stone,
             [at(theta, radius*r) for r in (.24,.65,.99)], radius*.023, 6)
        cx, cz = .68*radius*cos(theta), z+.68*radius*sin(theta)
        petal = []
        for p in range(13):
            t = p*2*pi/12
            r = radius*(.145 + .026*cos(4*t))
            petal.append((frame(cx+(r-radius*.018)*cos(t), cz+(r-radius*.018)*sin(t)),
                          frame(cx+(r+radius*.018)*cos(t), cz+(r+radius*.018)*sin(t))))
        for (a,b),(c,d) in zip(petal,petal[1:]):
            quad(name+' · petals',stone,a,b,d,c,double=True)
    for frac in (.24, .98, 1.055):
        thick = .032 if frac < 1 else .048
        steps = 48 if radius > 3 else 16
        for i in range(steps):
            a,b = i*2*pi/steps,(i+1)*2*pi/steps
            quad(name+' · rings',stone,at(a,radius*(frac-thick)),at(a,radius*(frac+thick)),
                 at(b,radius*(frac+thick)),at(b,radius*(frac-thick)),double=True)


def window(name, surface, face, length, width, bottom, spring, rise, top, seed, lights=3, floor=0):
    """Wall at surface, recessed glazing, and mouldings at face."""
    wall(name+' · wall', surface, -length/2, -width/2, floor, top)
    wall(name+' · wall', surface, width/2, length/2, floor, top)
    wall(name+' · wall', surface, -width/2, width/2, floor, bottom)
    n = 14
    outline = arch(surface, width, spring, rise, n)
    for i, (a,b) in enumerate(zip(outline, outline[1:])):
        u0, u1 = width/2*(i/n-1), width/2*((i+1)/n-1)
        quad(name+' · wall', '#bdb098', a, b, surface(u1,top), surface(u0,top), double=True)
        quad(name+' · reveal', '#a59a83', a,b,face(u1, spring+rise*arch_height(2*u1/width)),
             face(u0, spring+rise*arch_height(2*u0/width)), double=True)
    band(name+' · hood mould', PALE, face, width, spring, rise, .16, 12)
    band(name+' · hood mould', RIB, face, width+.36, spring, rise+.19, .11, 12)
    stopper = spring + .24*rise
    step = width/lights
    for i in range(lights):
        offset = (i-(lights-1)/2)*step
        gap = step*.84
        peak = min(spring+rise*arch_height((abs(offset)+gap/2)*2/width)-.10, stopper+.40)
        def centered(u,z):
            return surface(u+offset,z)
        def mould(u,z):
            return face(u+offset,z)
        ledge = spring-.20*rise
        def lead(u,z):
            pt = centered(u,z)
            inward = mould(u,z)
            return tuple(a-.10*(b-a) for a,b in zip(pt,inward))
        lead_top=arch(lead,gap,ledge,max(.2, peak-ledge),4)
        for j,(p,q) in enumerate(zip(lead_top,lead_top[1:])):
            u0,u1=gap/2*(j/4-1),gap/2*((j+1)/4-1)
            quad(name+' · lead backing',LEAD,lead(u0,bottom+.12),lead(u1,bottom+.12),q,p,double=True)
        leaded_lancet(name+' · leaded lights', centered, gap, bottom+.12, ledge,
                       max(.2, peak-ledge), seed*17+i, (seed+i)%5)
        band(name+' · mullions', RIB, mould, gap, ledge, max(.2, peak-ledge), .07, 8)
        for u in (offset-gap/2, offset+gap/2):
            tube(name+' · mullions', RIB, [face(u,bottom),face(u,ledge)], .067, 6)
    for u in (-width/2,width/2):
        tube(name+' · jambs', PALE, [face(u,bottom),face(u,spring)], .13)
        quad(name+' · reveal', '#a59a83', surface(u,bottom), surface(u,spring),
             face(u,spring), face(u,bottom), double=True)
    tube(name+' · sill', RIB, [face(-width/2-.19,bottom),face(width/2+.19,bottom)], .14)
    center = spring+.47*rise
    r = min(.205*width, .31*rise)
    if lights >= 2:
        wheel(name+' · tracery trefoil', face, center, r, 6, seed)
