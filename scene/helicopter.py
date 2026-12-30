"""What is left of a police helicopter: its tail came through the outer wall of the right gallery, knocked two arches down and
rests on the stump of a column, with the tail rotor over the nave.

  python helicopter.py     paints the atlas of this piece: textures/helideco-*, public/scene/helideco-*

The tail lies along x. s is the distance from the broken root (x = S0) to the fin (towards -x), y is up and +z is the side that
the visitor sees. a goes around the boom: 0 is the belly, pi / 2 the side of the visitor, pi the top.
"""
import math
import random
import sys

import kit
import paint
from kit import NODES, T, Vector, box, lathe, np, part, rock, rubble, tube

PI, TAU = math.pi, 2 * math.pi
S0, END = 2.65, 6.35                       # the point that rests on the column, and where the boom meets the fin
WALL, NAVE, GAL = 9.5, 6.0, 4.6            # same as station.py, which cannot be imported while it runs
PLACE = T(6.0, 6.52, -4.8, ry=.346) @ T(rz=.3) @ T(rx=-.2)
HOLES = [(-6.5, 2.3, 5.4, 8.75)]
FALLEN = {(1, 3, 0), (1, 3, 1)}

SIZE = 2048
RECT = {  # x, y, w, h in pixels, from the top left
    'boom': (0, 0, 2048, 760), 'finr': (0, 764, 336, 484), 'finl': (340, 764, 336, 484), 'stab': (680, 764, 306, 150), 'end': (680, 918, 130, 220), 'primer': (990, 764, 480, 484),
    'blade': (1476, 764, 572, 130), 'metal': (1476, 898, 572, 350), 'wall': (0, 1252, 756, 796), 'ceiling': (764, 1252, 640, 640), 'floor': (1412, 1252, 636, 796),
}
SA, SB = -.4, 7.15                         # part of the boom that the atlas covers
FINBOX, STABBOX, ENDBOX = (6.3, 7.5, -.66, 1.12), (5.02, 5.6, 1.0), (5.08, 5.6, -.34, .5)
WALLBOX, CEILBOX, FLOORBOX = (-5.3, -9.28, 4.62, 8.89), (6.1, 9.48, -5.2, -8.6), (6.15, 9.45, -4.5, -8.6)


def at(name, u, v):
    """u, v from 0 to 1, v up -> texture coordinates, two pixels away from the neighbours."""
    x, y, w, h = RECT[name]; u, v = min(1, max(0, u)), min(1, max(0, v)); return (x + 2 + u * (w - 4)) / SIZE, 1 - (y + 2 + (1 - v) * (h - 4)) / SIZE


# ---------------------------------------------------------------- shapes that carry the atlas
def sheet(m, fn, A, B, flip=False, to=None, skip=None, mat='helideco'):
    """Grid of fn(a, b) -> (point, (u, v)), seen from the side of a x b, or from the point `to`."""
    n = len(A); P = [fn(a, b) for b in B for a in A]; F = []
    for j in range(len(B) - 1):
        for i in range(n - 1):
            if skip and skip(i, j): continue
            q = (j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
            if to is not None:
                p = [Vector(P[k][0]) for k in q]; flip = (p[2] - p[0]).cross(p[3] - p[1]).dot(Vector(to) - (p[0] + p[2]) / 2) < 0
            F.append((q[0], q[3], q[2], q[1]) if flip else q)  # same diagonal as its other side, or the two would cross
    part('obj', mat).add([tuple(p[0]) for p in P], F, m, [p[1] for p in P] if mat == 'helideco' else None)


def loft(m, rings, uv=None, cap=True, mat='helideco'):
    """Skin over closed rings. uv(ring, point) -> (u, v)"""
    n = len(rings[0]); v = [tuple(p) for r in rings for p in r]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)]
    if cap: f += [tuple(range(n - 1, -1, -1)), tuple(range(len(v) - n, len(v)))]
    part('obj', mat).add(v, kit.outward(v, f), m, uv and [uv(k, i) for k in range(len(rings)) for i in range(n)])


def course(mat, poly, a, b, m=None):
    """Stone of the arcade: its outline [(z, y)] between two x."""
    loft(m, [[(x, y, z) for z, y in poly] for x in (a, b)], mat=mat)


def dress(m, name, make):
    """Gives the painted metal of the atlas to what make('tmp') builds with the plain tools of the kit."""
    make('tmp'); p = kit.PARTS.pop(('obj', 'tmp')); fold = lambda t: abs(t % 2 - 1)
    part('obj', 'helideco').add(p.v, p.f, m, [at(name, fold(x * .7 + z * .9), fold(y * 1.1 + z * .5)) for x, y, z in p.v])


def bend(pts, step=5):
    """Soft curve through the points."""
    P = [Vector(p) for p in pts]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for j in range(step): t = j / step; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(P[-2])]


# ---------------------------------------------------------------- the boom
DENTS = ((2.62, 0, .17, .8, .085), (2.25, .2, .13, .7, -.022), (3.02, .1, .13, .7, -.02), (1.75, 2.5, .22, .4, .06), (3.3, 1.35, .1, .3, .026), (5.72, 1.9, .13, .4, .024), (4.9, .75, .1, .3, .018), (4.8, 3.4, .16, .5, .03))
COL = [TAU * i / 36 for i in range(37)]
BAY = (3.75, 4.35, 6, 11)                  # avionics bay whose door sprang open: s, s, columns


def size(s):
    """Half height and half width of the boom. Its end closes like a wedge inside the fin."""
    h = .385 - .235 * min(max(s, 0), END) / END; t = max(0, (s - 6.0) / .98); return h * (1 - .4 * t * t), h * .92 * (1 - t) + .008 * t


def skin(s, a, off=0.0):
    """Point of the skin, with its dents, off metres outside of it."""
    h, w = size(s); c, d = math.cos(a), math.sin(a); y, z = -math.copysign(abs(c) ** .8, c) * h, math.copysign(abs(d) ** .8, d) * w
    k = off - sum(q * math.exp(-((s - s1) / ds) ** 2 - (((a - a1 + PI) % TAU - PI) / da) ** 2) for s1, a1, ds, da, q in DENTS)
    crush = max(0, 1 - s / 2) ** 2; k += crush * (.06 * math.sin(a * 3 + s * 4 + 1) + .045 * math.sin(a * 5 - s * 7) + .02 * math.sin(a * 9 + s * 13)); l = math.hypot(y, z)
    return Vector((S0 - s, .3 * (.385 - size(min(s, 6.0))[0]) + y * (1 + k / l) * (1 - .14 * crush), z * (1 + k / l) * (1 + .1 * crush)))


def on_boom(s, a):
    return at('boom', 1 - (s - SA) / (SB - SA), a / TAU)


def primer(s, a):
    return at('primer', s / 2.4, a / TAU)


