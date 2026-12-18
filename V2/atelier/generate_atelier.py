"""Build the Haughwout street-facing retail display mesh."""
from collections import defaultdict
from math import cos, sin, tau, pi
from pathlib import Path
from random import Random
import json

RUNS = (
    ("Broadway", -508.011, -6626.125, -.536493174, -.843904659, 18.9583, 9, 5),
    ("Broome west", -518.648, -6643.289, .886880178, -.461999512, 21.9026, 10, 10),
    ("Broome east", -499.223, -6653.408, .886925, -.461913, 9.268, 4, 3),
)
BASE, TOP = 7.7218703714, 31.093
GROUND_HEAD = (TOP - BASE) / 5.24 * 1.24
GLAZING, REAR = .38, .16
WHITE, METAL, BLACK = "#eee6d8", "#414342", "#322b2c"
LED, RED = "#fff1ce", "#aa343f"
PALETTES = (
    ("#e9b5b6", "#f6ddc3", "#cf8692", "#a47eac"),
    ("#ddaa78", "#efce9c", "#b77e60", "#f1dec5"),
    ("#a1c1cf", "#d7cce6", "#788fa9", "#d6e6ed"),
    ("#9bb9a2", "#e5d68b", "#619a90", "#d8dfaf"),
)

def band(color, factor):
    rgb = bytes.fromhex(color[1:])
    return "#" + bytes(min(255, round(c * factor)) for c in rgb).hex()


class Bay:
    def __init__(self, run, number):
        self.street, self.x, self.y, self.u, self.v, *_ = run
        self.number = number
        self.parts = defaultdict(lambda: ([], []))

    def mesh(self, part, color, points, faces):
        vertices, triangles = self.parts[part, color]
        offset = len(vertices)
        vertices.extend(points)
        triangles.extend(tuple(offset + i for i in face) for face in faces)

    def quad(self, part, color, a, b, c, d):
        self.mesh(part, color, [a, b, c, d], [(0, 1, 2), (0, 2, 3)])

    def panel(self, part, color, left, right, low, high, depth):
        self.quad(part, color, (left, depth, low), (right, depth, low),
                  (right, depth, high), (left, depth, high))

    def box(self, part, color, left, right, low, high, back, front):
        verts = [(t, d, z) for z in (low, high)
                 for t, d in ((left, back), (left, front), (right, front), (right, back))]
        faces = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7)]
        for i in range(4):
            j = (i + 1) % 4
            faces.extend(((i, j, j + 4), (i, j + 4, i + 4)))
        self.mesh(part, color, verts, faces)

    def lathe(self, part, color, x, depth, profile, sides=16, flatten=1):
        """Sweep (height, radius) rings, collapsing the poles to single vertices."""
        rings, points, faces = [], [], []
        for z, r in profile:
            rings.append(list(range(len(points), len(points) + (sides if r else 1))))
            if r:
                points.extend((x + r*cos(i*tau/sides), depth - r*flatten*sin(i*tau/sides), z)
                              for i in range(sides))
            else:
                points.append((x, depth, z))
        for a, b in zip(rings, rings[1:]):
            for i in range(sides):
                j = (i+1) % sides
                if len(a) == 1:
                    faces.append((a[0], b[j], b[i]))
                elif len(b) == 1:
                    faces.append((a[i], a[j], b[0]))
                else:
                    faces.extend(((a[i], a[j], b[j]), (a[i], b[j], b[i])))
        self.mesh(part, color, points, faces)

    def oval(self, part, color, x, d, z, rx, ry, rz, sides=7, bands=4):
        profile = [(z-rz, 0)]
        for ring in range(1, bands):
            angle = pi*ring/bands
            profile.append((z-rz*cos(angle), rx*sin(angle)))
        profile.append((z+rz, 0))
        self.lathe(part, color, x, d, profile, sides, ry/rx)

    def packets(self):
        for (part, color), (vertices, faces) in self.parts.items():
            assert len(vertices) < 30_000
            assert all(.15999 <= d <= .40001 for _, d, _ in vertices)
            world = [(round(self.x + self.u*t + self.v*d, 5),
                      round(self.y + self.v*t - self.u*d, 5),
                      round(BASE + z, 5)) for t, d, z in vertices]
            name = f"Haughwout | {self.street} {self.number:02} | {part}"
            yield [name, color, world, faces]


