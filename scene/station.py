"""The main hall of the home page: a ruined police station at night, lit by the moon and by what is left of the power.

  python station.py photo <name> <w> <h> <spp> [state] [view]
  python station.py bake <light map size> <spp>     then     python station.py pack
"""
import math
import random
import sys

import kit
from kit import (NODES, R, T, V, Vector, box, cable, cloth, cornice, cycles, emit, lathe, light, moulding, np, os, part, prism, quad, rock, rubble, text, tube, world)

NAVE, WALL, GAL, PLAT, ROOF = 6.0, 9.5, 4.6, .6, 13.0      # half widths, gallery floor, raised floor of the statue, roof
FRONT, STEP, BACK = 13.0, -5.5, -20.5
BAYS = [11, 6.5, 2, -2.5, -7, -11.5, -16, BACK]
SX, SY, SZ = 0, 3.3, -12.2                                 # feet of the statue
LAMPS, SPOTS = [], []
wood, stone = 'mahogany', 'pale'


# ---------------------------------------------------------------- pieces of the building
def plane(mat, a, b, c, d, step=1.1, g='shell', to=None):
    """Flat rectangle with enough vertices for the light map to follow."""
    A, B, D = map(Vector, (a, b, d))
    quad(g, mat, a, b, c, d, max(1, round((B - A).length / step)), max(1, round((D - A).length / step)), to=to)


def side_wall(sx, x, z0, z1, y0, y1, mat, inward=True, holes=()):
    """Wall along z at x (z0 > z1), seen from the nave. holes = [(z centre, width, y0, y1)]"""
    def put(a, b, c, d):
        if a - b < .01 or d - c < .01: return
        p = [(sx * x, c, a), (sx * x, c, b), (sx * x, d, b), (sx * x, d, a)]
        plane(mat, *p, to=(0 if inward else sx * 99, (c + d) / 2, (a + b) / 2))
    z = z0
    for c, w, h0, h1 in sorted(holes, reverse=True):
        put(z, c + w / 2, y0, y1); put(c + w / 2, c - w / 2, y0, max(y0, h0)); put(c + w / 2, c - w / 2, min(y1, h1), y1); z = c - w / 2
    put(z, z1, y0, y1)


def balusters(a, b, ya, yb, gap=.235, h=.86, mat=wood, g='obj', broken=()):
    """Turned balusters and rails from a to b (x, z)."""
    A, B = Vector((a[0], ya, a[1])), Vector((b[0], yb, b[1]))
    L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(L / gap)); k = h / .86
    prof = [(.045, 0), (.045, .05), (.022, .08), (.03, .12), (.058, .24), (.05, .32), (.024, .44), (.02, .52), (.036, .56), (.022, .6), (.045, .64), (.045, .68)]
    segs = 8
    if min(ya, yb) > 3: prof, segs = [(.045, 0), (.045, .05), (.024, .09), (.057, .25), (.022, .46), (.036, .56), (.022, .61), (.045, .68)], 6  # far from the camera
    for i in range(n):
        if i in broken: continue
        p = A.lerp(B, (i + .5) / n)
        lathe(g, mat, [(r, y * k) for r, y in prof], segs, T(p.x, p.y + .09, p.z), False)
    ang, pitch, S = math.atan2(-(b[1] - a[1]), b[0] - a[0]), math.atan2(yb - ya, L), (B - A).length
    m = T(*A) @ T(ry=ang) @ T(rz=pitch)
    box(g, mat, 0, S, 0, .09, -.085, .085, m, .012)
    if not broken:
        box(g, mat, 0, S, h - .1, h - .05, -.06, .06, m, .01); box(g, mat, 0, S, h - .05, h + .02, -.095, .095, m, .025)
    else:  # the rail snapped where the balusters are missing
        x0, x1 = min(broken) / n * S, (max(broken) + 1) / n * S
        for u0, u1 in ((0, x0 + .1), (x1 - .05, S)): box(g, mat, u0, u1, h - .1, h + .02, -.09, .09, m, .02)
        box(g, mat, 0, (x1 - x0) * .8, -.05, .05, -.09, .09, m @ T(x0 + .1, h - .05, .05, rz=-.9, ry=.3), .02)


def newel(x, z, y, h=1.2, w=.42, mat=wood):
    m = T(x, y, z)
    box('obj', mat, -w / 2 - .05, w / 2 + .05, 0, .14, -w / 2 - .05, w / 2 + .05, m, .02)
    box('obj', mat, -w / 2, w / 2, .14, h - .16, -w / 2, w / 2, m, .025)
    for a in range(4):
        r = m @ T(ry=a * math.pi / 2); box('obj', mat, -w * .32, w * .32, .24, h - .28, w / 2 - .005, w / 2 + .018, r, .012)
    box('obj', mat, -w / 2 - .04, w / 2 + .04, h - .16, h - .1, -w / 2 - .04, w / 2 + .04, m, .015)
    box('obj', mat, -w / 2 - .08, w / 2 + .08, h - .1, h, -w / 2 - .08, w / 2 + .08, m, .03)


def sconce(x, y, z, side, e=60):
    m = T(x, y, z, ry=side)
    box('obj', 'brass', -.06, .06, -.2, .16, 0, .025, m, .01)
    tube('obj', 'brass', [(0, -.08, .02), (0, -.16, .1), (0, -.12, .19), (0, -.02, .22)], .013, 7, m)
    lathe('obj', 'brass', [(.02, -.02), (.055, 0), (.07, .035), (.062, .045)], 12, m @ T(0, 0, .22), False)
    lathe('light', 'lamp', [(.05, .03), (.085, .1), (.105, .2), (.115, .23)], 14, m @ T(0, 0, .22), False)
    lathe('light', 'lamp', [(.112, .23), (.1, .2), (.08, .1), (.02, .04)], 14, m @ T(0, 0, .22), False)
    LAMPS.append((tuple(m @ Vector((0, .3, .24))), e, .07))


def pilaster(sx, z, y0, y1, w=.62, d=.26, mat=wood):
    m = T(sx * NAVE, 0, z, ry=-sx * math.pi / 2)
    box('obj', mat, -w / 2 - .09, w / 2 + .09, y0, y0 + .3, 0, d + .1, m, .03); box('obj', mat, -w / 2 - .05, w / 2 + .05, y0 + .3, y0 + .42, 0, d + .05, m, .03)
    box('obj', mat, -w / 2, w / 2, y0 + .42, y1 - .36, 0, d, m, .03)
    box('obj', mat, -w * .3, w * .3, y0 + 1.25, y1 - .7, d - .01, d + .02, m, .015); box('obj', mat, -w * .3, w * .3, y0 + .55, y0 + 1.1, d - .01, d + .02, m, .015)
    for i, (o, h) in enumerate(((.04, .1), (.09, .12), (.14, .14))):
        box('obj', mat, -w / 2 - o, w / 2 + o, y1 - .36 + i * .12, y1 - .36 + i * .12 + h, 0, d + o, m, .02)


def door(m, w, h, mat=wood, open_=0.0):
    """Double door with a pediment. open_ in radians."""
    for s in (-1, 1):
        box('obj', mat, s * (w / 2 + .02), s * (w / 2 + .24), 0, h + .06, -.06, .16, m, .03); box('obj', mat, s * (w / 2 + .07), s * (w / 2 + .19), .3, h - .1, .15, .19, m, .015)
        box('obj', mat, s * (w / 2 - .01), s * (w / 2 + .28), 0, .26, -.06, .21, m, .03)
        lm = m @ T(s * w / 2, 0, .02, ry=s * open_); lw = w / 2
        x0, x1 = (0, lw) if s < 0 else (-lw, 0)
        box('obj', mat, x0, x1, .01, h, -.035, .035, lm, .008)
        for y0, y1, gl in ((.12, .62, 0), (.74, 1.02, 0), (1.14, h - .14, 1)):
            box('obj', mat, x0 + .1, x1 - .1, y0, y1, .03, .055, lm, .02)
            if gl: box('obj', 'black', x0 + .17, x1 - .17, y0 + .07, y1 - .07, .05, .06, lm)
        k = x1 - .07 if s < 0 else x0 + .07
        tube('obj', 'brass', [(k, .98, .05), (k, 1, .1), (k, 1.2, .1), (k, 1.22, .05)], .012, 7, lm)
    box('obj', mat, -w / 2 - .32, w / 2 + .32, h + .06, h + .2, -.06, .24, m, .03); box('obj', mat, -w / 2 - .4, w / 2 + .4, h + .2, h + .28, -.06, .32, m, .025)
    lathe('obj', mat, [(.62, 0), (.62, .16), (.5, .2), (.5, 0)], 18, m @ T(0, h + .28, .02) @ T(rx=math.pi / 2), False, -math.pi / 2, math.pi / 2)
    lathe('obj', mat, [(.5, .06), (.01, .06)], 18, m @ T(0, h + .28, .02) @ T(rx=math.pi / 2), False, -math.pi / 2, math.pi / 2)


