"""Generate Liberty Island from a licensed scan and a frozen OSM extract."""
from collections import defaultdict
from pathlib import Path
import json
import math
import re
import struct
import sys
import xml.etree.ElementTree as ET

import numpy as np
import orjson
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize, unary_union
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent.parent), str(HERE / ".deps")]
import geo
from fast_simplification import simplify

Z_GRADE = 4.78
Z_PEDESTAL = Z_GRADE + 46.94
LIMIT = 29_997
RNG = np.random.default_rng(1886)
groups = defaultdict(list)
active_terrain = False


def emit(name, color, vertices, triangles):
    if len(triangles):
        groups[name, color].append((np.asarray(vertices), np.asarray(triangles, dtype=np.int32)))


def mesh_ring(name, color, lower, upper):
    n = len(lower)
    i = np.arange(n)
    j = (i + 1) % n
    triangles = np.concatenate([np.column_stack((i, j, j+n)),
                                np.column_stack((i, j+n, i+n))])
    emit(name, color, np.vstack((lower, upper)), triangles)


def xyz(xy, z):
    return np.column_stack((xy, np.broadcast_to(z, len(xy))))


def solid(name, sides, roof, geometry, bottom, top):
    for poly in geo.polys(geometry):
        xy, tri, ends = geo.plane(poly)
        z = top(xy) if callable(top) else top
        emit(name + " roof", roof, xyz(xy, z), tri)
        emit(name + " underside", sides, xyz(xy, bottom), tri[:, ::-1])
        for section in np.split(np.arange(len(xy)), ends[:-1]):
            mesh_ring(name, sides, xyz(xy, bottom)[section], xyz(xy, z)[section])


def patch(name, color, geometry, z):
    if active_terrain:
        if geometry.is_empty:
            return
        xmin,ymin,xmax,ymax=geometry.bounds
        for x in range(math.floor(xmin/12)*12, math.ceil(xmax/12)*12, 12):
            for y in range(math.floor(ymin/12)*12, math.ceil(ymax/12)*12, 12):
                for corners in (((x,y),(x+12,y),(x+12,y+12)),
                                ((x,y),(x+12,y+12),(x,y+12))):
                    clip=geometry.intersection(Polygon(corners))
                    for poly in geo.polys(clip):
                        xy,tri,_=geo.plane(poly)
                        emit(name,color,xyz(xy,z),tri)
        return
    for poly in geo.polys(geometry):
        xy, tri, _ = geo.plane(poly)
        emit(name, color, xyz(xy, z), tri)


def box(name, color, a, b, width, bottom, top):
    footprint = LineString((a, b)).buffer(width / 2, cap_style="flat")
    solid(name, color, color, footprint, bottom, top)


def post(name, color, xy, width, lo, hi):
    xy = np.asarray(xy)
    side = np.array([width/2, 0])
    box(name, color, xy-side, xy+side, width, lo, hi)


def lerp_points(line, spacing):
    return [np.asarray(line.interpolate(d).coords[0])
            for d in np.linspace(0, line.length, max(2, round(line.length / spacing) + 1))]


def tags(element):
    return {tag.get("k"): tag.get("v") for tag in element.findall("tag")}


def load_map():
    root = ET.parse(HERE / "island.osm")
    elements = root.findall("node")
    xy = geo.ll(np.array([(float(n.get("lon")), float(n.get("lat"))) for n in elements]))
    nodes = dict(zip((n.get("id") for n in elements), xy))
    ways = {}
    for way in root.findall("way"):
        refs = [n.get("ref") for n in way.findall("nd")]
        if any(ref not in nodes for ref in refs):
            continue
        points = np.array([nodes[ref] for ref in refs])
        line = LineString(points)
        poly = Polygon(points).buffer(0) if line.is_ring else None
        ways[int(way.get("id"))] = (tags(way), line, poly)
    tagged_nodes = [(tags(n), point) for n, point in zip(elements, xy) if n.findall("tag")]
    return ways, tagged_nodes


