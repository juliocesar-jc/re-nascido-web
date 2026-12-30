"""The finale of the home page: the blue gate of the station, rebuilt, in front of what is left of the building.

  python gate.py textures                            the drawings and surfaces only this set uses
  python gate.py photo <name> <w> <h> <spp> [state] [view]      OPEN=<degrees> opens the doors, FOG=0 and RAIN=0 take the weather off
  python gate.py bake <light map size> <spp>     then     python gate.py pack
  OPEN=70 python gate.py still <name> <w> <h> <spp> <view>      photo of the open door with the finishing of the site -> public/scene/<name>.webp

Old: the building, the portico, the street. New: the doors, their frame, the fanlight, the stone around them, the lanterns and the sign.
States: storm = moon and rain sky. lamps = lanterns, sign, porch, and the hall behind the doors.
"""
import math
import random
import sys

import kit
from kit import (NODES, T, V, Matrix, Vector, bmesh, bpy, box, cable, cloth, cornice, emit, lathe, light, moulding, np, os, part, prism, quad, rock, rubble, tube, world)

PI = math.pi
PY, RISE, RUN, N = .9, .15, .37, 6          # porch floor, and the six steps down to the street
PZ = 3.35                                   # front edge of the porch
DW, DH = 1.36, 3.34                         # one leaf
SPRING = PY + DH + .2                       # where the fanlight starts
ENT = 7.05                                  # underside of the entablature
EX, EZ = 5.0, 3.12                          # half width and front of the entablature
COLS = ((-4.2, 1), (-2.95, 1), (2.95, 1), (4.2, 0))
SPILL = (0, 4.6, -1.25)                      # the light that comes out over the steps
OPEN = math.radians(float(os.environ.get('OPEN', '0')))
WARM, MOON, LAMPS = [], [], []
old, trim, new, blue = 'stone', 'gateold', 'gatenew', 'gatepaint'

kit.MATS |= {
    'gatepaint': ('gatepaint', 1.6, None, None, 0), 'gatenew': ('gatenew', 2.4, None, None, 0), 'gateold': ('gateold', 2.4, None, None, 0), 'gatepave': ('gatepave', 4.0, None, None, 0), 'gatestep': ('gatestep', 2.4, None, None, 0),
    'gatebadge': ('gatebadge', 0, None, None, 0), 'warm': 'emit', 'window': 'emit', 'hall': 'emit', 'void': 'emit',
}
CLEAN, WET = ('gatepaint', 'gatenew', 'gatebadge', 'tile'), ('stone', 'gateold', 'gatepave', 'gatestep')


# ---------------------------------------------------------------- shapes this set needs
def panel(g, mat, m, x0, x1, y0, y1, prof):
    """Moulded panel facing +z: rectangles one inside the other, prof = [(inset, z)], the last one closed."""
    v = [(x, y, z) for i, z in prof for x, y in ((x0 + i, y0 + i), (x1 - i, y0 + i), (x1 - i, y1 - i), (x0 + i, y1 - i))]
    f = [(k * 4 + i, k * 4 + (i + 1) % 4, k * 4 + 4 + (i + 1) % 4, k * 4 + 4 + i) for k in range(len(prof) - 1) for i in range(4)]
    part(g, mat).add(v, f + [tuple(len(v) - 4 + i for i in range(4))], m)


def wall(mat, m, x0, x1, y0, y1, holes=(), top=None, step=1.2, g='shell'):
    """Wall in the plane of m, facing +z, with arched or square openings. holes = [(centre, half width, sill, spring, arched)]"""
    xs = {x0, x1} | {x0 + (x1 - x0) * i / max(1, round((x1 - x0) / step)) for i in range(max(1, round((x1 - x0) / step)))}
    for c, h, a, b, arch in holes: xs |= {c + h * math.cos(PI * k / 14) for k in range(15)} if arch else {c - h, c + h}
    xs = sorted(xs); xs = [x for i, x in enumerate(xs) if x0 - 1e-6 <= x <= x1 + 1e-6 and (i == 0 or x - xs[i - 1] > 1e-4)]
    for a, b in zip(xs, xs[1:]):
        runs, lo = [], (y0, y0)
        for c, h, s, sp, arch in sorted([q for q in holes if q[0] - q[1] < (a + b) / 2 < q[0] + q[1]], key=lambda q: q[2]):
            runs.append((lo, (s, s))); up = lambda x: sp + (math.sqrt(max(0, h * h - (x - c) ** 2)) if arch else 0); lo = (up(a), up(b))
        runs.append((lo, (top(a), top(b)) if top else (y1, y1)))
        for (p, q), (r, s) in runs:
            if r - p > .01 or s - q > .01: quad(g, mat, (a, p, 0), (b, q, 0), (b, max(s, q), 0), (a, max(r, p), 0), 1, max(1, round((r - p) / step)), m)


def reveal(mat, m, c, h, s, sp, arch, d, g='obj', sill=True):
    """Thickness of an opening of `wall`, going back by d."""
    n = 14; p = [(c - h, s)] + ([(c - h * math.cos(PI * k / n), sp + h * math.sin(PI * k / n)) for k in range(n + 1)] if arch else [(c - h, sp), (c + h, sp)]) + [(c + h, s)]
    if sill: p.append(p[0])
    for a, b in zip(p, p[1:]): quad(g, mat, (a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], -d), (a[0], a[1], -d), max(1, round(math.dist(a, b) / .8)), 1, m)


def voussoirs(mat, m, cx, cy, r0, r1, n, z0, z1, g='obj', gap=.006, a0=0, a1=PI, b=.012, skip=()):
    """Arch of cut stones, each with its own chamfer, facing +z."""
    for i in range(n):
        if i in skip: continue
        s, e = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        def ring(o, z):
            k = 3; S, E, R0, R1 = s + (gap + o) / r1, e - (gap + o) / r1, r0 + o, r1 - o
            return [(cx + R1 * math.cos(S + (E - S) * j / k), cy + R1 * math.sin(S + (E - S) * j / k), z) for j in range(k + 1)] + [(cx + R0 * math.cos(E - (E - S) * j / k), cy + R0 * math.sin(E - (E - S) * j / k), z) for j in range(k + 1)]
        q = [ring(0, z0), ring(0, z1 - b), ring(b, z1)]; c = len(q[0]); v = [p for r in q for p in r]
        f = [(j * c + i_, j * c + (i_ + 1) % c, j * c + c + (i_ + 1) % c, j * c + c + i_) for j in (0, 1) for i_ in range(c)] + [tuple(range(c - 1, -1, -1))]
        t = 2 * c; f += [(t + j, t + j + 1, t + c - 2 - j, t + c - 1 - j) for j in range(3)]
        part(g, mat).add(v, kit.outward(v, f), m)


def ashlar(mat, m, x0, x1, y0, y1, rows, seed, w=.95, z=.05, b=.02, g='obj', miss=0.0):
    """Rusticated blocks standing out of a wall."""
    r = random.Random(seed); h = (y1 - y0) / rows
    for j in range(rows):
        x = x0
        while x < x1 - .02:
            e = min(x1, x + w * r.uniform(.7, 1.25));
            if x1 - e < w * .35: e = x1
            if r.random() >= miss:
                o = r.uniform(-.012, .012); panel(g, mat, m, x + .008, e - .008, y0 + j * h + .008, y0 + (j + 1) * h - .008, [(0, 0), (0, z - b + o), (b, z + o)])
            x = e


def letters(mats, s, size, depth, m, grow=.0, space=1.0, cap=True, font='SairaSemiCondensed'):
    """Like kit.text, with a weight that can grow and its letters set apart."""
    g, mat = mats; cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.extrude = depth / 2; cu.offset = grow; cu.space_character = space
    cu.align_x, cu.align_y, cu.resolution_u = 'CENTER', 'CENTER', 2; cu.font = bpy.data.fonts.load(f'{kit.HERE}/fonts/{font}.ttf', check_existing=True)
    o = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    part(g, mat).add([tuple(p.co) for p in me.vertices], [tuple(p.vertices) for p in me.polygons], m)
    xs = [p.co.x for p in me.vertices]; bpy.data.meshes.remove(me)
    return min(xs), max(xs)


def crest_at(m, r):
    """Badge of the project: enamel plate, turned brass rim, and the star in relief."""
    n = 48; v = [(0, 0, .03)] + [(r * .93 * math.cos(2 * PI * i / n), r * .93 * math.sin(2 * PI * i / n), .03) for i in range(n)]
    part('obj', 'gatebadge').add(v, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], m, [(p[0] / r / .93 * .5 + .5, p[1] / r / .93 * .5 + .5) for p in v])
    lathe('obj', 'brass', [(r * .9, .028), (r * .92, .045), (r * .955, .058), (r * .985, .05), (r, .03), (r, -.03)], 56, m @ T(rx=PI / 2), False)
    lathe('obj', 'brass', [(r * .62, .028), (r * .635, .04), (r * .65, .04), (r * .665, .028)], 56, m @ T(rx=PI / 2), False)
    for R0, R1, z, k in ((.56, .2, .075, 0), (.36, .17, .062, PI / 8)):   # two stars, folded like cut metal
        p = [((R0 if i % 2 == 0 else R1) * r * math.sin(k + PI * i / 8), (R0 if i % 2 == 0 else R1) * r * math.cos(k + PI * i / 8), .03) for i in range(16)]
        part('obj', 'gold').add([(0, 0, z)] + p, [(0, (i + 1) % 16 + 1, i + 1) for i in range(16)], m)
    lathe('obj', 'gatepaint', [(r * .17, .06), (r * .17, .085), (r * .15, .092), (0, .095)], 28, m @ T(rx=PI / 2), False)
    lathe('obj', 'brass', [(r * .165, .08), (r * .18, .095), (r * .2, .08), (r * .2, .05)], 28, m @ T(rx=PI / 2), False)