def board(m, w, h, seed):
    r = random.Random(seed)
    box('obj', wood, -w / 2, w / 2, 0, h, 0, .05, m, .015); box('obj', 'cardboard', -w / 2 + .07, w / 2 - .07, .07, h - .07, .045, .055, m)
    for i in range(int(w * h * 7)):
        a, b = r.choice(((.21, .29), (.15, .2), (.29, .21), (.1, .1)))
        cx, cy = r.uniform(-w / 2 + .2, w / 2 - .2), r.uniform(.2, h - .2)
        box('obj', r.choice(('paper', 'paper', 'paper', 'folder', 'white')), -a / 2, a / 2, -b / 2, b / 2, 0, .003, m @ T(cx, cy, .057 + i * .0006, rz=r.uniform(-.12, .12)))


def upper_rail(sx):
    """Third level: iron railing with square panels."""
    for zz in np.arange(FRONT - .6, BACK, -.9):
        box('obj', 'iron', sx * (NAVE - .06), sx * NAVE, 8.92, 9.86, zz - .025, zz + .025); box('obj', 'iron', sx * (NAVE - .05), sx * (NAVE - .02), 9.1, 9.65, zz - .12, zz - .78)
    for y in (9.02, 9.74, 9.86): box('obj', 'iron', sx * (NAVE - .07), sx * (NAVE + .01), y - .025, y + .025, FRONT, BACK)


def shell():
    gone = {(-1, 4, 1)}.union(*(getattr(M, 'FALLEN', ()) for M in PIECES))
    # floors: main level, raised level of the statue, the two ramps
    plane('tile', (-NAVE, 0, FRONT), (NAVE, 0, FRONT), (NAVE, 0, -1.6), (-NAVE, 0, -1.6)); plane('tile', (-3, 0, -1.6), (3, 0, -1.6), (3, 0, STEP), (-3, 0, STEP))
    for sx in (-1, 1):
        a, b = sorted((sx * 3, sx * NAVE)); plane('tile', (a, 0, -1.6), (b, 0, -1.6), (b, PLAT, STEP), (a, PLAT, STEP), .7)
    h0, h1, up = SZ + 2.14, SZ - 1.75, (0, 50, -10)  # raised floor, with the shaft of the passage left open
    for x0, x1, z0, z1 in ((-NAVE, NAVE, STEP, h0), (-NAVE, -.62, h0, h1), (.62, NAVE, h0, h1), (-NAVE, NAVE, h1, BACK)): plane('tile', (x0, PLAT, z0), (x1, PLAT, z0), (x1, PLAT, z1), (x0, PLAT, z1), to=up)
    # mosaic, set in the floor in front of the desk
    quad('obj', 'crest', (-2.5, .006, 3.9), (2.5, .006, 3.9), (2.5, .006, .15), (-2.5, .006, .15), 24, 18, None, (1, 1))
    for k, c in ((2.62, 'black'), (2.9, 'brass')):  # frame lines around it
        for s in (-1, 1): box('obj', c, s * k - .03, s * k + .03, 0, .005, .02, 4.03); box('obj', c, -k, k, 0, .005, 2.03 + s * (k - .62) - .03, 2.03 + s * (k - .62) + .03)

    doors = {-1: {1: 0, 3: .5}, 1: {2: 1.25, 4: 0}}
    for sx in (-1, 1):
        holes = [((BAYS[i] + BAYS[i + 1]) / 2, 1.75, 0, 2.5 + (PLAT if BAYS[i] < STEP else 0)) for i in doors[sx]]
        side_wall(sx, NAVE, FRONT, BACK, 1.2, GAL - .4, stone, True, holes); side_wall(sx, NAVE, FRONT, BACK, 0, 1.2, 'dado', True, holes)
        moulding('obj', wood, [(sx * NAVE, FRONT), (sx * NAVE, BACK)][::sx], cornice(1.16, .12, .07)); moulding('obj', wood, [(sx * NAVE, FRONT), (sx * NAVE, BACK)][::sx], [(.05, 0), (.05, .2), (.02, .24), (0, .25)])
        # a dark room behind each open door
        for i in doors[sx]:
            c, y = (BAYS[i] + BAYS[i + 1]) / 2, PLAT if BAYS[i] < STEP else 0
            door(T(sx * NAVE, y, c, ry=-sx * math.pi / 2), 1.7, 2.45, wood, doors[sx][i])
            for q in ([(sx * NAVE, y, c + 1.4), (sx * WALL, y, c + 1.4), (sx * WALL, y, c - 1.4), (sx * NAVE, y, c - 1.4)], [(sx * WALL, y, c + 1.4), (sx * WALL, y, c - 1.4), (sx * WALL, y + 3, c - 1.4), (sx * WALL, y + 3, c + 1.4)],
                      [(sx * NAVE, y, c - 1.4), (sx * WALL, y, c - 1.4), (sx * WALL, y + 3, c - 1.4), (sx * NAVE, y + 3, c - 1.4)]):
                plane('plaster', *q, to=(sx * 7.7, y + 1.5, c))
        for z in BAYS[:-1]: pilaster(sx, z, PLAT if z < STEP else 0, GAL - .38)
        for i, z in enumerate(BAYS[:-1]):
            if i not in (0,): sconce(sx * (NAVE - .27), 3.05 + (PLAT if z < STEP else 0) * .5, z, -sx * math.pi / 2)
        for i in range(len(BAYS) - 1):
            if i in doors[sx] or any((sx, i) in getattr(M, 'SKIP_BOARDS', ()) for M in PIECES): continue
            c = (BAYS[i] + BAYS[i + 1]) / 2; board(T(sx * (NAVE - .005), 1.45 + (PLAT if c < STEP else 0), c, ry=-sx * math.pi / 2), 2.1, 1.25, i * 7 + sx)

        # entablature and the gallery on top of it
        ln = [(sx * NAVE, FRONT), (sx * NAVE, BACK)][::sx]
        moulding('obj', wood, ln, [(0, GAL - .44), (.1, GAL - .43), (.12, GAL - .3), (.2, GAL - .27), (.22, GAL - .18), (.34, GAL - .1), (.36, GAL), (.36, GAL + .04), (0, GAL + .05)])
        z = FRONT - .3
        while z > BACK: box('obj', wood, sx * (NAVE - .2), sx * (NAVE - .3), GAL - .27, GAL - .16, z, z - .11, None, .01); z -= .24
        a, b = sorted((sx * (NAVE - .3), sx * WALL)); plane('oak', (a, GAL, FRONT), (b, GAL, FRONT), (b, GAL, BACK), (a, GAL, BACK))
        torn = [h for M in PIECES for h in getattr(M, 'HOLES', [])] if sx > 0 else []
        side_wall(sx, WALL, FRONT, BACK, GAL, 8.9, 'plaster', True, [h for h in ((4.2, 1.1, 5.8, 8), (-4.7, 1.1, 5.8, 8), (-13.7, 1.1, 5.8, 8)) if all(abs(h[0] - t[0]) > (h[1] + t[1]) / 2 for t in torn)] + torn)
        for c in (4.2, -4.7, -13.7):
            if any(abs(c - t[0]) < (1.1 + t[1]) / 2 for t in torn): continue
            p = [(sx * (WALL + .1), 5.8, c + .55), (sx * (WALL + .1), 5.8, c - .55), (sx * (WALL + .1), 8, c - .55), (sx * (WALL + .1), 8, c + .55)]
            quad('light', 'glass', *p, to=(0, 7, c))
            for k in (-.18, .18): box('obj', 'iron', sx * (WALL - .02), sx * (WALL + .06), 5.8, 8, c + k - .02, c + k + .02)
            for k in (6.4, 7, 7.6): box('obj', 'iron', sx * (WALL - .02), sx * (WALL + .06), k - .02, k + .02, c - .55, c + .55)
        plane('plaster', *[(sx * NAVE, 8.9, BACK), (sx * WALL, 8.9, BACK), (sx * WALL, 8.9, FRONT), (sx * NAVE, 8.9, FRONT)], to=(0, 0, 0))
        # arcade: two arches per bay on columns, with the balustrade between their pedestals
        x = NAVE - .12
        for i in range(len(BAYS) - 1):
            z0, z1 = BAYS[i], BAYS[i + 1]; L = z0 - z1
            for j in (0, 1):
                c, half, sp = z0 - L * (.25 + .5 * j), L / 4 - .2, 7.2
                if (sx, i, j) in gone: continue  # this one fell
                n = 10
                pts = [(c + half * math.cos(math.pi * k / n), sp + half * math.sin(math.pi * k / n)) for k in range(n + 1)]
                for p, q in zip(pts, pts[1:]): prism('obj', stone, [(p[0], p[1]), (q[0], q[1]), (q[0], 8.55), (p[0], 8.55)], sx * (x - .02), sx * (x + .34), 'x')
                for k in range(n):  # archivolt
                    a0, a1 = math.pi * k / n, math.pi * (k + 1) / n
                    prism('obj', stone, [(c + r * math.cos(t), sp + r * math.sin(t)) for r, t in ((half, a0), (half + .16, a0), (half + .16, a1), (half, a1))], sx * (x - .07), sx * x, 'x')
                box('obj', stone, sx * (x - .12), sx * (x + .1), sp + half - .04, sp + half + .34, c - .1, c + .1, None, .03)
                for e in (-1, 1): prism('obj', stone, [(c + e * half, sp), (c + e * (half + .2), sp), (c + e * (half + .2), 8.55), (c + e * half, 8.55)], sx * (x - .02), sx * (x + .34), 'x')
            for j, zz in enumerate((z0, z0 - L / 2)):
                if zz > FRONT - .5: continue
                fallen = (sx, i, j) in gone
                box('obj', stone, sx * (x - .2), sx * (x + .3), GAL + .04, GAL + .98, zz - .24, zz + .24, None, .03)
                box('obj', stone, sx * (x - .25), sx * (x + .35), GAL + .96, GAL + 1.05, zz - .29, zz + .29, None, .025)
                m = T(sx * (x + .06), GAL + 1.05, zz); H = 7.2 - GAL - 1.05
                sh = [(.24, 0), (.24, .05), (.2, .08), (.215, .12), (.17, .17), (.165, H * .5), (.145, H - .3), (.165, H - .28), (.15, H - .25)]
                if fallen: lathe('obj', stone, sh[:5] + [(.16, .5), (.09, .62), (0, .58)], 16, m); continue
                lathe('obj', stone, sh + [(.17, H - .18), (.24, H - .08), (.25, H - .05)], 14, m, False)
                box('obj', stone, -.26, .26, H - .06, H + .02, -.26, .26, m, .02)
                for a in range(8): tube('obj', stone, [(.15 * math.sin(a * .785), H - .24, .15 * math.cos(a * .785)), (.2 * math.sin(a * .785), H - .16, .2 * math.cos(a * .785)), (.235 * math.sin(a * .785), H - .1, .235 * math.cos(a * .785))], .03, 4, m, .02)
            for j in (0, 1):
                a, b = z0 - L * .5 * j - .24, z0 - L * .5 * (j + 1) + .24
                balusters((sx * x, a), (sx * x, b), GAL + .04, GAL + .04, broken=(3, 4, 5) if (sx, i, j) in gone else ())
        moulding('obj', stone, ln, cornice(8.5, .42, .34))
        upper_rail(sx)
        side_wall(sx, 6.7, FRONT, BACK, 8.9, ROOF, 'plaster')
        for zz in BAYS: box('obj', stone, sx * 6.7, sx * 6.42, 8.9, ROOF - .4, zz - .25, zz + .25, None, .03)
    plane(stone, (NAVE, 0, FRONT), (-NAVE, 0, FRONT), (-NAVE, ROOF, FRONT), (NAVE, ROOF, FRONT), to=(0, 3, 0))