def masonry(footprint, name, lower, upper, course, width, palette, taper=0):
    poly = max(geo.polys(footprint), key=lambda p: p.area)
    coords = np.asarray(poly.exterior.coords)
    count = max(1, round((upper-lower)/course))
    heights = np.linspace(lower, upper, count + 1)
    center = np.asarray(poly.centroid.coords[0])
    radius = np.linalg.norm(coords[0]-center)
    for row, (z0, z1) in enumerate(zip(heights[:-1], heights[1:])):
        for a, b in zip(coords[:-1], coords[1:]):
            length = np.linalg.norm(b-a)
            if length < .15:
                continue
            n = max(1, round(length/width))
            jambs = np.r_[0, (np.arange(1, n) + ((row % 2)*.48-.24))/n, 1]
            normal = np.array([b[1]-a[1], a[0]-b[0]]) / length
            for u, v in zip(jambs[:-1], jambs[1:]):
                line = a + np.array([u+.005/length, v-.005/length])[:, None]*(b-a)
                depth = RNG.uniform(.065, .115)
                rings = [center + (line-center)*(1-taper*(z-lower)/(upper-lower)/radius)
                         + depth*normal for z in (z0+.009, z1-.009)]
                p, q = (xyz(ring, z) for ring, z in zip(rings, (z0+.009, z1-.009)))
                emit(name, palette[RNG.integers(len(palette))], np.vstack((p,q)),
                     [[0,1,3],[0,3,2]])


def pedestal(ways):
    shape = lambda key: ways[key][2]
    fort = shape(32965412)
    core = shape(229651145)
    center = np.asarray(core.centroid.coords[0])
    solid("Fort Wood • eleven-point granite rampart", "#82766b", "#a7a398", fort, Z_GRADE, 12.25)
    masonry(fort, "Fort Wood • granite ashlar", Z_GRADE, 12.23, .53, 1.10,
            ("#998a7b", "#8f8276", "#a69988", "#938577", "#a09282"))
    lip = fort.buffer(.13, join_style="mitre").difference(fort.buffer(-2.02, join_style="mitre"))
    solid("Fort Wood • rampart coping", "#a99c8c", "#b9ab98", lip, 12.20, 12.74)
    terreplein = fort.buffer(-2.04).difference(shape(229651147).buffer(.6))
    patch("Fort Wood • interior terrace", "#85885d", terreplein, 12.27)
    for key, lo, hi, name in [
        (229651147, 12.25,16.50,"Lower foundation"),
        (229651143, 16.50,20.50,"Upper foundation"),
        (229651144, 20.50,25.65,"Pedestal base"),
    ]:
        p = shape(key)
        solid(name, "#b1a08a", "#c2b19a", p, lo, hi)
        masonry(p, name+" • granite courses", lo, hi, .64, 1.5,
                ("#b4a18c","#b7a691","#ac9c87","#bdad95"))
        solid(name+" • belt course", "#beac95","#ccbaa2",p.buffer(.25,join_style="mitre"), hi-.35,hi)
    # Batter the tall central shaft and add the horizontal cornice stack.
    rim = np.asarray(geo.s.orient_polygons(core).exterior.coords)[:-1]
    shaft_base = center + (rim-center)*1.09
    shaft_top = center + (rim-center)*.90
    mesh_ring("Hunt pedestal • tapered granite shaft","#ad9a83",xyz(shaft_base,25.30),xyz(shaft_top,40.75))
    masonry(Polygon(shaft_base), "Hunt pedestal • ashlar joints", 25.30,40.75,.67,1.43,
            ("#b09e86","#b4a18a","#b7a68e","#bba890","#aa987f"),
            taper=np.linalg.norm(shaft_base[0]-shaft_top[0]))
    for scale, lo, hi in [(1.0,40.68,41.24),(1.12,41.24,41.63),
                           (1.24,41.63,42.50),(1.28,42.50,42.84),
                           (1.04,42.84,46.55),(1.15,46.55,47.25),
                           (1.04,47.25,48.25),(.87,48.25,Z_PEDESTAL)]:
        solid("Hunt pedestal • cornices and plinth","#b8a68e","#cdbba1",
              affinity.scale(core, scale, scale, origin=tuple(center)),lo,hi)
    for a,b in zip(rim,np.roll(rim,-1,axis=0)):
        edge=(b-a)/np.linalg.norm(b-a)
        normal=np.array([edge[1],-edge[0]])
        aa=center+(a-center)*1.055
        bb=center+(b-center)*1.055
        for x in (.15,.32,.50,.68,.85):
            mid=aa*(1-x)+bb*x+normal*.16
            box("Pedestal • dark loggia openings","#524c43",mid-edge*.47,mid+edge*.47,.12,43.02,46.05)
        for x in (.06,.235,.41,.59,.765,.94):
            mid=aa*(1-x)+bb*x+normal*.40
            box("Pedestal • observation loggia piers","#c5b29a",mid-edge*.25,mid+edge*.25,.54,42.84,46.48)
        for x in (.08,.92):
            mid=aa*(1-x)+bb*x+normal*.12
            box("Pedestal • corner pilasters","#b9a68f",mid-edge*.53,mid+edge*.53,.65,26,39.8)
        mid=(a+b)/2
        for z in (29.1,34.2,38.1):
            scale=1.09-(z-25.30)*.19/15.45
            m=center+(mid-center)*scale+normal*.13
            box("Pedestal • inset openings","#544e45",m-edge*.35,m+edge*.35,.09,z,z+1.05)
    # Take azimuth from the ground plan, selecting the southeast-facing normal.
    angles = []
    for a,b in zip(rim,np.roll(rim,-1,axis=0)):
        e=(b-a)/np.linalg.norm(b-a)
        angles.append(np.array([e[1],-e[0]]))
    front=max(angles,key=lambda n:n @ np.array([1,-1]))
    return fort, center, front