# ---------------------------------------------------------------- the gate: everything here is new
def leaf(s):
    """One door leaf. s = -1 left, 1 right. It hangs from its outer edge."""
    name = 'leafL' if s < 0 else 'leafR'; g = f'obj@{name}'
    NODES[name] = [s * DW, PY, -.16]
    m = T(s * DW, PY + .012, -.16, ry=s * OPEN); w, h = DW - .006, DH - .02
    X = lambda a: -s * a                                            # a = distance from the hinge
    def bx(mat, a, b, y0, y1, z0, z1, ch=.008): box(g, mat, X(a), X(b), y0, y1, z0, z1, m, ch)
    def pan(mat, a, b, y0, y1, prof, back=False):
        x0, x1 = sorted((X(a), X(b))); panel(g, mat, m @ T(ry=PI) if back else m, *((-x1, -x0) if back else (x0, x1)), y0, y1, prof)
    st, z = .17, .036
    bx(blue, .004, st, 0, h, -z, z); bx(blue, w - st + .02, w - .002, 0, h, -z, z)                                   # stiles
    rails_ = ((0, .34), (1.12, 1.32), (2.02, 2.18), (h - .17, h))
    for a, b in rails_: bx(blue, st, w - st + .02, a, b, -z, z, .004)
    for a, b in ((.34, 1.12), (1.32, 2.02)):                                                                       # raised and fielded panels, both sides
        for back in (False, True):
            pan(blue, st, w - st + .02, a, b, [(0, z), (.012, z + .016), (.03, z + .02), (.046, z + .008), (.052, z - .014), (.075, z - .016), (.135, z + .004), (.14, z + .01)], back)
            x0, x1 = st + .235, w - st - .215; pan(blue, x0, x1, a + .235, b - .235, [(0, z + .009), (.008, z + .018), (.018, z + .018), (.026, z + .008)], back)
    # the window: six panes with bevelled edges, warm light behind
    a, b, y0, y1 = st, w - st + .02, 2.18, h - .17
    for q in (a, b - .035): bx(blue, q, q + .035, y0, y1, -z - .012, z + .014, .01)
    for q in (y0, y1 - .035): bx(blue, a, b, q, q + .035, -z - .012, z + .014, .01)
    pw, ph = (b - a - .07) / 2, (y1 - y0 - .07) / 3
    for i in range(1, 2): bx('brass', a + .035 + pw * i - .011, a + .035 + pw * i + .011, y0 + .03, y1 - .03, -.02, .03, .007)
    for j in range(1, 3): bx('brass', a + .03, b - .03, y0 + .035 + ph * j - .011, y0 + .035 + ph * j + .011, -.018, .027, .007)
    for i in range(2):
        for j in range(3):
            u0, u1, t0, t1 = a + .045 + pw * i, a + .025 + pw * (i + 1), y0 + .045 + ph * j, y0 + .025 + ph * (j + 1)
            pan('warm', u0, u1, t0, t1, [(0, .001), (.03, .012)])
    # brass: kick plate, studs, hinges, pull, lock
    pan('brass', .05, w - .045, .04, .29, [(0, z), (0, z + .004), (.004, z + .006)])
    pan('brass', .05, w - .045, .04, .29, [(0, z), (0, z + .004), (.004, z + .006)], True)
    def stud(a, y, r=.017):
        lathe(g, 'brass', [(r * 1.25, 0), (r, .005), (r * .7, .012), (0, .016)], 8, m @ T(X(a), y, z) @ T(rx=PI / 2), False)
    for y in (.065, .265):
        for k in range(8): stud(.08 + (w - .155) * k / 7, y, .008)
    for y in (1.22, 2.1):
        for k in range(7): stud(st + .06 + (w - 2 * st - .1) * k / 6, y)
    for k in range(13): stud(.085, .42 + k * .225, .014)
    for y in (.46, 1.22, 2.1, 2.92):                                                                                # hinges: barrel and strap
        lathe(g, 'brass', [(.0, -.1), (.012, -.095), (.021, -.085), (.021, -.03), (.024, -.028), (.024, .028), (.021, .03), (.021, .085), (.012, .095), (0, .1)], 12, m @ T(0, y, z + .012), False)
        bx('brass', .015, .14, y - .05, y + .05, z, z + .008, .003)
    if s < 0: bx('brass', w - .03, w + .02, .02, h - .02, z, z + .014, .005)                                        # strip that covers the joint
    k = w - .085                                                                                                    # pull handle on its plate
    pan('brass', k - .045, k + .045, .92, 1.78, [(0, z), (0, z + .006), (.012, z + .014), (.018, z + .012)])
    grip = [(X(k), 1.0, z + .01), (X(k), 1.005, z + .055), (X(k), 1.05, z + .085), (X(k), 1.35, z + .092), (X(k), 1.65, z + .085), (X(k), 1.695, z + .055), (X(k), 1.7, z + .01)]
    tube(g, 'brass', grip, .0135, 10, m)
    for y in (1.0, 1.7): lathe(g, 'brass', [(.032, 0), (.034, .006), (.024, .014), (.018, .03)], 16, m @ T(X(k), y, z + .012) @ T(rx=PI / 2), False)
    for y in (1.13, 1.57): lathe(g, 'brass', [(.0135, -.02), (.021, -.012), (.0225, 0), (.021, .012), (.0135, .02)], 14, m @ T(X(k), y, z + .089), False)
    lathe(g, 'brass', [(.026, 0), (.028, .004), (.02, .01), (.008, .01), (.008, .002)], 18, m @ T(X(k), .83, z) @ T(rx=PI / 2), False)
    tube(g, 'brass', [(X(k), 1.0, -z), (X(k), 1.02, -z - .07), (X(k), 1.68, -z - .07), (X(k), 1.7, -z)], .012, 8, m)


def gate():
    for s in (-1, 1): leaf(s)
    # frame of dark metal, with a bright bead, and the transom
    for s in (-1, 1):
        box('obj', 'iron', s * DW, s * (DW + .11), PY, SPRING, -.26, -.06, None, .012); box('obj', 'brass', s * (DW + .012), s * (DW + .03), PY + .02, SPRING - .14, -.062, -.048, None, .005)
        box('obj', 'iron', s * (DW + .05), s * (DW + .11), PY, SPRING, -.07, -.02, None, .012)
    box('obj', 'iron', -DW - .11, DW + .11, SPRING - .17, SPRING, -.26, -.03, None, .014); box('obj', 'iron', -DW - .11, DW + .11, SPRING - .05, SPRING + .02, -.27, .015, None, .014)
    box('obj', 'brass', -DW - .04, DW + .04, SPRING - .115, SPRING - .1, -.032, -.018, None, .004)
    for k in range(23): lathe('obj', 'brass', [(.011, 0), (.009, .008), (0, .012)], 8, T(-DW + 2 * DW * k / 22, SPRING - .143, -.03) @ T(rx=PI / 2), False)
    box('obj', 'brass', -DW, DW, PY - .002, PY + .012, -.27, -.05, None, .005)                                        # threshold
    # fanlight: rays from the badge to the arch, two rings, warm glass
    n, R0, c = 28, DW, SPRING + .02
    P = lambda r, a: (r * math.cos(a), c + r * math.sin(a))
    v = [(*P(r, PI * i / n), -.17) for r in (.02, DW * .5, DW + .03) for i in range(n + 1)]
    part('obj', 'warm').add(v, [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in (0, 1) for i in range(n)])
    lathe('obj', 'iron', [(DW, -.26), (DW, -.05), (DW + .015, -.035), (DW + .05, -.03), (DW + .06, -.02), (DW + .11, -.02), (DW + .11, -.26)], 40, T(0, c - .02, 0) @ T(rx=PI / 2), False, PI / 2, PI * 1.5)
    lathe('obj', 'brass', [(DW - .012, -.12), (DW - .012, -.1), (DW + .004, -.1)], 40, T(0, c - .02, 0) @ T(rx=PI / 2), False, PI / 2, PI * 1.5)
    for k in range(1, 10):
        a = PI * k / 10; box('obj', 'iron', .4, DW + .01, -.013, .013, -.2, -.1, T(0, c, 0, rz=a), .006); box('obj', 'brass', .46, DW - .01, -.0045, .0045, -.101, -.094, T(0, c, 0, rz=a), .002)
    for r in (.93,): lathe('obj', 'iron', [(r - .013, -.2), (r - .013, -.1), (r + .013, -.1), (r + .013, -.2)], 40, T(0, c, 0) @ T(rx=PI / 2), False, PI / 2, PI * 1.5)
    for k in range(10):                                                                                             # small arches between the rays
        a0, a1 = PI * k / 10 + .03, PI * (k + 1) / 10 - .03; mid = (a0 + a1) / 2
        tube('obj', 'brass', [(*P(.95 + (DW - .14 - .95) * (1 - abs(2 * t - 1) ** 2.4), a0 + (a1 - a0) * t), -.105) for t in np.linspace(0, 1, 11)], .0075, 5)
    lathe('obj', 'iron', [(.0, -.09), (.47, -.09), (.47, -.2)], 40, T(0, c + .3, 0) @ T(rx=PI / 2), False)
    crest_at(T(0, c + .3, -.07), .46)

    # new stone around it: plinths, jambs with a recessed panel, imposts, archivolt with a carved bead, keystone
    r0, r1 = DW + .11, DW + .62
    for s in (-1, 1):
        box('obj', new, s * r0, s * (r1 + .05), PY, PY + .34, -.3, .16, None, .02); box('obj', new, s * r0, s * (r1 + .02), PY + .34, PY + .42, -.3, .125, None, .03)
        y = PY + .42; k = 5; H = (SPRING - .3 - y) / k
        for i in range(k): box('obj', new, s * r0, s * r1, y + i * H + .004, y + (i + 1) * H - .004, -.3, .08, None, .014)
        x0, x1 = sorted((s * (r0 + .1), s * (r1 - .1))); panel('obj', new, T(z=.08), x0, x1, y + .12, SPRING - .42, [(0, 0), (.0, .012), (.02, .02), (.035, .004), (.035, -.0)][:4] + [(.05, .001)])
        for o, a, b in ((.03, .3, .24), (.06, .24, .14), (.1, .14, .05), (.08, .05, .0)): box('obj', new, s * (r0 - .0), s * (r1 + o), SPRING - a, SPRING - b, -.3, .08 + o, None, .014)
    voussoirs(new, T(), 0, SPRING, r0, r1 - .12, 13, -.3, .08, b=.014); voussoirs(new, T(), 0, SPRING, r1 - .115, r1 + .03, 13, -.3, .125, b=.02)
    for i in range(46):
        a = PI * (i + .5) / 46; lathe('obj', new, [(.021, 0), (.017, .012), (0, .02)], 7, T((r1 - .165) * math.cos(a), SPRING + (r1 - .165) * math.sin(a), .078) @ T(rx=PI / 2), False)
    prof = [(SPRING + r0 - .03, .19, .16), (SPRING + r1 + .2, .29, .26)]
    v = [(sx * w, y, z) for y, w, d in prof for z in (-.3, d) for sx in (-1, 1)]; part('obj', new).add(v, kit.outward(v, [(0, 1, 3, 2), (4, 6, 7, 5), (2, 3, 7, 6), (0, 4, 5, 1), (0, 2, 6, 4), (1, 5, 7, 3)]))
    y0, y1 = SPRING + r0 + .04, SPRING + r1 + .13; tl = math.atan2(.1, y1 - y0)
    panel('obj', new, T(0, y0, .176, rx=tl), -.13, .13, 0, y1 - y0, [(0, 0), (0, .02), (.02, .026), (.035, .01), (.05, .012)])
    box('obj', new, -.34, .34, SPRING + r1 + .2, SPRING + r1 + .27, -.3, .31, None, .02)

    # narrow blue panels beside it, each with its lamp
    for s in (-1, 1):
        a, b = r1 + .1, r1 + .66; x0, x1 = sorted((s * a, s * b)); top = SPRING - .02
        box('obj', 'iron', x0 - .03, x1 + .03, PY, top + .04, -.1, .008, None, .008)
        for y0, y1 in ((PY + .06, PY + .86), (PY + .92, top - .02)):
            panel('obj', blue, T(z=.015), x0 + .02, x1 - .02, y0, y1, [(0, 0), (0, .014), (.014, .024), (.032, .026), (.046, .012), (.05, -.004), (.075, -.004), (.13, .012), (.135, .018)])
            for px in (x0 + .045, x1 - .045):
                for py in (y0 + .03, y1 - .03): lathe('obj', 'brass', [(.012, 0), (.009, .007), (0, .01)], 8, T(px, py, .041) @ T(rx=PI / 2), False)
        box('obj', new, x0 - .06, x1 + .06, top + .04, top + .2, -.1, .1, None, .025); box('obj', new, x0 - .06, x1 + .06, PY, PY + .05, -.1, .06, None, .012)
        torch(T((x0 + x1) / 2, PY + 2.2, .04), 1.0)


def torch(m, s, e=58):
    """Wall lamp: brass back plate and arm, glass cylinder in a cage."""
    m = m @ T(s=s)
    panel('obj', 'brass', m, -.055, .055, -.24, .2, [(0, 0), (0, .01), (.012, .018), (.02, .014)])
    tube('obj', 'brass', [(0, -.16, .01), (0, -.2, .07), (0, -.17, .14), (0, -.08, .165)], .012, 8, m); tube('obj', 'brass', [(0, .1, .01), (0, .08, .08), (0, .0, .1)], .007, 6, m)
    q = m @ T(0, -.08, .165)
    lathe('obj', 'brass', [(.0, -.05), (.012, -.045), (.02, -.03), (.014, -.015), (.05, 0), (.075, .01), (.078, .03), (.066, .035)], 18, q, False)
    lathe('light', 'lamp', [(.058, .03), (.062, .08), (.062, .27), (.05, .3)], 18, q, False)
    lathe('obj', 'brass', [(.07, .29), (.082, .3), (.08, .315), (.05, .34), (.03, .375), (.034, .385), (.012, .4), (.016, .42), (0, .44)], 18, q, False)
    for k in range(6): a = PI * k / 3; tube('obj', 'brass', [(.072 * math.cos(a), .02, .072 * math.sin(a)), (.074 * math.cos(a), .3, .074 * math.sin(a))], .0036, 5, q)
    lathe('obj', 'brass', [(.071, .15), (.077, .155), (.071, .16)], 18, q, False)
    LAMPS.append((tuple(q @ Vector((0, .17, .12))), e, .06))