def ruins():
    """The roof and the back wall are torn open: this is where the moon comes in."""
    r = random.Random(21)
    zs = [FRONT, 8, 4, .5] + [.5 - .8 * i for i in range(1, 27)] + [BACK - .3]
    hl, hr = [], []
    for z in zs:  # edges of the hole, 0 where the roof is whole
        t = kit.math.sin(max(0, min(1, (1.2 - z) / 15)) * math.pi * .5) if z < 1.2 else 0
        hl.append(-t * 5.1 + r.uniform(-.5, .5) * (t > 0)); hr.append(t * 4.7 + r.uniform(-.55, .55) * (t > 0))
    for i in range(len(zs) - 1):
        for x0, x1, x2, x3 in ((-6.7, hl[i], hl[i + 1], -6.7), (hr[i], 6.7, 6.7, hr[i + 1])):
            a, b, c, d = (x0, ROOF, zs[i]), (x1, ROOF, zs[i]), (x2, ROOF, zs[i + 1]), (x3, ROOF, zs[i + 1])
            quad('shell', 'plaster', d, c, b, a, 4, 1)
            for p, q in ((b, c), (d, a)):
                if abs(p[0]) < 6 and abs(q[0]) < 6: quad('obj', 'concrete', p, q, (q[0], ROOF + .4, q[2]), (p[0], ROOF + .4, p[2])); quad('obj', 'concrete', q, p, (p[0], ROOF + .4, p[2]), (q[0], ROOF + .4, q[2]))
        if zs[i] < 0:
            for x in (hl[i], hr[i]):  # bent rods in the broken edge
                if r.random() < .55: tube('obj', 'rust', [(x, ROOF + .15, zs[i]), (x - x * .06, ROOF + .02, zs[i]), (x - x * .1 + r.uniform(-.2, .2), ROOF - r.uniform(.3, 1.1), zs[i] + r.uniform(-.2, .2))], .014, 5)
    for z in (10.8, 6.5, 2): box('obj', wood, -6.7, 6.7, ROOF - .5, ROOF, z - .22, z + .22, None, .04)
    for k, z in enumerate((-2.8, -7.4, -11.8, -16.4)):  # steel arches that held the skylight
        cut = {0: (0, 99), 1: (0, 99), 2: (0, 8), 3: (7, 99)}[k]; n = 16
        def at(i, o):
            a = math.pi * i / n; w = 6.7 - o * .3
            sag = -.9 * math.exp(-((i - 9) / 2.2) ** 2) if k == 1 else 0
            return (-math.cos(a) * w, ROOF - 1.1 + math.sin(a) * (2.3 - o) + sag, z + (.35 * math.sin(i) * .3 if k == 1 else 0))
        for i in range(n):
            if not cut[0] <= i < cut[1]: continue
            for o in (0, .42): tube('obj', 'rust', [at(i, o), at(i + 1, o)], .045, 5)
            tube('obj', 'rust', [at(i, 0), at(i + 1, .42)], .022, 4); tube('obj', 'rust', [at(i, .42), at(i, 0)], .022, 4)
        if cut[1] < 99: tube('obj', 'rust', [at(8, 0), (at(8, 0)[0] + .4, at(8, 0)[1] - .5, z), (at(8, 0)[0] + .5, at(8, 0)[1] - 1.7, z + .2)], .04, 5)
    for z0, z1, x in ((-3, -7.4, -3.4), (-3, -7.4, 3.6), (-7.4, -11.8, 4.2), (-2.8, -11.8, -5)): tube('obj', 'rust', [(x, ROOF + .4, z0), (x * 1.02, ROOF + .2, z1)], .04, 5)
    for a, b, s in (((-5, 12.7, -4), (-1.5, 12, -7.4), 1.6), ((4.8, 12.8, -9), (2, 12.6, -11.8), 2.4), ((-6, 9.4, -8), (-4.2, 11.5, -11.8), 1.1), ((4.2, 11.5, -5.6), (5.9, 9, -9.5), .8)): cable('obj', 'black', a, b, s)
    for x, z, h in ((-2.2, -7.4, 2.4), (3.1, -9.2, 3.3), (-4.4, -13, 2.8), (1.4, -4, 1.7)): tube('obj', 'black', [(x, 12.7, z), (x + .05, 12.7 - h * .5, z + .04), (x - .04, 12.7 - h, z)], .014, 5)

    # back wall: whole at the sides, broken down in the middle, with what is left of the great window
    n = 34; xs = [-6.7 + 13.4 * i / n for i in range(n + 1)]
    top = lambda x: 12.6 - 5.6 * math.exp(-((x - .5) / 3.3) ** 4) + .55 * math.sin(x * 5.1) + .35 * math.sin(x * 11.7 + 1)
    for a, b in zip(xs, xs[1:]):
        c = (a + b) / 2; inside = abs(c) < 1.75
        lo = 6.3 if inside else GAL
        for y0, y1 in (((GAL, 6.3),) if inside else ((GAL, None),)):
            ya, yb = (y1, y1) if y1 else (top(a), top(b))
            quad('shell', stone, (a, y0, BACK), (b, y0, BACK), (b, yb, BACK), (a, ya, BACK), 1, 5)
            if not y1: quad('obj', 'concrete', (a, ya, BACK), (b, yb, BACK), (b, yb + .05, BACK - .5), (a, ya + .05, BACK - .5), to=(c, 40, BACK))
    for sx in (-1, 1):  # jambs and the start of the arch
        box('obj', stone, sx * 1.75, sx * 2.1, 6.1, 9.6 if sx < 0 else 8.4, BACK - .1, BACK + .22, None, .03)
        for k in range(5): a0, a1 = k * .16, (k + 1) * .16; prism('obj', stone, [(sx * rr * math.cos(a), (9.6 if sx < 0 else 8.4) + rr * math.sin(a)) for rr, a in ((1.75, a0), (2.1, a0), (2.1, a1), (1.75, a1))], BACK - .1, BACK + .22) if sx < 0 else None
    box('obj', stone, -2.3, 2.3, 6.05, 6.3, BACK - .1, BACK + .4, None, .04)
    for x, h in ((-1.1, 3.2), (-.45, 2.1), (.2, 2.7), (.85, 1.2), (1.35, 1.9)): tube('obj', 'iron', [(x, 6.3, BACK + .05), (x + .02, 6.3 + h * .7, BACK + .05), (x + r.uniform(-.25, .25), 6.3 + h, BACK + r.uniform(-.1, .3))], .03, 5)
    for y, x1 in ((7, 1.75), (7.7, .5), (8.4, -.7)): box('obj', 'iron', -1.75, x1, y - .025, y + .025, BACK + .02, BACK + .08)
    plane(stone, (-6.7, PLAT, BACK), (6.7, PLAT, BACK), (6.7, GAL, BACK), (-6.7, GAL, BACK), to=(0, 3, 0))

    # the city behind, and the sky
    r = random.Random(5)
    for i in range(26):
        x, z, w, h = r.uniform(-26, 26), r.uniform(-52, -34), r.uniform(3, 7), r.uniform(3, 11)
        box('obj', 'black', x - w / 2, x + w / 2, -2, h, z - 2, z + 2); box('obj', 'black', x - w * .3, x + w * .1, h, h + r.uniform(.5, 2.4), z - 1, z + 1)
    lathe('light', 'sky', [(90, -8), (88, 14), (74, 44), (42, 66), (1, 74)], 32, T(0, 0, -10), False)
    p = part('light', 'sky'); p.f = [tuple(reversed(q)) for q in p.f]

    # rubble under the hole
    rubble('obj', 'concrete', -4.6, PLAT, -9.8, 1.5, 1.8, .95, 95, 1); rubble('obj', 'concrete', 4.9, PLAT, -7.6, 1.1, 1.3, .55, 55, 2, .34); rubble('obj', 'concrete', 2.6, GAL, -18.8, 1.8, 1.1, .7, 60, 3)
    rubble('obj', stone, -5.1, 0, .4, .9, 1.5, .4, 36, 4, .3); rubble('obj', 'concrete', 1.9, PLAT, -8, .8, .5, .2, 24, 6, .22)
    for x, y, z, ry, rz, L in ((-4.2, 1.3, -9.4, .7, .42, 3.4), (-5, 1.1, -10.4, -.4, .2, 2.6), (4.6, 1, -7.9, 2.2, .35, 2.4), (-4.7, .5, .2, 1.1, .3, 1.8)): box('obj', wood, -L / 2, L / 2, -.09, .09, -.12, .12, T(x, y, z, ry=ry, rz=rz), .015)
    for x, z, s in ((-2.6, 1.6, .16), (3.3, .8, .12), (-3.6, 3.4, .1), (4.2, 3.1, .14), (1.4, 5.2, .07), (-1.2, 4.9, .06)): rock('obj', 'concrete', s, T(x, s * .4, z, ry=x), int(x * 100) + 999)