def plush(bay, x, z, s, color, detail, kind):
    """Original rabbit, bear and cat plush shapes with sewn facial details."""
    part, d = "Soft toys", .251
    oval = bay.oval
    oval(part, color, x, d, z+.37*s, .34*s, .061, .37*s, 10, 5)
    oval(part, detail, x, d+.042, z+.34*s, .23*s, .027, .25*s)
    oval(part, color, x, d, z+.88*s, .43*s, .072, .36*s, 12, 6)
    for sign in (-1, 1):
        ear_height = (.27, .155, .125)[kind]
        ear_x = x + sign*.29*s
        oval(part, color, ear_x, d-.008, z+1.13*s, .142*s, .04, ear_height*s)
        oval(part, detail, ear_x, d+.025, z+1.15*s, .079*s, .014, ear_height*.66*s, 8, 4)
        oval(part, color, x+sign*.322*s, d, z+.42*s, .146*s, .052, .196*s)
        oval(part, detail, x+sign*.23*s, d+.029, z+.135*s, .172*s, .055, .135*s)
        oval(part, BLACK, x+sign*.149*s, d+.069, z+.94*s, .029*s, .008, .032*s, 8, 4)
        oval(part, WHITE, x+sign*.149*s-.007*s, d+.077, z+.95*s, .011*s, .003, .011*s, 8, 4)
        oval(part, "#d78c92", x+sign*.248*s, d+.056, z+.84*s, .052*s, .007, .024*s, 8, 4)
    oval(part, detail, x, d+.070, z+.813*s, .101*s, .021, .058*s)
    oval(part, BLACK, x, d+.088, z+.836*s, .035*s, .008, .021*s, 8, 4)
    bay.box("Swing tags", WHITE, x+.36*s, x+.46*s, z+.41*s, z+.56*s, .297, .304)


def bottle(bay, x, z, height, radius, color, kind):
    part, d = "Bottles and jars", .247
    cap = z + height*.87
    bay.lathe(part, color, x, d, [(z, 0), (z, radius*.82), (z+.014, radius),
                                 (cap-.028, radius), (cap-.010, radius*.77),
                                 (cap, radius*.57), (cap, 0)], 16, .72)
    r = radius*(.62 if kind else .79)
    bay.lathe(part, WHITE if kind else band(color, .73), x, d,
              [(cap+.001, 0), (cap+.001, r), (z+height-.004, r),
               (z+height, r*.88), (z+height, 0)], 16, .72)
    front = d + radius*.73
    bay.panel("Packaging labels", WHITE, x-radius*.62, x+radius*.62,
              z+height*.24, z+height*.56, front)
    bay.panel("Packaging labels", band(color, .63), x-radius*.37, x+radius*.37,
              z+height*.39, z+height*.43, front+.0015)


def carton(bay, x, z, width, height, color, accent):
    l, r = x-width/2, x+width/2
    bay.box("Collectible cartons", band(color, .72), l, r, z, z+height, .191, .293)
    bay.panel("Collectible cartons", color, l+.004, r-.004, z+.004, z+height-.005, .294)
    bay.panel("Folded carton lids", band(color, 1.1), l+.006, r-.006,
              z+height-.028, z+height-.013, .295)
    bay.oval("Embossed carton badges", accent, x, .296, z+.55*height,
             width*.30, .0035, height*.22, 12, 6)
    bay.panel("Packaging labels", WHITE, x-width*.29, x+width*.18,
              z+.13*height, z+.17*height, .296)