def boom(m):
    r = random.Random(4)
    # the skin is ripped away on the side of the visitor, so that the frames show
    edge = [.3 + 1.02 * math.exp(-((a - 1.72) / .78) ** 2) + .1 * math.sin(5 * a + 1) + r.uniform(-.1, .1) for a in COL]; edge[-1] = edge[0]
    row = [0, .14, .34, .62, 1]; S = [1.62, 1.82, 2.02, 2.2, 2.36, 2.5, 2.62, 2.74, 2.88, 3.05, 3.25, 3.5, 3.75, 3.95, 4.15, 4.35, 4.6, 4.85, 5.15, 5.45, 5.7, 5.85, 6.05, 6.2, 6.4, 6.6, 6.78, 6.9, 6.98]
    torn = lambda j, t: edge[j] + (S[0] - edge[j]) * t
    sheet(m, lambda j, t: (skin(torn(j, t), COL[j]), on_boom(torn(j, t), COL[j])), range(37), row)
    sheet(m, lambda j, t: (skin(torn(j, t), COL[j], -.007 * (t > 0)), primer(torn(j, t), COL[j])), range(37), row, True)
    # the bulkhead behind the frames: without it you look through the whole boom
    P = [skin(1.6, a, -.004) for a in COL[:36]]; part('obj', 'helideco').add([tuple(p) for p in P], [tuple(range(35, -1, -1))], m, [at('primer', .42 + p.z * .5, .5 + p.y * .6) for p in P])
    part('obj', 'black').add([(P[0].x + .006, .02 - .13 * math.cos(a), .13 * math.sin(a)) for a in COL[:36:3]], [tuple(range(11, -1, -1))], m)
    b0, b1 = S.index(BAY[0]), S.index(BAY[1])
    sheet(m, lambda j, s: (skin(s, COL[j]), on_boom(s, COL[j])), range(37), S, skip=lambda i, k: b0 <= k < b1 and BAY[2] <= i < BAY[3])
    # tongues of torn metal: columns, length and curl (outwards when positive)
    for ja, jb, long, curl in ((3, 6, .5, 1.9), (6, 9, .62, 2.7), (9, 12, .78, 2.1), (13, 16, .36, .8), (17, 20, .55, 1.5), (21, 24, .4, -.5), (25, 28, .5, 1.2), (30, 33, .6, .9)):
        am, half = (COL[ja] + COL[jb]) / 2, (COL[jb] - COL[ja]) / 2; n = Vector((0, -math.cos(am), math.sin(am))); cut = {j: r.uniform(.5, 1.2) for j in range(ja, jb + 1)}; roll = r.uniform(-.5, .5)
        def tongue(j, u, off):  # off follows the curl, and is 0 along the edges, where both sides meet
            off *= 0 < u < 1 and ja < j < jb; u *= cut[j]; a = am + (COL[j] - am) * (1 - .5 * min(1, u) ** 1.7); e = edge[j] + (max(edge[ja:jb + 1]) - edge[j]) * min(1, u) * .5; w = curl * u + 1e-4; k = long / curl
            return skin(e, a) + Vector((k * math.sin(w) - off * math.sin(w), 0, 0)) + n * (k * (1 - math.cos(w)) * (1 + roll * (a - am) / half) + off * math.cos(w))
        U = [0, .2, .42, .64, .84, 1]
        sheet(m, lambda j, u: (tongue(j, u, 0), on_boom(edge[j] - u * long, COL[j])), range(ja, jb + 1), U, True)
        sheet(m, lambda j, u: (tongue(j, u, -.005), primer(1.2 - u * long, COL[j])), range(ja, jb + 1), U)
    # frames and stringers
    for s, a0, a1 in ((.12, 2.5, 5.9), (.52, .3, 5.5), (.92, -.6, 5.3), (1.32, 0, TAU)):
        n = 26; rings = []
        for i in range(n + 1): a = a0 + (a1 - a0) * i / n; o = .02 * math.sin(a * 3 + s * 9) * (s < 1); p, q = skin(s, a, -.013 + o), skin(s, a, -.07 + o); x = Vector((.013, 0, 0)); rings.append([p + x, p - x, q - x, q + x])
        loft(m, rings, lambda k, i, s=s: at('primer', .1 + s * .3 + (i > 1) * .08, k / 26))
    for k in range(11):
        a = .35 + k * .57; s1 = r.uniform(-.5, .35); w = Vector((0, -math.cos(a), math.sin(a))) * r.uniform(-.1, .34) + Vector((r.uniform(-.1, 0), r.uniform(-.1, .1), r.uniform(-.1, .1))); kink = Vector((-.3, r.uniform(-.5, .3), r.uniform(-.5, .5))); path = []
        for s in np.linspace(1.7, s1, 8): out = max(0, .55 - s) / .8; path.append(tuple(skin(max(s, .1), a, -.026) + Vector((max(0, .1 - s), 0, 0)) + w * out * out + kink * max(0, out - .75)))
        dress(m, 'metal' if k % 3 else 'primer', lambda g: tube('obj', g, path, .0145, 4, taper=.008))
    # drive shaft of the tail rotor under its cover, along the top
    top = lambda s: skin(s, PI)
    dress(m, 'metal', lambda g: tube('obj', g, [tuple(top(s) + Vector((0, .035, 0))) for s in (1.9, 1.2, .5)] + [tuple(top(.1) + Vector((0, .07, .03))), tuple(top(0) + Vector((.28, .14, .08)))], .026, 9))
    lathe('obj', 'iron', [(.03, -.05), (.05, -.045), (.05, -.015), (.034, -.01), (.034, .01), (.05, .015), (.05, .045), (.03, .05)], 12, m @ T(*(top(.95) + Vector((0, .035, 0)))) @ T(rz=PI / 2))
    for s0, s1, lift in ((1.62, 2.43, .05), (2.42, 3.73, 0), (3.72, 5.03, 0), (5.02, 6.42, 0)):  # each one ends inside the next
        A = [PI * i / 6 for i in range(7)]; S_ = [s0, s0 + .012] + list(np.linspace(s0, s1, max(4, round((s1 - s0) / .3)))[1:-1]) + [s1 - .03, s1]
        def cover(a, s):
            k = 1 if s0 < s < s1 else .82 if s < s1 else .7; w = .075 - .006 * s - .03 * max(0, s - 5.9); up = lift * max(0, 1 - (s - s0) / .5) ** 2; c = top(s)
            return Vector((c.x, c.y - .012 + up + math.sin(a) ** .8 * .088 * k, math.cos(a) * w * k)), on_boom(s, PI - .42 * math.cos(a))
        sheet(m, cover, A, S_); sheet(m, lambda a, k: (cover(a, s0)[0] * k + (top(s0) + Vector((0, lift, 0))) * (1 - k), at('metal', a / PI, k * .2)), A, (0, 1))
        if lift: sheet(m, cover, (0, PI), S_, True)  # its underside shows where it is bent up
        for s in (s0 + .1, s1 - .1): c = top(s); box('obj', 'steel', c.x - .02, c.x + .02, c.y + .015, c.y + .05, .06, .076, m, .004)
    # the bay: pocket, boxes, cables, and its door hanging from the hinge
    s0, s1, j0, j1 = BAY; J = range(j0, j1 + 1); deep = -.15; sm = (s0 + s1) / 2; mid = skin(sm, 1.5, .4)
    sheet(m, lambda j, s: (skin(s, COL[j], deep), at('primer', .55 + (s - s0) * .5, .2 + (j - j0) * .05)), J, np.linspace(s0, s1, 4), to=mid)
    for s in (s0, s1): sheet(m, lambda j, o: (skin(s, COL[j], o), at('primer', .8 + o, j / 20)), J, (0, deep), to=skin(sm, 1.5, -.05))
    for j in (j0, j1): sheet(m, lambda s, o: (skin(s, COL[j], o), at('primer', .4 + s * .1, .5 + o)), np.linspace(s0, s1, 4), (0, deep), to=skin(sm, 1.5, -.05))
    q = m @ T(*skin(sm + .1, 1.4, -.1)); box('obj', 'black', -.12, .12, -.07, .07, -.05, .05, q, .008); box('obj', 'iron', -.1, .1, -.05, .05, .045, .058, q, .005)
    for i in range(4): lathe('obj', 'steel', [(.012, 0), (.012, .02), (.009, .024)], 8, q @ T(-.075 + i * .05, -.025, .056) @ T(rx=PI / 2))
    for i, c in enumerate(('red', 'black', 'yellow', 'black')): e = skin(sm - .05 + i * .06, .85, .11 + .02 * i); tube('obj', c, bend([tuple(skin(sm + .17 - i * .05, 1.35, -.02)), tuple(skin(sm + .06 - i * .02, 1.1, .07)), tuple(e), tuple(e + Vector((.03 * i - .05, -.16 - .07 * (i % 3), .05)))], 4), .0065, 5, m)
    hinge, n_ = COL[j0], Vector((0, -math.cos(COL[j0]), math.sin(COL[j0]))); t_ = Vector((0, math.sin(COL[j0]), math.cos(COL[j0]))); swing = 2.5
    K = (0, .06, .33, .66, .94, 1); Z = list(np.linspace(s0 + .01, s1 - .01, 5))
    def leaf(s, k, o):  # its two sides meet along the edges
        w = swing + k * .35; return skin(s, hinge, .012) + (t_ * math.cos(w) + n_ * math.sin(w)) * k * .27 + (n_ * math.cos(w) - t_ * math.sin(w)) * o * (0 < k < 1 and Z[0] < s < Z[-1]) + Vector((.03 * k * k, 0, 0))
    sheet(m, lambda s, k: (leaf(s, k, .009), on_boom(s, hinge + k * (COL[j1] - hinge))), Z, K, True); sheet(m, lambda s, k: (leaf(s, k, 0), at('primer', .3 + (s - s0) * .6, .05 + k * .24)), Z, K)
    for s in (s0 + .1, s1 - .1): p = skin(s, hinge, .012); lathe('obj', 'steel', [(.009, -.04), (.009, .04)], 7, m @ T(*p) @ T(rz=PI / 2))
    # straps where the panels meet, and small hatches with their latches
    for s in (2.9, 5.0, 6.18): sheet(m, lambda a, k: (skin(s + (k - 1.5) * .022, a, (0, .006, .006, 0)[k]), on_boom(s + (k - 1.5) * .022, a)), COL, range(4))
    for s, a, w, h in ((3.28, 1.45, .13, .28), (4.7, 1.45, .1, .26), (4.7, .5, .1, .17)):
        U = (-1, -.93, 0, .93, 1); sheet(m, lambda u, v: (skin(s + v * w, a + u * h, .009 * (abs(u) < 1 and abs(v) < 1)), on_boom(s + v * w, a + u * h)), U, U)
        for u in (-.6, .6): p = skin(s + w * .8, a + u * h, .009); lathe('obj', 'steel', [(.011, 0), (.011, .004), (0, .005)], 8, m @ T(*p, rx=PI / 2 - a) @ T(rx=PI / 2))
    # blade antenna under the belly, folded back by the crash
    p = skin(3.42, 0); loft(m, [[p + Vector((x * k - y * .5, -y, z * k)) for x, z in ((.07, 0), (.03, .011), (-.07, 0), (.03, -.011))] for y, k in ((-.01, 1.3), (.05, 1), (.17, .7), (.19, .5))], lambda k, i: at('stab', .1 + k * .1, .2 + i * .1))