def centre():
    """Piers, counter, stairs, and the statue on its pedestal."""
    for sx in (-1, 1):  # the two great piers
        m = T(sx * 4.15, 0, STEP - .1)
        for w, y0, y1, b in ((.78, 0, .32, .04), (.7, .32, .5, .05), (.56, .5, ROOF + .3, .05)): box('obj', wood, -w, w, y0, y1, -w, w, m, b)
        for a in range(4):
            q = m @ T(ry=a * math.pi / 2)
            for y0, y1 in ((.75, 2.5), (2.75, 5.6), (5.95, 9.6)): box('obj', wood, -.36, .36, y0, y1, .55, .575, q, .02); box('obj', wood, -.28, .28, y0 + .08, y1 - .08, .57, .59, q, .015)
        for y in (2.55, 5.7, 9.7): moulding('obj', wood, [(sx * 4.15 + dx * .56, STEP - .1 + dz * .56) for dx, dz in ((1, 1), (-1, 1), (-1, -1), (1, -1))], cornice(y, .2, .1), None, True)
        # flag on a slanted pole
        f = T(sx * 3.62, 6.7, STEP + .45, ry=sx * .25)
        tube('obj', 'brass', [(0, 0, 0), (-sx * 1.05, 2.05, .65)], .022, 7, f); lathe('obj', 'gold', [(.02, 0), (.055, .05), (.03, .1), (0, .16)], 8, f @ T(-sx * 1.05, 2.03, .65), False)
        sh = kit.Matrix.Identity(4); sh[1][0] = -sx * 1.55; sh[2][0] = -sx * -.0
        cloth('obj', 'flag' if sx < 0 else 'banner', .98, 2.5, f @ T(-sx * .58, 1.12, .36) @ sh, 3 + sx, torn=.28)
    # counter between the piers
    box('obj', wood, -3.6, 3.6, 0, 1.42, STEP - .45, STEP + .1, None, .02); box('obj', wood, -3.6, 3.6, 1.42, 1.5, STEP - .55, STEP + .2, None, .025); box('obj', wood, -3.6, 3.6, 0, .16, STEP + .1, STEP + .15, None, .02)
    for i in range(6): x = -3 + i * 1.2; box('obj', wood, x - .5, x + .5, .26, 1.28, STEP + .09, STEP + .13, None, .03); box('obj', wood, x - .38, x + .38, .38, 1.16, STEP + .12, STEP + .15, None, .025)
    for sx in (-1, 1):  # sides of the ramps, and the balustrades down them
        for x, to in ((3.0, 0), (3.1, 99)): quad('obj', wood, (sx * x, -.02, -1.6), (sx * x, -.02, STEP), (sx * x, PLAT, STEP), (sx * x, .01, -1.6), 6, 2, to=(sx * to, .3, -4))
        newel(sx * 3.05, -1.55, 0); balusters((sx * 3.05, -1.8), (sx * 3.05, -4.85), .04, PLAT); newel(sx * 3.05, -5, .1, 1.45)

    # stairs to the gallery, one on each side of the statue
    N, rise, run, x0, x1, z0 = 24, (GAL - PLAT) / 24, .34, 3.3, 5.75, -8.3
    for sx in (-1, 1):
        for i in range(N):
            z = z0 - i * run; y = PLAT + (i + 1) * rise
            box('obj', stone, sx * x0, sx * x1, max(PLAT, y - .5), y, z, z - run - .02, None, 0); box('obj', 'black', sx * x0, sx * x1, y - .035, y + .006, z + .02, z - .03)
        for x in (x0, x1):
            q = [(z0 + .05, PLAT), (z0 - N * run, PLAT), (z0 - N * run, GAL), (z0 + .05, PLAT + .22)]
            prism('obj', wood, q, sx * x - .07, sx * x + .07, 'x')
        balusters((sx * x0, z0 - .1), (sx * x0, z0 - N * run), PLAT + .24, GAL + .04); newel(sx * x0, z0 + .18, PLAT, 1.35)
        plane('oak', *sorted_quad(sx * 2.9, sx * NAVE, GAL, z0 - N * run, BACK)); plane(stone, (sx * x1, PLAT, z0 - N * run), (sx * 3.1, PLAT, z0 - N * run), (sx * 3.1, GAL, z0 - N * run), (sx * x1, GAL, z0 - N * run), to=(sx * 4, 3, 0))
    plane('oak', (-2.9, GAL, -15.6), (2.9, GAL, -15.6), (2.9, GAL, BACK), (-2.9, GAL, BACK))
    # curved wall that wraps the statue from behind
    lathe('obj', stone, [(3.05, PLAT), (3.05, 1.5), (3.05, 2.6), (3.05, 3.7), (3.05, 4.8), (3.05, 5.35), (2.95, 5.4), (2.95, 5.52), (3.5, 5.52), (3.5, 5.4), (3.4, 5.35), (3.4, PLAT)], 36, T(SX, 0, SZ), False, math.pi * .54, math.pi * 1.46)
    for a, d in ((math.pi * .54, -.2), (math.pi * 1.46, .2)):   # its two ends, beside the stairs
        P = lambda q, y: (SX + q * math.sin(a), y, SZ + q * math.cos(a)); out = (SX + 3.2 * math.sin(a + d), 4, SZ + 3.2 * math.cos(a + d))
        for q0, q1, y0, y1 in ((3.05, 3.4, PLAT, 5.35), (2.95, 3.5, 5.35, 5.52)): quad('obj', stone, P(q0, y0), P(q1, y0), P(q1, y1), P(q0, y1), 1, 8, to=out)
    for a in np.linspace(math.pi * .58, math.pi * 1.42, 8): box('obj', stone, -.14, .14, PLAT, 5.35, -.02, .07, T(SX + 3.05 * math.sin(a), 0, SZ + 3.05 * math.cos(a), ry=a + math.pi), .02)

    pedestal()
    slab(); plate(); statue()
    pole = T(SX + 1.12, 0, SZ + .35, rz=-.03)
    tube('obj', 'steel', [(0, 3.3, 0), (0, 9.1, 0)], .038, 9, pole); lathe('obj', 'brass', [(.04, 9.1), (.07, 9.14), (.05, 9.2), (.085, 9.32), (0, 9.62)], 10, pole, False)
    cloth('obj', 'flag', 1.15, 2.7, pole @ T(.56, 9, -.12, ry=.3), 11, torn=.5, fold=.13)
    for s in (-1, 1): sconce(s * 2.72, 2.4, SZ + 1.3, 0, 34)