def fitout(bay, left, right, mode, palette, rng):
    finish = palette[1]
    middle = (left + right)/2
    low, head = .56, GROUND_HEAD-.87
    bay.panel("Warm rear display wall", "#c8b5a3", left, right, low, head, REAR)
    for i in range(6):
        z0 = low + i*(head-low)/6
        bay.panel("Backlit wall panels", band(finish, 1.05-.053*i),
                  left+.038, right-.038, z0+.009, z0+(head-low)/6-.009, .166)
    for x in (left, right-.035):
        bay.box("Display reveals", "#aaa295", x, x+.035, low, head, .162, .366)
        bay.box("Glazing jambs", METAL, x, x+.035, low, head, .364, GLAZING)
        bay.panel("Glazing edge catches", "#9a9b93", x+.009, x+.013, low, head, .381)
    bay.box("Terrazzo sill", "#b5aaa1", left, right, low-.035, low+.025, .164, .361)
    bay.box("Black glazing top rail", METAL, left, right, head-.035, head, .361, GLAZING)
    bay.box("Glass transom rail", METAL, left, right, 2.616, 2.658, .366, GLAZING)
    bay.panel("Glazing gasket", "#656764", middle-.011, middle+.011, low+.025, head-.038, GLAZING)
    bay.panel("Glazing edge catches", "#818783", left+.039, left+.043, low+.10, 2.60, GLAZING)
    bay.panel("Glazing edge catches", "#777e7e", right-.044, right-.041, 2.66, head-.1, GLAZING)
    bay.box("Display canopy", WHITE, left+.038, right-.038, head-.21, head-.08, .169, .344)
    bay.box("Light box diffuser", LED, left+.08, right-.08, head-.20, head-.132, .344, .349)
    bay.box("Crimson fixture header", RED, left+.067, right-.067, head-.35, head-.26, .171, .216)
    for i in range(3):
        x = left + (i+.5)*(right-left)/3
        z = head-.385
        bay.lathe("Track spot housings", BLACK, x, .288,
                  [(z, 0), (z, .044), (z+.05, .044), (z+.067, .032), (z+.067, 0)], 16)
        bay.lathe("Track spot lenses", LED, x, .288,
                  [(z-.005, 0), (z-.005, .034), (z-.001, .034), (z-.001, 0)], 16)
    levels = (.72, 1.29, 1.87, 2.43, 3.03, 3.56)
    if mode == 3:
        bay.box("Feature podium deck", WHITE, left+.052, right-.052, .677, .73, .173, .345)
        bay.box("Feature pedestal", band(palette[0], .80), middle-.33, middle+.33,
                .73, 1.12, .179, .335)
        bay.box("Feature pedestal top", palette[0], middle-.35, middle+.35,
                1.10, 1.15, .173, .344)
        plush(bay, middle, 1.15, .72, palette[0], "#f5deca", 0)
        for direction in (-1, 1):
            x = middle+direction*.49
            carton(bay, x, .73, .19, .22, palette[2], palette[1])
            carton(bay, x, .95, .16, .19, palette[1], palette[0])
    for row, z in enumerate(levels):
        if mode == 3 and row in (0, 1, 2):
            continue
        bay.box("Powder-coated shelves", WHITE, left+.049, right-.049, z-.043, z, .171, .348)
        bay.box("Shelf light strips", LED, left+.071, right-.071, z-.045, z-.034, .308, .340)
        for x in (left+.093, right-.093):
            bay.box("Shelf brackets", "#938e88", x-.021, x+.021, z-.10, z-.043, .172, .261)
        soft_toys = right-left > 1 and (row in (1, 3, 4) if mode == 0 else row == 1+mode)
        count = max(1, min(6, int((right-left-.16)/(.39 if soft_toys else .23))))
        width = (right-left-.16)/count
        for col in range(count):
            x = left+.08+(col+.5)*width
            hue = palette[(col+(row//2)+rng.randrange(2))%len(palette)]
            if soft_toys:
                scale = min(width*.80, .305 if row < 4 else .28)*rng.uniform(.86, 1)
                plush(bay, x, z, scale, hue, "#f5deca", (row+col+mode)%3)
            elif mode == 1 or row == 5:
                carton(bay, x, z, width*rng.uniform(.63, .81),
                       rng.uniform(.15, .255), hue, palette[(col+1)%4])
            else:
                bottle(bay, x, z, rng.uniform(.165, .25), min(.085, width*.37), hue, col%2)
            bay.panel("Ticket rail cards", "#fdf4df", x-.028, x+.028, z-.026, z-.008, .349)
            bay.panel("Ticket rail type", "#81726d", x-.016, x+.014, z-.020, z-.017, .351)


def entry(bay, left, right, palette, rng):
    mid = (left+right)/2
    # Leave the existing central glass and handles exposed.
    for a, b in ((left, mid-.36), (mid+.36, right)):
        fitout(bay, a, b, 1, palette, rng)
    for x in (mid-.353, mid+.353):
        bay.box("Entrance door stops", METAL, x-.016, x+.016, .035, 2.645, .255, GLAZING)
    bay.box("Entrance transom", METAL, mid-.352, mid+.352, 2.614, 2.658, .19, GLAZING)
    bay.box("Entrance threshold", "#a29a8d", mid-.352, mid+.352, .008, .035, .163, .378)
    bay.panel("Entrance clerestory backing", "#cbb9a5", mid-.35, mid+.35,
              2.665, GROUND_HEAD-.89, REAR)
    bay.panel("Entrance ceiling light", LED, mid-.284, mid+.284,
              3.40, 3.46, .317)


def main():
    target = Path(__file__).with_name("atelier.jsonl")
    temp = target.with_suffix(".jsonl.tmp")
    with temp.open("w", encoding="utf-8") as output:
        for run_index, run in enumerate(RUNS):
            street, _, _, _, _, width, count, door = run
            step = width/count
            objects = triangles = 0
            for i in range(count):
                bay = Bay(run, i+1)
                left, right = i*step+.393, (i+1)*step-.205
                palette = PALETTES[(i+2*run_index)%len(PALETTES)]
                rng = Random(48800+100*run_index+i)
                if i+1 == door:
                    entry(bay, left, right, palette, rng)
                else:
                    mode = 3 if i in (1, 6) else (0, 1, 2, 0, 2, 1, 0)[(i+2*run_index)%7]
                    fitout(bay, left, right, mode, palette, rng)
                for packet in bay.packets():
                    output.write(json.dumps(packet, separators=(",", ":"))+"\n")
                    objects += 1
                    triangles += len(packet[3])
            print(f"{street}: {count} bays, {objects:,} objects, {triangles:,} triangles")
    temp.replace(target)


if __name__ == "__main__":
    main()