# ---------------------------------------------------------------- the portico: old, still standing
def fluted(m, r0, r1, y0, y1, mat, n=20, broken=None):
    v, f, rows = [], [], 6; k = n * 3
    for j in range(rows + 1):
        t = j / rows; r = r0 + (r1 - r0) * (t ** 1.6)
        for i in range(k):
            a = 2 * PI * i / k; q = r * (1 - (.055 if i % 3 == 1 else .055 * .82 if False else 0)); q = r if i % 3 == 0 else r * .945
            a += (.0 if i % 3 == 0 else (.012 if i % 3 == 1 else -.012) * -1)
            y = y0 + (y1 - y0) * t
            if broken and j == rows: y += broken * math.sin(a * 2 + 1) + broken * .6 * math.sin(a * 5)
            v.append((q * math.sin(a), y, q * math.cos(a)))
        if j == rows: break
        f += [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for i in range(k)]
    if broken:
        v.append((.03, y1 - .1, .02)); c = len(v) - 1; f += [(rows * k + i, rows * k + (i + 1) % k, c) for i in range(k)]
    part('obj', mat).add(v, f, m)


def capital(m, mat, r):
    """Ionic: egg and dart ring, two pairs of scrolls, cushion and abacus."""
    lathe('obj', mat, [(r, 0), (r + .02, .012), (r + .02, .03), (r, .04), (r, .07), (r + .05, .1), (r + .07, .14), (r + .03, .16)], 24, m, False)
    for i in range(9): a = -PI / 2 + PI * i / 8; lathe('obj', mat, [(.02, -.03), (.027, 0), (.015, .03), (0, .04)], 6, m @ T((r + .055) * math.sin(a), .1, (r + .055) * math.cos(a)), False)
    w = r + .13
    box('obj', mat, -w + .02, w - .02, .13, .235, -r - .035, r + .035, m, .025)
    for s in (-1, 1):
        for z in (1,):
            q = m @ T(s * w, .1, z * (r + .035)); a = np.linspace(0, 2 * PI * 2.1, 30)
            tube('obj', mat, [(-s * math.cos(t + PI / 2) * (.13 * (1 - t / (2 * PI * 2.1)) ** .8 + .018), math.sin(t + PI / 2) * (.13 * (1 - t / (2 * PI * 2.1)) ** .8 + .018), .01 * z) for t in a], .021, 5, q, .009)
            lathe('obj', mat, [(0, -.03), (.12, -.03), (.12, .0), (.05, .006), (.03, .02), (0, .026)], 16, q @ T(rx=PI / 2), False)
        lathe('obj', mat, [(.125, -r), (.095, -r * .5), (.082, 0), (.095, r * .5), (.125, r)], 18, m @ T(s * w, .1, 0) @ T(rx=PI / 2), False)
    box('obj', mat, -w - .05, w + .05, .235, .275, -r - .09, r + .09, m, .014); box('obj', mat, -w - .08, w + .08, .275, .33, -r - .12, r + .12, m, .02)


def column(x, z, whole):
    m = T(x, PY, z); r = .33
    box('obj', trim, -.5, .5, 0, .12, -.5, .5, m, .02); box('obj', trim, -.45, .45, .12, .2, -.45, .45, m, .03); box('obj', trim, -.4, .4, .2, .74, -.4, .4, m, .015)
    for k in range(4): panel('obj', trim, m @ T(ry=k * PI / 2) @ T(z=.4), -.3, .3, .29, .66, [(0, 0), (0, .012), (.02, .02), (.035, .003), (.045, .003)])
    box('obj', trim, -.44, .44, .74, .8, -.44, .44, m, .02); box('obj', trim, -.49, .49, .8, .87, -.49, .49, m, .02)
    lathe('obj', trim, [(.46, .87), (.46, .93), (.42, .95), (.4, .97), (.385, 1.0), (.4, 1.03), (.41, 1.06), (.4, 1.09), (r + .015, 1.11), (r, 1.15)], 36, m, False)
    if not whole: return fluted(m, r, r * .985, 1.15, 2.35, trim, broken=.16)
    fluted(m, r, r * .86, 1.15, ENT - PY - .33, trim); capital(m @ T(0, ENT - PY - .33, 0), trim, r * .86)


def portico():
    for x, ok in COLS: column(x, 2.62, ok)
    for s in (-1, 1): # flat pillars against the wall, behind the columns
        for x in (3.0, 4.25):
            m = T(s * x, PY, .02); box('obj', trim, -.4, .4, 0, .2, 0, .2, m, .02); box('obj', trim, -.33, .33, .2, ENT - PY - .3, 0, .13, m, .02); box('obj', trim, -.38, .38, ENT - PY - .3, ENT - PY - .2, 0, .18, m, .015); box('obj', trim, -.43, .43, ENT - PY - .2, ENT - PY, 0, .23, m, .02)
    # floor of the porch, steps with a worn nosing, and the walls on both sides of them
    quad('shell', 'gatestep', (-EX, PY, PZ), (EX, PY, PZ), (EX, PY, 0), (-EX, PY, 0), 12, 4)
    quad('shell', 'gatestep', (-DW - .2, PY, 0), (DW + .2, PY, 0), (DW + .2, PY, -.5), (-DW - .2, PY, -.5), 4, 1)
    r = random.Random(3)
    for i in range(N):
        y, z = PY - i * RISE, PZ + i * RUN; k = 26; X = [-EX + 2 * EX * j / k for j in range(k + 1)]
        chips = [.012 if r.random() < .8 else r.uniform(.03, .07) for _ in X]
        if i: quad('shell', 'gatestep', (-EX, y, z), (EX, y, z), (EX, y, z - RUN), (-EX, y, z - RUN), 12, 1)
        for j in range(k):   # rounded front edge, chipped here and there
            a, b, c, d = X[j], X[j + 1], chips[j], chips[j + 1]
            quad('obj', 'gatestep', (a, y - c, z + .022), (b, y - d, z + .022), (b, y + .0005, z + .018 - d), (a, y + .0005, z + .018 - c)); quad('obj', 'gatestep', (a, y - .045, z + .022), (b, y - .045, z + .022), (b, y - d, z + .022), (a, y - c, z + .022))
        quad('obj', 'gatestep', (-EX, y - .045, z), (EX, y - .045, z), (EX, y - .045, z + .022), (-EX, y - .045, z + .022)); quad('shell', 'gatestep', (-EX, y - RISE, z), (EX, y - RISE, z), (EX, y, z), (-EX, y, z), 12, 1)
    # entablature: three bands, frieze with grooved tablets, teeth, crown. Its right corner is gone
    cut = 4.05; ln = [(cut, EZ), (-EX, EZ), (-EX, 0)]; y = ENT
    moulding('obj', trim, ln, [(-.75, y), (0, y), (0, y + .15), (.025, y + .155), (.025, y + .3), (.05, y + .305), (.05, y + .43), (.09, y + .46), (.09, y + .5), (.0, y + .51), (.0, y + 1.02), (.05, y + 1.05), (.05, y + 1.1), (.0, y + 1.12)])
    box('obj', trim, -EX + .02, cut, y, y + 1.6, EZ - .8, EZ - .005, None, 0); box('obj', trim, -EX + .02, -EX + .8, y, y + 1.6, 0, EZ - .7)
    crown = cornice(y + 1.24, .36, .46); moulding('obj', trim, [(cut - .35, EZ), (-EX, EZ), (-EX, 0)], [(0, y + 1.1), (.04, y + 1.12), (.04, y + 1.24)] + crown[1:])
    x = -EX + .1
    while x < cut - .5: box('obj', trim, x, x + .09, y + 1.13, y + 1.24, EZ, EZ + .13, None, .008); x += .165
    for i in range(9):   # grooved tablets
        x = -4.62 + i * 1.02
        if x > cut - .3 or abs(x) < 1.9: continue
        for k in (-1, 0, 1): box('obj', trim, x + k * .115 - .045, x + k * .115 + .045, y + .52, y + .98, EZ - .01, EZ + .045, None, .02)
        box('obj', trim, x - .19, x + .19, y + .97, y + 1.03, EZ, EZ + .06, None, .008)
        for k in range(6): lathe('obj', trim, [(.012, .03), (.02, 0), (0, 0)], 6, T(x - .15 + k * .06, y + .42, EZ + .06), False)
    # broken end: blocks at different depths, rods, and the pieces on the floor
    for x0, x1, y0, y1, z1 in ((cut - .02, cut + .35, y, y + .42, EZ), (cut - .02, cut + .16, y + .42, y + .8, EZ - .05), (cut - .4, cut - .05, y + 1.05, y + 1.48, EZ + .1), (cut - .02, cut + .62, y - .0, y + .2, EZ - .25)): box('obj', trim, x0, x1, y0, y1, EZ - .8, z1, T(0, 0, 0), .05)
    for i in range(16): rock('obj', trim, r.uniform(.1, .26), T(cut + r.uniform(-.1, .4), y + r.uniform(.1, 1.3), EZ - r.uniform(0, .7), r.uniform(0, 6), r.uniform(0, 3)), 300 + i)
    for i in range(7): a = (cut + .1, y + r.uniform(.2, 1.3), EZ - r.uniform(.1, .7)); tube('obj', 'rust', [a, (a[0] + r.uniform(.3, .5), a[1] + r.uniform(-.05, .1), a[2]), (a[0] + r.uniform(.6, 1.1), a[1] + r.uniform(-.5, .2), a[2] + r.uniform(-.2, .2))], .012, 5)
    box('obj', trim, cut - .3, EX, y + .1, y + 1.2, 0, EZ - 1.4, None, .05)
    # roof of the porch, seen from above and from below: coffers with a rose, four of them with a lamp
    quad('obj', trim, (-EX, y + 1.6, EZ), (cut, y + 1.6, EZ), (cut, y + 1.6, 0), (-EX, y + 1.6, 0), 8, 3)
    cy = y + .3; nx, nz, x0, z0, W, D = 9, 2, -4.5, .12, 1.0, 1.08
    quad('obj', trim, (x0 - .4, cy + .22, 0), (x0 + 9.4, cy + .22, 0), (x0 + 9.4, cy + .22, EZ - .7), (x0 - .4, cy + .22, EZ - .7), 18, 5)
    for i in range(nx + 1): box('obj', trim, x0 + i * W - .1, x0 + i * W + .1, cy, cy + .24, 0, EZ - .75, None, .02)
    for j in range(nz + 1): box('obj', trim, x0 - .4, x0 + nx * W + .4, cy, cy + .24, z0 + j * D - .1, z0 + j * D + .1, None, .02)
    for i in range(nx):
        for j in range(nz):
            m = T(x0 + (i + .5) * W, cy + .2, z0 + (j + .5) * D, rx=PI / 2)
            panel('obj', trim, m, -.42, .42, -.46, .46, [(0, 0), (.03, .1), (.06, .06), (.09, .06), (.11, .02), (.14, .02)])
            if i in (2, 4, 6) and j == 1:
                lathe('obj', 'brass', [(.17, 0), (.17, .03), (.15, .05), (.13, .05)], 24, m @ T(0, 0, .02) @ T(rx=PI / 2), False); lathe('light', 'lamp', [(.135, .045), (.09, .075), (0, .085)], 20, m @ T(0, 0, .02) @ T(rx=PI / 2), False)
                LAMPS.append(((x0 + (i + .5) * W, cy - .1, z0 + (j + .5) * D), 62, .1))
            else: lathe('obj', trim, [(.15, 0), (.13, .03), (.07, .035), (.05, .06), (0, .07)], 10, m @ T(0, 0, .02) @ T(rx=PI / 2), False)
    sign()
    flags()