def pedestal():
    """Base of the statue: two steps and a drum, the front block with the way into the passage, and the tunnel with its stairs."""
    n = 10
    # pedestal: two steps and a drum, open at the front, where the passage is
    gap = .42
    m = T(SX, 0, SZ)
    for r_, y0, y1 in ((3.0, PLAT, .78), (2.62, .78, .96)): lathe('obj', stone, [(r_, y0), (r_, y1 - .03), (r_ - .03, y1), (r_ - .9, y1)], 44, m, False, gap * .8, 2 * math.pi - gap * .8)
    drum = [(2.12, .96), (2.12, 1.1), (2.04, 1.14), (1.98, 1.2), (1.95, 1.3), (1.95, 2.1), (1.99, 2.14), (2.05, 2.2), (2.14, 2.26), (2.16, 2.34), (2.16, 2.45), (2.1, 2.5), (1.2, 2.5)]
    lathe('obj', stone, drum, 44, m, False, gap, 2 * math.pi - gap)
    lathe('obj', stone, [(1.4, 2.5), (1.4, 2.62), (1.3, 2.68), (1.24, 2.74), (1.24, 3.1), (1.32, 3.18), (1.36, 3.22), (1.36, 3.3), (0, 3.3)], 40, m, False)
    for a in np.linspace(.75, 2 * math.pi - .75, 11): box('obj', stone, -.3, .3, 1.36, 2.04, 1.93, 1.975, m @ T(ry=a), .02)
    fz = SZ + 2.2  # front block that holds the plate and the passage
    for s in (-1, 1): box('obj', stone, s * .62, s * 1.02, PLAT, 2.06, SZ + 1.2, fz, None, .03); box('obj', stone, s * .56, s * 1.08, PLAT, .82, SZ + 1.2, fz + .06, None, .03); box('obj', stone, s * .7, s * .94, .95, 1.9, fz - .01, fz + .025, None, .02)
    prism('obj', stone, [(-1.08, 2.06), (1.08, 2.06), (1.08, 2.52), (-1.08, 2.52)], SZ + 1.1, fz - .34); prism('obj', stone, [(fz + .07, 2.06), (fz + .07, 2.14), (fz - .34, 2.52), (fz - .36, 2.06)], -1.08, 1.08, 'x')
    for i in range(n):  # round top of the passage
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n; p, q = [(.62 * math.cos(a), 1.5 + .5 * math.sin(a)) for a in (a0, a1)]
        prism('obj', stone, [p, q, (q[0], 2.06), (p[0], 2.06)], SZ + 1.2, fz)
    ze = SZ - 1.75  # tunnel: walls, vault and steps that go down to a light
    for s in (-1, 1): quad('obj', 'concrete', (s * .616, -2.4, fz - .205), (s * .616, -2.4, ze), (s * .616, 1.5, ze), (s * .616, 1.5, fz - .205), 9, 9, to=(0, 0, SZ))
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        quad('obj', 'concrete', (.616 * math.cos(a0), 1.5 + .496 * math.sin(a0), fz - .205), (.616 * math.cos(a1), 1.5 + .496 * math.sin(a1), fz - .205), (.616 * math.cos(a1), 1.5 + .496 * math.sin(a1), ze), (.616 * math.cos(a0), 1.5 + .496 * math.sin(a0), ze), 1, 9, to=(0, 1.2, SZ))
    for i in range(13): box('obj', stone, -.62, .62, PLAT - .215 * (i + 1) - .3, PLAT - .215 * (i + .15), fz - .3 - i * .28, fz - .62 - i * .28, None, .012)
    quad('light', 'fog', (-.62, -2.4, ze), (.62, -2.4, ze), (.62, 2, ze), (-.62, 2, ze), to=(0, 0, 0))


def slab():
    """The stone that closes the passage. The site moves it down, into the floor."""
    fz, n = SZ + 2.2, 10; NODES['passage'] = [0, PLAT, fz - .12]
    prism('obj@passage', stone, [(-.612, PLAT), (.612, PLAT)] + [(.612 * math.cos(math.pi * i / n), 1.5 + .492 * math.sin(math.pi * i / n)) for i in range(n + 1)], fz - .2, fz - .08)


def statue():
    """What stands on the pedestal, under the dust sheet. Its feet are at (SX, SY, SZ)."""
    if os.path.exists(f'{kit.CACHE}/sheet.npz'):
        d = np.load(f'{kit.CACHE}/sheet.npz'); v = d['v']; v = np.stack([v[:, 0] * 1.1 + SX, SY + (v[:, 1] - 1.5) * 1.1, SZ + (v[:, 2] + 8.4) * 1.1], -1)
        part('obj', 'sheet').add([tuple(p) for p in v], [tuple(int(i) for i in f) for f in d['f']])


def sorted_quad(xa, xb, y, za, zb):
    a, b = sorted((xa, xb)); return (a, y, za), (b, y, za), (b, y, zb), (a, y, zb)


MEDALS = ('lion', 'unicorn', 'maiden')
TILT = math.atan2(.38, .41)  # slope of the plate


def plate():
    """Brass plate with three sockets, and the three medals. The site brings the medals here one by one."""
    fz = SZ + 2.2; m = T(0, 2.33, fz - .13, rx=-(math.pi / 2 - TILT))   # local x right, y up the slope, z out of it
    box('obj', 'brass', -.86, .86, -.225, .225, .0, .018, m, .008)
    for s in (-1, 1): box('obj', 'brass', -.84, .84, s * .2, s * .212, .016, .026, m, .004); box('obj', 'brass', s * .82, s * .834, -.21, .21, .016, .026, m, .004)
    for i, name in enumerate(MEDALS):
        x = (i - 1) * .46
        lathe('obj', 'brass', [(.185, .018), (.185, .034), (.172, .038), (.162, .034), (.16, .012), (0, .012)], 40, m @ T(x, 0, 0) @ T(rx=math.pi / 2), False)
        p = m @ Vector((x, 0, .03)); NODES[name] = [p.x, p.y, p.z, TILT - math.pi / 2]
        medal(f'obj@{name}', i, m @ T(x, 0, .012))
    r = random.Random(4)
    for s in (-1, 1):  # engraved branches between the sockets
        for k in range(2):
            c = s * (.23 + k * .46)
            for a in np.linspace(-1.2, 1.2, 7): tube('obj', 'gold', [(c, a * .1, .019), (c + .035 * math.cos(a * 2), a * .1 + .03, .021), (c + .05 * math.cos(a * 2), a * .1 + .055, .019)], .0035, 4, m); tube('obj', 'gold', [(c, a * .1, .019), (c - .035 * math.cos(a * 2), a * .1 + .03, .021), (c - .05 * math.cos(a * 2), a * .1 + .055, .019)], .0035, 4, m)


def medal(g, i, m):
    """Relief from a height drawing (scene/medals.py), pushed out of a disc."""
    f = f'{kit.CACHE}/medal-{MEDALS[i]}.npy'
    h = np.load(f) if os.path.exists(f) else np.zeros((64, 64)); n = h.shape[0]; NR, NA, rad = 54, 124, .152
    v, uv = [], []
    for j in range(NR + 1):
        for k in range(NA):
            r, a = j / NR, 2 * math.pi * k / NA; x, y = r * math.cos(a), r * math.sin(a)
            u, w = (x * .5 + .5) * (n - 1), (.5 - y * .5) * (n - 1); z = h[int(w), int(u)] * .016 if r < .985 else 0
            v.append((x * rad, y * rad, .02 + z)); uv.append((x * rad, y * rad))
    fs = [(j * NA + k, (j + 1) * NA + k, (j + 1) * NA + (k + 1) % NA, j * NA + (k + 1) % NA) for j in range(NR) for k in range(NA)]
    part(g, 'bronze').add(v, fs, m, uv)
    lathe(g, 'bronze', [(rad, 0), (rad, .02), (rad - .002, .024)], NA, m @ T(rx=math.pi / 2), False)


