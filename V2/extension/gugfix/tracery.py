"""Architectural details measured in proportions from the two credited photographs."""
from math import cos, sin, pi, tau
import numpy as np

def lantern(g):
    # Six horseshoes, each connecting two of the twelve structural fins.
    R = 29.6 * g.FT
    phase = (g.PHASE + tau/24) % (tau/12)
    def h(r):
        return g.FT*(95 - 18*(r/R)**1.65)
    frame, reveal = '#595653', '#373637'
    for n in range(6):
        axis = phase + (n*2+0.5)*tau/12
        a = pi/12
        # Tangency points of a circular nose inside a 30 degree sector.
        d = 4.1
        radius = d*sin(a)
        end = d*cos(a)
        xy = [(r*cos(a),-r*sin(a)) for r in np.linspace(R+.55,end,35)[:-1]]
        xy += [(d+radius*cos(t),radius*sin(t)) for t in np.linspace(-pi/2-a,-3*pi/2+a,41)]
        xy += [(r*cos(a),r*sin(a)) for r in np.linspace(end,R+.55,35)[1:]]
        xy = np.array(xy) @ np.array([[cos(axis),sin(axis)],[-sin(axis),cos(axis)]])
        v = np.gradient(xy,axis=0)
        side = v[:,::-1]*[1,-1]/np.linalg.norm(v,axis=1)[:,None]
        for label,col,half,z1,z2 in [('structural returns','#787676',.148,-.52,-.04),
                                    ('inset bronze reveals',reveal,.155,-.56,-.515),
                                    ('inner ivory fillets','#cdc9bf',.092,-.575,-.558)]:
            g.strip('Oculus / '+label,col,[
                [(*(p+s*w),h(np.linalg.norm(p))-offset) for w,offset in
                 [(-half,-z1),(half,-z1),(half,-z2),(-half,-z2),(-half,-z1)]]
                for p,s in zip(xy,side)])
        # Tie rods cross the larger outer lights in the alternate, open sectors.
        for sign in [-1,1]:
            for r,s in zip(np.linspace(5,8,13)[:-1],np.linspace(5,8,13)[1:]):
                def pt(u):
                    return g.radial(axis+pi/6+sign*(u-6.5)*pi/18,u,h(u)-.18)
                g.bar('Oculus / cross ties',frame,pt(r),pt(s),.023)
    for j in range(12):
        a=phase+j*tau/12
        b=a+tau/12
        g.bar('Oculus / polygonal springing beam',frame,g.radial(a,R, h(R)-.16),
              g.radial(b,R,h(R)-.16),.215,.39)
        for t in (a+.065,b-.065):
            x,y,_=g.radial(t,R+.46,0)
            g.cylinder('Oculus / recessed downlight trim',reveal,x,y,.106,h(R)-.53,h(R)-.29,16)
            g.cylinder('Oculus / downlight diffuser','#fffef0',x,y,.080,h(R)-.54,h(R)-.529,16)
    for level in range(1,6):
        for t in np.arange(24)/24+level:
            a,ri,_,z=g.spiral(t)
            ctr=g.radial(a,ri+.63,z-.207)
            for k in range(5):
                r=.182-.033*k
                corners=[(ctr[0]+r*cos(a+i*pi/2+pi/4),ctr[1]+r*sin(a+i*pi/2+pi/4),ctr[2]-.008*k) for i in range(4)]
                for p,q in zip(corners,corners[1:]+corners[:1]):
                    g.bar('Grand ramp / soffit return grilles',reveal,p,q,.018,.020)

def finish(g):
    # Annular walk, curb-mounted outer guard, lantern facets and curb flashing.
    for i in range(104):
        t=i*tau/104
        g.bar('Roof / pickets','#686763',g.radial(t,18.68,24.46),g.radial(t,18.68,25.33),.034)
    for h in (24.91,25.32):
        g.cap_ring('Roof / guard rails','#686763',(0,0),18.65,18.71,h,.046)
    for i in range(48):
        a,b=i*tau/48,(i+1)*tau/48
        def skirt(t):
            return [g.radial(t,r,z) for r,z in [(10.39,24.47),(9.60,24.82),(8.08,24.80),(7.79,24.72)]]
        g.strip('Roof / folded lantern apron','#a79e8e',[skirt(a),skirt(b)])
        for p,q in zip(skirt(a),skirt(a)[1:]):
            g.bar('Roof / standing seams','#776f65',p,q,.031)
    for i in range(5):
        x=12.92+1.55*i
        g.box('East 88th / low openings','#343b40',x-.53,-15.83,x+.53,-15.799,.34,1.98)
        for dx in (-.52,0,.52):
            g.box('East 88th / sash','#948c7f',x+dx-.024,-15.86,x+dx+.024,-15.82,.34,1.98)
        g.box('East 88th / stone sill','#c4bbaa',x-.60,-15.93,x+.60,-15.79,.28,.35)
    # Recessed north loading bay with slender mullions and a dark steel hood.
    for x in np.linspace(5.16,8.35,6):
        g.box('East 89th / steel framing','#3b3836',x-.026,41.85,x+.026,42.01,.02,3.54)
    g.box('East 89th / canopy','#44413c',4.52,41.76,10.96,43.27,3.54,3.76)
    for x in [4.67,10.82]:
        g.bar('East 89th / hung supports','#6e6356',(x,41.86,4.76),(x,43.21,3.68),.032)
    for i in range(2):
        g.box('Tower / rooftop fan housings','#a49b8b',6+i*4.28,16.12,9.60+i*4.28,19.05,47.26,48.32)
        for j in range(6):
            g.box('Tower / screen louvers','#514d47',6.2+i*4.28,16.08,9.40+i*4.28,16.145,47.45+j*.12,47.505+j*.12)
