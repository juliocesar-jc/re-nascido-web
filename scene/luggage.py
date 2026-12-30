"""What people left in the hall: gas cylinders, suitcases, cardboard boxes, the luggage trolley, and the save corner (typewriter, lantern and storage chest).

  python luggage.py tex      paints the atlas 'savedeco'
"""
import importlib
import math
import random
import sys

import kit
import paint
from kit import T, Vector, box, lathe, np, part

PI = math.pi
RECT = {  # x, y, w, h in the atlas, in 1024ths, from the top left
    'tan': (0, 0, 256, 180), 'red': (256, 0, 256, 180), 'navy': (512, 0, 256, 180), 'olive': (768, 0, 256, 180), 'gas': (0, 180, 200, 330), 'gas2': (200, 180, 200, 330),
    'boxa': (400, 180, 208, 165), 'boxb': (608, 180, 208, 165), 'boxc': (816, 180, 208, 165), 'blanket': (400, 345, 200, 165), 'roll': (600, 345, 110, 110), 'tin': (710, 345, 110, 110), 'cross': (820, 345, 110, 110),
    'tape': (600, 458, 310, 20), 'corr': (600, 480, 310, 12), 'scale': (600, 494, 310, 16), 'typed': (0, 510, 220, 300), 'form': (220, 510, 170, 230), 'keys': (390, 510, 312, 104), 'badge': (390, 614, 312, 44),
    'labels': (390, 658, 312, 120), 'enamel': (702, 510, 322, 268), 'plank': (220, 778, 804, 246), 'hide': (0, 810, 220, 214),
}
KEYS = ('^ZXCVBNM,.^', 'ASDFGHJKL;*', 'QWERTYUIOP-', '234567890=&')  # from the space bar up


# ---------------------------------------------------------------- shapes
def at(name, u, v):
    """u, v from 0 to 1 inside a drawing, v up -> place in the atlas, one pixel away from its neighbours."""
    x, y, w, h = RECT[name]; return (x + 1 + u * (w - 2)) / 1024, 1 - (y + 1 + (1 - v) * (h - 2)) / 1024


def patch(P, m, name=None, q=(0, 0, 1, 1), mat='savedeco', away=None, back=False, turn=False):
    """Skin over rows of points P[j][i], seen from the side where i runs right and j runs up (turn: from the other side), or from the side opposite to the point `away`.
    name, q: the drawing on it, and the part of the drawing (u0, v0, u1, v1). back: a second skin behind, for thin sheets."""
    nj, ni = len(P), len(P[0]); v = [Vector(p) for r in P for p in r]; f = [(j * ni + i, j * ni + i + 1, (j + 1) * ni + i + 1, (j + 1) * ni + i) for j in range(nj - 1) for i in range(ni - 1)]
    uv = [at(name, q[0] + (q[2] - q[0]) * i / (ni - 1), q[1] + (q[3] - q[1]) * j / (nj - 1)) for j in range(nj) for i in range(ni)] if name else None
    face = lambda t: (v[t[2]] - v[t[0]]).cross(v[t[3]] - v[t[1]]); flip = lambda F: [(a, d, c, b) for a, b, c, d in F]  # keeps the first corner: a bent face is cut along the same diagonal on both sides
    if away is not None: turn = sum(face(t).dot(v[t[0]] + v[t[2]] - 2 * Vector(away)) for t in f) < 0  # every face votes: one alone may lean the other way
    if turn: f = flip(f)
    part('obj', mat).add(v, f, m, uv)
    if back:  # a hair behind: two skins in the same place would keep the light from each other
        N = [Vector() for _ in v]
        for t in f:
            for i in t: N[i] += face(t)
        part('obj', mat).add([p - n.normalized() * .0008 for p, n in zip(v, N)], flip(f), m, uv)


def rr(w, h, r, n=3):
    """Rounded rectangle, counter-clockwise from the right side, 4 (n + 1) points."""
    r = max(1e-4, min(r, w / 2 - 1e-4, h / 2 - 1e-4)); return [(sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a)) for q, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for a in (PI / 2 * (q + i / n) for i in range(n + 1))]


def loft(mat, rings, m, uv=None, cap=True, loop=False):
    """Skin over closed rings with the same number of points. loop: the last ring meets the first one."""
    n, k = len(rings[0]), len(rings); v = [p for r in rings for p in r]
    f = [(a * n + i, a * n + (i + 1) % n, b * n + (i + 1) % n, b * n + i) for a, b in [(j, (j + 1) % k) for j in range(k if loop else k - 1)] for i in range(n)]
    if cap and not loop: f += [tuple(range(n - 1, -1, -1)), tuple(range(len(v) - n, len(v)))]
    part('obj', mat).add(v, kit.outward(v, f), m, uv)


def slab(mat, w, d, h, m, r=.01, e=.003, n=3):
    """Rounded board lying on y = 0."""
    loft(mat, [[(x, y, z) for x, z in rr(w - 2 * i, d - 2 * i, r - i, n)] for i, y in ((e, 0), (0, e), (0, h - e), (e, h))], m)


def rod(mat, path, r, m, segs=8, flat=1.0, cap=True):
    """Tube with its own radius at each point. flat: squashed towards the plane of the bend. cap=False when both ends are inside something."""
    P = [Vector(p) for p in path]; rad = r if isinstance(r, (list, tuple)) else [r] * len(P); up, rings = None, []
    for k, p in enumerate(P):
        d = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized(); up = up or (Vector((0, 0, 1)) if abs(d.z) < .8 else Vector((0, 1, 0)))
        a = d.cross(up).normalized(); up = a.cross(d).normalized(); rings.append([tuple(p + (a * math.cos(2 * PI * i / segs) + up * flat * math.sin(2 * PI * i / segs)) * rad[k]) for i in range(segs)])
    loft(mat, rings, m, cap=cap)


def disc(name, r, m, n=16, q=(0, 0, 1, 1)):
    """Round print on y = 0, facing up."""
    P = [(math.sin(2 * PI * i / n), math.cos(2 * PI * i / n)) for i in range(n)]; part('obj', 'savedeco').add([(x * r, 0, -y * r) for x, y in P], [tuple(range(n - 1, -1, -1))], m, [at(name, q[0] + (q[2] - q[0]) * (.5 + x / 2), q[1] + (q[3] - q[1]) * (.5 + y / 2)) for x, y in P])


def beam(mat, x0, x1, y0, y1, z0, z1, m, b=0.0, along=0, off=0.0):
    """kit.box with the grain of the wood along one of its axes."""
    P = part('obj', mat); o = len(P.v); box('obj', mat, x0, x1, y0, y1, z0, z1, None, b); a, c = (k for k in range(3) if k != along)
    for i in range(o, len(P.v)): p = P.v[i]; P.uv[i] = (p[a] + p[c] + off, p[along] + off); P.v[i] = tuple(m @ Vector(p))


def hoop(mat, w, h, t, d, m):
    """Rectangular buckle or ring: outer size, thickness of the wire, depth. It faces +z."""
    loft(mat, [[(x * k, y * j, z) for k, j, z in ((w / 2, h / 2, 0), (w / 2, h / 2, d), (w / 2 - t, h / 2 - t, d), (w / 2 - t, h / 2 - t, 0))] for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1))], m, loop=True)


def plate(mat, x0, x1, y0, y1, z1, m, b=.002, z0=0.0):
    """Metal or leather plate that lies on something: bevelled in front, open behind."""
    c = lambda i, z: [(x0 + i, y0 + i, z), (x1 - i, y0 + i, z), (x1 - i, y1 - i, z), (x0 + i, y1 - i, z)]
    part('obj', mat).add(c(0, z0) + c(0, z1 - b) + c(b, z1), [(k + i, k + (i + 1) % 4, k + 4 + (i + 1) % 4, k + 4 + i) for k in (0, 4) for i in range(4)] + [(8, 9, 10, 11)], m)


def rivet(mat, r, m):
    """Round head on y = 0, open below."""
    n = 6; v = [(R * math.sin(2 * PI * i / n), y, R * math.cos(2 * PI * i / n)) for R, y in ((r, 0), (r * .62, r * .5)) for i in range(n)]
    part('obj', mat).add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))], m)


# ---------------------------------------------------------------- gas cylinder
def cylinder(m, mat='green'):
    """Medical oxygen, 1.35 m tall."""
    p = m.translation; r = random.Random(round(p.x * 53 + p.z * 31)); name = 'gas' if mat == 'green' and r.random() < .6 else 'gas2'; n = 16
    dents = [(r.uniform(-2, 2), y, r.uniform(.004, .009)) for y in (.36, .74)]
    prof = [(.092, .004), (.1, .014), (.1, .36), (.1, .74), (.1, 1.0), (.0965, 1.055), (.083, 1.11), (.06, 1.152), (.034, 1.176)]
    q = lambda R, y, a: R - sum(k * math.exp(-((a - b) / .5) ** 2 - ((y - c) / .15) ** 2) for b, c, k in dents)
    patch([[(q(R, y, a) * math.sin(a), y, q(R, y, a) * math.cos(a)) for a in (2 * PI * (i / n - .5) for i in range(n + 1))] for R, y in prof], m, name, (0, 0, 1, .99))
    lathe('obj', 'rust', [(.09, 0), (.1045, .003), (.106, .04), (.1, .046)], n, m)
    lathe('obj', 'steel', [(.036, 1.17), (.043, 1.176), (.043, 1.2), (.034, 1.207), (.02, 1.207)], 12, m, False)
    lathe('obj', 'brass', [(.024, 1.2), (.024, 1.255), (.014, 1.262), (.014, 1.297)], 8, m)
    o = m @ T(0, 1.23, 0, ry=.5, rx=PI / 2); lathe('obj', 'brass', [(.013, .018), (.013, .04), (.018, .042), (.018, .062)], 8, o); lathe('obj', 'black', [(.012, .06), (.012, .0625)], 8, o)
    w = m @ T(0, 1.31, 0, ry=r.uniform(0, 3)); loft('red', [[(R * math.sin(a), y, R * math.cos(a)) for R, y in ((.038, -.008), (.047, 0), (.038, .008), (.031, 0))] for a in (2 * PI * i / 10 for i in range(10))], w, loop=True)
    for k in (0, 1): box('obj', 'red', -.034, .034, -.004, .004, -.005, .005, w @ T(ry=k * PI / 2))