# ---------------------------------------------------------------- the police desk
def desk():
    C, N, a0 = (0, -6.6), 44, math.radians(37)
    P = lambda r, t, y: (C[0] + r * math.sin(t), y, C[1] + r * math.cos(t))
    def arc(r0, r1, y0, y1, mat, b=0.0, span=a0):
        prof = [(r0, y0), (r1 - b, y0), (r1, y0 + b), (r1, y1 - b), (r1 - b, y1), (r0, y1)] if b else [(r0, y0), (r1, y0), (r1, y1), (r0, y1)]
        n = len(prof); v = [P(r, -span + 2 * span * i / N, y) for i in range(N + 1) for r, y in prof]
        f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(N) for k in range(n)] + [tuple(range(n - 1, -1, -1)), tuple(range(N * n, N * n + n))]
        part('obj', mat).add(v, kit.outward(v, f))
    arc(3.35, 3.86, 0, .1, 'black'); arc(3.3, 3.92, .1, .16, wood, .015); arc(3.3, 3.85, .16, .94, wood); arc(3.3, 3.93, .9, .96, wood, .015)
    arc(3.22, 4.06, .985, 1.05, wood, .025); arc(3.8, 3.98, .955, .985, 'gold', .005); arc(3.3, 3.95, .2, .225, 'gold', .005)
    arc(2.75, 3.3, .7, .75, wood, .01)  # inner work surface
    for i in range(13):
        a = -a0 + 2 * a0 * (i + .5) / 13; m = T(*P(3.85, a, 0), ry=a)
        box('obj', wood, -.165, .165, .28, .86, -.02, .022, m, .02); box('obj', wood, -.12, .12, .34, .8, .015, .038, m, .02)
        if i: box('obj', wood, -.025, .025, .23, .9, 0, .05, T(*P(3.85, -a0 + 2 * a0 * i / 13, 0), ry=-a0 + 2 * a0 * i / 13), .01)
    top = lambda t, r, y=1.05, ry=0: T(*P(r, t, y), ry=t + ry)
    crt(top(-.33, 3.5, 1.05, .22)); lamp_(top(.26, 3.62, 1.05, -.5)); phone(top(-.02, 3.62, 1.05, .3)); radio(top(.5, 3.6, 1.05, -.2)); fan(top(-.55, 3.55, 1.05, .5))
    r = random.Random(8)
    for i in range(34):  # papers, folders and books
        t, rr = r.uniform(-.58, .58), r.uniform(3.32, 3.92)
        if min(abs(t - x) for x in (-.33, .26, -.02, .5, -.55)) < .06: continue
        k = r.random(); m = top(t, rr, 1.05 + i * .0004, r.uniform(-1.2, 1.2))
        if k < .62: box('obj', 'paper', -.105, .105, 0, .0012, -.148, .148, m)
        elif k < .82: box('obj', 'folder', -.12, .12, 0, .005, -.16, .16, m, .001)
        else:
            for j in range(r.randint(2, 4)): box('obj', r.choice(('navy', 'red', 'green', 'leather')), -.1, .1, j * .034, j * .034 + .031, -.14, .14, m @ T(ry=r.uniform(-.2, .2)), .004); box('obj', 'paper', -.096, .102, j * .034 + .003, j * .034 + .028, -.136, .136, m)
    # sign on a post
    m = T(*P(3.55, -.66, 0), ry=-.35); lathe('obj', wood, [(.16, 0), (.16, .04), (.05, .07), (.028, .12), (.028, 2.32), (0, 2.34)], 14, m); box('obj', 'navy', -.42, .42, 2.08, 2.32, .02, .06, m, .01); box('obj', 'gold', -.43, .43, 2.07, 2.33, .01, .04, m, .008)
    text('obj', 'gold', 'RECEPÇÃO', .13, .012, m @ T(0, 2.2, .066)); text('obj', 'gold', 'RECEPÇÃO', .13, .012, m @ T(0, 2.2, .002, ry=math.pi))


def crt(m):
    """Computer of the front desk: a deep beige monitor on its case, with keyboard and mouse. The launcher runs on it."""
    box('obj', 'beige', -.23, .23, 0, .105, -.24, .2, m, .012)
    for y in (.03, .06): box('obj', 'black', .06, .2, y, y + .008, .195, .203, m)
    box('obj', 'black', -.19, -.03, .035, .07, .195, .202, m, .003); lathe('obj', 'green', [(.006, 0), (.006, .004), (0, .005)], 8, m @ T(.185, .085, .2) @ T(rx=math.pi / 2))
    lathe('obj', 'beige', [(.14, 0), (.15, .02), (.09, .04), (.09, .06)], 20, m @ T(0, .105, -.02))
    f = m @ T(0, .165, .02, rx=-.05)
    for x0, x1, y0, y1 in ((-.22, -.182, 0, .36), (.182, .22, 0, .36), (-.182, .182, 0, .05), (-.182, .182, .325, .36)): box('obj', 'beige', x0, x1, y0, y1, .06, .16, f, .008)
    v = [(-.21, .01, .07), (.21, .01, .07), (.21, .35, .07), (-.21, .35, .07), (-.15, .05, -.22), (.15, .05, -.22), (.15, .3, -.22), (-.15, .3, -.22)]
    part('obj', 'beige').add(v, kit.outward(v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]), f)
    n = 12; g = [(-.184 + .368 * i / n, .048 + .28 * j / n) for j in range(n + 1) for i in range(n + 1)]  # bulged glass
    part('light', 'screen').add([(x, y, .135 + .016 * (1 - (x / .184) ** 2) * (1 - ((y - .188) / .14) ** 2)) for x, y in g], [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)], f, [((x + .184) / .368, (y - .048) / .28) for x, y in g])
    for i in range(3): box('obj', 'black', .07 + i * .03, .09 + i * .03, .018, .03, .158, .164, f, .002)
    k = m @ T(0, 0, .33, rx=.05); box('obj', 'beige', -.22, .22, 0, .022, -.075, .075, k, .006)
    for r_ in range(5):
        for c in range(14): box('obj', 'white', -.2 + c * .0286, -.176 + c * .0286, .02, .031, -.06 + r_ * .0245, -.0395 + r_ * .0245, k, .002)
    NODES['terminal'] = list((m @ Vector((0, .165 + .19, .17))))


def lamp_(m, pivot=None):
    """Brass gooseneck desk lamp."""
    lathe('obj', 'brass', [(.095, 0), (.095, .012), (.085, .022), (.03, .032), (.012, .05)], 26, m)
    path = [(0, .04, 0), (0, .2, 0), (0, .32, -.01), (0, .4, .03), (0, .43, .1), (0, .41, .17)]
    pts = [tuple(Vector(path[i]).lerp(Vector(path[i + 1]), t)) for i in range(len(path) - 1) for t in (0, .5)] + [path[-1]]
    tube('obj', 'brass', pts, .0095, 9, m); s = m @ T(0, .41, .2, rx=.5)
    lathe('obj', 'brass', [(.012, .07), (.03, .062), (.055, .03), (.09, -.02), (.1, -.05), (.096, -.05), (.085, -.02), (.05, .024), (.02, .05)], 26, s, False)
    lathe('light', 'lamp', [(.001, -.052), (.02, -.046), (.034, -.026), (.028, 0), (.012, .02)], 14, s, False)
    SPOTS.append((tuple(s @ Vector((0, -.03, 0))), tuple(s @ Vector((0, -1, .12))), 46))


def phone(m):
    box('obj', 'black', -.1, .1, 0, .05, -.1, .1, m, .018); box('obj', 'black', -.07, .07, .05, .08, -.09, -.01, m, .012); lathe('obj', 'white', [(.055, 0), (.055, .006), (.02, .009), (0, .009)], 24, m @ T(0, .052, .045, rx=.25))
    for s in (-1, 1): box('obj', 'black', s * .115, s * .06, .1, .135, -.085, -.02, m, .012)
    box('obj', 'black', -.1, .1, .115, .138, -.07, -.036, m, .01)
    tube('obj', 'black', [(-.1 - .01 * math.sin(t * 5) - t * .02, .02 + .008 * math.cos(t * 9), -.04 + t * .035) for t in np.linspace(0, 6, 34)], .0035, 4, m)


def radio(m):
    box('obj', 'black', -.2, .2, 0, .13, -.12, .12, m, .012); box('obj', 'steel', -.185, .185, .02, .115, .118, .124, m, .004)
    for i in range(4): lathe('obj', 'black', [(.013, 0), (.013, .014), (.009, .017), (0, .017)], 12, m @ T(-.14 + i * .045, .045, .124) @ T(rx=math.pi / 2))
    for i in range(7): box('obj', 'black', .03, .16, .035 + i * .011, .04 + i * .011, .122, .127, m)
    tube('obj', 'steel', [(.17, .13, -.08), (.21, .5, -.12)], .003, 5, m)
    tube('obj', 'black', [(-.15, .02, .124), (-.17, 0, .17), (-.12, .004, .21), (-.06, .02, .2)], .004, 5, m); box('obj', 'black', -.08, -.03, 0, .035, .17, .24, m, .008)