def cables(m):
    """What still hangs from the root."""
    r = random.Random(9); g = m.to_3x3().inverted() @ Vector((0, -1, 0))
    for i, c in enumerate(('black', 'red', 'yellow', 'steel', 'white', 'black')):
        a = .4 + i * .99; p = skin(.75, a, -.12); q = p + Vector((.75, r.uniform(-.12, .05), r.uniform(-.1, .1))); L = r.uniform(.5, 1.5); w = Vector((r.uniform(-.2, .2), 0, r.uniform(-.2, .2)))
        tube('obj', c, bend([tuple(p), tuple(q), tuple(q + Vector((.12, 0, 0)) + g * L * .45 + w * .3), tuple(q + g * L + w)], 4), .013 if c == 'black' else .009, 5, m)


# ---------------------------------------------------------------- fin, stabiliser, rotor
FIN = ((-.62, 6.98, 7.26, .012), (-.58, 6.9, 7.3, .035), (-.32, 6.66, 7.24, .055), (-.05, 6.42, 7.2, .08), (.12, 6.3, 7.18, .095), (.3, 6.44, 7.2, .09), (.55, 6.63, 7.27, .078), (.8, 6.83, 7.35, .062), (.98, 6.97, 7.41, .05), (1.05, 7.05, 7.42, .034), (1.08, 7.14, 7.4, .01))
CHORD = (0, .015, .06, .16, .36, .62, .84, 1)


def foil(c, thick):
    """Half thickness of a wing section."""
    return thick * 5 * (.2969 * math.sqrt(c) - .126 * c - .3516 * c * c + .2843 * c ** 3 - .1015 * c ** 4) * (c < 1)


def fin_point(c, y, side, off=0.0):
    le, te, th = (np.interp(y, [f[0] for f in FIN], [f[k] for f in FIN]) for k in (1, 2, 3)); s = le + (te - le) * c
    z = side * (foil(c, th) + off) - .3 * max(0, y - .72) ** 2 * (.4 + c) + .05 * c * math.exp(-((y - .45) / .12) ** 2)  # the tip is bent, the trailing edge has a kink
    return Vector((S0 - s, y + .07, z)), s


def fin(m):
    a, b, lo, hi = FINBOX; Y = [f[0] for f in FIN]; Y = Y[:4] + [.03] + Y[4:]
    for side, name in ((1, 'finr'), (-1, 'finl')):
        def face(c, y): p, s = fin_point(c, y, side); u = (s - a) / (b - a); return p, at(name, 1 - u if side > 0 else u, (y - lo) / (hi - lo))
        sheet(m, face, CHORD, Y, side > 0)
    edge = ((.05, 1), (.014, 1), (0, 1), (.014, -1), (.05, -1))  # steel strip on the leading edge
    sheet(m, lambda k, y: (fin_point(edge[k][0], y, edge[k][1], .004)[0] + Vector((.004 * (k == 2), 0, 0)), None), range(5), [.24, .4, .55, .7, .86, 1.0], mat='steel')
    # skid that kept the rotor off the ground
    tube('obj', 'steel', bend([(S0 - 6.95, -.42, 0), (S0 - 7.05, -.6, .0), (S0 - 7.2, -.68, .02), (S0 - 7.42, -.66, .06), (S0 - 7.52, -.6, .08)], 4), .019, 8, m, .014)
    # beacon on the tip, white light on the trailing edge
    p = fin_point(.45, 1.05, 1)[0]; q = m @ T(p.x, p.y + .015, -.03); lathe('obj', 'black', [(.045, 0), (.045, .018), (.036, .022)], 14, q); lathe('obj', 'red', [(.034, .02), (.035, .05), (.026, .072), (.01, .082), (0, .083)], 14, q, False)
    p = fin_point(1, .2, 1)[0]; q = m @ T(p.x, p.y, p.z, rz=PI / 2); lathe('obj', 'black', [(.026, -.01), (.026, .014)], 12, q); lathe('obj', 'white', [(.02, .013), (.019, .028), (.01, .038), (0, .04)], 12, q, False)


def wing(m, z0, z1, n, broken=0, seed=1):
    """Piece of the stabiliser between two spans."""
    r = random.Random(seed); rings = []
    for k in range(n + 1):
        z = z0 + (z1 - z0) * k / n; le, te = 5.1 + .07 * z, 5.54; ring = []
        for side, cs in ((1, CHORD[:-1]), (-1, CHORD[:0:-1])):
            for c in cs: jag = r.uniform(-.09, .05) * broken * (k == (n if broken > 0 else 0)); ring.append(Vector((S0 - (le + (te - le) * c), .02 + side * foil(c, .058 - .02 * z), z + jag)))
        rings.append(ring)
    loft(m, rings, lambda k, i: at('stab', abs(rings[k][i].z) / STABBOX[2], (S0 - rings[k][i].x - STABBOX[0]) / (STABBOX[1] - STABBOX[0])))


def stabiliser(m):
    wing(m, .12, .93, 5); a, b, lo, hi = ENDBOX
    prof, rings = ((-.3, 5.33, 5.52, .006), (-.28, 5.3, 5.54, .02), (0, 5.12, 5.55, .032), (.22, 5.24, 5.56, .028), (.44, 5.38, 5.58, .02), (.46, 5.42, 5.57, .006)), []  # end plate
    for y, le, te, th in prof: rings.append([Vector((S0 - (le + (te - le) * c), y, .94 + side * foil(c, th) + .04 * y)) for side, cs in ((1, CHORD[:-1]), (-1, CHORD[:0:-1])) for c in cs])
    loft(m, rings, lambda k, i: at('end', 1 - (S0 - rings[k][i].x - a) / (b - a), (rings[k][i].y - lo) / (hi - lo)))
    lathe('obj', 'chrome', [(.013, 0), (.013, .01), (.009, .02), (0, .023)], 10, m @ T(S0 - 5.2, .02, .968) @ T(rx=PI / 2))
    # the far side snapped: a stump with the spar, and the rest that hangs by its skin
    wing(m, -.44, -.12, 2, -1, 5); tube('obj', 'steel', [(S0 - 5.27, .02, -.3), (S0 - 5.27, .015, -.5), (S0 - 5.28, -.03, -.6)], .02, 8, m)
    h = m @ T(0, -.02, -.5) @ T(rx=-1.2, ry=.3) @ T(0, 0, .44); wing(h, -.95, -.46, 3, 1, 8); tube('obj', 'steel', [(S0 - 5.27, .02, -.6), (S0 - 5.27, .02, -.38)], .02, 8, h)
    sheet(m, lambda x, k: (Vector((x, .02 - .05 * k * k, -.4 - .13 * k)), at('stab', .5 + k * .1, .6 + (x + 2.8) * .4)), (-2.82, -2.76, -2.7), (0, .5, 1)); sheet(m, lambda x, k: (Vector((x, .016 - .05 * k * k, -.4 - .13 * k)), at('stab', .5 + k * .1, .6 + (x + 2.8) * .4)), (-2.82, -2.76, -2.7), (0, .5, 1), True)
    for x in (-2.55, -2.6): tube('obj', 'black', bend([(x, .02, -.4), (x - .03, -.06, -.55), (x + .02, -.2, -.56)], 3), .006, 4, m)


def blade(m, tip, bent=0.0, jag=0, seed=0):
    """Rotor blade along +x, flat to +z. bent: how far its outer half turns to +z. jag: broken end."""
    r = random.Random(seed); rings, U = [], []; x, z, last = .15, 0, .15
    for k, q in enumerate(np.linspace(.15, tip, 9)):
        t = min(1, max(0, (q - .36) / .2)); f = bent * t * t * (3 - 2 * t); x += (q - last) * math.cos(f); z += (q - last) * math.sin(f); last = q
        tw, w = .2 * (1 - q / .8), .14 * (.72 if k == 8 and not jag else .8 if not k else 1); ring = []; U.append(q)
        for side, cs in ((1, CHORD[:-1:2] + (.9,)), (-1, (1, .84, .36, .06))):
            for c in cs:
                e, o = (.35 - c) * w, side * foil(c, .02); e, o = e * math.cos(tw) - o * math.sin(tw), e * math.sin(tw) + o * math.cos(tw); d = r.uniform(-.07, .03) * jag * (k == 8)
                ring.append(Vector((x - o * math.sin(f) + d * math.cos(f), e, z + o * math.cos(f) + d * math.sin(f))))
        rings.append(ring)
    C = CHORD[:-1:2] + (.9, 1, .84, .36, .06); loft(m, rings, lambda k, i: at('blade', U[k] / .82, 1 - C[i]))