def load_scan():
    source = (HERE / "metron.glb").read_bytes()
    length = struct.unpack_from("<I", source, 12)[0]
    doc = json.loads(source[20:20+length])
    data_start = 28+length

    def accessor(i):
        item=doc["accessors"][i]
        view=doc["bufferViews"][item["bufferView"]]
        offset=data_start+view.get("byteOffset",0)+item.get("byteOffset",0)
        dtype={5123:"<u2",5125:"<u4",5126:"<f4"}[item["componentType"]]
        width=3 if item["type"]=="VEC3" else 1
        return np.frombuffer(source,dtype,item["count"]*width,offset)

    points, faces = [], []
    offset = 0
    for mesh in doc["meshes"]:
        for primitive in mesh["primitives"]:
            p=accessor(primitive["attributes"]["POSITION"]).reshape(-1,3)
            f=accessor(primitive["indices"]).reshape(-1,3).astype(np.int32)
            points.append(p)
            faces.append(f+offset)
            offset += len(p)
    return np.concatenate(points), np.concatenate(faces)


def sculpture(center, front):
    points, faces = load_scan()
    # Accessors use a downwards Y axis. Slice at the top of the replica plinth.
    # Retain triangles crossing the cut and sink their bottom edge into the stone.
    cut=28.0
    faces=faces[(points[faces,1] <= cut).any(axis=1)]
    used, remap = np.unique(faces, return_inverse=True)
    verts, welded=np.unique(points[used],axis=0,return_inverse=True)
    faces=welded[remap].reshape(-1,3)
    verts, faces=simplify(verts,faces,target_count=min(355_000,len(faces)),agg=5)
    right=np.array([-front[1],front[0]])
    scale=46.05/(cut-verts[:,1].min())
    xy=center+scale*((verts[:,0]+169.3)[:,None]*right+(708.6-verts[:,2])[:,None]*front)
    z=Z_PEDESTAL+(cut-verts[:,1])*scale
    vertices=xyz(xy,np.maximum(z,Z_PEDESTAL-.04))
    heights=z[faces].mean(axis=1)-Z_PEDESTAL
    # The gold material begins at the flame above the green torch gallery.
    copper=heights<44.16
    emit("Liberty Enlightening the World • copper patina","#83b4a0",vertices,faces[copper])
    emit("Liberty Enlightening the World • gilded flame","#cf9f43",vertices,faces[~copper])