def fan(m):
    lathe('obj', 'green', [(.09, 0), (.09, .015), (.03, .03), (.014, .06), (.014, .2)], 18, m); c = m @ T(0, .29, 0)
    for r_ in (.04, .075, .11, .14): tube('obj', 'steel', [(r_ * math.cos(a), r_ * math.sin(a), .05) for a in np.linspace(0, 2 * math.pi, 29)], .0022, 4, c)
    for a in np.linspace(0, 2 * math.pi, 21)[:-1]: tube('obj', 'steel', [(.02 * math.cos(a), .02 * math.sin(a), .058), (.14 * math.cos(a), .14 * math.sin(a), .05), (.145 * math.cos(a), .145 * math.sin(a), 0)], .0016, 4, c)
    for a in (0, 2.09, 4.19): quad('obj', 'green', (0, -.02, .0), (.12, -.05, .02), (.12, .05, -.01), (0, .02, 0), 2, 2, c @ T(rz=a)); quad('obj', 'green', (0, .02, 0), (.12, .05, -.01), (.12, -.05, .02), (0, -.02, 0), 2, 2, c @ T(rz=a))
    lathe('obj', 'green', [(.045, -.06), (.05, 0), (.03, .02), (0, .03)], 14, c @ T(rx=math.pi / 2))


# ---------------------------------------------------------------- what people left behind
def cylinder(m, mat='green'):
    lathe('obj', mat, [(.1, 0), (.105, .02), (.105, 1.05), (.09, 1.14), (.05, 1.21), (.035, 1.24)], 16, m); lathe('obj', 'steel', [(.03, 1.24), (.03, 1.32), (.05, 1.33), (.05, 1.38), (0, 1.4)], 10, m, False); box('obj', 'white', -.06, .06, .6, .85, .1, .107, m, .002)


def screen(m, n=4, seed=0):
    """Hospital folding screen."""
    r = random.Random(seed); x = 0; a = .45
    for i in range(n):
        q = m @ T(x, 0, 0, ry=a if i % 2 else -a) if i == 0 else q @ T(.66, 0, 0, ry=2 * a if i % 2 else -2 * a)
        for px in (0, .64): tube('obj', 'steel', [(px, .03, 0), (px, 1.78, 0)], .014, 6, q)
        for y in (.24, 1.76): tube('obj', 'steel', [(0, y, 0), (.64, y, 0)], .01, 6, q)
        cloth('obj', 'divider', .6, 1.45, q @ T(.32, 1.74, 0), seed + i, 16, 12, .022)


def gurney(m):
    for sx in (-1, 1):
        for sz in (-1, 1): tube('obj', 'steel', [(sx * .3, .1, sz * .75), (sx * .28, .78, sz * .7)], .016, 6, m); lathe('obj', 'black', [(.055, -.014), (.06, 0), (.055, .014)], 14, m @ T(sx * .3, .06, sz * .75) @ T(rz=math.pi / 2))
        tube('obj', 'steel', [(sx * .3, .78, -.95), (sx * .3, .78, .95)], .016, 6, m); tube('obj', 'steel', [(sx * .29, .32, -.74), (sx * .29, .32, .74)], .012, 6, m)
        tube('obj', 'steel', [(sx * .33, .8, -.45), (sx * .33, 1.02, -.4), (sx * .33, 1.02, .4), (sx * .33, .8, .45)], .011, 6, m)
    box('obj', 'leather', -.3, .3, .79, .9, -.94, .94, m, .035); box('obj', 'white', -.24, .24, .9, .99, -.9, -.6, m, .04)


def bench(m, L=1.9):
    for y0, y1, z0, z1 in ((.42, .47, -.2, .02), (.42, .47, .04, .24)): box('obj', wood, -L / 2, L / 2, y0, y1, z0, z1, m, .012)
    for y in (.6, .78): box('obj', wood, -L / 2, L / 2, y, y + .13, -.27, -.235, m, .012)
    for s in (-1, 1):
        x = s * (L / 2 - .2); tube('obj', 'iron', [(x, 0, .22), (x, .4, .2), (x, .42, -.2), (x, .93, -.29)], .02, 6, m); tube('obj', 'iron', [(x, 0, -.27), (x, .42, -.2)], .02, 6, m); tube('obj', 'iron', [(x, .42, .2), (x, .66, .22), (x, .68, -.22)], .016, 6, m)


def case(m, w, h, d, mat):
    box('obj', mat, -w / 2, w / 2, 0, h, -d / 2, d / 2, m, .02)
    for s in (-1, 1): box('obj', 'brass', s * w * .3 - .02, s * w * .3 + .02, h * .45, h * .62, d / 2 - .002, d / 2 + .012, m, .003); box('obj', 'black', s * w * .3 - .018, s * w * .3 + .018, 0, h + .003, -d / 2 - .003, d / 2 + .003, m)
    tube('obj', 'black', [(-.07, h * .56, d / 2), (-.06, h * .56, d / 2 + .04), (.06, h * .56, d / 2 + .04), (.07, h * .56, d / 2)], .009, 6, m)


def carton(m, s, seed):
    r = random.Random(seed); w, h, d = s, s * r.uniform(.6, .85), s * r.uniform(.7, 1); box('obj', 'cardboard', -w / 2, w / 2, 0, h, -d / 2, d / 2, m, .004); box('obj', 'paper', -.03, .03, h - .001, h + .001, -d / 2 - .001, d / 2 + .001, m); box('obj', 'white', -.08, .02, h * .4, h * .62, d / 2, d / 2 + .001, m)


def cart(m):
    """Luggage cart left in front of the desk."""
    box('obj', 'steel', -.75, .75, .15, .19, -.4, .4, m, .012)
    for x in (-.6, .6):
        for z in (-.3, .3): lathe('obj', 'black', [(.07, -.02), (.075, 0), (.07, .02)], 16, m @ T(x, .075, z) @ T(rx=math.pi / 2))
    tube('obj', 'steel', [(.72, .19, -.34), (.72, .85, -.34), (.72, 1, -.24), (.72, 1, .24), (.72, .85, .34), (.72, .19, .34)], .017, 7, m); tube('obj', 'steel', [(.72, .6, -.34), (.72, .6, .34)], .012, 6, m)
    case(m @ T(.25, .19, 0, ry=.05), .78, .5, .5, 'green'); carton(m @ T(-.42, .19, .1, ry=-.1), .5, 3); carton(m @ T(-.38, .55, -.02, ry=.25), .42, 5)


def plant(m, seed, n=17, h=1.0):
    r = random.Random(seed); lathe('obj', 'leather', [(.13, 0), (.17, .26), (.19, .28), (.19, .32), (.165, .32), (.15, .28), (0, .28)], 18, m, False)
    for i in range(n):
        a, L, b = i * 2.4 + r.uniform(-.3, .3), h * r.uniform(.6, 1), r.uniform(.5, 1.25); pts = [(L * b * t * .75, .3 + L * (1.2 * t - 1.05 * t * t * b), 0) for t in np.linspace(0, 1, 9)]; q = m @ T(ry=a)
        v = []; w = lambda t: .055 * math.sin(math.pi * min(1, t * .92 + .08))
        for k, p in enumerate(pts): t = k / 8; v += [(p[0], p[1] - .012, -w(t)), (p[0], p[1], 0), (p[0], p[1] - .012, w(t))]
        f = [(k * 3 + j, k * 3 + j + 1, k * 3 + j + 4, k * 3 + j + 3) for k in range(8) for j in (0, 1)]; nn = len(v)
        part('obj', 'leaf').add(v + v, f + [tuple(x + nn for x in reversed(u)) for u in f], q)


def ladder(m):
    for s in (-1, 1): box('obj', 'steel', s * .2 - .02, s * .2 + .02, 0, 2.7, -.035, .035, m, .006)
    for y in np.arange(.25, 2.6, .28): box('obj', 'steel', -.2, .2, y - .012, y + .012, -.03, .03, m)