def rotor(m):
    """Gearbox on the fin, hub, pitch links, and four blades: two whole, one bent, one broken."""
    g = m @ T(S0 - 7.0, .66, .02) @ T(rx=PI / 2)  # local y comes out of the fin
    lathe('obj', 'paint', [(.125, 0), (.125, .035), (.115, .042), (.092, .046), (.088, .12), (.094, .124), (.094, .14), (.075, .148), (.052, .165), (.046, .2), (.052, .204), (.052, .216), (.03, .22)], 16, g)
    for i in range(8):
        a = i * PI / 4 + .2; lathe('obj', 'steel', [(.009, .034), (.009, .05), (0, .052)], 6, g @ T(.108 * math.sin(a), 0, .108 * math.cos(a)))
        if i % 2: box('obj', 'paint', -.006, .006, .044, .12, .08, .108, g @ T(ry=a), .003)
    tube('obj', 'black', bend([(.07, .1, .05), (.13, .12, .07), (.2, .05, .06), (.24, -.01, .05)], 3), .008, 5, g)
    lathe('obj', 'steel', [(.022, .2), (.022, .4)], 10, g, False); lathe('obj', 'iron', [(.045, .235), (.058, .245), (.058, .3), (.045, .31)], 16, g); lathe('obj', 'steel', [(.02, .36), (.036, .364), (.036, .385), (.022, .39), (.016, .42), (0, .425)], 12, g, False)
    h = m @ T(S0 - 7.0, .66, .292)
    for i, (a, tip, bent, jag) in enumerate(((.26, .8, .1, 0), (.26 + PI / 2, .8, -.12, 0), (.26 + PI, .82, 1.0, 0), (.26 - PI / 2, .4, .3, 1))):
        q = h @ T(rz=a); box('obj', 'iron', .02, .1, -.028, .028, -.02, .02, q, .006); box('obj', 'steel', .085, .235, -.035, .035, .011, .021, q, .004); box('obj', 'steel', .085, .235, -.035, .035, -.021, -.011, q, .004)
        for x in (.11, .2): lathe('obj', 'iron', [(.008, .02), (.008, .03), (0, .031)], 6, q @ T(x, 0, 0) @ T(rx=PI / 2))
        box('obj', 'iron', -.012, .012, 0, .065, -.008, .008, q @ T(.13, .03, .0), .003); tube('obj', 'steel', [(.13, .088, .0), (.055, .028, .098)], .006, 5, q); tube('obj', 'steel', [(.0, 0, .085), (.055, .028, .098)], .008, 5, q)
        blade(q, tip, bent, jag, i)


def tail(m):
    boom(m); cables(m); fin(m); stabiliser(m); rotor(m)


def studio(m):
    """The tail alone, at the height of the eyes."""
    tail(m @ T(.95, 1.5, 0))


# ---------------------------------------------------------------- what it did to the building
def anchor():
    """What holds the tail up: the spars that did not break run from the root to a frame of the wreck, jammed in the hole of the wall."""
    r = random.Random(13); C = Vector((WALL + .1, 7.5, -6.08)); n = 24
    ring = lambda a, k, x=0.0: C + Vector((x + .12 * math.cos(a), -math.cos(a) * .5 * k * (1 + .09 * math.sin(3 * a + 1)), math.sin(a) * .43 * k * (1 + .12 * math.sin(2 * a + 2))))
    rings = [[ring(TAU * i / n, k, x) for k, x in ((1, .03), (1, -.03), (.83, -.03), (.83, .03))] for i in range(n + 1)]; loft(None, rings, lambda k, i: at('metal', abs(k / n * 2 - 1), .1 + (i > 1) * .15), False)
    # rags of its skin, torn towards the hall
    for a0, a1, long in ((1.9, 3.5, .42), (3.9, 5.2, .3), (5.7, 7.2, .36)):
        J = [a0 + (a1 - a0) * i / 6 for i in range(7)]; cut = [r.uniform(.45, 1) for _ in J]
        rag = lambda j, t, o: ring(J[j], 1.02 + .25 * t * t + o * (0 < t < 1 and 0 < j < 6), -.03 - long * t * cut[j]); U = (0, .3, .65, 1)
        sheet(None, lambda j, t: (rag(j, t, 0), on_boom(.2 + t * .3, J[j] - 1)), range(7), U); sheet(None, lambda j, t: (rag(j, t, -.015), primer(.3 - t * .2, J[j] - 1)), range(7), U, True)  # - 1 keeps them inside the atlas
    # two spars pulled straight along the top, two that buckled under the weight
    for a, sag in ((2.35, .0), (3.95, .03), (1.0, .26), (5.2, .2)):
        p, q = PLACE @ skin(.1, a, -.04), ring(a, .92); path = [PLACE @ skin(1.3, a, -.035), PLACE @ skin(.7, a, -.035), p, p.lerp(q, .5) + Vector((0, -sag, sag * .5)), q, q + Vector((.45, -.12, r.uniform(-.1, .1))), q + Vector((.8, -.5, r.uniform(-.2, .2)))]
        dress(None, 'metal', lambda g: tube('obj', g, bend([tuple(v) for v in path], 3), .022, 5))
    for a in (.4, 3.1, 4.6): p = PLACE @ skin(.75, a, -.12); q = ring(a, .6); tube('obj', 'black', bend([tuple(p), tuple(p.lerp(q, .5) + Vector((0, -.12, 0))), tuple(q), tuple(q + Vector((.6, -.5, r.uniform(-.2, .2))))], 4), .012, 5)
    # blocks that hold the frame
    for y, z, t in ((7.98, -5.72, .3), (7.2, -5.56, -.2), (8.1, -6.2, .1)): box('obj', 'pale', -.17, .17, -.11, .11, -.19, .19, T(WALL + .16, y, z, rx=t, ry=t * .6), .018)