def sign():
    """Letters on an iron frame, over the porch."""
    y, z = ENT + 1.6, EZ + .02; c = y + .98
    m = T(-.3, c, z); size = 1.62
    x0, x1 = letters(('light', 'sign'), 'RE:NASCIDO', size, .012, m @ T(0, 0, .105), .022, 1.1)
    letters(('obj', 'iron'), 'RE:NASCIDO', size, .19, m, .042, 1.1)
    for h in (-.62, .62):
        box('obj', 'iron', x0 - .3, x1 + .3, h - .035, h + .035, -.2, -.13, m, .006); box('obj', 'iron', x0 - .3, x1 + .3, h - .035, h - .028, -.2, -.06, m)
    n = 9
    for i in range(n + 1):
        x = x0 - .2 + (x1 - x0 + .4) * i / n; box('obj', 'iron', x - .03, x + .03, -.98, .72, -.2, -.14, m, .006); tube('obj', 'iron', [(x, .55, -.2), (x, -.98, -1.25)], .022, 6, m)
        box('obj', 'iron', x - .09, x + .09, -.98, -.96, -.28, -.06, m, .004)
        if i < n: q = (x1 - x0 + .4) / n; tube('obj', 'iron', [(x, -.6, -.17), (x + q, .6, -.17)] if i % 2 else [(x, .6, -.17), (x + q, -.6, -.17)], .012, 5, m)
    for k in range(7): x = x0 + (x1 - x0) * (k + .5) / 7; cable('obj', 'black', (m @ Vector((x, -.55, -.12)))[:], (m @ Vector((x + .8, -.98, -.5)))[:], .12, .011, 8)
    box('obj', 'iron', x1 + .02, x1 + .3, -.5, -.05, -.32, -.2, m, .01)
    NODES['sign'] = [-.3, c, z, x0 - .3, x1 - .3]
    # the heartbeat of the project on the frieze, in brass over a new plate
    q = T(-.3, ENT + .76, EZ)
    panel('obj', new, q, -1.62, 1.62, -.25, .25, [(0, 0), (0, .05), (.02, .065), (.045, .05), (.05, .045)]); box('obj', 'gatepaint', -1.55, 1.55, -.18, .18, .04, .052, q)
    beat = lambda t: sum(h * math.exp(-((t - a) / w) ** 2) for a, w, h in ((.18, .035, .13), (.285, .012, -.16), (.32, .013, 1), (.352, .014, -.34), (.55, .05, .22)))
    tube('obj', 'gold', [(-1.45 + 2.9 * k / 220, -.05 + .19 * beat((k / 220 * 3) % 1), .062) for k in range(221)], .0095, 5, q)
    for sx in (-1, 1):
        for sy in (-1, 1): lathe('obj', 'brass', [(.02, 0), (.016, .012), (0, .018)], 10, q @ T(sx * 1.5, sy * .135, .052) @ T(rx=PI / 2), False)


def flags():
    for s in (-1, 1):
        x, y, z = s * 2.95, 4.75, 2.62 + .3
        f = T(x, y, z); d = Vector((s * .52, 1.0, .74)).normalized(); L = 2.5
        box('obj', 'brass', -.07, .07, -.18, .12, -.02, .03, f, .01); lathe('obj', 'brass', [(.035, -.02), (.04, .06), (.03, .2), (.026, .22)], 12, f @ T(0, -.03, .03, rx=.7), False)
        tube('obj', 'steel', [(0, 0, .03), tuple(d * L)], .021, 8, f); lathe('obj', 'gold', [(.02, 0), (.055, .05), (.03, .1), (0, .17)], 10, f @ T(*(d * L)) @ T(rx=.7), False)
        n, w, h = 26, 1.35, 2.15; rr = random.Random(5 + s); ph = [rr.uniform(0, 6) for _ in range(3)]  # hangs from the pole, heavy with water
        v, uv, k, nv = [], [], 18, 18
        for j in range(nv + 1):
            for i in range(k + 1):
                a, t = i / k, j / nv; top = d * (L - .12 - a * w)
                fold = .16 * (.25 + .75 * t) * math.sin(a * 13 + ph[0] + t * .7) + .05 * math.sin(a * 27 + ph[1]) * t
                pull = (1 - t) ** 2
                v.append((top.x + fold * .9 * (1 - pull) + (top.x * 0), top.y - t * h * (1 - .05 * math.sin(a * 7 + ph[2])) - .05 * t, top.z * (1 - .35 * t) + .28 * t + fold * .35)); uv.append((a, 1 - t))
        fs = [(j * (k + 1) + i, (j + 1) * (k + 1) + i, (j + 1) * (k + 1) + i + 1, j * (k + 1) + i + 1) for j in range(nv) for i in range(k)]; c = len(v)
        part('obj', 'flag').add(v + v, fs + [tuple(q + c for q in reversed(p)) for p in fs], f, uv + uv)


def lantern(m, e=520):
    """Street lantern on its iron post."""
    lathe('obj', 'iron', [(.24, 0), (.24, .05), (.2, .08), (.17, .2), (.19, .24), (.15, .3), (.11, .36), (.095, .5), (.12, .54), (.085, .6)], 8, m, False)
    fl = m @ T(); lathe('obj', 'iron', [(.075, .6), (.06, 2.0)], 12, fl, False)
    lathe('obj', 'iron', [(.06, 2.0), (.09, 2.03), (.09, 2.07), (.055, 2.12), (.07, 2.2), (.04, 2.3), (.05, 2.36), (.13, 2.42), (.2, 2.45), (.2, 2.48)], 16, m, False)
    tube('obj', 'iron', [(-.42, 2.14, 0), (.42, 2.14, 0)], .016, 7, m)
    for s in (-1, 1): lathe('obj', 'iron', [(0, -.03), (.03, 0), (0, .03)], 8, m @ T(s * .43, 2.14, 0), False); tube('obj', 'iron', [(s * .06, 2.02, 0), (s * .2, 2.0, 0), (s * .28, 2.07, 0), (s * .24, 2.13, 0)], .01, 6, m)
    a = lambda k: PI / 6 + k * PI / 3; y0, y1, r0, r1 = 2.48, 3.22, .19, .315
    P = lambda k, y, o=0: ((r0 + (r1 - r0) * (y - y0) / (y1 - y0) + o) * math.cos(a(k)), y, (r0 + (r1 - r0) * (y - y0) / (y1 - y0) + o) * math.sin(a(k)))
    for k in range(6):
        tube('obj', 'iron', [P(k, y0), P(k, y1)], .017, 6, m)
        for y in (y0 + .01, y1 - .01, y0 + .52): tube('obj', 'iron', [P(k, y), P(k + 1, y)], .012 if y == y0 + .52 else .02, 6, m)
        q = [P(k + 1, y0, -.012), P(k, y0, -.012), P(k, y1, -.012), P(k + 1, y1, -.012)]; quad('light', 'lamp', *q, 1, 1, m)
        tube('obj', 'iron', [Vector(P(k, y0 + .52)).lerp(Vector(P(k + 1, y0 + .52)), .5)[:], Vector(P(k, y1)).lerp(Vector(P(k + 1, y1)), .5)[:]], .009, 5, m)
        lathe('obj', 'iron', [(.03, 0), (.012, .05), (.022, .08), (0, .13)], 7, m @ T(*P(k, y1 + .03, .05)), False)
    lathe('obj', 'iron', [(.33, y1 - .02), (.37, y1), (.37, y1 + .03), (.3, y1 + .06), (.2, y1 + .2), (.12, y1 + .27), (.12, y1 + .33), (.16, y1 + .35), (.13, y1 + .4), (.05, y1 + .46), (.03, y1 + .52), (.045, y1 + .56), (0, y1 + .64)], 6, m @ T(ry=PI / 6 + PI / 3 * .5 + PI / 6), False)
    LAMPS.append((tuple(m @ Vector((0, y0 + .4, 0))), e, .16))


def approach():
    """What stands between the street and the steps."""
    for s in (-1, 1):
        x0, x1 = s * EX, s * (EX + .95); z1 = PZ + N * RUN - .1
        box('obj', trim, x0, x1, -.02, .2, PZ - .4, z1 + .06, None, .03); box('obj', trim, x0, x1, .2, PY + .02, PZ - .4, z1, None, .02); box('obj', trim, s * (EX - .05), s * (EX + 1.02), PY + .02, PY + .15, PZ - .45, z1 + .07, None, .035)
        for a, b in ((PZ - .25, PZ + .75), (PZ + .85, z1 - .12)): panel('obj', trim, T(s * (EX + .95), 0, 0, ry=s * PI / 2), *sorted((-s * a, -s * b)), .28, PY - .06, [(0, 0), (0, .015), (.03, .025), (.05, .003), (.06, .003)])
        panel('obj', trim, T(z=z1), *sorted((s * (EX + .1), s * (EX + .85))), .28, PY - .06, [(0, 0), (0, .015), (.03, .025), (.05, .003), (.06, .003)])
        m = T(s * (EX + .48), PY + .15, z1 - .5)      # plinth of the lantern, new
        box('obj', new, -.4, .4, 0, .14, -.4, .4, m, .025); box('obj', new, -.34, .34, .14, .72, -.34, .34, m, .02)
        for k in range(4): panel('obj', new, m @ T(ry=k * PI / 2) @ T(z=.34), -.25, .25, .22, .64, [(0, 0), (0, .01), (.018, .018), (.03, .003), (.04, .003)])
        box('obj', new, -.39, .39, .72, .79, -.39, .39, m, .02); box('obj', new, -.43, .43, .79, .87, -.43, .43, m, .025); lantern(m @ T(0, .87, 0))
    # walls with railings, swept up to the portico
    for s in (-1, 1):
        zz = 4.6; X0, X1 = EX + .95, 17
        prof = lambda x: 1.75 + 1.1 * max(0, 1 - (x - X0) / 2.2) ** 2
        k = 26; xs = [X0 + (X1 - X0) * (i / k) ** 1.6 for i in range(k + 1)]
        for a, b in zip(xs, xs[1:]):
            if s > 0 and 9.4 < a < 11.4: continue   # a gap where something went through
            q = [(a, 0), (b, 0), (b, prof(b)), (a, prof(a))]; prism('obj', old, [(s * p, y) for p, y in q], zz - .18, zz + .18)
            prism('obj', trim, [(s * a, prof(a)), (s * b, prof(b)), (s * b, prof(b) + .13), (s * a, prof(a) + .13)], zz - .27, zz + .27)
        r = random.Random(17 + s); x = X0 + .8
        while x < X1:
            if not (s > 0 and 9.2 < x < 12):
                b, l, y = prof(x) + .13, r.uniform(-.1, .1) * (r.random() < .4), .95; tube('obj', 'iron', [(s * x, b, zz), (s * x + l, b + y, zz + l * .6)], .014, 4); lathe('obj', 'iron', [(.014, 0), (.034, .05), (0, .17)], 4, T(s * x + l, b + y, zz + l * .6), False)
            x += .2
        for h in (.2, .82): tube('obj', 'iron', [(s * p, prof(p) + .13 + h, zz) for p in np.linspace(X0 + .1, 9.2 if s > 0 else X1, 14)], .016, 5)
        for x in (X0 + .02, 8.9, 13.2):
            box('obj', trim, s * (x - .28), s * (x + .28), 0, prof(x) + 1.0, zz - .3, zz + .3, None, .03); box('obj', trim, s * (x - .36), s * (x + .36), prof(x) + 1.0, prof(x) + 1.14, zz - .38, zz + .38, None, .03); lathe('obj', trim, [(.12, 0), (.1, .06), (.22, .22), (.2, .36), (.08, .5), (0, .54)], 16, T(s * x, prof(x) + 1.14, zz), False)


def window(m, c, w, y0, sp, arch=True, state='broken', seed=0, d=.3, mat=trim, n=6, b=.02):
    """Opening of an old wall: dressed stone around it, and what is left of the frame."""
    r = random.Random(seed); h = w
    reveal(trim, m, c, h, y0, sp, arch, d)
    for s in (-1, 1): box('obj', mat, c + s * h, c + s * (h + .2), y0, sp, -.05, .07, m, b)
    if arch: voussoirs(mat, m, c, sp, h, h + .22, n, -.05, .07, b=.02)
    else: box('obj', mat, c - h - .28, c + h + .28, sp, sp + .3, -.05, .1, m, .03)
    box('obj', mat, c - h - .28, c + h + .28, y0 - .16, y0, -.1, .16, m, b)
    for s in (-1, 1): box('obj', mat, c + s * (h + .02), c + s * (h + .22), y0 - .4, y0 - .16, -.05, .1, m, b * 2)
    top = sp + (h if arch else 0)
    if state == 'lit': quad('light', 'window', (c - h, y0, -d + .06), (c + h, y0, -d + .06), (c + h, top, -d + .06), (c - h, top, -d + .06), 1, 1, m); LAMPS.append((tuple(m @ Vector((c, (y0 + sp) / 2, .5))), 34, .3))
    elif state == 'dark': quad('light', 'void', (c - h, y0, -d + .02), (c + h, y0, -d + .02), (c + h, top, -d + .02), (c - h, top, -d + .02), 1, 1, m)
    for k in (-1 / 3, 1 / 3):
        y = top if state == 'lit' else y0 + (top - y0) * (1 if r.random() < .5 else r.uniform(.3, .8)); y = min(y, sp + math.sqrt(max(0, h * h * (1 - k * k))) if arch else sp)
        box('obj', 'iron', c + k * h * 1.0 - .03, c + k * h + .03, y0, y, -d + .1, -d + .16, m)
    j = y0 + .7
    while j < sp + .05:
        if state == 'lit' or r.random() < .75: x1 = h if state == 'lit' or r.random() < .6 else r.uniform(-.3, .5) * h; box('obj', 'iron', c - h, c + x1, j - .025, j + .025, -d + .1, -d + .16, m)
        j += .7
    if state == 'boards':
        quad('light', 'void', (c - h, y0, -d + .02), (c + h, y0, -d + .02), (c + h, top, -d + .02), (c - h, top, -d + .02), 1, 1, m)
        for k in range(int((sp - y0) / .42)): box('obj', 'oak', -h - .12, h + .12, -.1, .1, .0, .035, m @ T(c, y0 + .3 + k * .42, .04 + .01 * k % .03, rz=r.uniform(-.13, .13)), .006)