def clutter():
    r = random.Random(12)
    cart(T(-1.55, 0, -1.35, ry=.22)); bench(T(2.45, PLAT, -7.95, ry=2.7))
    screen(T(5.5, 0, 6.6, ry=math.pi / 2 + .25), 4, 1); screen(T(-5.4, PLAT, -6.4, ry=-.5), 3, 9)
    gurney(T(4.5, 0, 3.4, ry=.25)); gurney(T(-4.75, 0, 7.2, ry=-.12))
    for x, z, ry in ((-3.55, -8, .3), (-3.72, -8.28, 1.2), (3.6, -7.9, 2)): cylinder(T(x, PLAT, z, ry=ry))
    cylinder(T(-3.4, .1, .35, rx=math.pi / 2, ry=.5))
    ladder(T(5.62, PLAT, -6.2, ry=-math.pi / 2, rx=-.16)); ladder(T(5.1, .35, -1.6, ry=.9, rx=-1.42))
    for x, z, s, ry, y in ((5.2, 1.3, .55, .2, 0), (5.45, .7, .5, .9, 0), (5.28, 1.1, .45, .5, .42), (4.7, .95, .4, 1.3, 0), (-5.3, 2.4, .5, .4, 0), (-5.35, 1.85, .42, 1, 0), (-5.32, 2.2, .4, .1, .38)): carton(T(x, y, z, ry=ry), s, int(x * 50 + z * 9))
    case(T(-4.3, 0, 4.9, ry=-.4), .6, .4, .2, 'leather')
    for x, y, z, s in ((-3.35, 1.5, STEP - .1, 1), (3.35, 1.5, STEP - .1, 2), (-2.6, 0, -1.2, 3)): plant(T(x, y, z), s)
    for x in (-1.4, 1.5): plant(T(x, 1.5, STEP - .15, s=.62), int(x * 9) + 40)
    for sx in (-1, 1):  # shelves and boxes seen through the arches
        for zz in (8.6, 4.4, -.4, -5, -9.4, -14):
            for k in range(6): carton(T(sx * r.uniform(6.9, 8.8), GAL, zz + r.uniform(-1.2, 1.2), ry=r.uniform(0, 3)), r.uniform(.4, .75), int(zz * 31) + k + sx * 7)
            for y in (0, .7, 1.4, 2.1): box('obj', wood, sx * 9.05, sx * 9.45, GAL + y, GAL + y + .04, zz + 1.2, zz - .2)
            for y in (0, .7, 1.4):
                z = zz + 1.15
                while z > zz - .15: w = r.uniform(.03, .07); box('obj', r.choice(('navy', 'leather', 'red', 'green', 'folder')), sx * 9.1, sx * 9.35, GAL + y + .04, GAL + y + r.uniform(.3, .46), z, z - w); z -= w + r.choice((.002, .002, .15))
    for i in range(230):  # paper all over the floor
        x, z = r.gauss(0, 3), r.uniform(-5, 11)
        if abs(x) > 5.7 or (z < -1.7 and abs(x) < 4.3): continue
        y = max(0, (-1.6 - z) / 3.9 * PLAT) if abs(x) > 3 else 0
        quad('obj', 'paper', *[(sx_ * .105, .003 + .03 * r.random() ** 3, sz * .148) for sx_, sz in ((-1, 1), (1, 1), (1, -1), (-1, -1))], 1, 1, T(x, y + .008 + i * .00002, z, ry=r.uniform(0, 6.3)))


# ---------------------------------------------------------------- light
MOON, WARM = [], []
TEAL, AMBER = (.36, .72, .92), (1, .56, .2)


def gobo(src, to, e, bars=(3, 4)):
    """Moonlight through a window that is never seen: a spot with a frame in front of it."""
    MOON.append(light('SPOT', src, e, TEAL, .02, to, spot_size=.62, spot_blend=.12))
    o = MOON[-1]; m = o.matrix_basis.copy() if False else None
    d = (V(*to) - V(*src)).normalized(); q = d.to_track_quat('-Z', 'Y').to_matrix().to_4x4(); base = kit.Matrix.Translation(V(*src) + d * 1.0) @ q
    me = kit.bpy.data.meshes.new('gobo'); v, f = [], []
    def bar(x0, x1, y0, y1):
        k = len(v); v.extend([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]); f.append((k, k + 1, k + 2, k + 3))
    W, H = .19, .25
    for x0, x1, y0, y1 in ((-1, -W, -1, 1), (W, 1, -1, 1), (-W, W, H, 1), (-W, W, -1, -H)): bar(x0, x1, y0, y1)
    for i in range(1, bars[0]): x = -W + 2 * W * i / bars[0]; bar(x - .012, x + .012, -H, H)
    for i in range(1, bars[1]): y = -H + 2 * H * i / bars[1]; bar(-W, W, y - .012, y + .012)
    me.from_pydata(v, [], f); g = kit.bpy.data.objects.new('gobo', me); g.matrix_world = base; kit.bpy.context.collection.objects.link(g)
    g.visible_camera = g.visible_glossy = False; MOON.append(g)


def lights():
    MOON.append(light('SUN', (-6.5, 17, -27), 26, TEAL, .012, (.3, 3.2, -11.5)))
    MOON.append(light('AREA', (-.3, ROOF + 1.2, -10), 2600, TEAL, .1, (0, 0, -8), shape='RECTANGLE', size=9, size_y=17))
    MOON.append(light('AREA', (.3, 9.8, BACK - 2.5), 900, (.5, .78, .95), .1, (0, 3, -6), shape='RECTANGLE', size=6, size_y=5))
    for sx in (-1, 1):
        for z in (4.2, -4.7, -13.7): MOON.append(light('AREA', (sx * (WALL + .25), 6.9, z), 80, TEAL, .1, (0, 5, z), shape='RECTANGLE', size=1, size_y=2.1))
    gobo((-5.4, 11.6, 5.2), (NAVE, 1.9, -.4), 15000); gobo((5.2, 11.8, -1), (-NAVE, 2.2, -5.2), 12000); gobo((4.4, 12.2, 9), (-1.8, 0, 1.4), 9000)
    for p, e, s in FIRES: MOON.append(light('POINT', p, e, (1, .42, .12), s))
    for p, e, s in LAMPS: WARM.append(light('POINT', p, e, AMBER, s))
    for p, to, e in WARM_SPOTS: WARM.append(light('SPOT', p, e, (1, .62, .27), .03, to, spot_size=1.9, spot_blend=.6))
    for p, to, e in SPOTS: WARM.append(light('SPOT', p, e * 7, (1, .62, .27), .03, to, spot_size=2.3, spot_blend=.7))
    WARM.append(light('POINT', NODES['terminal'][:3], 3.2, (.7, .85, 1), .1))
    WARM.append(light('POINT', (0, -1.1, SZ - .9), 60, (1, .58, .26), .12))  # deep in the passage
    WARM.append(light('SPOT', (1.6, 11.6, -4.6), 2400, (1, .78, .55), .1, (.1, 5, SZ), spot_size=.42, spot_blend=.8))  # what is left of a stage light, on the statue


def state(which):
    a, b = which in ('storm', 'all'), which in ('lamps', 'all')
    for o in MOON: o.hide_render = not a
    for o in WARM: o.hide_render = not b
    emit('glass', (.3, .55, .72), .7 if a else 0); emit('sky', (.13, .25, .33), .42 if a else 0); emit('lamp', (1, .58, .24), 11 if b else 0); emit('screen', (.6, .7, .8), 1.5 if b else 0); emit('fog', (1, .6, .3), 0)
    world(TEAL, .035 if a else 0)


VIEWS = {  # position, target, vertical fov, frame centre
    'title': ((0, 1.7, 10.8), (0, 1.7, -20), 31, (.64, .66)),
    'phone': ((0, 1.7, 12.2), (0, 1.7, -20), 50, (.5, .56)),
    'statue': ((-2.4, 1.9, -3.6), (0, 4.4, SZ), 46, (.6, .5)),
    'plate': ((-.5, 3.1, -8.1), (0, 2.25, -10.1), 34, (.5, .5)),
    'desk': ((1.75, 1.72, -1.0), (-.35, 1.2, -3.2), 36, (.56, .5)),
    'gallery': ((-7.2, 6.9, -1.5), (2.5, 2.2, -8.5), 50, (.55, .5)),
    'side': ((-3.6, 1.6, 6.4), (6, 3.6, -2), 50, (.5, .5)),
}


# ---------------------------------------------------------------- pieces with a file of their own
# Each one may bring: REPLACES = {name of a function of this file: the new function}, HOLES = openings in the outer wall of the
# right gallery [(z centre, width, y0, y1)], FALLEN = arches that are gone {(side, bay, half)}, SKIP_BOARDS = bays without a notice board
# {(side, bay)}, and place(), which puts its pieces in the hall and may add to LAMPS, WARM_SPOTS and FIRES (these burn without power).
PIECES, WARM_SPOTS, FIRES = [], [], []


def pieces():
    import importlib
    for name in os.environ.get('PIECES', 'goddess,figure,plaque,pedestal,luggage,lawkeeping,furniture,helicopter').split(','):
        if name and os.path.exists(f'{kit.HERE}/{name}.py'):
            M = importlib.import_module(name); PIECES.append(M); globals().update(getattr(M, 'REPLACES', {}))


def build():
    pieces(); kit.reset(); shell(); ruins(); centre(); desk(); clutter()
    for M in PIECES:
        if hasattr(M, 'place'): M.place()
    kit.assemble(); lights()


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'pack': kit.pack('station', clean=True)
    else:
        build()
        if a[0] == 'photo': state(a[5] if len(a) > 5 else 'all'); kit.photo(a[1], int(a[2]), int(a[3]), int(a[4]), VIEWS[a[6] if len(a) > 6 else 'title'])
        else:
            # the site shows the backs of the medals and the empty sockets: light them with the medals out in the air. Only the light changes,
            # the coordinates that are written do not include this move
            for (g, _), o in kit.OBJ.items():
                if g in ('obj@lion', 'obj@unicorn', 'obj@maiden'): o.location += kit.V(0, .22, .204)
            kit.bake('station', state, int(a[1]), int(a[2]))