def breach():
    """The hole: the plaster around it, the masonry behind, blocks about to fall and bent rods. It hides the straight opening of the wall."""
    r = random.Random(31); zc, w, y0, y1 = HOLES[0]; yc = (y0 + y1) / 2; za, zb, ya, yb = WALLBOX; N = 64; O = Vector((WALL, yc, zc)); inside = Vector((WALL + .2, yc, zc))
    def ray(a, z0, z1, h0, h1):  # from the centre of the hole to a rectangle
        c, s = math.cos(a), math.sin(a); return min(((z0 if c > 0 else z1) - zc) / c if abs(c) > 1e-6 else 99, ((h1 if s > 0 else h0) - yc) / s if abs(s) > 1e-6 else 99)
    wave = lambda a, k: .5 + .22 * math.sin(a * 3 + k) + .16 * math.sin(a * 7 + 2 * k) + .12 * math.sin(a * 13 + 3 * k)
    AN = [TAU * i / N for i in range(N)]; big = [ray(a, za, zb, ya, yb) for a in AN]; hole = [ray(a, zc + w / 2, zc - w / 2, y0, y1) for a in AN]
    chip = [h * (.97 - .2 * wave(a, 1) + r.uniform(-.05, .03)) for h, a in zip(hole, AN)]; core = [c * (.96 - .2 * wave(a, 4) - r.choice((0, .03, .1))) for c, a in zip(chip, AN)]
    P = lambda i, d, x: Vector((x, yc + math.sin(AN[i % N]) * d, zc + math.cos(AN[i % N]) * d))
    uv = lambda p: at('wall', (za - p.z) / (za - zb), (p.y - ya) / (yb - ya)); near = Vector((0, yc, zc))
    def plaster(i, t): i %= N; p = P(i, big[i] + (chip[i] - big[i]) * t, WALL - .004 - .012 * t ** 6); return p, uv(p)
    ring = range(N + 1); sheet(None, plaster, ring, (0, .25, .5, .72, .88, 1), to=near)
    sheet(None, lambda i, x: (P(i, chip[i % N], WALL + x), uv(P(i, chip[i % N] * 1.02, 0))), ring, (-.016, .05), to=inside)
    sheet(None, lambda i, t: (P(i, chip[i % N] * 1.1 * (1 - t) + core[i % N] * t, WALL + .045 + .02 * t), None), ring, (0, .5, 1), to=near, mat='concrete')
    back = [c * r.uniform(.98, 1.14) for c in core]
    sheet(None, lambda i, t: (P(i, core[i % N] * (1 - t) + back[i % N] * t, WALL + .065 + .4 * t), None), ring, (0, .35, .7, 1), to=inside, mat='concrete')
    for k in range(23):  # dressed blocks of the wall that lost their neighbours
        i = r.randrange(N); d = core[i] * r.uniform(1.0, 1.16); a, b, c = r.uniform(.12, .24), r.uniform(.09, .13), r.uniform(.1, .18); p = P(i, d, WALL + r.uniform(.12, .32)); loose = r.random() < .35
        box('obj', 'pale', -c, c, -b, b, -a, a, T(p.x - loose * .1, round(p.y / .22) * .22 if not loose else p.y, p.z, rx=r.uniform(-.05, .05) + loose * r.uniform(-.4, .4), rz=loose * r.uniform(-.3, .3), ry=loose * r.uniform(-.3, .3)), .018)
    for k in range(16): i = r.randrange(N); rock('obj', r.choice(('concrete', 'concrete', 'pale')), r.uniform(.06, .17), T(*P(i, core[i] * r.uniform(.97, 1.06), WALL + r.uniform(0, .3)), ry=r.uniform(0, 6), rx=r.uniform(-1, 1)), 400 + k)
    for k in range(13):
        i = r.randrange(N); d = core[i]; p, x = P(i, d * 1.04, WALL + .2), r.uniform(-.5, .1); L = r.uniform(.25, .6)
        tube('obj', 'rust', bend([tuple(p), tuple(P(i, d - L * .5, WALL + .2)), tuple(P(i, d - L * .8, WALL + .2 + x * .5) + Vector((0, r.uniform(-.1, .1), 0))), tuple(P(i, d - L, WALL + .2 + x) + Vector((0, r.uniform(-.25, .05), r.uniform(-.1, .1))))], 2), .012, 4)
    kit.quad('obj', 'plaster', (WALL, 5.6, -5.251), (WALL + .5, 5.6, -5.251), (WALL + .5, 8.5, -5.251), (WALL, 8.5, -5.251), 1, 4, to=(WALL, 7, 0))  # side of the window next to it, which would show the back of the stones
    # soot on the ceiling, scorched boards on the floor
    a, b, c, d = CEILBOX; sheet(None, lambda x, z: (Vector((x, 8.893, z)), at('ceiling', (x - a) / (b - a), (c - z) / (c - d))), np.linspace(a, b, 7), np.linspace(c, d, 7), to=(7, 0, -6))
    a, b, c, d = FLOORBOX; sheet(None, lambda x, z: (Vector((x, GAL + .005, z)), at('floor', (x - a) / (b - a), (c - z) / (c - d))), np.linspace(a, b, 9), np.linspace(c, d, 10), to=(7, 9, -6))


def column(z):
    """Whole column of the arcade, a little thicker than the stump that the hall leaves there, so that it hides it."""
    H = 7.2 - GAL - 1.05; m = T(NAVE - .06, GAL + 1.05, z); sh = [(.244, 0), (.244, .054), (.204, .084), (.219, .124), (.175, .174), (.168, H * .5), (.145, H - .3), (.165, H - .28), (.15, H - .25)]
    lathe('obj', 'pale', sh + [(.17, H - .18), (.24, H - .08), (.25, H - .05)], 16, m, False); box('obj', 'pale', -.26, .26, H - .06, H + .02, -.26, .26, m, .02)
    for a in range(8): a *= PI / 4; tube('obj', 'pale', [(k * math.sin(a), H - y, k * math.cos(a)) for k, y in ((.15, .24), (.2, .16), (.235, .1))], .03, 4, m, .02)


def stump(z):
    """Broken top of the column that carries the tail: a rough edge that bites into the boom, over the smooth stump of the hall."""
    r = random.Random(41); top = [r.uniform(.56, .74) for _ in range(14)]; q = Vector((NAVE - .06, GAL + 1.05, z)); P = lambda i, k, y: q + Vector((k * math.sin(TAU * i / 14), y, k * math.cos(TAU * i / 14)))
    sheet(None, lambda i, t: (P(i, .17, .3 + (top[i % 14] - .3) * t), None), range(15), (0, 1), mat='pale'); sheet(None, lambda i, k: (P(i, .17 * (1 - k), top[i % 14] * (1 - k) + .62 * k), None), range(15), (0, .5, 1), mat='concrete')


def voussoirs(c, a0, a1, n, m=None, rise=.42, seed=0):
    """Piece of an arch of the arcade between two angles, with the masonry over it. Without m it is in its place."""
    r = random.Random(seed); x, half, sp = NAVE - .12, .925, 7.2; P = lambda rad, t: (c + rad * math.cos(t), sp + rad * math.sin(t))
    for k in range(n):
        t0, t1 = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n; h0, h1 = [min(1.35 / max(.2, math.sin(t)), half + rise + r.uniform(-.1, .08)) for t in (t0, t1)]
        course('pale', [P(half, t0), P(h0, t0), P(h1, t1), P(half, t1)], x - .02, x + .34, m); course('pale', [P(half, t0), P(half + .16, t0), P(half + .16, t1), P(half, t1)], x - .07, x, m)


def ramp(z):
    """Height of the ramp under the crash."""
    return min(.6, max(0, (-1.6 - z) / 3.9 * .6))


def heap(mat, x, z, *a):
    """Heap on the ramp. The one of the kit has a flat foot, so its stones are moved to follow the slope."""
    p = part('obj', mat); k = len(p.v); rubble('obj', mat, x, ramp(z), z, *a); p.v[k:] = [(u, v + ramp(w) - ramp(z), w) for u, v, w in p.v[k:]]


def arcade():
    """The two arches that it knocked down: what stayed up, and what fell."""
    r = random.Random(17); x = NAVE - .12; c0, c1, half = -3.625, -5.875, .925
    column(-2.5); stump(-4.75); voussoirs(c0, 0, .95, 3, seed=2); voussoirs(c1, PI, PI - .7, 2, seed=3)
    for z0, z1 in ((-2.5, c0 + half), (c1 - half, -7.0)): course('pale', [(z0, 7.2), (z1, 7.2), (z1, 8.55), (z0, 8.55)], x - .02, x + .34)
    zs = np.linspace(-2.6, -6.9, 17); low = [8.22 + .3 * math.sin(i / 16 * PI) ** .5 * r.uniform(.35, 1.02) if 0 < i < 16 else 7.95 for i in range(17)]
    for i in range(16): course('pale' if i % 5 else 'concrete', [(zs[i], low[i]), (zs[i + 1], low[i + 1]), (zs[i + 1], 8.56), (zs[i], 8.56)], x - .02 + r.uniform(-.015, .03), x + .33)
    for z, dx, dz, L in ((-3.3, -.2, .3, .5), (-3.42, .1, -.15, .3), (-5.2, .15, .35, .6), (-6.15, -.25, -.3, .45)): tube('obj', 'rust', bend([(x + .15, 8.56, z), (x + .15, 8.3, z), (x + .15 + dx * .3, 8.2 - L * .5, z + dz * .4), (x + .15 + dx, 8.2 - L * .7, z + dz)], 3), .011, 5)
    # an arch in one piece, flat on the boards of the gallery, and the shaft of the column
    voussoirs(0, .5, 1.75, 4, T(7.5, GAL + .21, -3.35, ry=.12, rz=PI / 2 - .04) @ T(-6.05, -7.6, 0), .3, 5)
    for p, a, b in ((T(3.95, ramp(-5.15) + .165, -5.15, ry=1.35, rz=1.72), .16, .95), (T(5.65, ramp(-2.75) + .17, -2.75, ry=-.9, rz=1.455), .165, .62), (T(6.5, GAL + .16, -6.35, ry=1.2, rz=1.57), .16, .8)):
        lathe('obj', 'pale', [(a * .2, -.03), (a * .8, .02), (a, .06), (a * .97, b - .05), (a * .7, b), (a * .15, b - .06)], 14, p)
    p = T(3.86, .63, -3.6, ry=.6, rx=2.5); lathe('obj', 'pale', [(.12, -.02), (.15, .03), (.17, .1), (.24, .2), (.25, .23)], 14, p); box('obj', 'pale', -.26, .26, .22, .3, -.26, .26, p, .02)
    for bx, bz, turn in ((5.45, -2.3, .4), (3.75, -2.2, 2.6), (3.3, -3.95, 1.75), (5.8, -2.1, 1.2), (5.1, -5.3, .15)): m = T(bx, ramp(bz) + .05, bz, rx=.153) @ T(ry=turn, rz=1.55); lathe('obj', 'mahogany', [(.045, 0), (.045, .05), (.024, .09), (.057, .25), (.022, .46), (.036, .56), (.022, .61), (.045, .68)], 7, m)