def building():
    """Central block, wings and clock tower, with their roofs open."""
    F = T()
    r = random.Random(77); jag = lambda s, a: (lambda x: a + .5 * math.sin(x * 2.3 + s) + .33 * math.sin(x * 5.9 + s * 2) + .2 * math.sin(x * 13.7))
    # wall of the porch, with the opening of the gate
    hw = DW + .5
    wall(old, F, -7.6, 7.6, 0, ENT + 1.9, [(0, hw, 0, SPRING, True), (-3.62, .3, PY + 1.2, PY + 3.6, True), (3.62, .3, PY + 1.2, PY + 3.6, True)], step=1.0)
    for s in (-1, 1): window(F, s * 3.62, .3, PY + 1.2, PY + 3.6, True, 'boards' if s < 0 else 'dark', 4 + s, .25)
    for s in (-1, 1):
        ashlar(old, T(), *sorted((s * 5.05, s * 7.6)), 0, ENT + 1.7, 15, 40 + s, 1.0, .06, .022, miss=.05)
        for k in range(16): w = .62 if k % 2 else .9; box('obj', trim, s * (7.72 - w), s * 7.72, k * .56 + .01, k * .56 + .55, -.7 if k % 2 else -.45, .12, None, .03)
    moulding('obj', trim, [(7.7, -9), (7.7, .03), (-7.7, .03), (-7.7, -9)], cornice(ENT + 1.75, .5, .42))
    # upper storey: three tall windows with the sky behind, half columns, cornice
    Y0, Y1 = ENT + 2.2, 19.4; top = jag(2, Y1 + .4); W3 = [(-3.1, .85), (0, .95), (3.1, .85)]
    wall(old, F, -7.6, 7.6, Y0, Y1, [(c, h, Y0 + 1.1, 14.6, True) for c, h in W3] + [(c, .75, 16.6, 17.9, True) for c, _ in W3], top=lambda x: top(x) - max(0, x - 3.4) * .9, step=1.3)
    for i, (c, h) in enumerate(W3): window(F, c, h, Y0 + 1.1, 14.6, True, 'broken', 11 + i, .5); window(F, c, .75, 16.6, 17.9, True, 'broken', 31 + i, .5)
    for x in (-6.4, -4.9, -1.55, 1.55, 4.9, 6.4):
        a = abs(x) > 1.6 and abs(x) > 6; m = T(x, Y0, .02); H = 15.9 - Y0
        box('obj', trim, -.42, .42, 0, .5, 0, .42, m, .03)
        if x == 6.4: lathe('obj', trim, [(.34, .5), (.3, .62), (.29, 3.1), (.2, 3.5), (0, 3.4)], 18, m @ T(0, 0, .1), False); continue
        lathe('obj', trim, [(.36, .5), (.36, .58), (.31, .68), (.3, 1.2), (.29, 3), (.27, H - .5), (.31, H - .46), (.28, H - .4), (.38, H - .1), (.4, H)], 20, m @ T(0, 0, .1), False); box('obj', trim, -.46, .46, H, H + .14, 0, .56, m, .03)
    moulding('obj', trim, [(5.2, .03), (-7.7, .03), (-7.7, -9)], cornice(16.0, .5, .5)); moulding('obj', trim, [(1.8, .03), (-7.7, .03), (-7.7, -9)], cornice(Y1 - .55, .7, .7))
    for s in (-1, 1):
        for k in range(19 if s < 0 else 13): w = .55 if k % 2 else .85; box('obj', trim, s * (7.72 - w), s * 7.72, Y0 + k * .55, Y0 + k * .55 + .54, -.7 if k % 2 else -.45, .1, None, .03)
        q = T(s * 7.6, 0, 0, ry=s * PI / 2); wall(old, q, *((0, 9) if s > 0 else (-9, 0)), 0, 19, [], top=lambda x: 18.5 - (abs(x) * .5 if s > 0 else 0) + .5 * math.sin(x * 4), step=1.6)
        quad('shell', old, *[(s * 7.0, *p) for p in ([(ENT + 2.2, 0), (ENT + 2.2, -9), (17, -9), (18, 0)] if s < 0 else [(ENT + 2.2, -9), (ENT + 2.2, 0), (14, 0), (13, -9)])], 5, 5)
    for i in range(26): rock('obj', trim, r.uniform(.12, .4), T(r.uniform(1.8, 7.2), 0, r.uniform(-.4, .1), r.uniform(0, 6)) @ T(0, 19.4 - 0, 0), 500 + i) if False else None

    # wings: two floors, bare rafters where the roof was
    for s in (-1, 1):
        q = T(0, 0, -3.2); a, b = (7.6, 18.5); cs = [9.4, 11.8, 14.2, 16.6]; sg = lambda x: s * x
        tp = (lambda x: 11.2) if s < 0 else (lambda x: 11.2 - 6.2 * max(0, min(1, (x - 11.2) / 5)) ** 1.2 + .4 * math.sin(x * 6.1) + .25 * math.sin(x * 14))
        holes = [(sg(c), .52, 1.4, 3.6, True) for c in cs] + [(sg(c), .5, 6.4, 8.7, True) for c in cs if s < 0 or c < 13]
        wall(old, q, *sorted((sg(a), sg(b))), 0, 11.2, holes, top=tp, step=1.6)
        for i, c in enumerate(cs):
            window(q, sg(c), .52, 1.4, 3.6, True, r.choice(('boards', 'dark')), 60 + i + s, n=5, b=0); lit = s > 0 and i == 0 or s < 0 and i == 2
            if s < 0 or c < 13: window(q, sg(c), .5, 6.4, 8.7, True, 'lit' if lit else 'dark' if i % 2 else 'broken', 80 + i + s, n=5, b=0)
        ln = [(18.5, -3.17), (7.6, -3.17)] if s > 0 else [(-7.6, -3.17), (-18.5, -3.17)]
        moulding('obj', trim, ln if s < 0 else [(12.6, -3.17), (7.6, -3.17)], cornice(10.7, .5, .45)); moulding('obj', trim, ln, cornice(5.1, .3, .22))
        for k in range(8 if s < 0 else 4):   # rafters
            x = sg(8 + k * 1.5); l = r.uniform(.6, 1); tube('obj', 'oak', [(x, 11.1, -3.3), (x + r.uniform(-.1, .1), 11.1 + 3.4 * l, -3.3 - 1.6 * l)], .085, 4)
        for h in (.35, .8): tube('obj', 'oak', [(sg(7.7), 11.1 + 3.4 * h, -3.3 - 1.6 * h), (sg(12.4 if s > 0 else 15.4), 11.1 + 3.4 * h + .1, -3.3 - 1.6 * h)], .05, 4)
        box('obj', old, sg(9.0), sg(10.1), 11.5, 16.4 if s < 0 else 14.7, -6.2, -5.2, None, .05); box('obj', trim, sg(8.9), sg(10.2), 16.4 if s < 0 else 14.6, 16.65 if s < 0 else 14.8, -6.3, -5.1, None, .05)
    # clock tower
    x, w, z = -15.2, 2.7, -1.6; q = T(x, 0, z)
    wall(old, q, -w, w, 0, 25, [(0, .55, 13.4, 17.4, True), (-1.35, .4, 13.4, 16.6, True), (1.35, .4, 13.4, 16.6, True), (0, .8, 6.8, 9.6, True)], top=lambda x: 25 + .4 * math.sin(x * 5) - max(0, x - .6) * 1.1, step=1.7)
    window(q, 0, .55, 13.4, 17.4, True, 'broken', 5, .5, b=0); window(q, -1.35, .4, 13.4, 16.6, True, 'broken', 6, .5, b=0); window(q, 1.35, .4, 13.4, 16.6, True, 'broken', 7, .5, b=0); window(q, 0, .8, 6.8, 9.6, True, 'dark', 8, .4)
    wall(old, T(x + w, 0, z, ry=PI / 2), 0, 5, 0, 24, [], top=lambda u: 22.4 + .7 * math.sin(u * 3), step=1.7)
    for s in (-1, 1): box('obj', trim, x + s * (w - .35), x + s * (w + .12), 0, 23.4, z - .3, z + .2, None, .05)
    moulding('obj', trim, [(x + w + .1, z - 5), (x + w + .1, z + .03), (x - w - .1, z + .03)], cornice(11.6, .5, .4)); moulding('obj', trim, [(x + w + .1, z - 5), (x + w + .1, z + .03), (x - w - .1, z + .03)], cornice(18.6, .5, .45)); moulding('obj', trim, [(x + 1.4, z + .03), (x - w - .1, z + .03)], cornice(23.2, .7, .6))
    ck = T(x, 21, z + .04) @ T(rx=PI / 2); lathe('obj', trim, [(1.25, 0), (1.25, .16), (1.12, .2), (1.02, .1), (1.02, .03)], 36, ck, False); lathe('obj', 'white', [(1.02, .03), (0, .03)], 36, ck, False)
    for k in range(12): a = PI * k / 6; box('obj', 'black', -.03, .03, .78, .94, .04, .06, T(x, 21, z + .04, rz=a))
    box('obj', 'black', -.03, .03, -.1, .72, .07, .09, T(x, 21, z + .04, rz=.7)); box('obj', 'black', -.04, .04, -.1, .5, .07, .09, T(x, 21, z + .04, rz=2.4))
    for k in range(7): a = k / 6; tube('obj', 'rust', [(x - w + a * 2 * w, 24.4, z - .2), (x + (a - .5) * 1.6, 27.6 + r.uniform(-1.6, .6), z - 2)], .06, 4)