# ---------------------------------------------------------------- hard suitcase of the 1950s
SKINS = {'leather': 'tan', 'green': 'olive', 'navy': 'navy', 'red': 'red'}


def buckle(m):
    """Brass buckle on a strap that runs along y, facing +z, with the free end of the leather under it."""
    hoop('brass', .044, .034, .005, .006, m); plate('brass', -.0025, .0025, -.016, .014, .009, m, .001, .004); plate('leather', -.0175, .0175, .021, .031, .009, m); plate('leather', -.0135, .0135, .012, .09, .0055, m @ T(rx=-.05), .0015)


def case(m, w, h, d, mat='leather', lie=False):
    """Standing on its long side: the handle is on top, the big faces look to +z and -z. lie: for a case that lies flat, with +z down: buckled on top."""
    skin, metal = SKINS[mat], 'brass' if mat != 'navy' else 'steel'; r, e, k = .045, .02, d / 2; rnd = random.Random(int(w * 991 + d * 77))
    bulge = lambda x, y: .011 * max(0, 1 - (2 * x / w) ** 2) * max(0, 1 - (2 * y / h) ** 2)
    c = m @ T(0, h / 2, 0); rings, uv, base = [], [], rr(w, h, r)
    for i, z in ((.3 * h, k), (.11 * h, k), (e, k), (e * .3, k - e * .3), (0, k - e), (0, 0), (0, e - k), (e * .3, e * .3 - k), (e, -k), (.11 * h, -k), (.3 * h, -k)):
        q = rr(w - 2 * i, h - 2 * i, max(r - i, .012)); rings.append([(x, y, z + math.copysign(bulge(x, y), z)) for x, y in q])
        t = k - abs(z); uv += [at(skin, .5 + (x if i >= e else X * (1 - 2 * t / w)) / w, .5 + (y if i >= e else Y * (1 - 2 * t / h)) / h) for (x, y), (X, Y) in zip(q, base)]  # the sides mirror the border of the face
    loft('savedeco', rings, c, uv)
    loft(metal, [[(x, y, z) for x, y in rr(w + 2 * o, h + 2 * o, r + o)] for z, o in ((-.009, 0), (-.006, .003), (.006, .003), (.009, 0))], c, cap=False)  # the lip where the two halves close
    # corner caps
    x0, y0, s = w / 2, h / 2, .7071; line = lambda i: [(x0 - r - .012, y0 - i), (x0 - r, y0 - i), (x0 - r + (r - i) * s, y0 - r + (r - i) * s), (x0 - i, y0 - r), (x0 - i, y0 - r - .012)]
    a, b = line(e)[0], line(e)[-1]; chord = [(a[0] + (b[0] - a[0]) * t - .012 * math.sin(PI * t), a[1] + (b[1] - a[1]) * t - .012 * math.sin(PI * t)) for t in (0, .25, .5, .75, 1)]
    P = [[(x, y, z) for x, y in L] for L, z in ((line(-.003), k - e - .018), (line(-.003), k - e), (line(e * .3 - .002), k - e * .3 + .002), (line(e), k + .003), (chord, k + .0045))]
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1,) if lie else (-1, 1): patch([[(sx * x, sy * y, sz * z) for x, y, z in row] for row in P], c, mat='leather' if mat != 'leather' else 'brass', away=(0, 0, 0))
    # straps, and what closes them
    for sx in (-1, 1):
        x = sx * w * .3; L = rr(d + .017, h + .008, .022, 2); loft('leather', [[(x + o, y * i, z * i) for z, y in L] for o, i in ((-.0155, .985), (-.0145, 1), (.0145, 1), (.0155, .985))], c, cap=False)
        buckle(c @ (T(x, h / 2 + .004, .02) @ T(rx=-PI / 2) if lie else T(x, h * .17, d / 2 + .0085)))
        if not lie: plate('leather', x - .019, x + .019, -h * .28, -h * .28 + .02, k + .013, c, .002, k)
        l = c @ T(sx * w * .19, h / 2, 0) @ T(rx=-PI / 2); plate(metal, -.017, .017, -.03, .026, .007, l); plate(metal, -.011, .011, -.014, .018, .012, l, .003); plate(metal, -.007, .007, -.03, -.018, .012, l, .003)  # latch across the lip
    # handle
    t = c @ T(0, h / 2, 0); rod('leather', [(x, y, 0) for x, y in ((-.066, .016), (-.06, .034), (-.04, .045), (0, .049), (.04, .045), (.06, .034), (.066, .016))], [.005, .008, .0115, .0125, .0115, .008, .005], t, cap=False)
    for s in (-1, 1): plate(metal, s * .066 - .014, s * .066 + .014, -.011, .011, .006, t @ T(rx=-PI / 2)); rod(metal, [(s * .066, .012 + .012 * math.sin(a), .01 * math.cos(a)) for a in np.linspace(-.5, PI + .5, 6)], .0024, t, 4, cap=False)
    # travel labels
    for sz in (-1,) if lie else (-1, 1):
        f = c @ T(ry=0 if sz > 0 else PI)
        for i, ((x, y), n) in enumerate(zip(rnd.sample([(-.1, .19), (.09, .16), (-.08, -.2), (.12, -.17), (-.02, -.01)], 3), rnd.sample(range(8), 3))):
            a, b = .058, .044; x, y, t = x * w, y * h, rnd.uniform(-.3, .3); P = [[(x + u * math.cos(t) - v * math.sin(t), y + u * math.sin(t) + v * math.cos(t)) for u in (-a, a)] for v in (-b, b)]
            patch([[(X, Y, k + bulge(X, Y) + .002 + i * .0012) for X, Y in row] for row in P], f, 'labels', (n % 4 / 4 + .004, 1 - (n // 4 + 1) / 2 + .01, n % 4 / 4 + .246, 1 - n // 4 / 2 - .01))


# ---------------------------------------------------------------- cardboard box
def cardboard(m, w, h, d, r, state):
    """state: 'far' (few faces, for the upper gallery), 'shut' (taped) or 'open'."""
    far = state == 'far'; cx, cz, dent = r.choice((-1, 1)) * w / 2, r.choice((-1, 1, 1)) * d / 2, r.uniform(.2, 1) * (state != 'shut' or .3); fat = [r.uniform(-.35 * (state != 'open'), 1) * .035 for _ in range(4)]
    def soft(x, y, z):  # one corner took a knock
        t = dent * math.exp(-((x - cx) / (.28 * w)) ** 2 - ((y - h) / (.4 * h)) ** 2 - ((z - cz) / (.28 * d)) ** 2); return (x - cx * .13 * t, y - h * .13 * t, z - cz * .13 * t)
    def on(k, t, y, o): a = k * PI / 2; return soft(t * math.cos(a) + o * math.sin(a), y, -t * math.sin(a) + o * math.cos(a))
    size = lambda k: ((w, d / 2) if k % 2 == 0 else (d, w / 2)); swell = lambda k, t, y: fat[k] * (w + d) / 2 * math.cos(PI * t / size(k)[0]) * math.sin(PI * min(1, .06 + .94 * y / h))
    c, Ys = .007, (0, .5, 1) if far else (0, .3, .72, 1); prints = [r.choice(('boxa', 'boxa', 'boxb')), r.choice(('boxb', 'boxc')), r.choice(('boxa', 'boxc')), r.choice(('boxb', 'boxc'))]
    for k in range(4):
        L, O = size(k); S = [(L / 2 - c) * s for s in ((-1, 0, 1) if far else (-1, -.4, .4, 1))]
        patch([[on(k, t, y * h, O + swell(k, t, y * h)) for t in S] for y in Ys], m, prints[k], (.58, 0, 0, 1) if prints[k] == 'boxc' and r.random() < .7 else (0, 0, 1, 1))  # the torn label only on some
        if not far: patch([[on(k, L / 2 - c, y * h, O + swell(k, L / 2 - c, y * h)), on(k, L / 2, y * h, O - c)] for y in Ys], m, 'boxc', (.02, .02, .04, .98))
    if far:
        for k in (0, 2): patch([[on(k, t, h, d / 2) for t in (-w / 2, w / 2)], [on(k, t, h + .012, .002) for t in (-w / 2, w / 2)]], m, 'boxc', (0, 0, .58, 1))
        return patch([[(x, h + .014, z) for x in (-w / 2 - .001, w / 2 + .001)] for z in (.028, -.028)], m, 'tape')
    lids = {'shut': ((0, .014, 0), (2, .009, 0)), 'open': ((0, r.choice((3.6, 2.2, 3.9)), -.6), (1, r.uniform(1.9, 2.5), .5), (2, r.uniform(1.5, 2.2), .7), (3, r.uniform(2, 3.7), .4))}[state]
    for k, a, bend in lids:
        L, O = size(k); F, th, n = d / 2 - .001, .005, 1 if state == 'shut' else 3; row, o, y = [], O, h - .004 * (state == 'shut')  # shut lids cover the edge of the walls: no slot around them
        for j in range(n + 1):
            q = a + bend * j / n; row.append((o, y, math.sin(q), math.cos(q), (L / 2 + (.001 if state == 'shut' else -.003)) * (1 - .03 * j / n * (state != 'shut')))); o -= F / n * math.cos(q); y += F / n * math.sin(q)
        G = lambda t, s: [[on(k, x * e[4], e[1] + e[3] * s, e[0] + e[2] * s) for x in t] for e in row]; mid = Vector(on(k, 0, row[n // 2][1], row[n // 2][0])) + Vector(on(k, 0, row[-1][1], row[-1][0])); mid /= 2
        up, lo = (G((-1, -.4, .4, 1), t) for t in (th, 0)); patch(up, m, 'boxc', (0, 0, .58, 1)); state == 'open' and patch(lo, m, 'boxc', (.58, .1, 0, .9), turn=True)
        patch([up[-1], lo[-1]], m, 'corr', away=mid)
        for i in (0, -1): patch([[e[i] for e in up], [e[i] for e in lo]], m, 'corr', (0, 0, .5, 1), away=mid)
    if state == 'open':
        for k in range(4): L, O = size(k); patch([[on(k, t * (L / 2 - .003), y, o) for t in (1, .4, -.4, -1)] for y, o in ((.01, O - .004), (h - .001, O - .004), (h, O))], m, 'boxc')
        patch([[(x, .012, z) for x in (-w / 2, w / 2)] for z in (d / 2, -d / 2)], m, 'boxc')
        for i in range(3): patch([[(sx * d * .3, h * (.6 + .07 * i) + r.uniform(-.02, .02), sz * d * .4) for sx in (-1, 0, 1)] for sz in (1, -1)], m @ T(ry=r.uniform(-.25, .25) + PI / 2 * (w > d)), 'form')
        return
    # tape over the seam and down both sides: one end came loose
    b, side, y0 = .026, w / 2 + .0015, h + d / 2 * math.sin(.014) + .0027; top = [on(0, x, y0, 0) for x in (-side, -.2 * w, .2 * w, side)]; drop = r.uniform(.25, .5) * h
    strip = lambda pts, q, two=False: patch([[(p[0], p[1], p[2] + z) for p in pts] for z in (b, -b)], m, 'tape', q, away=None if two else (0, h / 2, 0), back=two)
    strip(top, (.2, 0, .8, 1)); s = [1, 3][r.random() < .5]
    for k in (1, 3): sg = 1 if k == 1 else -1; g = lambda y: sg * (side + swell(k, 0, y)); strip([top[-1 if k == 1 else 0], (g(h - drop), h - drop, top[1][2])], (.8, 0, 1, 1)); k == s and strip([(g(h - drop), h - drop, top[1][2]), (g(h - drop) + sg * .012, h - drop - .03, top[1][2] + .004), (g(h - drop) + sg * .036, h - drop - .04, top[1][2] + .01), (g(h - drop) + sg * .05, h - drop - .024, top[1][2] + .014)], (.8, 0, 1, 1), True)


def carton(m, s, seed):
    r = random.Random(seed); w, h, d, y = s, s * r.uniform(.6, .85), s * r.uniform(.7, 1), m.translation.y
    if y < .3: h = min(h, .373 if m.translation.x < 0 else .413)  # the hall stands a second box at .38 on the left and at .42 on the right: the ones below end there
    cardboard(m, w, h, d, r, 'far' if y > 4 else 'open' if y > .3 or seed % 8 == 3 else 'shut')  # what carries another box stays shut


# ---------------------------------------------------------------- the trolley and its load
def bedroll(m, L=.5, r=.1):
    """Blanket rolled along z and tied with rope, resting on y = 0."""
    n, c = 16, m @ T(0, r * .93, 0); rows = [(-.5, .84), (-.485, .97), (-.33, 1.02), (-.25, .9), (-.17, 1.03), (.17, 1.02), (.25, .9), (.33, 1.02), (.485, .97), (.5, .84)]
    def ring(z, k): return [(R * math.sin(a), max(-r * .93, R * math.cos(a)), z * L) for R, a in ((r * k * (.93 + .11 * i / n + .02 * math.sin(i * 2.1 + z * 9)), .9 - 2 * PI * i / n) for i in range(n + 1))]
    G = [ring(z, k) for z, k in rows]; patch([[g[i] for g in G] for i in range(n + 1)], c, 'blanket', away=(0, 0, 0)); patch([[g[0] for g in G], [g[-1] for g in G]], c, 'blanket', (0, 0, 1, .06), away=(0, -9, 0))  # and the edge of its last turn
    for s in (-1, 1): R = G[-1 if s > 0 else 0]; v = [(0, 0, s * (L / 2 - .004))] + R; part('obj', 'savedeco').add(v, [(0, i + 1, i + 2)[::s] for i in range(n)], c, [at('roll', .5 + s * p[0] / r * .47, .5 + p[1] / r * .47) for p in v])
    for z in (-.25, .25):
        R = [Vector(p) for p in ring(z, .92)]; rod('rope', [tuple(p * 1.03) for p in R[:-1] + R[:1]], .0065, c, 5, cap=False); k = R[2] * 1.1; lathe('obj', 'rope', [(.008, -.012), (.015, 0), (.007, .012)], 8, c @ T(*k, rx=.8))
        for s in (-1, 1): rod('rope', [tuple(k), (k.x + .02, k.y - .012, k.z + s * .018), (k.x + .038, k.y - .045, k.z + s * .03), (k.x + .036, k.y - .085, k.z + s * .034)], [.006, .006, .0055, .009], c, 4)


def doctor(m):
    """Old medical bag."""
    P = ((.35, .15, .03, 0), (.38, .18, .04, .012), (.385, .185, .04, .09), (.37, .15, .04, .16), (.33, .07, .025, .205), (.315, .042, .018, .22)); rings = [[(x, y, z) for x, z in rr(w, d, r)] for w, d, r, y in P]
    loft('savedeco', rings, m, [at('hide', .5 + p[0] / .42, p[1] / .24) for q in rings for p in q])
    loft('brass', [[(x, y, z) for x, z in rr(w, d, .01, 1)] for w, d, y in ((.318, .046, .212), (.322, .05, .216), (.322, .05, .23), (.316, .044, .234))], m); lathe('obj', 'brass', [(.013, 0), (.012, .007), (.005, .012)], 11, m @ T(0, .222, .024, rx=PI / 2))
    for s in (-1, 1):
        rod('leather', [(x, y, s * z) for x, y, z in ((-.075, .2, .036), (-.073, .235, .034), (-.062, .262, .03), (-.036, .28, .026), (0, .286, .024), (.036, .28, .026), (.062, .262, .03), (.073, .235, .034), (.075, .2, .036))], [.006, .0065, .008, .0095, .01, .0095, .008, .0065, .006], m, 6, cap=False)
        for x in (-.075, .075): plate('brass', x - .012, x + .012, .186, .206, .047, m @ T(ry=0 if s > 0 else PI), .003, .03)
    disc('cross', .034, m @ T(.1, .055, .0932, rx=PI / 2 + .03), 18)
    for x in (-1, 1): rod('leather', [(x * a, y, z) for a, y, z in ((.155, .001, .075), (.163, .014, .089), (.164, .09, .092), (.156, .16, .075), (.142, .208, .032))], .0055, m, 5, 1.5)


def hat(m):
    """Felt hat, pinched in front (+z)."""
    n = 24; prof = [(.1, .001), (.146, .007), (.148, .0105), (.1, .006), (.09, .013), (.085, .06), (.076, .098), (.055, .108), (.022, .09), (.002, .087)]; rows = []
    for j, (r, y) in enumerate(prof):
        row = []
        for i in range(n + 1): a = 2 * PI * i / n; f = max(0, math.cos(a)); row.append((r * math.sin(a) * (1 - .34 * f ** 3 * (j > 4)), y + (.014 * math.cos(2 * a) ** 2 * (1 if abs(math.sin(a)) > .7 else -.3) if j in (1, 2) else 0) - .012 * f * (j > 5), r * 1.14 * math.cos(a)))
        rows.append(row)
    patch(rows, m, mat='folder'); patch([[(r * math.sin(a), y, r * 1.14 * math.cos(a)) for a in (2 * PI * i / n for i in range(n + 1))] for r, y in ((.0925, .011), (.0873, .038))], m, mat='black')


def caster(m, turn):
    q = m @ T(ry=turn); w = q @ T(.022, .085, 0, rx=PI / 2); lathe('obj', 'black', [(.05, -.014), (.076, -.018), (.085, -.01), (.085, .01), (.076, .018), (.05, .014)], 14, w, False); lathe('obj', 'steel', [(.014, -.018), (.052, -.013), (.052, .013), (.014, .018)], 11, w)
    for s in (-1, 1): loft('steel', [[(x, y, z) for x, y in ((.034, .085), (.012, .07), (-.012, .196), (.03, .196))] for z in (s * .022, s * .027)], q); rivet('steel', .01, w @ T(0, s * .026, 0, rx=0 if s > 0 else PI))
    box('obj', 'steel', -.03, .036, .192, .2, -.032, .032, q); lathe('obj', 'steel', [(.022, .198), (.022, .222)], 8, q)


def cart(m):
    """Porter's trolley, 1.4 m long, loaded in a hurry."""
    rnd = random.Random(2); X, Z, y = .7, .33, .238
    for sx in (-1, 1):
        for sz in (-1, 1): caster(m @ T(sx * .56, 0, sz * .24), rnd.uniform(-.7, .7))
    L = rr(2 * X, 2 * Z, .09); L = L + L[:1]; rod('brass', [(x, y, z) for x, z in L], .017, m, cap=False); rod('soot', [(x * 1.016, y, z * 1.035) for x, z in L], .013, m, 4, cap=False)  # frame, and the rubber that saves the doors
    S = [(z, h) for i in range(8) for z0 in ((i - 4) * .08,) for z, h in ((z0 + .001, .004), (z0 + .005, .012), (z0 + .075, .012), (z0 + .079, .004))]; patch([[(x, y + h, -z) for x in np.linspace(.012 - X, X - .012, 4)] for z, h in S], m, 'plank'); box('obj', 'soot', -X + .01, X - .01, y - .014, y + .004, -Z + .008, Z - .008, m)  # boards
    # bow at the end where the porter pushes
    bow = [(-.29, y), (-.29, .5)] + [(-.29 * math.copysign(abs(math.cos(a)) ** .75, math.cos(a)), .76 + .26 * math.sin(a) ** .85) for a in (PI * i / 14 for i in range(15))] + [(.29, .5), (.29, y)]; lean = lambda h: X - .03 + max(0, h - .3) * .1
    rod('brass', [(lean(h), h, z) for z, h in bow], .0165, m, 11, cap=False); rod('leather', [(lean(h), h, z) for z, h in bow[7:12]], .021, m, 11)
    for h in (.46, .72): rod('brass', [(lean(h), h, -.29), (lean(h), h, .29)], .011, m, 6, cap=False); [lathe('obj', 'brass', [(.019, -.02), (.026, 0), (.019, .02)], 11, m @ T(lean(h), h, s * .29), False) for s in (-1, 1)]
    for s in (-1, 1): rod('brass', [(-X + .02, y, s * .28), (-X + .01, .4, s * .28)], .0145, m, cap=False); lathe('obj', 'brass', [(.015, 0), (.026, .014), (.021, .038), (.006, .047)], 11, m @ T(-X + .01, .395, s * .28))
    rod('brass', [(-X + .013, .365, -.28), (-X + .013, .365, .28)], .009, m, 6, cap=False)
    t = y + .013; case(m @ T(-.24, t + .115, -.245, ry=.05, rx=PI / 2), .74, .5, .23, 'red', True)
    cardboard(m @ T(-.4, t + .24, 0, ry=-.12), .36, .235, .3, random.Random(3), 'shut'); doctor(m @ T(-.41, t + .4835, .01, ry=.2)); bedroll(m @ T(-.065, t + .238, .0, ry=-.1), .5)
    case(m @ T(.4, t, .14, ry=-.1, rx=-.07), .52, .4, .17, 'leather'); cardboard(m @ T(.42, t, -.13, ry=.06), .46, .5, .26, random.Random(8), 'shut'); hat(m @ T(.4, t + .505, -.12, ry=.5, rx=.03))


# ---------------------------------------------------------------- typewriter
def typewriter(m):
    """Mechanical, of the 1930s, on y = 0. The typist sits at +z."""
    c, b = lambda *a: box('obj', *a), 'black'; up = m @ T(rx=-PI / 2)
    # side frames: one outline, softened at its edges
    side = [(.19, .012), (.192, .036), (.176, .046), (.07, .1), (.052, .128), (.04, .158), (.022, .168), (-.15, .168), (-.17, .15), (-.17, .012)]
    for s in (-1, 1):
        loft(b, [[(s * x, .08 + (y - .08) * k, z * k) for z, y in side] for x, k in ((.152, .97), (.155, 1), (.17, 1), (.174, .97))], m)
        patch([[(s * .1746, y0 * (1 - v) + y1 * v, z) for z, y0, y1 in ((.13, .024, .06), (.07, .022, .09), (.03, .022, .148), (-.155, .022, .152))][::s] for v in (0, 1)], m, 'enamel')
        for z in (-.13, .15): lathe('obj', b, [(.016, 0), (.014, .014)], 11, m @ T(s * .15, 0, z), False)
    c(b, -.16, .16, .012, .024, -.165, .185, m); plate(b, -.156, .156, .014, .044, .192, m, .004, .178); c(b, -.156, .156, .02, .16, -.17, -.158, m)
    patch([[(x, h, .1925) for x in (-.12, .12)] for h in (.0165, .0415)], m, 'badge')
    # keys, each on its lever
    for j, row in enumerate(KEYS):
        for i, ch in enumerate(row):
            x, y, z = (i - 5) * .0252 + (.004, -.004, -.01, -.016)[j], .058 + j * .0155, .16 - j * .0262; q = m @ T(x, y, z, rx=.16)
            lathe('obj', 'chrome', [(.0088, -.006), (.0107, -.0015), (.0093, .0022)], 11, q, False); disc('keys', .0094, q @ T(0, .002, 0), 11, (i / 12, j / 4, (i + 1) / 12, (j + 1) / 4)); rod('steel', [(0, -.004, 0), (0, -.03, 0)], .002, q, 3, cap=False)
        c('steel', -.15, .15, .026 + j * .013, .029 + j * .013, .13 - j * .0262, .15 - j * .0262, m)
    c('leather', -.082, .082, .0425, .0535, .1725, .188, m, .0035); [c('steel', s * .07 - .002, s * .07 + .002, .032, .046, .14, .18, m) for s in (-1, 1)]
    # front plate with its round opening, and the bowl of type bars behind it
    R, cy, N = .098, .166, 14; A = [PI * i / N - PI / 2 for i in range(N + 1)]; plane = lambda x, y, o=0: (x, y, .058 - (y - .09) * .26 + o)
    def rim(a): s, k = math.sin(a), math.cos(a); t = min(.152 / max(abs(s), 1e-6), .106 / max(k, 1e-6)); return s * t, cy - k * t
    patch([[plane(*rim(a)) for a in A], [plane(R * math.sin(a), cy - R * math.cos(a)) for a in A]], m, mat=b, away=(0, .1, -9))
    patch([[plane(k * math.sin(a), cy - k * math.cos(a), o) for a in A] for k, o in ((R + .005, .001), (R + .001, .004), (R - .001, .002), (R, -.012))], m, mat='chrome', away=(0, .1, -9))
    bowl = lambda k, a: (k * math.sin(a), cy - .012 - k * math.cos(a) * .92, .036 - (R - k) * 1.25); patch([[bowl(k, a) for a in A] for k in (R, .05, .012)], m, mat='iron', away=(0, 0, -9))
    for i in range(27):
        a = (i - 13) / 13 * 1.4; p, q = Vector(bowl(.04, a)) + Vector((0, 0, .006)), Vector(bowl(.089, a)) + Vector((0, 0, .012)); rod('steel', [tuple(p), tuple(q)], [.0014, .0017], m, 4, cap=False); plate('chrome', -.0026, .0026, -.007, .004, .0045, m @ T(*q, rz=a), .0006, -.002)
    loft('steel', [[(k * math.sin(a), cy - .012 - k * math.cos(a), z) for k in (.03, .044) for a in (A if k < .04 else A[::-1])] for z in (-.042, -.03)], m)  # the slotted segment they turn on
    # top, ribbon spools and ribbon
    for s in (-1, 1):
        plate(b, *sorted((s * .1, s * .158)), -.03, .15, .168, up, .003, .158); q = m @ T(s * .124, .167, -.022)
        lathe('obj', b, [(.034, 0), (.036, .015), (.0305, .0195)], 16, q, False); lathe('obj', 'chrome', [(.031, .018), (.031, .022), (.023, .0235), (.01, .0235), (.008, .031), (.004, .032)], 16, q)
        for i in range(3): disc('enamel', .0055, q @ T(.0165 * math.sin(i * 2.094), .0239, .0165 * math.cos(i * 2.094)), 7, (.4, .3, .45, .35))
        for y0, y1, mt in ((.197, .2035, b), (.1905, .197, 'red')): patch([[(s * .09, y - .004, -.03), (s * .05, y, -.05), (0, y, -.056)] for y in (y0, y1)], m, mat=mt, back=True)
    c('steel', -.012, .012, .15, .206, -.0605, -.0575, m); c(b, -.101, .101, .15, .1675, -.15, -.09, m)
    # carriage
    c('steel', -.172, .172, .168, .176, -.138, -.056, m, .003); c(b, -.198, .198, .174, .19, -.138, -.112, m, .004); roll = m @ T(0, .21, -.088) @ T(rz=PI / 2)
    lathe('obj', 'soot', [(.0225, -.158), (.0225, .158)], 18, roll, False)
    for s in (-1, 1):
        lathe('obj', 'chrome', [(.007, s * .155), (.007, s * .212)], 11, roll, False); lathe('obj', b, [(.013, s * .196), (.0205, s * .2), (.0205, s * .216), (.016, s * .221)], 16, roll); lathe('obj', 'brass', [(.013, s * .2205), (.012, s * .2225)], 12, roll)
        loft(b, [[(s * x, .2 + y * k, -.093 + z * k) for z, y in rr(.082, .068, .022)] for x, k in ((.161, 1), (.17, 1), (.172, .96))], m); lathe('obj', 'chrome', [(.0085, s * .172), (.007, s * .176)], 11, roll)
    # table behind the paper, scale and bail
    patch([[(x, y, z) for x in (-.145, .145)] for y, z in ((.196, -.118), (.232, -.124), (.262, -.137), (.275, -.146))], m, 'enamel', (0, .55, 1, 1), back=True); rod('chrome', [(-.145, .2755, -.146), (.145, .2755, -.146)], .003, m, 6)
    patch([[(x, y, z) for x in (-.14, .14)] for y, z in ((.199, -.0605), (.209, -.0628))], m, 'scale', back=True); rod('chrome', [(-.158, .222, -.092), (-.155, .243, -.066), (-.14, .246, -.062), (.14, .246, -.062), (.155, .243, -.066), (.158, .222, -.092)], .0024, m, 5, cap=False)
    for x in (-.07, .07): lathe('obj', 'soot', [(.0065, -.01), (.0065, .01)], 11, m @ T(x, .246, -.0605, rz=PI / 2))
    # return lever
    rod('chrome', [(-.166, .222, -.075), (-.19, .238, -.052), (-.205, .247, -.018), (-.211, .25, .018), (-.207, .249, .046)], [.0042, .004, .0045, .0062, .0066], m, 8, .5); lathe('obj', 'chrome', [(.009, -.006), (.009, .008), (.005, .011)], 11, m @ T(-.168, .222, -.078))
    # the sheet being typed: round the platen and up, with a tired curl
    S = [(.2, -.0635), (.214, -.0635), (.228, -.071), (.25, -.083), (.29, -.103), (.335, -.121), (.38, -.142), (.415, -.171), (.432, -.205)]; curl = lambda x, k: -.06 * abs(x / .105) ** 3 * k
    patch([[(x, y - .012 * max(0, k - .5) * (x / .105), z + curl(x, max(0, k - .4))) for x in (-.105, -.055, 0, .055, .105)] for k, (y, z) in ((i / 8, p) for i, p in enumerate(S))], m, 'typed', (0, .06, 1, .98), back=True)


# ---------------------------------------------------------------- lantern, desk, chair, chest
def lantern(m):
    """Oil lantern, .3 m tall. It is what lights the corner."""
    lathe('obj', 'red', [(.058, 0), (.067, .006), (.067, .034), (.052, .05), (.03, .056)], 16, m, False); lathe('obj', 'brass', [(.03, .055), (.036, .066), (.036, .076), (.02, .082)], 16, m, False); lathe('obj', 'brass', [(.011, 0), (.011, .009)], 11, m @ T(.042, .046, .02, rz=-.5))
    lathe('light', 'lamp', [(.024, .08), (.037, .094), (.044, .117), (.043, .142), (.034, .168), (.029, .182)], 14, m, False); lathe('obj', 'red', [(.026, .178), (.039, .187), (.022, .206), (.022, .236), (.037, .241), (.034, .25), (.006, .264)], 14, m)
    for s in (-1, 1):
        rod('red', [(s * x, y, 0) for x, y in ((.05, .035), (.072, .045), (.083, .065), (.087, .095), (.082, .15), (.072, .195), (.06, .216), (.042, .228), (.018, .23))], .0082, m, 6)
        for z in (-1, 1): rod('steel', [(s * .036, .072, z * .02), (s * .046, .1, z * .024), (s * .042, .15, z * .024), (s * .03, .186, z * .02)], .0016, m, 3, cap=False)
    rod('steel', [(.0505 * math.sin(a), .13, .0505 * math.cos(a)) for a in np.linspace(0, 2 * PI, 15)], .0016, m, 3, cap=False); rod('steel', [(.084 * math.cos(a), .19 + .1 * math.sin(a), .055 * math.sin(a)) for a in np.linspace(0, PI, 13)], .002, m, 4, cap=False)


def desk(m):
    """Small writing desk of the watchman: .88 m wide, with its drawer half open."""
    wd, W, D, H = 'mahogany', .44, .26, .73
    beam(wd, -W, W, H - .024, H, -D, D, m, .007, 0, .3); beam(wd, .014 - W, W - .014, H - .035, H - .022, .014 - D, D - .014, m, 0, 0, .3)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = sx * (W - .05), sz * (D - .05); ring = lambda r, y: [(x + a * r, y, z + b * r) for a, b in ((1, .75), (.75, 1), (-.75, 1), (-1, .75), (-1, -.75), (-.75, -1), (.75, -1), (1, -.75))]
            loft(wd, [ring(.016, 0), ring(.019, .02), ring(.015, .035), ring(.028, H - .16), ring(.03, H - .15), ring(.03, H - .03)], m)
        beam(wd, sx * (W - .06), sx * (W - .04), H - .15, H - .03, .07 - D, D - .07, m, 0, 2); beam(wd, sx * (W - .06), sx * (W - .04), .12, .145, .06 - D, D - .06, m, 0, 2); beam(wd, sx * (W - .07), sx * (W - .135), H - .138, H - .03, D - .055, D - .035, m, 0, 1)
    beam(wd, .07 - W, W - .07, H - .15, H - .03, .035 - D, .055 - D, m); beam(wd, .07 - W, W - .07, H - .15, H - .137, D - .055, D - .03, m, .003); beam(wd, .06 - W, W - .06, .12, .145, -.012, .012, m, .004)
    q = m @ T(0, H - .134, D + .03); beam(wd, -.3, .3, 0, .1, -.018, 0, q, .004, 0, .6); beam(wd, -.265, .265, .02, .08, -.004, .005, q, .002, 0, .1)
    for s in (-1, 1): beam('oak', s * .285, s * .275, .006, .085, -.3, -.018, q, 0, 2); lathe('obj', 'brass', [(.009, 0), (.006, .008), (.015, .018), (.006, .028)], 11, q @ T(s * .14, .05, .004, rx=PI / 2))
    beam('oak', -.28, .28, .006, .014, -.3, -.018, q); patch([[(x, .062, z) for x in (-.15, .06)] for z in (-.02, -.28)], q, 'form'); box('obj', 'folder', -.2, .1, .014, .061, -.29, -.02, q)


def chair(m):
    """Plain wooden chair."""
    wd = 'oak'; slab(wd, .42, .4, .028, m @ T(0, .435, 0), .05, .008); slab(wd, .34, .32, .006, m @ T(0, .461, .005), .06, .003)
    for s in (-1, 1):
        rod(wd, [(s * .175, 0, .18), (s * .165, .16, .17), (s * .16, .437, .155)], [.0145, .02, .021], m, cap=False); rod(wd, [(s * .175, 0, -.22), (s * .17, .2, -.185), (s * .165, .45, -.165), (s * .172, .65, -.19), (s * .18, .9, -.25)], [.014, .02, .022, .019, .015], m)
        rod(wd, [(s * .17, .17, .168), (s * .17, .19, -.185)], .0115, m, 6, cap=False)
    rod(wd, [(-.17, .18, -.01), (.17, .18, -.01)], .0115, m, 6, cap=False); rod(wd, [(-.165, .27, .163), (.165, .27, .163)], .0125, m, 6, cap=False)
    for y0, y1, z, b in ((.8, .905, -.232, .05), (.67, .71, -.2, .038), (.56, .6, -.18, .034)):  # curved rails of the back
        S = ((y0, -.008), (y0, .006), (y1, -.012), (y1, -.026)); X = np.linspace(-.178, .178, 6); loft(wd, [[(x, y, z - b * (1 - (x / .178) ** 2) + o) for y, o in S] for x in X], m, [(y + o, x + y0) for x in X for y, o in S])  # grain along the rail


def chest(m):
    """Storage chest: oak planks, iron bands, brass corners. 1.1 m wide, .62 m tall."""
    W, D, y0, y1, up = .55, .28, .045, .4, .19; iron, br = 'iron', 'brass'; n = 8; arc = lambda a, o=0: ((D + o) * math.cos(a), y1 + .02 + (up + o) * math.sin(a)); side = lambda s: m @ T(s * W, 0, 0, ry=s * PI / 2)
    # boards, sunk at both edges so that every joint draws a line
    def plank(P, u, k): patch([[(x, y, z) for x in np.linspace(-W, W, 5)] for z, y in P], m, 'plank', (u, k / 4 + .008, u + .92, k / 4 + .242), away=(0, .3, 0))
    h = (y1 - y0) / 3
    for i in range(3):
        a, b = y0 + i * h, y0 + (i + 1) * h; plank([(D - .007, a), (D, a + .007), (D, b - .007), (D - .007, b)], .035 * i, i)
        for s in (-1, 1): patch([[(x, y, z) for x in np.linspace(-D, D, 3)] for z, y in ((-.007, a), (0, a + .007), (0, b - .007), (-.007, b))], side(s), 'plank', (.1 + .3 * (s > 0), i / 4 + .008, .55 + .3 * (s > 0), i / 4 + .242))
        plank([(.007 - D, a), (-D, a + .007), (-D, b - .007), (.007 - D, b)], .07 - .035 * i, i + 1)
    box('obj', 'soot', .012 - W, W - .012, y1 - .03, y1 + .03, .02 - D, D - .02, m); box('obj', 'soot', .01 - W, W - .01, y0 - .005, y0 + .002, .01 - D, D - .01, m)  # dark behind the slot of the lid, and a floor
    for i in range(n): a, b, t = PI * i / n, PI * (i + 1) / n, .03; plank([arc(a, -.007), arc(a + t), arc(b - t), arc(b, -.007)], .07 * (i % 2), (i * 3 + 1) % 4)
    for s in (-1, 1):
        fan = [(s * W, y, z) for z, y in (arc(PI * i / n) for i in range(n + 1))]; part('obj', 'savedeco').add(fan, [tuple(range(n + 1))[::-s]], m, [at('plank', .5 + p[2] / 1.2, .02 + (p[1] - y1) / .24 * .22) for p in fan])
        q = side(s) @ T(0, .26, 0); rod(iron, [(.075 * math.cos(a), .02 - .062 * math.sin(a), .02 + .01 * math.sin(a)) for a in np.linspace(0, PI, 9)], .0085, q, 7, cap=False); [plate(iron, x * .075 - .017, x * .075 + .017, -.012, .05, .014, q, .004) for x in (-1, 1)]  # drop handle
        for a, b in ((y0 - .012, y0 + .03), (y1 - .034, y1 - .002), (y1 + .004, y1 + .036)): plate(iron, -D, D, a, b, .007, side(s), .003, -.01)
        box('obj', 'mahogany', s * .4 - .05, s * .4 + .05, 0, .036, -D + .02, D - .02, m)
    # iron: rims, bands over the lid and down the body
    for a, b in ((y0 - .012, y0 + .03), (y1 - .034, y1 - .002), (y1 + .004, y1 + .036)): plate(iron, -W - .006, W + .006, a, b, D + .008, m, .003, D - .02); plate(iron, -W - .006, W + .006, a, b, D + .008, m @ T(ry=PI), .003, D - .02)
    for x, w in ((-.528, .024), (-.2, .021), (.2, .021), (.528, .024)):
        patch([[(x + e * w, arc(a, o)[1], arc(a, o)[0]) for e, o in ((-1, -.002), (-.88, .0065), (.88, .0065), (1, -.002))] for a in (PI * i / n for i in range(n + 1))], m, mat=iron, away=(0, .3, 0)); plate(iron, x - w, x + w, y0, y1, D + .0065, m, .0025, D - .01)
        for i in (.5, 1.5, 2.5): (za, ya), (zb, yb) = arc(PI * i / n - PI / 16, .006), arc(PI * i / n + PI / 16, .006); rivet(br, .009, m @ T(x, (ya + yb) / 2, (za + zb) / 2, rx=PI / 2 - math.atan2(za - zb, yb - ya)))
        for y in (.13, .22, .31): rivet(br, .009, m @ T(x, y, D + .006, rx=PI / 2))
    # brass corners, with their rivets
    for sx in (-1, 1):
        for y, k in ((y0 - .014, 1), (y1, -1)):
            for q, L in ((m @ T(sx * (W + .009), y, D + .0085), sx), (side(sx) @ T(-sx * (D + .0085), y, .009), -sx)):
                O = [(0, 0), (-.13 * L, 0), (-.13 * L, k * .03), (-.105 * L, k * .042), (-.045 * L, k * .1), (-.03 * L, k * .118), (0, k * .118)]; O = O if L * k > 0 else O[::-1]
                v = [(x * e, yy * e, z) for z, e in ((-.006, 1), (.002, 1), (.004, .97)) for x, yy in O]; part('obj', br).add(v, [(i + (j + 1) % 7, i + j, i + 7 + j, i + 7 + (j + 1) % 7) for i in (0, 7) for j in range(7)] + [tuple(range(20, 13, -1))], q)
                for x, yy in ((-.018, .1), (-.018, .018), (-.112, .017)): rivet(iron, .0078, q @ T(x * L, k * yy, .0035, rx=PI / 2))
    # two draw latches and the lock
    for x in (-.36, .36):
        q = m @ T(x, y1, D + .008); plate(br, -.034, .034, -.105, -.022, .007, q); plate(br, -.026, .026, .006, .052, .008, q); plate(br, -.017, .017, -.088, .03, .016, q, .004); plate(br, -.023, .023, -.102, -.076, .026, q, .006)
        rod(br, [(-.02, .016, .006), (-.022, .02, .02), (0, .024, .024), (.022, .02, .02), (.02, .016, .006)], .004, q, 5); [rivet(iron, .005, q @ T(s * .027, y, .007, rx=PI / 2)) for s in (-1, 1) for y in (-.032, -.095)]
    q = m @ T(0, y1 - .055, D + .007); loft(br, [[(x, y, z) for x, y in rr(w, h, .02)] for w, h, z in ((.11, .125, .005), (.1, .115, .01))], q); plate(br, -.02, .02, .02, .098, .019, q, .005); lathe('obj', iron, [(.02, .009), (.018, .0135)], 14, q @ T(0, -.012, 0, rx=PI / 2)); plate('soot', -.0028, .0028, -.027, -.004, .0148, q, .0002, .013)


def corner(m):
    """The save corner: desk with the typewriter and the lantern, a chair pushed aside, the chest in front of them."""
    q = m @ T(-.16, 0, -.36, ry=-.06); desk(q); t = q @ T(0, .73, 0)
    typewriter(t @ T(-.02, 0, .0, ry=-.09)); lantern(t @ T(.33, 0, -.1, ry=.6))
    for x, z, a, k in ((-.33, .02, .16, 0), (-.335, .035, -.1, 1)): patch([[(u, .002 + k * .0015 + .006 * k * (v < 0), v) for u in (-.085, .085)] for v in (.115, -.115)], t @ T(x, 0, z, ry=a), 'form')
    lathe('obj', 'red', [(.031, 0), (.032, .002), (.032, .012), (.033, .013), (.033, .021), (.03, .023)], 18, t @ T(.33, 0, .12), False); disc('tin', .0305, t @ T(.33, .0232, .12, ry=.4), 18)
    lathe('obj', 'steel', [(.026, 0), (.026, .002), (.012, .003), (.012, .013), (.026, .014), (.026, .016), (.006, .0165)], 16, t @ T(.265, 0, .165)); lathe('obj', 'soot', [(.022, .002), (.022, .0135)], 14, t @ T(.265, 0, .165), False)
    q = t @ T(-.4, .005, .13, ry=.5); rod('yellow', [(0, .004, 0), (.14, .004, 0)], .0036, q, 6); rod('paper', [(.14, .004, 0), (.153, .004, 0)], [.0036, .0009], q, 6); rod('soot', [(.151, .004, 0), (.157, .004, 0)], [.0011, .0002], q, 4); chair(m @ T(.62, 0, -.42, ry=-2.3)); chest(m @ T(-.08, 0, .6, ry=-.16))


def place():
    main = sys.modules['__main__']; hall = main if hasattr(main, 'WARM_SPOTS') else importlib.import_module('station')  # the hall is the main program when it runs as a script
    m = T(3.7, 0, -.45); corner(m); at_ = lambda x, y, z: tuple(m @ Vector((x, y, z)))
    hall.LAMPS.append((at_(.17, .86, -.46), 14, .03)); hall.WARM_SPOTS.append((at_(-.55, 2.2, 1.7), at_(-.08, .6, .1), 180))
    hall.WARM_SPOTS.append(((-2.2, 2.2, .7), (-1.5, .5, -1.35), 130))  # and the trolley, which nobody could see in the dark


REPLACES = {'cylinder': cylinder, 'case': case, 'carton': carton, 'cart': cart}


# ---------------------------------------------------------------- the atlas
def textures():
    from PIL import Image, ImageDraw, ImageFont
    N, k = 2048, 2; cv = paint.Canvas(N); st, hx = paint.smooth, paint.rgb; big, mid, spot = cv.fbm(6, 1, 7), cv.fbm(30, 2, 6), cv.fbm(96, 3, 4); fine = cv.value(1024, 4) * .6 + cv.value(512, 5) * .4
    C, Ro, H = np.zeros((N, N, 3)), np.full((N, N), .8), np.full((N, N), .5); ink, cut = Image.new('RGBA', (N, N)), Image.new('L', (N, N)); d, dc = ImageDraw.Draw(ink), ImageDraw.Draw(cut); rnd = random.Random(5)
    for _ in range(2600): x, y, a, L = rnd.uniform(0, N), rnd.uniform(0, N), rnd.gauss(.3, .8), rnd.expovariate(1 / 34); dc.line((x, y, x + L * math.cos(a), y + L * math.sin(a)), fill=rnd.randint(30, 255), width=rnd.choice((1, 1, 1, 2)))
    cut = np.asarray(cut) / 255; font = lambda s, n='SairaSemiCondensed': ImageFont.truetype(f'{kit.HERE}/fonts/{n}.ttf', s); TYPE = 'Cutive-Regular'
    def area(name): x, y, w, h = (a * k for a in RECT[name]); v, u = np.mgrid[0:h, 0:w]; u, v = (u + .5) / w, (v + .5) / h; return np.s_[y:y + h, x:x + w], u, v, np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h) / k, w, h  # slice, u, v (down), distance to the border in 1024ths, size
    def mix(a, b, t): return a * (1 - t[..., None]) + b * t[..., None]
    def streaks(w, h, nx, ny, seed, octaves=5):  # noise stretched along one side
        g = np.random.default_rng(seed); return sum(np.asarray(Image.fromarray(g.random((min(h, ny * 2 ** o), min(w, nx * 2 ** o))).astype('float32')).resize((w, h), Image.BICUBIC)) * .55 ** o for o in range(octaves)) / sum(.55 ** o for o in range(octaves))
    xy = lambda name: tuple(a * k for a in RECT[name])

    # skins of the suitcases, and the hide of the medical bag
    for i, (name, a, b, light, canvas) in enumerate((('tan', '#6B4020', '#A56C37', '#C79A62', 0), ('red', '#4A1611', '#842E22', '#A8604E', 0), ('navy', '#1D2B38', '#35495A', '#6B7D88', 1), ('olive', '#34382A', '#555A41', '#86876C', 1), ('hide', '#1C1310', '#3A251B', '#6B4C38', 0))):
        s, u, v, e, w, h = area(name); t = .25 + .5 * big[s]; c = mix(hx(a), hx(b), t) * (.9 + .12 * spot[s] + .1 * fine[s])[..., None]
        if canvas: c *= (1 + .07 * np.sin(u * w * PI / 2.5) * np.sin(v * h * PI / 2.5))[..., None]
        wear = st(.56, .74, spot[s] * .45 + fine[s] * .15 + mid[s] * .3 + .05 + .2 * np.exp(-e / 5)); c = mix(c, hx(light), wear * .5); c = mix(c, hx(light), cut[s] * .5); c *= (1 - .45 * np.exp(-e / 3.5) - .3 * st(.52, .72, streaks(w, h, 7, 5, i + 40)))[..., None]
        C[s], Ro[s], H[s] = c, .5 + .25 * wear + .15 * t, .5 + .07 * (spot[s] - .5) - .03 * wear - .04 * cut[s] + (.05 if canvas else .03) * fine[s]
        x, y, w, h = xy(name); g = 17
        if name != 'hide':
            for o in (0, 5):
                for (x0, y0, x1, y1) in ((x + g + o, y + g + o, x + w - g - o, y + g + o), (x + g + o, y + h - g - o, x + w - g - o, y + h - g - o), (x + g + o, y + g + o, x + g + o, y + h - g - o), (x + w - g - o, y + g + o, x + w - g - o, y + h - g - o)):
                    n = int(max(x1 - x0, y1 - y0) / 9)
                    for j in range(n): p = lambda q: (x0 + (x1 - x0) * q / n, y0 + (y1 - y0) * q / n); d.line((*p(j), *p(j + .62)), fill=(*(int(q * 255) for q in hx(light)), 215 if o else 90), width=2)

    # gas cylinders, unrolled: 1.2 m from top to bottom
    for i, (name, body, body2, neck, num) in enumerate((('gas', '#1F4B3E', '#2F6552', '#B9B6A6', '08'), ('gas2', '#2A2E31', '#42484B', '#A9803A', '02'))):
        s, u, v, e, w, h = area(name); Y = (1 - v) * 1.2; drip = streaks(w, h, 26, 3, 60 + i); c = mix(hx(body), hx(body2), st(.3, .7, big[s])); band = st(.0, .004, Y - .93 - .004 * (mid[s] - .5)); c = mix(c, hx(neck), band); c = mix(c, hx(neck), st(0, .003, Y - .885) * (1 - st(0, .003, Y - .905)))
        z = mid[s] * .35 + spot[s] * .5 + fine[s] * .08 + .2 * np.exp(-Y / .05) + .05 * np.exp(-((Y - 1.0) / .03) ** 2) + .03; chip, rim = st(.635, .645, z), st(.615, .635, z)
        c = mix(c, hx('#8C8778'), rim * .55); c = mix(c, mix(hx('#3A2116'), hx('#7A4A2A'), st(.35, .65, spot[s])), chip); run = st(.5, .75, drip) * (.25 + .75 * np.exp(-Y / .2)); c = mix(c, hx('#4A2C1B'), run * .55); c = mix(c, hx('#9A9688'), cut[s] * .45); c *= (1 - .3 * np.exp(-Y / .05))[..., None]
        C[s], Ro[s], H[s] = c, .38 + .42 * chip + .2 * run + .1 * mid[s], .5 - .3 * chip + .1 * spot[s]
        x, y, w, h = xy(name); X, Yp = lambda q: x + w * q, lambda q: y + h * (1 - q / 1.2); pale = (205, 200, 184, 235); a = 37; cx, cy = X(.5), Yp(.76)
        d.polygon([(cx, cy - a), (cx + a, cy), (cx, cy + a), (cx - a, cy)], fill=(196, 160, 52, 245)); d.line([(cx, cy - a + 6), (cx + a - 6, cy), (cx, cy + a - 6), (cx - a + 6, cy), (cx, cy - a + 6)], fill=(24, 22, 20, 235), width=3)
        d.ellipse((cx - 9, cy - 1, cx + 9, cy + 17), outline=(24, 22, 20, 240), width=4); d.polygon([(cx - 9, cy), (cx - 11, cy - 10), (cx - 5, cy - 6), (cx - 3, cy - 20), (cx + 3, cy - 10), (cx + 7, cy - 16), (cx + 11, cy - 4), (cx + 8, cy)], fill=(24, 22, 20, 240))
        side = Image.new('RGBA', (250, 70)); q = ImageDraw.Draw(side); q.text((125, 35), f'O2 - {num}', font=font(58), fill=pale, anchor='mm'); side = side.rotate(90, expand=True); ink.paste(side, (int(cx - 35), int(Yp(.5) - 125)), side)
        for q in (.12, .88): d.text((X(q), Yp(.82)), num, font=font(50), fill=pale, anchor='mm')
        d.rectangle((X(.72), Yp(.62), X(.93), Yp(.44)), fill=(188, 182, 164, 240)); d.rectangle((X(.72), Yp(.62), X(.93), Yp(.585)), fill=(122, 30, 34, 240)); [d.line((X(.75), Yp(.565 - j * .022), X(.75 + rnd.uniform(.08, .16)), Yp(.565 - j * .022)), fill=(70, 66, 58, 220), width=3) for j in range(5)]

    # cardboard: flutes under the paper, grease, water, worn edges
    for i, name in enumerate(('boxa', 'boxb', 'boxc')):
        s, u, v, e, w, h = area(name); c = mix(hx('#7D6040'), hx('#94744E'), .2 + .6 * big[s]) * (.92 + .1 * fine[s] + .06 * spot[s])[..., None] * (1 + .022 * np.sin(u * w * PI / 3))[..., None]
        z = np.roll(big, 311 * (i + 1), 0)[s]; wet = st(.55, .57, z + .16 * (v - .6)); ring = np.exp(-((z + .16 * (v - .6) - .555) / .007) ** 2); c *= (1 - .15 * wet - .2 * ring)[..., None]; worn = st(.6, .85, spot[s] + .35 * np.exp(-e / 2.5)); c = mix(c, hx('#B79A72'), worn * .5); c = mix(c, hx('#B79A72'), cut[s] * .35); c *= (1 - .4 * np.exp(-e / 1.5) * (1 - worn) - .22 * st(.5, .8, streaks(w, h, 9, 4, 80 + i)))[..., None]
        C[s], Ro[s], H[s] = c, .9 - .1 * wet, .5 + .006 * np.sin(u * w * PI / 3) + .2 * (mid[s] - .5) - .06 * cut[s]
        x, y, w, h = xy(name); K = (38, 30, 26, 225)
        def arrow(cx, cy, a): d.polygon([(cx, cy - a), (cx + a * .62, cy - a * .25), (cx + a * .26, cy - a * .25), (cx + a * .26, cy + a * .62), (cx - a * .26, cy + a * .62), (cx - a * .26, cy - a * .25), (cx - a * .62, cy - a * .25)], fill=K)
        if name == 'boxa':
            cx, cy, a = x + 86, y + 118, 54; d.rounded_rectangle((cx - 62, cy - 74, cx + 62, cy + 74), 8, outline=K, width=5); d.polygon([(cx - 31, cy - 58), (cx + 31, cy - 58), (cx + 27, cy - 18), (cx + 6, cy + 4), (cx - 6, cy + 4), (cx - 27, cy - 18)], fill=K); d.rectangle((cx - 4, cy, cx + 4, cy + 44), fill=K); d.rounded_rectangle((cx - 24, cy + 42, cx + 24, cy + 52), 4, fill=K); d.line([(cx + 6, cy - 60), (cx - 6, cy - 44), (cx + 7, cy - 34), (cx - 3, cy - 18)], fill=(150, 118, 80, 255), width=5)
            d.rounded_rectangle((x + 172, y + 44, x + 296, y + 192), 8, outline=K, width=5); arrow(x + 206, y + 118, 44); arrow(x + 262, y + 118, 44); d.line((x + 188, y + 172, x + 280, y + 172), fill=K, width=6)
            d.text((x + 28, y + 212), '0120-98', font=font(66), fill=K); d.rectangle((x + 318, y + 46, x + 398, y + 150), fill=(186, 178, 156, 235)); [d.rectangle((x + 326 + j * 6, y + 60, x + 326 + j * 6 + rnd.choice((2, 3, 4)), y + 116), fill=K) for j in range(11)]; d.text((x + 358, y + 133), '98 08', font=font(20), fill=K, anchor='mm')
        elif name == 'boxb': d.rounded_rectangle((x + w / 2 - 44, y + 52, x + w / 2 + 44, y + 80), 14, fill=(20, 14, 10, 255)); d.rounded_rectangle((x + w / 2 - 47, y + 49, x + w / 2 + 47, y + 83), 17, outline=(178, 148, 108, 200), width=3); d.text((x + w / 2, y + 196), '08', font=font(150), fill=(122, 32, 30, 215), anchor='mm'); arrow(x + 60, y + 190, 40); arrow(x + w - 60, y + 190, 40)
        else: d.polygon([(x + 250, y + 170), (x + 352, y + 164), (x + 360, y + 236), (x + 322, y + 244), (x + 300, y + 232), (x + 256, y + 248)], fill=(188, 178, 154, 220)); [d.line((x + 264, y + 186 + j * 13, x + 264 + rnd.uniform(40, 76), y + 184 + j * 13), fill=(84, 74, 62, 200), width=3) for j in range(4)]
    s, u, v, e, w, h = area('tape'); C[s] = hx('#A08256') * (.8 + .3 * mid[s] + .12 * st(.5, .6, streaks(w, h, 40, 2, 7)))[..., None]; Ro[s] = .5
    s, u, v, e, w, h = area('corr'); wave = np.abs(v - .5 - .3 * np.sin(u * w * 2 * PI / 13)); C[s] = mix(hx('#3A2A1B'), hx('#A98B62'), np.maximum(1 - st(.08, .2, wave), st(.36, .42, np.abs(v - .5)))); H[s] = .5 - .2 * st(.1, .3, wave)

    # wool: blanket, and the end of the roll
    s, u, v, e, w, h = area('blanket'); wool = lambda s, a: a * (.78 + .2 * fine[s] + .3 * mid[s])[..., None]; c = wool(s, hx('#5E5C50')); stripe = sum(st(p - .035, p - .03, u) * (1 - st(p + .03, p + .035, u)) for p in (.1, .9)); c = mix(c, wool(s, hx('#7A2B28')), stripe); c = mix(c, wool(s, hx('#A79E86')), sum(st(p - .012, p - .008, u) * (1 - st(p + .008, p + .012, u)) for p in (.17, .83))); c *= (1 - .22 * st(.45, .85, big[s] * .5 + mid[s] * .5))[..., None]; C[s], Ro[s], H[s] = c, .97, .5 + .045 * fine[s] + .025 * mid[s] + .012 * np.sin((u * w + v * h) * PI / 5)
    s, u, v, e, w, h = area('roll'); x, y = u - .5, v - .5; R, a = np.hypot(x, y) * 2, np.arctan2(y, x) / (2 * PI); t = (R * 6.2 - a + .6 * (mid[s] - .5)) % 1; gap = np.exp(-((t - .5) / .13) ** 2) * st(.04, .1, R); C[s], Ro[s], H[s] = mix(wool(s, hx('#6C6A5C')), hx('#14130F'), gap), .97, .6 - .3 * gap + .06 * fine[s]

    # small round prints
    for name, a in (('tin', '#5E1518'), ('cross', '#5A1417')): s, u, v, e, w, h = area(name); C[s] = hx(a) * (.8 + .4 * mid[s])[..., None]; Ro[s] = .35 if name == 'tin' else .7
    x, y, w, h = xy('tin'); cx, cy = x + w / 2, y + h / 2; G = (196, 158, 84, 255); ring = lambda r, f, t=4: d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=f, width=t); ring(104, G, 6); ring(92, G, 2); ring(44, G, 7); ring(13, G, 5); [d.ellipse((cx + 28 * math.sin(a) - 7, cy + 28 * math.cos(a) - 7, cx + 28 * math.sin(a) + 7, cy + 28 * math.cos(a) + 7), fill=G) for a in (0, 2.09, 4.19)]
    d.line((cx - 44, cy - 4, cx - 90, cy + 34), fill=G, width=7); [d.text((cx + 70 * math.sin(a), cy - 70 * math.cos(a)), '*', font=font(38), fill=G, anchor='mm') for a in (0, .8, 1.6, 2.4, 3.1)]
    x, y, w, h = xy('cross'); cx, cy = x + w / 2, y + h / 2; ring(102, (200, 192, 170, 255), 7); W_ = (204, 196, 176, 255); d.rectangle((cx - 17, cy - 60, cx + 17, cy + 60), fill=W_); d.rectangle((cx - 60, cy - 17, cx + 60, cy + 17), fill=W_)

    # typewriter: keys, badge, scale, black enamel with gold lines
    s, *_ = area('keys'); C[s] = hx('#777A7B'); Ro[s] = .25; x, y, w, h = xy('keys'); u = w / 12
    for j, row in enumerate(KEYS):
        for i, ch in enumerate(row):
            cx, cy = x + (i + .5) * u, y + (3.5 - j) * h / 4; dark = ch in '^*&'; r = u * .43; d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(22, 22, 23, 255) if dark else (206, 197, 172, 255), outline=(40, 40, 40, 255), width=2); f = (214, 206, 186, 255) if dark else (24, 22, 22, 255)
            if ch == '^': d.polygon([(cx, cy - 11), (cx + 10, cy + 1), (cx + 4, cy + 1), (cx + 4, cy + 10), (cx - 4, cy + 10), (cx - 4, cy + 1), (cx - 10, cy + 1)], fill=f)
            else: d.text((cx, cy + (6 if ch == '*' else 0)), ch, font=font(33), fill=f, anchor='mm')
    for name in ('badge', 'enamel'):
        s, u, v, e, w, h = area(name); worn = st(.62, .66, spot[s] * .7 + mid[s] * .3 - .04 + .2 * np.exp(-e / 3)); C[s] = mix(hx('#0D0E10') * (.8 + .5 * big[s])[..., None], hx('#5D5B56'), worn * .8 + cut[s] * .22); Ro[s] = .22 + .3 * worn + .14 * mid[s]
    x, y, w, h = xy('badge'); d.text((x + w / 2, y + h / 2 - 2), 'RE:NASCIDO', font=font(62, TYPE), fill=(204, 166, 92, 255), anchor='mm'); [d.line((x + q * w, y + h / 2, x + (q + .1) * w, y + h / 2), fill=G, width=3) for q in (.015, .885)]
    x, y, w, h = xy('enamel')
    for g, t in ((20, 5), (30, 2)): d.rounded_rectangle((x + g, y + g, x + w - g, y + h - g), 26, outline=G, width=t)
    for sx in (0, 1):
        for sy in (0, 1): cx, cy, a = x + (58 if not sx else w - 58), y + (58 if not sy else h - 58), -90 * sx + 90 * sy * (1 - 2 * sx); [d.arc((cx - r, cy - r, cx + r, cy + r), a, a + 270, fill=G, width=2) for r in (12, 20)]
    cx, cy = x + w / 2, y + h * .3; d.polygon([(cx + (34 if q % 2 == 0 else 12) * math.sin(PI * q / 8), cy - (34 if q % 2 == 0 else 12) * math.cos(PI * q / 8)) for q in range(16)], fill=G)
    s, u, v, e, w, h = area('scale'); C[s] = hx('#A9A189') * (.85 + .3 * mid[s])[..., None]; Ro[s] = .4; x, y, w, h = xy('scale'); [d.line((x + 10 + q * (w - 20) / 80, y + h, x + 10 + q * (w - 20) / 80, y + h - (15 if q % 10 == 0 else 10 if q % 5 == 0 else 6)), fill=(30, 28, 26, 255), width=2) for q in range(81)]; [d.text((x + 10 + q * (w - 20) / 80 + 4, y + 8), str(q), font=font(17), fill=(30, 28, 26, 255), anchor='lm') for q in range(0, 80, 10)]

    # paper: one line typed over and over, and a form
    for name in ('typed', 'form'): s, u, v, e, w, h = area(name); C[s] = mix(hx('#B9AE92'), hx('#CDC4AB'), st(.3, .7, big[s])) * (.95 + .08 * fine[s])[..., None] * (1 - .3 * np.exp(-e / 4) - .2 * st(.6, .75, mid[s]))[..., None]; Ro[s] = .92; H[s] = .5 + .15 * (mid[s] - .5)
    x, y, w, h = xy('typed'); f = font(17, TYPE)
    for j in range(19):
        px = x + 38
        for i, ch in enumerate('RE:NASCIDO  ' * 2 if j < 18 else 'RE:NASC'): a = rnd.randint(150, 250); d.text((px + 7.9, y + 54 + j * 28 + rnd.uniform(-1, 1)), ch, font=f, fill=(30, 27, 30, a) if (i + j) % 29 else (130, 24, 26, a), anchor='ms'); px += 15.8  # each letter in the middle of its cell, as the machine does it
    x, y, w, h = xy('form'); I = (52, 48, 42, 230); d.text((x + 24, y + 18), '08', font=font(56), fill=I); d.line((x + 100, y + 60, x + w - 24, y + 60), fill=I, width=3); [d.rectangle((x + 24, y + 92 + j * 30, x + w - 24, y + 122 + j * 30), outline=(90, 84, 72, 210), width=2) for j in range(5)]; d.line((x + 120, y + 92, x + 120, y + 242), fill=(90, 84, 72, 210), width=2)
    for j in range(5): d.text((x + 36, y + 95 + j * 30), str(rnd.randint(100, 999)), font=font(20, TYPE), fill=I); d.text((x + 132, y + 95 + j * 30), ' '.join(str(rnd.randint(10, 9999)) for _ in range(3)), font=font(20, TYPE), fill=I)
    for j in range(7): d.text((x + 26, y + 266 + j * 24), ' '.join(str(rnd.randint(1, 9999)) for _ in range(6))[:26], font=font(18, TYPE), fill=(60, 55, 50, 200))
    d.ellipse((x + 176, y + 300, x + 300, y + 424), outline=(120, 84, 44, 120), width=6)

    # travel labels: only pictures and numbers
    x, y, w, h = xy('labels'); a, b = w / 4, h / 2; pale, dark = (206, 196, 170, 255), (28, 34, 44, 255); s, *_ = area('labels'); C[s] = hx('#8C7A5A'); Ro[s] = .75
    for i, col in enumerate(((36, 84, 104), (176, 96, 38), (52, 78, 58), (150, 38, 36), (198, 160, 72), (30, 46, 74), (196, 186, 160), (112, 34, 36))):
        X, Y = x + (i % 4) * a, y + (i // 4) * b; d.rectangle((X, Y, X + a, Y + b), fill=pale); d.rectangle((X + 6, Y + 6, X + a - 6, Y + b - 6), fill=(*col, 255)); cx, cy = X + a / 2, Y + b / 2; P = lambda q, f=pale: d.polygon([(cx + p[0], cy + p[1]) for p in q], fill=f)
        if i == 0: P([(-44, 14), (44, 14), (32, 34), (-34, 34)]); P([(-4, 8), (-4, -40), (34, 8)]); P([(-10, 8), (-10, -28), (-34, 8)]); d.line((cx - 60, cy + 42, cx + 60, cy + 42), fill=pale, width=4)  # sailing boat
        elif i == 1: d.ellipse((cx + 10, cy - 38, cx + 48, cy), fill=(226, 196, 110, 255)); P([(-62, 40), (62, 40), (40, 28), (-20, 24)]); d.line([(cx - 22, cy + 30), (cx - 20, cy), (cx - 12, cy - 22)], fill=dark, width=7); [d.line([(cx - 12, cy - 22), (cx - 12 + q * .6, cy - 34 + abs(q) * .1), (cx - 12 + q, cy - 18 + abs(q) * .25)], fill=dark, width=6) for q in (-38, -24, 24, 38)]  # palm
        elif i == 2: P([(-62, 40), (-22, -30), (4, 10), (22, -12), (62, 40)]); P([(-22, -30), (-34, -9), (-24, -14), (-18, -6), (-9, -10)], (*col, 255))  # mountains
        elif i == 3: P([(-50, 6), (30, -8), (50, -22), (56, -18), (46, 0), (-44, 18)]); P([(-4, -2), (-30, -36), (-20, -36), (22, -6)]); P([(-4, 6), (-18, 40), (-8, 40), (22, 2)]); P([(-46, 8), (-56, -12), (-48, -12), (-36, 6)])  # aeroplane
        elif i == 4: d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), outline=dark, width=5); d.ellipse((cx - 17, cy - 38, cx + 17, cy + 38), outline=dark, width=4); [d.line((cx - math.sqrt(1444 - q * q), cy + q, cx + math.sqrt(1444 - q * q), cy + q), fill=dark, width=4) for q in (-17, 0, 17)]  # globe
        elif i == 5: P([(44 * math.sin(q * PI / 8) * (1 if q % 2 == 0 else .42), -44 * math.cos(q * PI / 8) * (1 if q % 2 == 0 else .42)) for q in range(16)], (204, 166, 92, 255))  # compass star
        elif i == 6: d.text((cx, cy - 2), '1998', font=font(62), fill=(122, 30, 34, 255), anchor='mm')
        else: d.text((cx, cy - 8), 'RE:NASCIDO', font=font(14, TYPE), fill=pale, anchor='mm'); d.line((cx - 60, cy + 14, cx + 60, cy + 14), fill=pale, width=3); d.text((cx, cy + 30), '08', font=font(26), fill=pale, anchor='mm')

    # four old boards for the chest: grain, knots, nail holes, dirt that never leaves the joints
    s, u, v, e, w, h = area('plank'); lane = np.floor(v * 4); y = v * 4 - lane; g = np.concatenate([streaks(w, h // 4, 3, 9, 100 + i, 4) for i in range(4)]); fibre = np.concatenate([streaks(w, h // 4, 3, 70, 110 + i, 3) for i in range(4)]); tone = np.array([.92, 1.12, .84, 1.02])[lane.astype(int)]
    rings = .5 + .5 * np.sin((g * 5 + y * 3.2 + .5 * mid[s]) * 2 * PI); c = mix(hx('#4A2F1B'), hx('#94683E'), .4 * rings + .6 * fibre) * tone[..., None]; edge = np.minimum(y, 1 - y); dirt = np.exp(-edge / .07) * .55 + .45 * st(.5, .75, streaks(w, h, 8, 12, 120)); c *= (1 - np.clip(dirt, 0, .8))[..., None]
    rub = st(.55, .8, spot[s] * .7 + .3 * np.exp(-edge / .06)); c = mix(c, hx('#B08A5E'), rub * .4); c = mix(c, hx('#C09C70'), cut[s] * .5); C[s], Ro[s], H[s] = c, .55 + .3 * dirt - .1 * rub, .5 + .008 * (rings - .5) + .03 * (fibre - .5) - .03 * cut[s]

    a = np.asarray(ink).astype(float) / 255; keep = a[..., 3] * (1 - .8 * st(.57, .66, mid * .45 + spot * .55) * (a[..., 3] < .99)) * (1 - .5 * cut); C = C * (1 - keep[..., None]) + a[..., :3] * keep[..., None]
    paint.save('savedeco', C, Ro, H, 2.2, 1024, 86); print('atlas ok')


if __name__ == '__main__' and sys.argv[1:] == ['tex']: textures()