def rubbish():
    """Rubble on the gallery, under the hole and by the rail, and what fell to the ramp and the raised floor."""
    rubble('obj', 'concrete', 8.65, GAL, -6.7, .85, 1.35, 1.05, 40, 71, .38); rubble('obj', 'pale', 8.2, GAL, -6.3, 1.1, 1.4, .5, 16, 72, .3); rubble('obj', 'concrete', 6.7, GAL, -6.3, .55, .7, .3, 13, 73, .22)
    # on both sides of the ramp: a bot stands in its middle, at (4.7, -3.8)
    heap('concrete', 5.5, -4.35, .36, .9, .36, 17, 74, .32); heap('pale', 3.55, -4.4, .36, .75, .22, 8, 75, .25)
    r = random.Random(3)
    for i in range(7): x, z = r.uniform(3.3, 5.6), r.uniform(-1.9, -5.2); rock('obj', r.choice(('concrete', 'pale')), r.uniform(.025, .07), T(x, ramp(z) + .02, z, ry=r.uniform(0, 6)), 900 + i)
    # what the tail lost: the end of the blade, and a sheet of skin
    q = T(3.65, .29, -2.95, ry=.5, rz=.12, rx=PI / 2 - .12); blade(q @ T(-.42, 0, 0), .82, .12, 0, 7)
    crumple = lambda u, v, o: Vector((u * .42, .06 + .05 * math.sin(u * 5 + v * 3) + .06 * v * v + .03 * math.sin(v * 9) + o * (abs(u) < 1 and abs(v) < 1), v * .3)); U, W = np.linspace(-1, 1, 7), np.linspace(-1, 1, 6); q = T(4.6, ramp(-2.4) + .03, -2.4, ry=-.5, rx=.12)
    sheet(q, lambda u, v: (crumple(u, v, 0), on_boom(2.2 + u * .42, 2.0 + v * .8)), U, W, True); sheet(q, lambda u, v: (crumple(u, v, -.004), primer(1 + u * .4, 3 + v)), U, W)


def place():
    tail(PLACE); anchor(); breach(); arcade(); rubbish()
    root = PLACE @ Vector((S0 - .5, .1, .1)); NODES['fire1'] = [round(root.x, 3), round(root.y, 3), round(root.z, 3), .75]; NODES['fire2'] = [6.7, GAL + .12, -6.75, .95]
    p = PLACE @ skin(4.05, 2.0); NODES['smoke'] = [round(p.x, 3), round(p.y, 3), round(p.z, 3), 4.6]; q = PLACE @ skin(4.05, 1.7, -.06); NODES['fire3'] = [round(q.x, 3), round(q.y, 3), round(q.z, 3), .42]
    S = next((sys.modules[n] for n in ('__main__', 'station') if hasattr(sys.modules.get(n), 'FIRES')), None)  # the set runs as a script: importing it would make a second one
    if S:  # FIRES burn with and without power. In LAMPS as well they would count twice, because the site adds both lights
        ember = tuple(PLACE @ skin(4.0, 1.2, .5))
        for p, e, soft in (((7.15, 5.75, -6.35), 60, .15), ((8.15, 6.75, -4.75), 26, .12), (ember, 13, .1)): S.FIRES.append((p, e, soft))


# ---------------------------------------------------------------- the paint
def noise(w, h, fx, fy, seed, octaves=5):
    """Cloud noise from 0 to 1 with fx by fy cells."""
    from PIL import Image
    out, top = np.zeros((h, w)), 0
    for k in range(octaves):
        nx, ny = int(fx * 2 ** k) + 1, int(fy * 2 ** k) + 1
        if nx > w or ny > h: break
        g = np.random.default_rng(seed + k * 17).random((ny, nx)).astype(np.float32); out += np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC)) * .5 ** k; top += .5 ** k
    return np.clip((out / top - .5) * 1.25 + .5, 0, 1)