def figure(m):
    """The statue of the hall without its sheet: a robed woman who holds up a banner. Seen far away, against the light."""
    bm = bmesh.new()
    def blob(x, y, z, rx, ry, rz, a=0): bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1, matrix=Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Diagonal((rx, ry, rz, 1)))
    def limb(p, q, r0, r1):
        for k in range(15): c = Vector(p).lerp(Vector(q), k / 14); w = r0 + (r1 - r0) * k / 14; blob(*c, w, w, w)
    n, rows = 72, [(.0, .56), (.3, .5), (.7, .43), (1.05, .37), (1.25, .33), (1.42, .27), (1.52, .25)]; v = []   # skirt with folds
    for y, w in rows:
        for i in range(n): a = 2 * PI * i / n; q = w * (1 + (.1 * math.sin(a * 9 + y * 1.4) + .05 * math.sin(a * 17 + 1)) * (1 - y / 1.8)); v.append(bm.verts.new((q * math.sin(a) + .06 * math.sin(y * 2), y, q * .8 * math.cos(a))))
    for j in range(len(rows) - 1):
        for i in range(n): bm.faces.new((v[j * n + i], v[j * n + (i + 1) % n], v[(j + 1) * n + (i + 1) % n], v[(j + 1) * n + i]))
    bm.faces.new(v[:n][::-1]); bm.faces.new(v[-n:])
    blob(.05, 1.75, 0, .27, .34, .2, .06); blob(.03, 1.98, .06, .25, .15, .17); limb((-.2, 2.13, 0), (.24, 2.15, 0), .1, .1); limb((.02, 2.15, 0), (.0, 2.36, .02), .075, .065)
    blob(-.01, 2.5, .03, .115, .15, .13); blob(.0, 2.55, -.04, .135, .13, .13); blob(.02, 2.56, -.18, .08, .075, .08)
    limb((.25, 2.14, 0), (.52, 2.42, .08), .085, .065); limb((.52, 2.42, .08), (.62, 2.84, .12), .062, .045); blob(.63, 2.9, .12, .055, .07, .055); limb((-.22, 2.12, 0), (-.37, 1.7, .08), .085, .065); limb((-.37, 1.7, .08), (-.2, 1.42, .24), .062, .045)
    limb((-.24, 2.12, .1), (.3, 1.3, .18), .05, .09); limb((.3, 1.3, .16), (.38, .55, .1), .1, .05)
    me = bpy.data.meshes.new('f'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('f', me); bpy.context.collection.objects.link(o)
    a = o.modifiers.new('r', 'REMESH'); a.mode, a.voxel_size = 'VOXEL', .024; b = o.modifiers.new('s', 'SMOOTH'); b.iterations = 3; c = o.modifiers.new('d', 'DECIMATE'); c.ratio = .06
    e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    part('obj', 'gatenew').add([tuple(q.co) for q in e.vertices], [tuple(q.vertices) for q in e.polygons], m); bpy.data.meshes.remove(e)
    tube('obj', 'steel', [(.6, 0, .14), (.64, 4.3, .13)], .024, 7, m); lathe('obj', 'gold', [(.02, 0), (.06, .06), (.03, .12), (0, .22)], 8, m @ T(.64, 4.3, .13), False)
    cloth('obj', 'flag', 1.15, 1.75, m @ T(1.22, 4.2, .13), 21, 14, 14, .1)


def hall():
    """What the doors open to: the station as it will be, in light and mist."""
    Z0, Z1, W, H = -.5, -17.5, 5.2, 8.6; a = 'gatenew'
    quad('shell', 'tile', (-W, PY, Z0), (W, PY, Z0), (W, PY, Z1), (-W, PY, Z1), 8, 14)
    for s in (-1, 1): quad('shell', a, *([(s * W, PY, Z0), (s * W, PY, Z1), (s * W, H, Z1), (s * W, H, Z0)][::1 if s > 0 else -1]), 8, 5)
    quad('shell', a, (-W, H, Z1), (W, H, Z1), (W, H, Z0), (-W, H, Z0), 6, 9)
    wall(a, T(0, 0, Z1), -W, W, PY, H, [(0, 1.9, PY + 2.1, 5.2, True), (-3.7, .55, PY + 2.1, 4.9, True), (3.7, .55, PY + 2.1, 4.9, True)])
    for c, h, sp in ((0, 1.9, 5.2), (-3.7, .55, 4.9), (3.7, .55, 4.9)):   # great window, morning light
        quad('light', 'hall', (c - h, PY + 2.1, Z1 - .12), (c + h, PY + 2.1, Z1 - .12), (c + h, sp + h, Z1 - .12), (c - h, sp + h, Z1 - .12)); reveal(a, T(0, 0, Z1), c, h, PY + 2.1, sp, True, .15)
        voussoirs(a, T(0, 0, Z1), c, sp, h, h + .3, 11, 0, .14)
        for k in range(1, 6 if h > 1 else 2): x = c - h + 2 * h * k / (6 if h > 1 else 2); box('obj', 'iron', x - .03, x + .03, PY + 2.1, sp + math.sqrt(max(0, h * h - (x - c) ** 2)), Z1 - .09, Z1 - .02)
        for y in np.arange(PY + 2.9, sp + .1, .8): box('obj', 'iron', c - h, c + h, y - .03, y + .03, Z1 - .09, Z1 - .02)
    wall(a, T(0, 0, Z0, ry=PI), -W, W, PY, H, [(0, DW + .15, PY, SPRING, True)])
    for s in (-1, 1): quad('shell', a, *([(s * (DW + .16), PY, -.26), (s * (DW + .16), PY, Z0), (s * (DW + .16), SPRING, Z0), (s * (DW + .16), SPRING, -.26)][::1 if s > 0 else -1]), 1, 4)
    zs = [-2.6, -5.6, -8.6, -11.6, -14.6]
    for s in (-1, 1):
        x = s * 2.75
        for z in zs:
            m = T(x, PY, z); box('obj', a, -.42, .42, 0, .16, -.42, .42, m, .025); box('obj', a, -.36, .36, .16, .7, -.36, .36, m, .02); box('obj', a, -.41, .41, .7, .8, -.41, .41, m, .025)
            lathe('obj', a, [(.33, .8), (.33, .87), (.27, .92), (.28, .96), (.24, 1.0), (.24, 2.2), (.21, 3.3), (.24, 3.34), (.22, 3.4), (.33, 3.58), (.33, 3.62)], 16, m, False); box('obj', a, -.38, .38, 3.62, 3.72, -.38, .38, m, .02)
            q = T(x - s * .34, PY + 2.45, z, ry=-s * PI / 2); lathe('light', 'lamp', [(.03, 0), (.08, .1), (.1, .24)], 12, q @ T(0, 0, .16), False); tube('obj', 'brass', [(0, -.1, -.08), (0, -.12, .1), (0, 0, .16)], .012, 6, q)
        for z in zs[:-1]:
            voussoirs(a, T(x, 0, z - 1.5, ry=PI / 2), 0, PY + 3.72, 1.14, 1.42, 7, -.28, .28, b=.02)
        box('obj', a, x - .3, x + .3, PY + 5.12, PY + 5.45, Z0 - .02, Z1, None, .03); box('obj', a, x - .38, x + .38, PY + 5.45, PY + 5.6, Z0 - .02, Z1, None, .03)
        n = 34
        for k in range(n): z = Z0 - .3 - k * (16.4 / n); lathe('obj', 'mahogany', [(.05, 0), (.05, .06), (.03, .1), (.06, .3), (.03, .55), (.05, .66)], 5, T(x, PY + 5.6, z), False)
        box('obj', 'mahogany', x - .09, x + .09, PY + 6.26, PY + 6.36, Z0, Z1, None, .03)
    # blue runner with a gold border, and the statue at the end of it, against the light
    for x0, x1, c, y in ((-1.0, 1.0, 'navy', .008), (-.94, -.88, 'gold', .011), (.88, .94, 'gold', .011)): box('obj', c, x0, x1, PY, PY + y, Z0 - .5, -12.2)
    m = T(0, PY, -13.6); lathe('obj', a, [(1.9, 0), (1.9, .16), (1.6, .18), (1.6, .34), (1.35, .36), (1.35, .5), (1.28, .55), (1.28, 1.2), (1.36, 1.26), (1.42, 1.34), (1.42, 1.42), (0, 1.42)], 40, m, False)
    figure(T(0, PY + 1.42, -13.6))
    m = T(0, 6.1, -7.1)  # hanging lamp of the nave
    tube('obj', 'brass', [(0, 0, 0), (0, 2.5, 0)], .012, 6, m)
    for R, y in ((.75, 0), (.42, .4)):
        lathe('obj', 'brass', [(R - .02, -.02), (R + .02, -.02), (R + .02, .02), (R - .02, .02), (R - .02, -.02)], 36, m @ T(0, y, 0), False)
        for k in range(8 if R > .5 else 5): t = 2 * PI * k / (8 if R > .5 else 5); lathe('light', 'lamp', [(.03, .03), (.055, .09), (.05, .16), (0, .2)], 10, m @ T(R * math.cos(t), y, R * math.sin(t)), False); tube('obj', 'brass', [(R * math.cos(t), y, R * math.sin(t)), (0, y + .7, 0)], .006, 4, m)


def street():
    quad('shell', 'gatepave', (-22, 0, 30), (22, 0, 30), (22, 0, -3.2), (-22, 0, -3.2), 22, 16)
    r = random.Random(31)
    # the column that fell, in drums, and the rest of the corner of the portico
    for x, z, ry, l, s in ((6.6, 7.4, .5, 1.1, 0), (7.6, 8.5, 1.15, .9, 1), (5.4, 6.45, 1.9, .55, 2)):
        m = T(x, .3, z, ry=ry) @ T(rz=PI / 2); v0 = len(part('obj', trim).v); fluted(m, .325, .31, -l / 2, l / 2, trim, broken=.09)
        k = 60; b = [tuple(m @ Vector((.33 * math.sin(2 * PI * i / k), -l / 2 + .0 * i, .33 * math.cos(2 * PI * i / k)))) for i in range(k)]; part('obj', trim).add(b, [tuple(range(k - 1, -1, -1))])
    capital(T(6.0, .33, 8.9, ry=.8, rx=1.9), trim, .29)
    rubble('obj', trim, 6.6, 0, 6.7, 1.9, 1.3, .75, 56, 1, .42); rubble('obj', old, 10.6, 0, 4.6, 1.6, 1.4, 1.0, 40, 2, .5); rubble('obj', old, -9.4, 0, 3.2, 1.8, .9, .6, 34, 3, .36); rubble('obj', trim, 14.5, 0, -1.6, 3.4, 1.6, 1.7, 40, 4, .66); rubble('obj', trim, 4.4, PY, 1.9, .55, .7, .22, 20, 5, .2)
    for i in range(46): x, z = r.choice((-1, 1)) * r.uniform(2.2, 10), r.uniform(5.9, 16); s = r.uniform(.03, .11); rock('obj', trim, s, T(x, s * .3, z, r.uniform(0, 6)), 700 + i)
    for i in range(14): s = r.uniform(.03, .07); k = r.randint(0, 5); rock('obj', trim, s, T(r.uniform(2.6, 4.8) * r.choice((-1, 1)), PY - k * RISE + s * .3, PZ + k * RUN - .15, r.uniform(0, 6)), 800 + i)
    # scaffold: the work that is still going on, on the right side
    X, Z = (5.9, 7.7, 9.5), (.75, 1.9)
    for x in X:
        for z in Z:
            h = 10.5 if x < 9 else 6.6; tube('obj', 'steel', [(x, 0, z), (x, h, z)], .025, 7); box('obj', 'steel', x - .09, x + .09, 0, .012, z - .09, z + .09)
            for y in (2.15, 4.3, 6.45, 8.6):
                if y < h: lathe('obj', 'rust', [(.03, -.04), (.043, -.03), (.043, .03), (.03, .04)], 8, T(x, y, z), False)
    for y in (2.15, 4.3, 6.45, 8.6):
        xe = 9.7 if y < 6.6 else 7.9
        for z in Z:
            tube('obj', 'steel', [(5.6, y, z), (xe, y, z)], .024, 7); tube('obj', 'steel', [(5.6, y + 1, z), (xe, y + 1, z)], .024, 7)
        for x in X:
            if x < xe: tube('obj', 'steel', [(x, y - .05, .6), (x, y - .05, 2.05)], .024, 7)
        if y != 6.45:
            for k in range(4): box('obj', 'oak', 5.55 + r.uniform(-.2, .1), xe + r.uniform(-.1, .25), y + .03, y + .075, .82 + k * .27, 1.06 + k * .27, None, .005)
    tube('obj', 'steel', [(5.9, .1, 1.95), (7.7, 4.2, 1.95)], .022, 6); tube('obj', 'steel', [(7.7, 4.3, 1.95), (9.5, 6.4, 1.95)], .022, 6); tube('obj', 'steel', [(7.7, 4.4, 1.95), (5.9, 8.5, 1.95)], .022, 6)
    cloth('obj', 'sheet', 1.7, 2.6, T(8.62, 6.4, 2.0), 7, 26, 22, .1, .5)
    for s in (-.2, .2): box('obj', 'steel', 6.75 + s - .02, 6.75 + s + .02, 0, 4.6, -.03, .03, T(0, 0, 2.62, rx=-.14), .006)
    for k in range(15): box('obj', 'steel', 6.55, 6.95, .28 * (k + 1) - .012, .28 * (k + 1) + .012, -.014, .014, T(0, 0, 2.62, rx=-.14))
    # barriers left on the street, and leaves
    for x, z, ry in ((-7.2, 8.6, .35), (8.9, 11.2, -.5)):
        m = T(x, 0, z, ry=ry)
        for s in (-1, 1):
            for t in (-1, 1): box('obj', 'oak', -.035, .035, 0, 1.08, -.02, .02, m @ T(s * .85, 0, t * .24, rx=-t * .22), .006)
            box('obj', 'oak', s * .85 - .03, s * .85 + .03, .4, .46, -.17, .17, m, .005)
        for y in (.62, .92): box('obj', 'beige', -1.15, 1.15, y - .09, y + .09, .03, .055, m, .006)
        for y in (.62, .92):
            for k in range(6): prism('obj', 'red', [(-1.05 + k * .38, y - .085), (-.9 + k * .38, y - .085), (-.77 + k * .38, y + .085), (-.92 + k * .38, y + .085)], .054, .0575, 'z', m)


def ivy():
    """Creeper that took the old stone. It stops where the new stone starts."""
    r = random.Random(9)
    def run(m, x, y, L, spread, n):
        for b in range(n):
            px, py, a = x + r.uniform(-.1, .1), y, PI / 2 + r.uniform(-spread, spread); pts = [(px, py, .03)]
            for k in range(int(L * r.uniform(.5, 1) / .22)):
                a += r.uniform(-.35, .35) + (PI / 2 - a) * .12; px += math.cos(a) * .22; py += math.sin(a) * .22; pts.append((px, py, .035 + r.uniform(0, .03)))
                for _ in range(3 if k > 1 else 1):
                    s = r.uniform(.05, .105); q = m @ T(px + r.uniform(-.17, .17), py + r.uniform(-.15, .15), .06 + r.uniform(0, .07), rz=r.uniform(-1.3, 1.3)) @ T(rx=r.uniform(-.7, .15), ry=r.uniform(-.5, .5))
                    part('obj', 'leaf').add([(0, -s, .01), (s * .85, -s * .35, 0), (s * .55, s * .5, .0), (0, s, -.02), (-s * .55, s * .5, 0), (-s * .85, -s * .35, 0), (0, 0, .018)], [(6, i, (i + 1) % 6) for i in range(6)], q)
            if len(pts) > 2: tube('obj', 'rust', pts, .011, 4, m, .004)
    run(T(z=.1), -6.6, 0, 8.0, .5, 6); run(T(z=.1), -5.5, 0, 5.0, .4, 3); run(T(z=.1), 7.1, 0, 5, .4, 3)
    run(T(z=4.78), -7.4, 0, 2.2, .9, 6); run(T(z=4.78), -11, 0, 2.2, .9, 5); run(T(z=4.78), 8.0, 0, 2, .9, 4)
    run(T(-4.2, 0, 3.12), 0, PY, 3.6, .25, 2)


def far():
    r = random.Random(5)
    for i in range(30):
        x, z, w, h = r.uniform(-46, 46), r.uniform(-46, -26), r.uniform(3, 7), r.uniform(6, 17)
        if abs(x) < 9: continue
        box('light', 'void', x - w / 2, x + w / 2, -2, h, z - 2, z + 2); box('light', 'void', x - w * .3, x + w * .1, h, h + r.uniform(.5, 2.4), z - 1, z + 1)
    lathe('light', 'sky', [(95, -8), (93, 14), (78, 46), (45, 70), (1, 80)], 32, T(0, 0, 0), False)
    p = part('light', 'sky'); p.f = [tuple(reversed(q)) for q in p.f]


# ---------------------------------------------------------------- surfaces only this set has
def textures(size=1024):
    """Made from noise and drawing, like the ones in textures.py: colour, relief and roughness -> scene/textures and public/scene."""
    from PIL import Image, ImageDraw, ImageFont
    yy, xx = np.mgrid[0:size, 0:size] / size
    def value(fx, fy, seed):
        g = np.random.default_rng(seed).random((fy, fx)); u, w = xx * fx, yy * fy; i, j = np.floor(u).astype(int), np.floor(w).astype(int); a, b = u - i, w - j
        a, b = a ** 3 * (a * (a * 6 - 15) + 10), b ** 3 * (b * (b * 6 - 15) + 10); i0, i1, j0, j1 = i % fx, (i + 1) % fx, j % fy, (j + 1) % fy
        return (g[j0, i0] * (1 - a) + g[j0, i1] * a) * (1 - b) + (g[j1, i0] * (1 - a) + g[j1, i1] * a) * b
    def fbm(f, seed, octaves=6, fy=None):
        t = s = 0; amp = 1
        for o in range(octaves):
            if f * 2 ** o > size // 2: break
            t = t + amp * value(f * 2 ** o, (fy or f) * 2 ** o, seed + o * 17); s += amp; amp *= .5
        return t / s
    st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    def ramp(t, *stops):
        t = np.clip(t, 0, 1)[..., None]; out = np.zeros((size, size, 3)) + hx(stops[0][1])
        for (a, p), (b, q) in zip(stops, stops[1:]): k = np.clip((t - a) / (b - a), 0, 1); out = np.where(t >= a, hx(p) * (1 - k) + hx(q) * k, out)
        return out
    def save(name, col, ro, h, k, web=1024, relief=512):
        img = lambda x: Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype('uint8'))
        gx, gy = ((np.roll(h, -1, a) - np.roll(h, 1, a)) * k * size / 1024 for a in (1, 0)); n = np.stack([-gx, gy, np.ones_like(gx)], -1); n = n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
        img(col).save(f'{kit.TEX}/{name}-color.png'); img(n).save(f'{kit.TEX}/{name}-normal.png'); img(ro).save(f'{kit.TEX}/{name}-rough.png')
        img(col).resize((web, web), Image.LANCZOS).save(f'{kit.OUT}/{name}-color.webp', quality=82, method=6)
        img(np.dstack([n[..., :2], np.clip(ro, 0, 1)])).resize((relief, relief), Image.LANCZOS).save(f'{kit.OUT}/{name}-nr.webp', quality=86, method=6)

    # enamel of the doors: deep blue, brushed on by hand, without a chip
    base, brush, peel = fbm(5, 1, 6), fbm(120, 2, 3, 3), fbm(150, 3, 2)
    save('gatepaint', ramp(base * .6 + brush * .4, (0, '#0B2E57'), (.5, '#0F3D70'), (1, '#174E8A')), .2 + .1 * base + .06 * brush, brush * .12 + peel * .07 + base * .1, 4, 512)
    # new limestone, just cut: warm, even, with faint beds
    base, bed, grain = fbm(5, 11, 7), fbm(3, 12, 6, 14), fbm(200, 13, 2)
    save('gatenew', ramp(base * .5 + bed * .5, (.1, '#A99F8A'), (.5, '#BDB49F'), (.9, '#CEC7B4')) * (.93 + .12 * grain[..., None]), .56 + .14 * base, base * .3 + grain * .09, 3.5, 512)

    # old limestone: rain streaks, soot under the ledges, fine pits
    base, streak, soot, pit, crack = fbm(5, 41, 7), fbm(22, 42, 5, 2), fbm(3, 43, 6), fbm(110, 44, 2), st(.978, .994, 1 - np.abs(fbm(3, 45, 7) - .5) * 2) * st(.5, .7, fbm(2, 46, 3))
    lichen = st(.66, .72, fbm(11, 47, 5)) * st(.4, .6, fbm(3, 48, 4))
    col = ramp(base, (0, '#55544C'), (.5, '#7B796D'), (1, '#9A9788')) * (1 - .5 * st(.45, .8, streak)[..., None]) * (1 - .4 * st(.45, .75, soot)[..., None]) * (.88 + .2 * pit[..., None]) * (1 - .6 * crack[..., None])
    save('gateold', col * (1 - .35 * lichen[..., None]) + hx('#6A6C50') * .35 * lichen[..., None], .72 + .2 * base, base * .9 + pit * .16 - crack * .8 - st(.74, .84, pit) * .25, 7)
    # paving of the street: 4 m, slabs laid in courses, puddles where they sank
    rows = 7; r = np.random.default_rng(5); d = np.full((size, size), 9.); cell = np.zeros((size, size)); ry = yy * rows; row = np.floor(ry).astype(int) % rows; fy = ry % 1
    for j in range(rows):
        cuts = np.sort((np.arange(5) + r.uniform(-.17, .17, 5) + j * .5) / 5 % 1); sel = row == j; x = xx[sel]; k = np.searchsorted(cuts, x) % 5
        dx = np.min(np.abs((x[:, None] - cuts[None] + .5) % 1 - .5), 1); d[sel] = np.minimum(dx, np.minimum(fy[sel], 1 - fy[sel]) / rows); cell[sel] = r.random(5)[k]
    joint = st(.0012, .0042, d + (fbm(40, 21, 3) - .5) * .003); base, agg = fbm(6, 22, 7), fbm(170, 23, 2); sunk = st(.5, .6, fbm(3, 24, 6) * .8 + (1 - cell) * .22); crack = st(.972, .992, 1 - np.abs(fbm(3, 25, 7) - .5) * 2) * st(.55, .7, fbm(2, 26, 3))
    col = ramp(base * .7 + cell * .3, (0, '#26292A'), (.5, '#3A3D3D'), (1, '#525350')) * (.82 + .36 * agg[..., None]) * (.25 + .75 * joint[..., None]) * (1 - .55 * crack[..., None]) * (1 - .42 * sunk[..., None])
    moss = (1 - joint) * st(.45, .7, fbm(9, 27, 4)); col = col * (1 - moss[..., None] * .7) + hx('#2C3620') * moss[..., None] * .7
    h = joint * .8 + base * .5 + agg * .16 + cell * .25 - crack * .5
    save('gatepave', col, np.clip((.5 + .25 * base) * (1 - sunk) + .035, 0, 1), h * (1 - sunk) + .55 * sunk, 7)
    # steps: worn stone, a joint every 1.2 m
    u = xx * 2 % 1; joint = st(.0012, .004, np.minimum(u, 1 - u) / 2); base, pit, worn = fbm(6, 31, 7), fbm(90, 32, 3), fbm(3, 33, 5)
    save('gatestep', ramp(base * .75 + .25 * worn, (0, '#4C4C47'), (.5, '#6B6A62'), (1, '#8A887C')) * (.86 + .24 * pit[..., None]) * (.35 + .65 * joint[..., None]), .2 + .5 * st(.35, .65, worn) * (.6 + .4 * base), joint * .7 + base * .5 + pit * .22 - st(.68, .8, pit) * .4, 7)

    # enamel badge of the project, new: no cracks
    n = 1536; im = Image.new('RGB', (n, n), '#16314F'); c = n / 2; R = c / .93; dr = ImageDraw.Draw(im); disc = lambda q, f: dr.ellipse((c - q, c - q, c + q, c + q), fill=f)
    gold, cream, navy = '#C79B4A', '#E6DFCB', '#0E3766'
    disc(c * 1.5, navy); disc(R * .89, gold); disc(R * .875, navy); disc(R * .665, gold); disc(R * .62, cream); disc(R * .6, '#0B2B52')
    for k in range(64):   # engraved rays behind the star
        a = PI * k / 32; dr.line([(c + R * .2 * math.sin(a), c - R * .2 * math.cos(a)), (c + R * .585 * math.sin(a), c - R * .585 * math.cos(a))], fill='#174A82', width=8)
    def ring_text(s, q, size_, mid, step, flip=False):
        f = ImageFont.truetype(f'{kit.HERE}/fonts/Cutive-Regular.ttf', size_)
        for i, ch in enumerate(s):
            a = mid + (i - (len(s) - 1) / 2) * step * (-1 if flip else 1); g = Image.new('L', (size_ * 2,) * 2, 0); ImageDraw.Draw(g).text((size_, size_), ch, font=f, fill=255, anchor='mm', stroke_width=3)
            g = g.rotate(-math.degrees(a) + (180 if flip else 0), resample=Image.BICUBIC); im.paste(Image.new('RGB', g.size, cream), (int(c + q * math.sin(a) - size_), int(c - q * math.cos(a) - size_)), g)
    ring_text('RE:NASCIDO', R * .765, int(R * .2), 0, .215); ring_text('O MULTIPLAYER DE VOLTA', R * .77, int(R * .118), PI, .1, True)
    for s in (-1, 1):
        for q, f in ((.05, gold), (.026, cream)): x, y = c + R * .77 * math.sin(s * 1.42), c - R * .77 * math.cos(s * 1.42); dr.polygon([(x + R * q * math.sin(PI * i / 5) * (1 if i % 2 == 0 else .42), y - R * q * math.cos(PI * i / 5) * (1 if i % 2 == 0 else .42)) for i in range(10)], fill=f)
    size = 1024; yy, xx = np.mgrid[0:size, 0:size] / size; a = np.asarray(im.resize((size, size), Image.LANCZOS)) / 255.; save('gatebadge', a, np.full((size, size), .16), a.mean(-1) * .35, 2, 512)