def mound(name, color, center, radii, phase=0.0):
    # Two staggered crown rings and alternating radii break the regular outline.
    n=8
    angles=np.arange(n)*2*np.pi/n+phase
    vertices=[[0,0,1]]
    for tilt, shift in ((np.pi/3,0),(2*np.pi/3,np.pi/n)):
        for theta in angles+shift:
            wobble=RNG.uniform(.83,1.17)
            vertices.append([np.sin(tilt)*np.cos(theta)*wobble,
                             np.sin(tilt)*np.sin(theta)*wobble,np.cos(tilt)])
    vertices.append([0,0,-1])
    faces=[]
    for i in range(n):
        a,b=i+1,(i+1)%n+1
        faces.extend([(0,a,b),(a,a+n,b),(b,a+n,b+n),(a+n,2*n+1,b+n)])
    emit(name,color,np.asarray(center)+np.array(vertices)*radii,faces)


def terrain_adjustment():
    grid=np.load(HERE / "terrain.npz")
    # The exposed upland is a low-relief landscaped platform. Clamp edge
    # bathymetry before smoothing to keep shore triangles above the water datum.
    height=gaussian_filter(np.clip(grid["z"],1.70,5.6),1.8)
    xmin,ymin=grid["x"][0],grid["y"][0]
    def sample(xy):
        x,y=(np.floor(xy/12)*12).T
        u,v=((xy-np.column_stack((x,y)))/12).T
        i=np.clip(np.rint((x-xmin)/2).astype(int),0,height.shape[1]-7)
        j=np.clip(np.rint((y-ymin)/2).astype(int),0,height.shape[0]-7)
        a,b,c,d=height[j,i],height[j,i+6],height[j+6,i],height[j+6,i+6]
        # Same diagonal used in patch(), so paving and turf stay aligned.
        return a*(1-np.maximum(u,v))+b*np.maximum(u-v,0)+c*np.maximum(v-u,0)+d*np.minimum(u,v)
    return sample