def textures():
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    st, hx = paint.smooth, paint.rgb; C, G, H = np.full((SIZE, SIZE, 3), .3), np.full((SIZE, SIZE), .7), np.full((SIZE, SIZE), .5)
    mix = lambda a, b, t: a * (1 - t[..., None]) + b * t[..., None]
    NAVY, WHITE, GOLD, METAL, SOOT, ASH = map(hx, ('#24446E', '#C2BFB2', '#C08C2E', '#7F8487', '#0C0B0A', '#5C5751'))
    font = lambda n: ImageFont.truetype(f'{kit.HERE}/fonts/SairaSemiCondensed.ttf', n)
    def layer(w, h, draw, blur=0.0):
        im = Image.new('L', (w, h), 0); draw(ImageDraw.Draw(im), im); im = im.filter(ImageFilter.GaussianBlur(blur)) if blur else im; return np.asarray(im) / 255
    def put(name, col, rough, height): x, y, w, h = RECT[name]; C[y:y + h, x:x + w] = col; G[y:y + h, x:x + w] = rough; H[y:y + h, x:x + w] = height
    def digits(im, cx, cy, w, h, turn=False):
        g = Image.new('L', (400, 260), 0); ImageDraw.Draw(g).text((200, 130), '98', font=font(280), fill=255, anchor='mm', stroke_width=5, stroke_fill=255); g = g.crop(g.getbbox()).resize((int(w), int(h)), Image.LANCZOS)
        if turn: g = g.rotate(180)
        im.paste(255, (int(cx - w / 2), int(cy - h / 2)), g)
    def scratches(w, h, n, seed, long, tilt=.12, where=None):
        r = random.Random(seed)
        def draw(d, im):
            for _ in range(n):
                x, y = where(r) if where else (r.uniform(0, w), r.uniform(0, h)); L, t = r.uniform(.15, 1) * long, r.gauss(0, tilt); d.line((x, y, x + L * math.cos(t), y + L * math.sin(t)), fill=r.randint(90, 255), width=r.choice((1, 1, 2, 2, 3)))
        return layer(w, h, draw, .5) * st(.25, .6, noise(w, h, w / 40, h / 40, seed + 5, 3))

    # ---- the boom: x runs from the fin (left) to the root, y from the belly around the visitor's side to the top and back
    x, y, w, h = RECT['boom']; s = SB - (np.arange(w) + .5) / w * (SB - SA); a = TAU * (1 - (np.arange(h) + .5) / h); s, a = np.meshgrid(s, a); up = -np.cos(a); X = lambda v: (SB - v) / (SB - SA) * w; Y = lambda v: (1 - v / TAU) * h
    b = .56 - 1.6 * st(5.92, 6.3, s); px = .012; band = lambda lo, hi, v: st(lo - px, lo + px, v) * (1 - st(hi - px, hi + px, v))
    col = mix(np.broadcast_to(NAVY, (h, w, 3)), WHITE, band(-.74, 9, up) * (1 - st(b - px, b + px, up))); col = mix(col, GOLD, band(.07, .19, up - b) + band(-.87, -.8, up) * (s < 5.95))
    def number(d, im):
        for t in (False, True): c = 1.44; digits(im, X(5.72), Y(TAU - c if t else c), 62, 150, t)
    col = mix(col, NAVY, layer(w, h, number)); red = band(6.36, 6.44, s); col = mix(col, hx('#8E1C1E'), red)
    def marks(d, im):  # keep away from the rotor
        for a_ in (1.5,): u, v = X(6.27), Y(a_); d.polygon([(u, v - 26), (u + 13, v + 14), (u - 13, v + 14)], fill=255)
    tri = layer(w, h, marks); col = mix(col, hx('#C79A25'), tri)
    def bang(d, im):
        for a_ in (1.5,): u, v = X(6.27), Y(a_); d.rectangle((u - 1.5, v - 12, u + 1.5, v + 3), fill=255); d.rectangle((u - 1.5, v + 6, u + 1.5, v + 10), fill=255)
    col = mix(col, SOOT * 2, layer(w, h, bang, .4))
    frames, joints, strings = [.12 + .4 * i for i in range(17)], (1.5, 2.9, 5.0, 6.18), [.3 + i * TAU / 12 for i in range(12)]
    def seams(d, im):
        for v in joints: d.line((X(v), 0, X(v), h), fill=255, width=3)
        for v in (.85, 2.35, 3.7, 5.0): [d.line((X(p), Y(k), X(q), Y(k)), fill=255, width=2) for p, q in ((-.4, 2.9), (2.9, 5.0), (5.0, 6.18)) for k in (v if v != 3.7 else 3.85,)]
        for s_, a_, w_, h_ in ((3.28, 1.45, .14, .3), (4.7, 1.45, .11, .28), (4.7, .5, .11, .19), (2.2, 4.4, .2, .3)): d.rounded_rectangle((X(s_ + w_), Y(a_ + h_), X(s_ - w_), Y(a_ - h_)), 5, outline=255, width=2)
        d.rectangle((X(BAY[1]) - 3, Y(COL[BAY[3]]) - 3, X(BAY[0]) + 3, Y(COL[BAY[2]]) + 3), outline=255, width=2)
    seam = layer(w, h, seams, .6)
    def rivets(d, im, k=2.1):
        dot = lambda u, v: d.ellipse((u - k * .85, v - k * 1.25, u + k * .85, v + k * 1.25), fill=255)
        for i, v in enumerate(frames): [dot(X(v), q) for q in np.arange(6, h, 21)]
        for v in joints: [dot(X(v) + e, q) for e in (-9, 9) for q in np.arange(10, h, 15)]
        for v in strings: [dot(q, Y(v)) for q in np.arange(5, w, 17)]
        for s_, a_, w_, h_ in ((3.28, 1.45, .115, .24), (4.7, 1.45, .085, .22), (4.7, .5, .085, .13)): [dot(X(s_ + e * w_), Y(a_ + f * h_)) for e, f in [(k_, q) for k_ in (-1, 1) for q in np.linspace(-1, 1, 6)] + [(q, k_) for k_ in (-1, 1) for q in np.linspace(-.7, .7, 4)]]
    riv = layer(w, h, rivets, .7); shade = np.roll(layer(w, h, lambda d, im: rivets(d, im, 3.2), 1.4), 2, 0)
    n1, n2, n3 = noise(w, h, 9, 5, 1), noise(w, h, 60, 34, 2, 4), noise(w, h, 24, 14, 3); near = np.clip(seam + layer(w, h, seams, 5) * 2.2 + .35 * riv, 0, 1)
    chip = st(.735, .775, n2 * .6 + n3 * .4 + .16 * near + .1 * st(3.6, 1.6, s)); scr = scratches(w, h, 260, 8, 330, .1, lambda r: (X(r.triangular(.8, 5.6, 2.6)), Y(r.choice((r.gauss(1.1, .5), r.uniform(0, TAU))))))
    deep = scratches(w, h, 26, 21, 520, .05, lambda r: (X(r.uniform(2.6, 4.6)), Y(r.gauss(.8, .35))))
    drip = noise(w, h, 64, 4, 9, 4); dirt = st(.5, .95, drip * .45 + n1 * .65); col = col * (1 - .36 * dirt[..., None]) * (.9 + .2 * n1[..., None]) * (1 - .5 * shade[..., None] * (1 - riv[..., None] * .6))
    halo = np.clip(st(.69, .75, n2 * .6 + n3 * .4 + .16 * near + .1 * st(3.6, 1.6, s)) - chip, 0, 1); col = mix(col, hx('#7D7A48') * .8, halo * .75); bare = np.clip(chip + scr * .85 + deep, 0, 1); col = mix(col, METAL * (.75 + .5 * n3[..., None]), bare); col = mix(col, SOOT, np.clip(seam * .75, 0, 1))
    burn = st(3.35, .7, s + (n1 - .5) * 2.0 + (n3 - .5) * .8); bay = np.exp(-((s - 4.05) / (.33 + .1 * (a - 1.9))) ** 2 + (n3 - .5) * 2.2) * st(1.0, 1.9, a) * st(3.9, 2.2, a); burn = np.clip(np.maximum(burn, bay * 1.0), 0, 1)
    scorch = st(.1, .4, burn); black = st(.3, .6, burn + (n2 - .5) * .3 + (n3 - .5) * .2); col = mix(col, col * np.array([.62, .44, .3]), scorch); col = mix(col, SOOT * (.8 + 1.1 * n3[..., None]), black * .94)
    ash = st(.6, .72, n3 * .7 + n2 * .3) * st(.75, 1, burn); col = mix(col, ASH * (.7 + .6 * n2[..., None]), ash * .4); heat = st(.6, .68, noise(w, h, 13, 8, 40)) * st(.6, .95, burn); col = mix(col, hx('#5E5A60') * (.7 + .6 * n2[..., None]), heat * .45)
    pillow = np.cos((s - .12) / .4 * TAU) * .5 * (.5 + n1); blister = st(.55, .75, n2) * scorch
    put('boom', col, np.clip(.42 + .2 * dirt - .1 * bare + .5 * black + .1 * scorch, 0, 1), .5 + riv * .03 - seam * .12 - .05 * chip - .05 * scr - pillow * .05 + noise(w, h, 40, 18, 12, 2) * .16 + blister * .07)

    # ---- fin, both sides
    for name in ('finr', 'finl'):
        x, y, w, h = RECT[name]; lo, hi = FINBOX[2:]; k = 1 if name == 'finr' else -1; v = hi - (np.arange(h) + .5) / h * (hi - lo); u = (np.arange(w) + .5) / w; u, v = np.meshgrid(u if k < 0 else 1 - u, v); s = FINBOX[0] + u * (FINBOX[1] - FINBOX[0]); V_ = lambda q: (hi - q) / (hi - lo) * h; U_ = lambda q: ((q - FINBOX[0]) / (FINBOX[1] - FINBOX[0])) * w if k < 0 else (1 - (q - FINBOX[0]) / (FINBOX[1] - FINBOX[0])) * w
        t = v - (s - 6.9) * .32; col = mix(np.broadcast_to(NAVY, (h, w, 3)), WHITE, st(.735, .745, t)); col = mix(col, GOLD, st(.655, .665, t) * (1 - st(.7, .71, t))); col = mix(col, GOLD, st(-.395, -.385, t) * (1 - st(-.35, -.34, t)))
        col = mix(col, WHITE, layer(w, h, lambda d, im: digits(im, U_(6.95), V_(-.2), 76, 56)))
        def seams(d, im):
            d.line((U_(6.42), V_(-.05), U_(6.99), V_(1.02)), fill=255, width=2); d.line((U_(7.06), V_(-.6), U_(7.06), V_(.2), U_(7.24), V_(1.02)), fill=255, width=2)
            for q in (-.05, .31, .66, .98): d.line((0, V_(q), w, V_(q)), fill=255, width=2)
        def rivets(d, im):
            for q in (-.09, -.01, .27, .35, .62, .7, .94): [d.ellipse((e - 2, V_(q) - 2, e + 2, V_(q) + 2), fill=255) for e in np.arange(4, w, 13)]
            for q in np.arange(-.6, 1.05, .045): [d.ellipse((U_(e) - 2, V_(q) - 2, U_(e) + 2, V_(q) + 2), fill=255) for e in (7.03 + max(0, q - .2) * .22, 7.09 + max(0, q - .2) * .22, 6.5 + abs(q + .02) * .5)]
        seam, riv = layer(w, h, seams, .6), layer(w, h, rivets, .7); n1, n2 = noise(w, h, 5, 8, 50 + k), noise(w, h, 26, 38, 60 + k, 4); near = layer(w, h, seams, 5) * 2 + st(.9, 1.05, v)
        chip = st(.72, .77, n2 * .7 + n1 * .3 + .14 * np.clip(near, 0, 1)); scr = scratches(w, h, 46, 70 + k, 150, .5); dirt = st(.4, .85, noise(w, h, 60, 5, 80 + k, 4) * .6 + n1 * .5); bare = np.clip(chip + scr * .8, 0, 1)
        col = col * (1 - .38 * dirt[..., None]) * (.88 + .24 * n1[..., None]); col = mix(col, METAL * (.75 + .5 * n2[..., None]), bare); col = mix(col, SOOT, np.clip(seam * .7, 0, 1)); film = st(.5, .1, u + (n1 - .5) * .5) * .45; col = mix(col, SOOT * 1.5, film)
        put(name, col, np.clip(.4 + .2 * dirt - .08 * bare + .3 * film, 0, 1), .5 + riv * .03 - seam * .12 - .05 * chip - .04 * scr + noise(w, h, 9, 13, 90, 2) * .14)

    # ---- stabiliser, end plate
    for name, sd in (('stab', 100), ('end', 110)):
        x, y, w, h = RECT[name]; u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); n1, n2 = noise(w, h, w / 60, h / 60, sd), noise(w, h, w / 12, h / 12, sd + 1, 4)
        if name == 'stab': col = mix(np.broadcast_to(NAVY, (h, w, 3)), WHITE, st(.86, .87, u)); col = mix(col, GOLD, st(.75, .76, u) * (1 - st(.81, .82, u)))
        else: col = mix(np.broadcast_to(NAVY, (h, w, 3)), WHITE, 1 - st(.33, .34, v + u * .12)); col = mix(col, GOLD, st(.38, .39, v + u * .12) * (1 - st(.44, .45, v + u * .12)))
        def rivets(d, im):
            if name == 'stab': [d.ellipse((q - 2, e - 2, q + 2, e + 2), fill=255) for e in (16, 62, 104, 138) for q in np.arange(5, w, 13)]; [d.ellipse((e - 2, q - 2, e + 2, q + 2), fill=255) for e in (60, 150, 240) for q in np.arange(5, h, 12)]
            else: [d.ellipse((q - 2, e - 2, q + 2, e + 2), fill=255) for e in (40, 100, 160) for q in np.arange(5, w, 13)]
        riv = layer(w, h, rivets, .7); chip = st(.71, .76, n2 * .65 + n1 * .35); scr = scratches(w, h, 30, sd + 2, 110, .3); bare = np.clip(chip + scr, 0, 1); col = mix(col * (.8 + .3 * n1[..., None]), METAL * (.75 + .5 * n2[..., None]), bare)
        put(name, col, .45 + .2 * n1 - .08 * bare, .5 + riv * .03 - .05 * chip - .04 * scr + n1 * .1)

    # ---- inside of the skin: primer with its stiffeners, darker towards the fire (left)
    x, y, w, h = RECT['primer']; u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); n1, n2 = noise(w, h, 6, 6, 120), noise(w, h, 36, 36, 121, 4); rib = np.clip(np.cos(v * 12 * TAU) * 3 - 2, 0, 1); bar = np.clip(np.cos(u * 6 * TAU) * 3 - 2, 0, 1)
    riv = layer(w, h, lambda d, im: [d.ellipse((p - 2, q - 2, p + 2, q + 2), fill=255) for q in np.arange(0, h, h / 12) for p in np.arange(5, w, 13)], .7); col = hx('#62694F') * (.75 + .5 * n1[..., None]) * (1 - .25 * np.maximum(rib, bar)[..., None])
    col = mix(col, METAL * .7, st(.68, .74, n2)); burn = st(.75, .1, u + (n1 - .5) * .9 + (n2 - .5) * .3); col = mix(col, SOOT * (.9 + 1.4 * n2[..., None]), burn * .92); put('primer', col, .6 + .3 * burn, .5 + .16 * np.maximum(rib, bar) + riv * .05 + n1 * .1)
    # ---- blades: dark, with a worn steel edge and the bands of the tip; and plain burnt metal
    x, y, w, h = RECT['blade']; u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); n1, n2 = noise(w, h, 14, 4, 130), noise(w, h, 80, 18, 131, 4); col = np.broadcast_to(hx('#5B6062'), (h, w, 3)) * (.8 + .5 * n1[..., None])
    for p, q, c in ((.80, .86, WHITE), (.86, .92, hx('#93211F')), (.92, 1.01, hx('#C39A2A'))): col = mix(col, c * (.8 + .3 * n1[..., None]), st(p - .002, p + .002, u) * (1 - st(q - .002, q + .002, u)))
    strip = 1 - st(.12, .14, v); col = mix(col, METAL * (.7 + .5 * n2[..., None]), strip * .9); scr = scratches(w, h, 60, 132, 90, 1.2); chip = st(.66, .72, n2 * .7 + n1 * .3); col = mix(col, METAL * .9, np.clip(scr * .7 + chip * .7, 0, 1)); put('blade', col, .5 - .12 * strip + .15 * n1, .5 - .08 * strip - .05 * chip - .04 * scr)
    x, y, w, h = RECT['metal']; n1, n2 = noise(w, h, 6, 4, 140), noise(w, h, 60, 40, 141, 4); col = METAL * (.5 + .6 * n1[..., None]); col = mix(col, hx('#6A4A32'), st(.55, .75, n1) * .6); col = mix(col, SOOT * 2, st(.5, .3, n1 * .6 + n2 * .4)); put('metal', col, .45 + .4 * st(.5, .3, n1), .5 + n2 * .1)

    # ---- pieces of the building around the crash: the same plaster and boards, at the same place of their pattern, under the soot.
    #      A little brighter than the originals, because this material is slightly metallic
    def sample(tex, size, U, V_):  # U, V_ in metres, as the box projection of the kit gives them
        p = np.asarray(Image.open(f'{kit.TEX}/{tex}').convert('RGB')).astype(float) / 255; n = p.shape[0]; out = 0
        for e, f in ((-.25, -.25), (.25, -.25), (-.25, .25), (.25, .25)): out = out + p[(((1 - ((V_ + f * .005) / size) % 1) * n).astype(int)) % n, ((((U + e * .005) / size) % 1) * n).astype(int) % n]
        return out / 4
    zc, hw, y0, y1 = HOLES[0]; hw /= 2
    x, y, w, h = RECT['wall']; za, zb, ya, yb = WALLBOX; u, v = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h); z, q = za + (zb - za) * u, ya + (yb - ya) * v; n1, n2, n3 = noise(w, h, 6, 7, 150), noise(w, h, 24, 28, 151), noise(w, h, 70, 70, 152, 4)
    base = sample('plaster-color.png', 3, -z, q); d = np.hypot(np.maximum(np.abs(z - zc) - hw * .8, 0), np.maximum(np.abs(q - (y0 + y1) / 2) - (y1 - y0) * .42, 0)); col = base * 1.22
    flake = st(.52, .54, n2 * .5 + n1 * .3 + st(.55, .02, d) * .34); under = hx('#6A5F50') * (.75 + .5 * n3[..., None]); col = mix(col, under, flake); lip = np.clip(st(.5, .52, n2 * .5 + n1 * .3 + st(.55, .02, d) * .34) - flake, 0, 1); col = mix(col, hx('#A79F8C'), lip * .7)
    crack = st(.975, 1, 1 - np.abs(noise(w, h, 5, 6, 160) - .5) * 2) * st(1.5, .4, d); col = mix(col, SOOT * 2, crack * .8)
    plume = np.exp(-((z + 6.35 + (q - 7.6) * .12) / (.75 + .25 * np.maximum(q - 7.6, 0))) ** 2) * st(7.0, 8.2, q); soot = np.clip(st(.8, 0, d + (n1 - .5) * .9) * st(5.0, 8.2, q + (n1 - .5)) * .8 + plume * .65 + (n2 - .5) * .35 + (n1 - .5) * .3, 0, 1) * st(0, .12, np.minimum(np.minimum(u, 1 - u), 1)); col = mix(col, col * np.array([.6, .47, .36]), st(.05, .4, soot)); col = mix(col, SOOT, st(.25, 1.0, soot) * .9)
    drip = st(.5, .8, noise(w, h, 60, 4, 161, 4)) * st(1.2, .3, d); col = col * (1 - .3 * drip[..., None]); put('wall', col, .9, .5 + base.mean(-1) * .25 - flake * .16 + under.mean(-1) * flake * .3 - crack * .2 + n3 * .03)
    x, y, w, h = RECT['ceiling']; x0, x1, za, zb = CEILBOX; u, v = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h); X_, z = x0 + (x1 - x0) * u, za + (zb - za) * v; n1, n2 = noise(w, h, 6, 6, 170), noise(w, h, 30, 30, 171); base = sample('plaster-color.png', 3, X_, -z)
    rim = lambda u, v, k: st(0, k, np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))); soot = np.clip(np.exp(-((X_ - 8.7) / 1.5) ** 2 - ((z + 6.35) / 1.0) ** 2) * 1.5 + (n1 - .5) * .7, 0, 1) * rim(u, v, .2); col = mix(base * 1.22, base * np.array([.7, .55, .43]), st(.05, .4, soot)); col = mix(col, SOOT, st(.25, .85, soot + (n2 - .5) * .2) * .94); put('ceiling', col, .92, .5 + base.mean(-1) * .2)
    x, y, w, h = RECT['floor']; x0, x1, za, zb = FLOORBOX; u, v = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h); X_, z = x0 + (x1 - x0) * u, za + (zb - za) * v; n1, n2 = noise(w, h, 6, 8, 180), noise(w, h, 40, 50, 181); base = sample('oak-color.png', 1.2, X_, -z)
    dust = st(.35, .75, n1 * .5 + n2 * .25 + .45 * np.exp(-((X_ - 8.7) / 1.3) ** 2 - ((z + 6.7) / 1.5) ** 2)) * rim(u, v, .15); col = mix(base * 1.22, hx('#7D776A') * (.7 + .5 * n2[..., None]), dust * .85); fire = np.clip(1.5 * np.exp(-((X_ - 6.75) / .6) ** 2 - ((z + 6.75) / .75) ** 2) + (n1 - .5) * .7, 0, 1) * rim(u, v, .06); col = mix(col, SOOT, st(.2, .8, fire) * .95); put('floor', col, .75 + .2 * dust, .5 + base.mean(-1) * .2 + n2 * dust * .15)
    paint.save('helideco', C, G, H, 2.2, 1024); print('textures ok')


if __name__ == '__main__': textures()