# ---------------------------------------------------------------- light
TEAL, AMBER, SIGN = (.36, .7, .95), (1, .6, .27), (.86, .95, 1)


def lights():
    MOON.append(light('SUN', (-15, 22, 17), 1.5, TEAL, .03, (0, 6, 0)))                              # rakes the front: every joint throws a shadow
    MOON.append(light('SUN', (13, 17, -19), 3.2, (.5, .78, 1), .03, (0, 6, 0)))                    # and an edge from behind
    MOON.append(light('AREA', (0, 26, 16), 3800, TEAL, .1, (0, 0, 2), shape='RECTANGLE', size=34, size_y=22))
    for p, e, s in LAMPS: WARM.append(light('POINT', p, e, AMBER, s))
    x, y, z = NODES['sign'][:3]
    WARM.append(light('AREA', (x, y, z + .32), 330, SIGN, .1, (x, y - 1.2, z + 5), shape='RECTANGLE', size=6.6, size_y=1.1)); WARM.append(light('AREA', (x, y - .2, z + .3), 120, SIGN, .1, (x, y - 3, z + .1), shape='RECTANGLE', size=6.4, size_y=.3))
    # the hall: morning through the great window, lamps, and a soft light over the doors
    WARM.append(light('AREA', (0, 4.9, -17.0), 1100, (1, .74, .44), .1, (0, 2.6, -3), shape='RECTANGLE', size=3.7, size_y=4)); WARM.append(light('AREA', (0, 8.2, -8), 750, (1, .74, .46), .1, (0, 0, -8), shape='RECTANGLE', size=5, size_y=14))
    WARM.append(light('SPOT', (0, 3.1, -7.2), 2200, (1, .7, .38), .25, (0, 1.1, 4), spot_size=1.1, spot_blend=.6))
    if OPEN: WARM.append(light('SPOT', SPILL, 9000, (1, .71, .38), .12, (0, .3, 5), spot_size=2.4, spot_blend=.5))   # the site draws this one by itself, as the doors move