def park(ways, tagged_nodes, fort):
    global active_terrain
    existing=set(groups)
    active_terrain=True
    island=max(polygonize([line for t,line,_ in ways.values() if t.get("natural")=="coastline"]),
               key=lambda p:p.area)
    lawn="#818b61"
    patch("Liberty Island • ground",lawn,island,Z_GRADE)
    shore=np.asarray(geo.s.orient_polygons(island.segmentize(3)).exterior.coords)[:-1]
    mesh_ring("Liberty Island • shoreline revetment","#756f63",xyz(shore,-.45),xyz(shore,Z_GRADE))
    coping=island.difference(island.buffer(-.7))
    patch("Liberty Island • seawall cap","#b6ad9e",coping,Z_GRADE+.05)
    lawn_ways=[]
    paving=defaultdict(list)
    buildings=[]
    for ident,(t,line,poly) in ways.items():
        if not line.intersects(island.buffer(110)):
            continue
        landuse=t.get("landuse")
        leisure=t.get("leisure")
        highway=t.get("highway")
        barrier=t.get("barrier")
        color=t.get("colour","")
        if t.get("man_made")=="pier" and poly is not None:
            name="East service pier" if ident==722541305 else "West passenger ferry pier"
            solid(name,"#8d7965","#a48c72",poly,1.91,2.68)
            boundary=LineString(poly.exterior.coords)
            for a in lerp_points(boundary,4.0)[:-1]:
                if not island.buffer(.5).covers(Point(a)):
                    post(name+" • pilings","#655747",a,.69,-1.6,2.30)
            for a,b in zip(boundary.coords[:-1],boundary.coords[1:]):
                segment=LineString((a,b))
                if segment.length>4:
                    box(name+" • timber curb","#756352",a,b,.23,2.68,2.86)
                    if segment.length > 15:
                        box(name+" • top rail","#767873",a,b,.055,3.53,3.59)
                        for p in lerp_points(segment,2.3):
                            post(name+" • rail posts","#767873",p,.065,2.70,3.57)
            continue
        if not island.buffer(5).covers(line.centroid):
            continue
        if poly is not None and (landuse in ("grass","flowerbed") or leisure=="garden"):
            name,color=("Flower beds","#82735b") if landuse=="flowerbed" else (
                ("Planted gardens","#62784e") if leisure=="garden" else ("Lawns","#8e9a6b"))
            lawn_ways.append((name,color,poly.intersection(island)))
        if highway in ("footway","pedestrian","service","steps") and t.get("tunnel")!="yes":
            material=t.get("surface")
            name,col=(("Brick walkways","#b28972") if t.get("colour")=="red" else
                      ("Timber walks","#9a8269") if material=="wood" else
                      ("Island service roads","#a2a19a") if highway=="service" else
                      ("Stone paths and plazas","#c1b6a4"))
            radius=2.5 if highway=="service" else 1.05
            pavement=poly if t.get("area")=="yes" and poly is not None else line.buffer(radius)
            paving[name,col].append(pavement.intersection(island).difference(fort))
            if highway=="steps" and line.length>=1.2 and not line.intersects(fort):
                count=int(t["step_count"]) if t.get("step_count","").isdigit() else 5
                for i in range(count):
                    start=line.interpolate(line.length*i/count).coords[0]
                    end=line.interpolate(line.length*(i+1)/count).coords[0]
                    if start!=end:
                        step=i if t.get("incline")!="down" else count-i-1
                        box("Outdoor stair treads",col,start,end,2.2,Z_GRADE+.05,
                            Z_GRADE+.1+step*.14)
        if barrier in ("wall","retaining_wall","hedge","fence") and not line.within(fort):
            if barrier=="fence":
                if t.get("fence_type")!="railing":
                    continue
                for a,b in zip(line.coords[:-1],line.coords[1:]):
                    if a!=b:
                        box("Park railings","#616760",a,b,.045,Z_GRADE+1.08,Z_GRADE+1.14)
                for point in lerp_points(line,2.4):
                    post("Park railings","#616760",point,.065,Z_GRADE,Z_GRADE+1.14)
            else:
                is_hedge=barrier=="hedge"
                h=min(4,float(t.get("height","1.05")) if re.fullmatch(r"[0-9.]+",t.get("height","1.05")) else 1.05)
                col="#526643" if is_hedge else color.lower() if re.fullmatch(r"#[0-9A-Fa-f]{6}",color) else "#9d9589"
                w=.51 if is_hedge else .22
                solid("Clipped hedges" if is_hedge else "Park garden walls",col,col,
                      line.buffer(w,cap_style="flat",join_style="mitre"),Z_GRADE,Z_GRADE+h)
        if (t.get("building") or t.get("building:part")) and poly is not None and ident!=32965412 and not poly.within(fort):
            buildings.append((ident,t,poly))

    for name,col,poly in lawn_ways:
        z={"Lawns":.015,"Planted gardens":.027,"Flower beds":.039}[name]
        patch(name,col,poly.difference(fort),Z_GRADE+z)
    # Each material is a single disjoint coverage; the narrower brick paths
    # take precedence at crossings.
    occupied=Polygon()
    for (name,col), geometries in sorted(paving.items()):
        union=unary_union(geometries)
        patch(name,col,union.difference(occupied),Z_GRADE+.062)
        occupied=occupied.union(union)

    paint={"lightgrey":"#c3c0b6","darkgrey":"#737777","gray":"#99988f","white":"#e0dfd5"}
    def color(value,default):
        return value.lower() if value and re.fullmatch(r"#[0-9A-Fa-f]{6}",value) else paint.get(value,default)

    for ident,t,p in buildings:
        name=t.get("name",f"Island building {ident}")
        raw=t.get("height","")
        height=float(raw) if re.fullmatch(r"[0-9.]+",raw) else 5.0
        if height==0:
            if ident in (888758560,888758634):
                continue
            height=5.7
        wall=color(t.get("building:colour"),"#bcb1a3")
        roof=color(t.get("roof:colour"),"#939186")
        top=Z_GRADE+height
        if t.get("roof:shape")=="skillion":
            angle=np.radians(float(t.get("roof:direction","0")))
            unit=np.array([np.sin(angle),np.cos(angle)])
            extent=np.asarray(p.exterior.coords)@unit
            low,high=extent.min(),extent.max()
            dh=float(t.get("roof:height","1"))
            top=lambda xy,unit=unit,low=low,high=high,dh=dh,z=top: z-dh*(xy@unit-low)/(high-low)
        solid(name,wall,roof,p,Z_GRADE,top)
        if name=="Statue of Liberty Museum":
            continue
        if ident in (32965685,32965687,279394296,253854783):
            for x,y in zip(p.exterior.coords[:-1],p.exterior.coords[1:]):
                line=LineString((x,y))
                if line.length<4.5:
                    continue
                edge=(np.array(y)-x)/line.length
                outward=np.array([-edge[1],edge[0]]) * (-1 if p.exterior.is_ccw else 1)
                for o in np.arange(2,line.length-1,3.0):
                    mid=np.array(x)+edge*o+outward*.03
                    box(name+" • glazing","#626d6a",mid-edge*.65,mid+edge*.65,.08,
                        Z_GRADE+1.05,Z_GRADE+2.75)
    greens=["#496244","#536f49","#60794e","#698153","#71865b","#7e905f"]
    for t,xy in tagged_nodes:
        point=Point(xy)
        if not (island.covers(point) and not fort.contains(point)):
            continue
        if t.get("natural")=="tree":
            h=RNG.uniform(5.8,11.0)
            radius=h*RNG.uniform(.22,.34)
            post("Tree trunks","#6d5f4d",xy,.27,Z_GRADE,Z_GRADE+h*.72)
            for i in range(6):
                azimuth=i*2.40
                offset=(i!=0)*radius*.52*np.array([np.cos(azimuth),np.sin(azimuth)])
                apex=Z_GRADE+h*(.80 if i==0 else RNG.uniform(.60,.77))
                mound("Mapped tree canopy",greens[RNG.integers(len(greens))],
                      [*(xy+offset),apex],[radius*.66,radius*.66,h*.24],azimuth)
        if t.get("amenity")=="bench":
            direction=np.array([.75,.66])
            box("Park benches","#856d54",xy-direction*.85,xy+direction*.85,.46,Z_GRADE+.43,Z_GRADE+.51)
            for x in (xy-direction*.62,xy+direction*.62):
                post("Park bench legs","#565954",x,.11,Z_GRADE,Z_GRADE+.48)
        if t.get("man_made")=="flagpole":
            h=float(t.get("height","25"))
            post("Flagpole","#c5c5ba",xy,.125,Z_GRADE,Z_GRADE+h)
            axis=np.array([.97,.243])
            flag_xy=xy+np.linspace(.06,4.85,17)[:,None]*axis
            normal=np.array([-axis[1],axis[0]])
            flag_xy+=.24*np.sin(np.linspace(0,3*np.pi,17))[:,None]*normal
            for stripe in range(13):
                z=Z_GRADE+h-.28-stripe*.193
                q=np.vstack((xyz(flag_xy,z),xyz(flag_xy,z-.193)))
                n=len(flag_xy)
                f=np.array([(j,j+1,j+n) for j in range(n-1)]+
                           [(j+1,j+n+1,j+n) for j in range(n-1)])
                emit("United States flag","#b13443" if stripe%2==0 else "#f0ebdc",q,
                     np.vstack((f,f[:,::-1])))
            q=np.vstack((xyz(flag_xy[:7],Z_GRADE+h-.274),xyz(flag_xy[:7],Z_GRADE+h-1.632)))
            n=7
            f=np.array([(j,j+1,j+n) for j in range(n-1)]+
                       [(j+1,j+n+1,j+n) for j in range(n-1)])
            for displacement in (-.011,.011):
                offset=np.r_[normal*displacement,0]
                emit("United States flag • canton","#324763",q+offset,np.vstack((f,f[:,::-1])))
    adjust=terrain_adjustment()
    for key in set(groups)-existing:
        name,_=key
        if " pier" in name:
            continue
        for v,_ in groups[key]:
            if "shoreline revetment" in name:
                upper=v[:,2]>0
                v[upper,2]+=adjust(v[upper,:2])-Z_GRADE
            elif name.startswith(("Island building","Crown Cafe","Generator Building","Gift Pavilion",
                                  "Liberty Island Information","Audio Tour","Mapped tree","Tree trunks",
                                  "Park bench","Flagpole","United States flag")):
                v[:,2]+=adjust(v[:,:2].mean(axis=0,keepdims=True))[0]-Z_GRADE
            else:
                v[:,2]+=adjust(v[:,:2])-Z_GRADE
    active_terrain=False