def state(which):
    a, b = which in ('storm', 'all'), which in ('lamps', 'all')
    for o in MOON: o.hide_render = not a
    for o in WARM: o.hide_render = not b
    emit('sky', (.16, .27, .34), .3 if a else 0); emit('lamp', (1, .6, .28), 14 if b else 0); emit('sign', (.9, .96, 1), 11 if b else 0)
    emit('warm', (1, .6, .26), 2.6 if b else 0); emit('window', (1, .55, .22), 2.2 if b else 0); emit('hall', (1, .76, .46), 7 if b else 0)
    world(TEAL, .02 if a else 0)


def finish_materials():
    """Rain on everything old, and no stains on what is new."""
    for name in WET + CLEAN:
        m = bpy.data.materials.get(name)
        if not m: continue
        nt = m.node_tree; b = nt.nodes['Principled BSDF']; rp = next(n for n in nt.nodes if n.type == 'VALTORGB').color_ramp
        if name in CLEAN: rp.elements[0].color = (.86, .86, .86, 1); continue
        rp.elements[0].color = (.3, .31, .32, 1); rp.elements[1].color = (.78, .8, .82, 1)
        ln = b.inputs['Roughness'].links[0]; src = ln.from_socket; mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = (.02, .5) if name in ('gatepave', 'gatestep') else (.3, .8)
        nt.links.new(src, mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    m = bpy.data.materials['warm']; nt = m.node_tree; b = nt.nodes['Principled BSDF']; geo, sep, wv, rmp, mul = (nt.nodes.new(x) for x in ('ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeTexWave', 'ShaderNodeValToRGB', 'ShaderNodeMix'))
    wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 1.6; wv.inputs['Detail'].default_value = 3; wv.bands_direction = 'X'
    no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 1.7; nt.links.new(geo.outputs['Position'], wv.inputs['Vector']); nt.links.new(geo.outputs['Position'], no.inputs['Vector']); nt.links.new(no.outputs[0], rmp.inputs[0])
    rmp.color_ramp.elements[0].position, rmp.color_ramp.elements[0].color, rmp.color_ramp.elements[1].position, rmp.color_ramp.elements[1].color = .3, (.32, .13, .035, 1), .72, (1, .66, .3, 1)
    mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = .55; nt.links.new(rmp.outputs[0], mul.inputs[6]); nt.links.new(wv.outputs[0], mul.inputs[7]); nt.links.new(mul.outputs[2], b.inputs['Emission Color'])
    for (g, mat), o in kit.OBJ.items():
        if mat in ('warm', 'window', 'hall'): o.visible_shadow = o.visible_diffuse = False
        if mat == 'sign': o.visible_diffuse = False
        if g == 'shell':   # quads of one wall become one surface, or every joint would leak in the light map
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0015); bm.to_mesh(o.data); bm.free()


def weather(view):
    """Only for the photos: mist that shows the light, and rain in front of the camera."""
    if os.environ.get('FOG', '1') != '0':
        def volume(name, x0, x1, y0, y1, z0, z1, density, ani):
            v = [(x, y, z) for y in (y0, y1) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]; me = bpy.data.meshes.new(name); me.from_pydata([V(*p) for p in v], [], [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)])
            o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
            out, sc = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeVolumeScatter'); sc.inputs['Density'].default_value = density; sc.inputs['Anisotropy'].default_value = ani; nt.links.new(sc.outputs[0], out.inputs['Volume']); me.materials.append(m)
        k = float(os.environ.get('FOG', '1')); volume('mist', -24, 24, -.5, 21, -.02, 24, .0032 * k, .4); volume('inside', -5, 5, PY + .02, 8.4, -17.3, -.32, .016 * k, .3)
    if os.environ.get('RAIN', '1') == '0': return
    r = random.Random(1); eye = Vector(view[0]); v, f = [], []
    fwd = (Vector(view[1]) - eye); fwd.y = 0; fwd.normalize(); side = Vector((-fwd.z, 0, fwd.x))
    for i in range(5200):
        d = r.uniform(1.6, 17); p = eye + fwd * d + side * r.uniform(-.75, .75) * d * (1.6 if view[2] < 60 else 1); p.y = r.uniform(0, 12)
        if p.z < EZ + .5 and p.y < ENT + 1.7 and abs(p.x) < EX: continue
        L, w = r.uniform(.18, .42), .0006 + .00036 * d; a = p + Vector((.035 * L, L, 0)); k = len(v)
        v += [tuple(V(*(p - side * w))), tuple(V(*(p + side * w))), tuple(V(*(a + side * w))), tuple(V(*(a - side * w)))]; f.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new('rain'); me.from_pydata(v, [], f); o = bpy.data.objects.new('rain', me); bpy.context.collection.objects.link(o); o.visible_shadow = o.visible_diffuse = False
    m = bpy.data.materials.new('rain'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out, mx, tr, di, tl = (nt.nodes.new(x) for x in ('ShaderNodeOutputMaterial', 'ShaderNodeMixShader', 'ShaderNodeBsdfTransparent', 'ShaderNodeBsdfTranslucent', 'ShaderNodeBsdfDiffuse'))
    ad = nt.nodes.new('ShaderNodeAddShader'); mx.inputs[0].default_value = .13; nt.links.new(di.outputs[0], ad.inputs[0]); nt.links.new(tl.outputs[0], ad.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(ad.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); me.materials.append(m)


def finishing(name):
    """What the site does after drawing: glow around the lights, vignette, and a little grain."""
    from PIL import Image, ImageFilter
    im = Image.open(f'{kit.CACHE}/{name}.png').convert('RGB'); w, h = im.size; a = np.asarray(im).astype(np.float32) / 255; hot = np.clip((a.max(-1, keepdims=True) - .72) / .28, 0, 1) ** 2 * a; glow = 0
    for r, k in ((.006, .3), (.018, .22), (.05, .17), (.12, .12)):
        glow = glow + k * np.stack([np.asarray(Image.fromarray((hot[..., i] * 255).astype('uint8')).resize((w // 4, h // 4)).filter(ImageFilter.GaussianBlur(r * h / 4)).resize((w, h), Image.BICUBIC)) / 255. for i in range(3)], -1)
    a = 1 - (1 - a) * (1 - glow); yy, xx = np.mgrid[0:h, 0:w]; d = np.hypot(xx / w - .5, (yy / h - .5) * .92); t = np.clip((d - .34) / .54, 0, 1); a = a * (1 - .5 * (t * t * (3 - 2 * t)))[..., None]
    a = a + (np.random.default_rng(1).random((h, w, 1)) - .5) * .022
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8')).save(f'{kit.OUT}/{name}.webp', quality=84, method=6)


VIEWS = {  # position, target, vertical fov, frame centre
    'arrive': ((-3.2, 1.35, 15.5), (-.2, 8.2, 3), 42, (.55, .5)),
    'front': ((0, 1.7, 15), (0, 4.4, 0), 40, (.5, .5)),
    'door': ((0, 1.9, 9.6), (0, 3.2, 0), 38, (.5, .5)),
    'leaf': ((-1.6, 2.1, 3.2), (-.5, 2.6, -.1), 44, (.5, .5)),
    'final': ((-.7, 1.5, 13.2), (0, 3.25, 0), 35, (.7, .52)),
    'near': ((-.5, 1.7, 9.2), (0, 2.9, 0), 36, (.68, .5)),
    'tall': ((0, 1.6, 14.5), (0, 3.2, 0), 50, (.5, .3)),
    'wide': ((-2, 2.2, 27), (0, 9.5, 0), 56, (.5, .5)),
    'capital': ((-4.6, 3.2, 7.2), (-2.4, 6.9, 2.6), 34, (.5, .5)),
}


def distant():
    """Pieces far from the camera keep long faces: the light of `kit.assemble` needs points every half metre only up close."""
    for (g, mat) in [k for k in kit.PARTS if k[0] == 'obj' and k[1] not in ('sheet', 'flag', 'brass', 'gold', 'leaf')]:
        p = kit.PARTS[(g, mat)]; v = np.array(p.v); near, away = [], []
        for f in p.f:
            x, y, z = v[f].mean(0); (away if y > ENT + 1.7 or abs(x) > 7.8 or z < -.6 or z > 9 else near).append(f)
        if away:
            q = part('coarse', mat); q.v, q.f = p.v, away; p.f = near
    return [k for k in kit.PARTS if k[0] == 'coarse']


def assemble():
    coarse = distant(); kit.assemble()
    for k in coarse:
        o = kit.OBJ.pop(k); me = o.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        for lim in (5, 2.6):
            e = [x for x in bm.edges if x.calc_length() > lim]
            if e: bmesh.ops.subdivide_edges(bm, edges=e, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(me); bm.free(); me.shade_smooth()
        bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_auto_smooth(angle=.62); o.select_set(False); kit.OBJ[('obj', k[1] + '~')] = o
    for k in [k for k in kit.OBJ if k[0] == 'obj' and not k[1].endswith('~')]:
        me = kit.OBJ[k].data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(me); bm.free()
    if os.environ.get('COUNT'):
        n = {k: sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o in kit.OBJ.items()}; print(*sorted(n.items(), key=lambda x: -x[1])[:16], 'tris', sum(n.values()), sep='\n')


def build():
    kit.reset(); WARM.clear(); MOON.clear(); LAMPS.clear()
    gate(); portico(); approach(); building(); hall(); street(); ivy(); far(); assemble(); finish_materials(); lights()
    NODES['lantern'] = [EX + .48, PY + 1.02 + 2.86, PZ + N * RUN - .6]


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'pack': kit.pack('gate')
    elif a[0] == 'textures': textures()
    else:
        build()
        if a[0] == 'photo':
            v = VIEWS[a[6] if len(a) > 6 else 'front']; weather(v); state(a[5] if len(a) > 5 else 'all'); kit.photo(a[1], int(a[2]), int(a[3]), int(a[4]), v)
        elif a[0] == 'still': v = VIEWS[a[5]]; weather(v); state('all'); kit.photo(a[1], int(a[2]), int(a[3]), int(a[4]), v); finishing(a[1])
        else: kit.bake('gate', state, int(a[1]), int(a[2]))