def write():
    out=HERE/"liberty.jsonl"
    tmp=out.with_suffix(".tmp")
    max_vertices=0
    with tmp.open("wb") as stream:
        counts=defaultdict(int)
        for (name,col),parts in groups.items():
            vertices=np.concatenate([v for v,_ in parts]).round(3)
            offsets=np.r_[0,np.cumsum([len(v) for v,_ in parts])]
            triangles=np.concatenate([f+o for (_,f),o in zip(parts,offsets)])
            a,b,c=vertices[triangles].transpose((1,0,2))
            cross=np.cross(b-a,c-a)
            triangles=triangles[(cross*cross).sum(1)>1e-10]
            if name.startswith("Liberty Enlightening"):
                # Nearby faces form a part, minimizing duplicate seam vertices.
                order=np.argsort(vertices[triangles,2].mean(1),kind="stable")
                triangles=triangles[order]
            chunk=LIMIT//3
            for start in range(0,len(triangles),chunk):
                faces=triangles[start:start+chunk]
                keep,index=np.unique(faces,return_inverse=True)
                assert len(keep)<=30_000 and np.isfinite(vertices[keep]).all()
                max_vertices=max(max_vertices,len(keep))
                counts[name]+=len(faces)
                counts["objects"]+=1
                label=name if len(triangles)<=chunk else f"{name} • {start//chunk+1:02}"
                stream.write(orjson.dumps([label,col,vertices[keep],index.reshape(-1,3)],
                                           option=orjson.OPT_SERIALIZE_NUMPY)+b"\n")
    total=sum(v for k,v in counts.items() if k!="objects")
    tmp.replace(out)
    print(f"{counts['objects']} objects, {total:,} triangles, max {max_vertices:,} vertices/object")
    for name,count in counts.items():
        if name.startswith("Liberty Enlightening"):
            print(f"  {name}: {count:,} triangles")


if __name__=="__main__":
    ways,nodes=load_map()
    fort,center,front=pedestal(ways)
    print(f"Center {center}; forward {front}; torch Z {Z_PEDESTAL+46.05:.2f}")
    sculpture(center,front)
    park(ways,nodes,fort)
    write()
