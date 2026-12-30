"""The base of the statue: two round steps that die into cheek blocks, a drum with carved panels, the block that carries the brass plate, and the passage under it all.

Local axes: x and z from the middle of the drum, z towards the visitor, y from the floor of the hall. The plate, the stone door
(plaque.py), the statue, the lights and the cameras count on the sizes of this piece: F, HALF, SPRING, RISE, the slope and the two tops.

Every stone is a part of its own, with sunk joints, and takes its picture from the inside of one block of the texture: that is
why no painted joint ever crosses a moulding.
"""
import importlib
import math
import random
import sys

from kit import T, Vector, lathe, np, part, quad, rock, tube

PI = math.pi
PLAT, SZ = .6, -12.2                                # as in station.py: raised floor, and the middle of the pedestal
F, E = 2.2, -1.75                                   # front of the entrance, and the end of the passage
HALF, SPRING, RISE = .62, 1.5, .5                   # the opening: half width, where the arch starts, and its height
JAMB, WIDE, TOP = 1.01, 1.079, 2.52                 # half widths of the jambs and of the block of the plate, and its top
SLOPE = math.atan2(.38, .41)
BROKEN = ((3.0, 2 * PI - .70), (2.62, .86), (3.0, 1.22))                 # the steps that lost a corner: radius, angle
NEAR = 1.8                                          # radians from the front: past this nobody sees the pedestal, and it is plain
R = random.Random()
HITS = []                                           # bites out of the stone: (centre, radius) of balls that take what is inside them
# blocks of the textures without plaster patches: size in metres, courses, and (left, right, course from the top) in fractions of the width.
# Of the pale stone only the lighter ones, the lightest twice: next to a dark one a ring of stones looks like a chess board
LIGHT = [(.333, .62, 0), (.333, .667, 2), (.333, .667, 4), (.333, .667, 6)]
CELLS = {'pale': (2.8, 7, LIGHT * 2 + [(.167, .5, 1), (.5, .833, 1), (.167, .5, 3), (.5, .833, 3), (.167, .5, 5), (.5, .833, 5)]),
         'stone': (2.4, 6, [((k + r % 2 / 2) / 3, (k + 1 + r % 2 / 2) / 3, r) for r in range(6) for k in range(3)])}


# ---------------------------------------------------------------- stones
def bite(p, out, wide, deep):
    """Chips the stone at p: the way out of it there, half the width of the chip, and its depth."""
    n = np.array(out, float); n /= np.linalg.norm(n); r = (wide * wide + deep * deep) / 2 / deep; HITS.append((np.array(p) + n * (r - deep), r))


def picture(u, v, mat, cell=None):
    """Moves a drawing in metres into one block of the texture. It turns or shrinks when it does not fit."""
    S, n, cells = CELLS[mat]; a, b, r = cell or R.choice(cells); cw, ch = (b - a) * S - .03, S / n - .03; fit = lambda w, h: min(1, cw / max(w, 1e-6), ch / max(h, 1e-6))
    if fit(np.ptp(v), np.ptp(u)) > fit(np.ptp(u), np.ptp(v)): u, v = -v, u
    w, h = np.ptp(u), np.ptp(v); s = fit(w, h); at = lambda q, size, room: (q - q.min() - size / 2) * s + R.uniform(-.5, .5) * (room - size * s)
    return at(u, w, cw) + (a + b) / 2 * S, at(v, h, ch) + S - (r + .5) * S / n


def lay(P, m=None, mat='pale', cell=None):
    """Surface over a grid of points: rows go up and columns to the right for who looks at it."""
    A = np.array(P, float); k, n = A.shape[:2]; du, dv = (np.linalg.norm(np.diff(A, axis=q), axis=2) for q in (1, 0))
    u = np.pad(du.cumsum(1), ((0, 0), (1, 0))); u -= u[:, -1:] / 2; v = np.broadcast_to(np.pad(dv.mean(1).cumsum(), (1, 0))[:, None], (k, n)); u, v = picture(u, v, mat, cell)
    for c, r in HITS: d = A - c; l = np.linalg.norm(d, axis=2, keepdims=True); A = np.where(l < r, c + d * r / np.maximum(l, 1e-9), A)
    part('obj', mat).add(A.reshape(-1, 3).tolist(), [(j * n + i, j * n + i + 1, j * n + n + i + 1, j * n + n + i) for j in range(k - 1) for i in range(n - 1)], m, list(zip(u.ravel().tolist(), v.ravel().tolist())))


def hew(faces, m=None, solid=True):
    """Stone with sharp edges, from its faces. With solid they all look away from its middle."""
    mid = np.mean([p for f in faces for p in f], 0); v, t, uv, use = [], [], [], []
    for f in faces:
        q = np.array(f, float); n = sum(np.cross(q[i] - q[0], q[i + 1] - q[0]) for i in range(1, len(q) - 1))
        if solid and n @ (q.mean(0) - mid) < 0: q = q[::-1]
        ax = int(np.argmax(np.abs(n))); t.append(tuple(range(len(v), len(v) + len(q)))); v += q.tolist(); uv += [(p[2], p[1]) if ax == 0 else (p[0], p[2]) if ax == 1 else (p[0], p[1]) for p in q.tolist()]; use.append(ax)
    # x and z share the width of the picture: measured from the middle of the stone, its faces lie over each other there and not side by side
    u, w = np.array(uv).T; k = np.concatenate([[a] * len(f) for a, f in zip(use, t)]); u = u - np.where(k == 0, mid[2], mid[0]); w = w - np.where(k == 1, mid[2], mid[1])
    part('obj', 'pale').add(v, t, m, list(zip(*(q.tolist() for q in picture(u, w, 'pale')))))


def block(x0, x1, y0, y1, z0, z1, c, m=None):
    """Box with bevelled edges."""
    x, y, z = ((min(a), max(a)) for a in ((x0, x1), (y0, y1), (z0, z1))); s = (-1, 1); P = lambda i, j, k, ax: tuple((q[e] - (0 if a == ax else d * c)) for a, (q, e, d) in enumerate(((x, i, s[i]), (y, j, s[j]), (z, k, s[k]))))
    f = [[P(i, *q, 0) for q in ((0, 0), (1, 0), (1, 1), (0, 1))] for i in (0, 1)] + [[P(a, j, b, 1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))] for j in (0, 1)] + [[P(a, b, k, 2) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))] for k in (0, 1)]
    f += [[P(i, j, 0, 0), P(i, j, 1, 0), P(i, j, 1, 1), P(i, j, 0, 1)] for i in (0, 1) for j in (0, 1)] + [[P(i, 0, k, 0), P(i, 1, k, 0), P(i, 1, k, 2), P(i, 0, k, 2)] for i in (0, 1) for k in (0, 1)] + [[P(0, j, k, 1), P(1, j, k, 1), P(1, j, k, 2), P(0, j, k, 2)] for j in (0, 1) for k in (0, 1)]
    hew(f + [[P(i, j, k, a) for a in range(3)] for i in (0, 1) for j in (0, 1) for k in (0, 1)], m)


def thin(p, tol=.009):
    """The same profile with fewer points, for what is far from the eye."""
    p = [tuple(q) for q in p]; a, b = np.array(p[0]), np.array(p[-1]); d = b - a; q = [abs(d[0] * (y - a[1]) - d[1] * (x - a[0])) / (np.hypot(*d) + 1e-9) for x, y in p[1:-1]]
    if not q or max(q) < tol: return [p[0], p[-1]]
    i = int(np.argmax(q)) + 1; return thin(p[:i + 1], tol)[:-1] + thin(p[i:], tol)


def run(prof, cols, m=None, cell=None):
    """Draws a profile [(out, up)] along columns [(place in space of a point of the profile, depth of the joint there)]."""
    p = np.array(prof, float); d = np.diff(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; t = np.concatenate([d[:1], d[:-1] + d[1:], d[-1:]]); t /= np.linalg.norm(t, axis=1)[:, None]
    lay([[at(o - ty * k, y + to * k) for at, k in cols] for (o, y), (to, ty) in zip(p, t)], m, cell=cell)


def turned(prof, a0, a1, n, m=None, cuts=(), sink=.013, cell=None):
    """One stone of a ring, from angle a0 to a1, with a joint at both ends. cuts = more angles, where it is chipped."""
    j = .007 / max(o for o, _ in prof); A = sorted({a0, a0 + j, a1 - j, a1, *np.linspace(a0, a1, n + 1)[1:-1], *(c for c in cuts if a0 + 2 * j < c < a1 - 2 * j)})
    run(prof, [(lambda o, y, a=a: (o * math.sin(a), y, o * math.cos(a)), sink if a in (a0, a1) else 0) for a in A], m, cell)


def sweep(path, prof, m=None, step=.3, joints=(), cuts=(), sink=.012):
    """Draws a profile along a line of the plan [(x, z)], with mitres. Out is on the right of who walks it. joints, cuts = [(side, metres from its start)]."""
    cell = R.choice(CELLS['pale'][2]); p = np.array(path, float); d = np.diff(p, axis=0); L = np.linalg.norm(d, axis=1); d /= L[:, None]; N = np.stack([-d[:, 1], d[:, 0]], 1); M = [N[0]] + [(a + b) / (1 + a @ b) for a, b in zip(N, N[1:])] + [N[-1]]
    for i, l in enumerate(L):
        stops = [0, *(t for s, t in joints if s == i), l]
        for a, b in zip(stops, stops[1:]):
            A = sorted({a, b, *(a + (b - a) * k / max(1, round((b - a) / step)) for k in range(1, max(1, round((b - a) / step)))), *(t for s, t in cuts if s == i and a < t < b), *([a + .008] if a else []), *([b - .008] if b < l else [])})
            def at(o, y, t): x, z = (p[i] + M[i] * o) * (1 - t) + (p[i + 1] + M[i + 1] * o) * t; return x, y, z
            run(prof, [(lambda o, y, t=t / l: at(o, y, t), sink if 0 < t < l and t in (a, b) else 0) for t in A], m, cell)


def frame(put, w, h, steps, nx, ny, m=None):
    """Mitred frame around a rectangle of half sizes w, h. steps = [(distance from its edge, height)], put = place in space of a point (x, y, height)."""
    for (c, s), L, D, n in zip(((1, 0), (0, 1), (-1, 0), (0, -1)), (w, h, w, h), (h, w, h, w), (nx, ny, nx, ny)):
        lay([[put(t * (L - ex) * c + (D - ey) * s, t * (L - ex) * s - (D - ey) * c, z) for t in np.linspace(-1, 1, n + 1)] for ex, ey, z in ((e, e, z) if np.isscalar(e) else ((e[0], e[1], z) if c else (e[1], e[0], z)) for e, z in steps)], m)


def bead(o, y, r, a0, a1, n):
    """Points of a round moulding, in degrees from the outside, upwards."""
    return [(o + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def moss(line, m, size=.03):
    """Moss in a corner of the stone. line = [(point, up the wall, out on the floor)]."""
    n = len(line); v = []; k = [math.sin(PI * (i + .5) / n) ** .6 * R.uniform(.45, 1.25) * size for i in range(n)]
    for (p, up, out), w in zip(line, k): p, up, out = map(Vector, (p, up, out)); h = w * R.uniform(.5, 1.1); v += [tuple(p + up * a * h + out * b * w) for a, b in ((1, -.12), (.72, .34), (.36, .74), (-.08, 1.05))]
    part('obj', 'leaf').add(v, [(i * 4 + j, i * 4 + 4 + j, i * 4 + 5 + j, i * 4 + 1 + j)[::-1] for i in range(n - 1) for j in range(3)], m)


# ---------------------------------------------------------------- the round part
def stones(a0, r, size):
    """Angles of the stones of a ring that is open at the front: (start, end, seen from close)."""
    k, b = max(1, round((NEAR - a0) * r / size)), max(1, round((2 * PI - 2 * NEAR) * r / size)); q = [a0 + (NEAR - a0) * i / k for i in range(k + 1)]
    return [(a, b_, True) for a, b_ in zip(q, q[1:])] + [(NEAR + (2 * PI - 2 * NEAR) * i / b, NEAR + (2 * PI - 2 * NEAR) * (i + 1) / b, False) for i in range(b)] + [(2 * PI - b_, 2 * PI - a, True) for a, b_ in zip(q, q[1:])]


def steps(m):
    """Two round steps with a moulded nose, worn and chipped where people walked."""
    for r, y0, y1, back, a0 in ((3.0, PLAT, .78, 2.57, .345), (2.62, .78, .96, 2.07, .392)):
        nose = [(r - .026, y0 - .004), (r - .026, y1 - .074), (r - .021, y1 - .060), (r - .007, y1 - .052), (r, y1 - .047), (r, y1 - .012), (r - .004, y1 - .004), (r - .012, y1)]
        tread = [nose[-1], (r - .05, y1 + .001), (r - .10, y1 + .001), (back, y1 + .005)]
        for a, b, near in stones(a0, r, .86):
            if not near: turned(thin(nose), a, b, 2, m); turned([nose[-1], tread[-1]], a, b, 2, m); continue
            cuts, at = [], lambda t, y: (r * math.sin(t), y, r * math.cos(t))
            chips = [(R.uniform(a + .02, b - .02), R.uniform(.04, .10), R.uniform(.015, .036)) for _ in range(R.choice((0, 1, 1, 2, 3)))] + [(c, .17, .07) for q, c in BROKEN if q == r and a < c < b]
            for c, w, d in chips: cuts += [c + k * w / r for k in ((-1.02, -.6, .5, 1.02) if w < .12 else (-1.02, -.75, -.4, .1, .5, .8, 1.02))]; bite(at(c, y1), (math.sin(c), R.uniform(.6, 1.3), math.cos(c)), w, d)
            bite(at((a + b) / 2, y1), (0, 1, 0), .36, .007)          # hollow of the feet
            cell = R.choice(CELLS['pale'][2]); turned(nose, a, b, 3, m, cuts, cell=cell); turned(tread, a, b, 3, m, cuts, cell=cell); HITS.clear()


BASE = [(2.12, .955), (2.12, 1.043), (2.112, 1.05)] + bead(2.084, 1.084, .034, -72, 78, 4) + [(2.072, 1.121), (2.072, 1.133), (2.040, 1.139), (2.004, 1.158), (1.976, 1.192), (1.958, 1.24), (1.947, 1.306)]
CROWN = [(1.946, 2.094), (1.962, 2.104), (1.969, 2.115), (1.962, 2.126), (1.95, 2.13), (1.95, 2.155), (1.958, 2.188), (1.982, 2.218), (2.020, 2.236), (2.036, 2.238), (2.036, 2.251), (2.070, 2.262), (2.094, 2.283), (2.103, 2.310), (2.130, 2.312), (2.130, 2.450), (2.105, 2.497), (2.03, 2.501)]
FOOT = [(1.40, 2.495), (1.40, 2.582), (1.392, 2.589)] + bead(1.368, 2.612, .024, -66, 82, 3) + [(1.352, 2.638), (1.352, 2.648), (1.318, 2.655), (1.284, 2.675), (1.257, 2.708), (1.24, 2.76)]
HEAD = [(1.24, 3.04), (1.253, 3.046), (1.257, 3.056), (1.253, 3.066), (1.24, 3.072), (1.244, 3.10), (1.262, 3.13), (1.292, 3.147), (1.306, 3.149), (1.306, 3.162), (1.334, 3.171), (1.350, 3.191), (1.355, 3.212), (1.36, 3.214), (1.36, 3.286), (1.345, 3.30)]


def star(m, r=.138, valley=.05, top=.034):
    """Patera of the panels: a ring around a star of eight rays, the one of the stone door."""
    ring = [(.186, -.014), (.186, .010), (.179, .017), (.166, .017), (.156, .004), (.040, .004)]
    lay([[(q * math.sin(a), -q * math.cos(a), z) for a in np.linspace(-PI, PI, 27)] for q, z in ring], m)
    P = lambda q, k, z: (-q * math.sin(k * PI / 8), q * math.cos(k * PI / 8), z)
    hew([f for k in range(0, 16, 2) for f in ([(0, 0, top), P(valley, k - 1, .008), P(r, k, .003)], [(0, 0, top), P(r, k, .003), P(valley, k + 1, .008)], [P(valley, k - 1, .008), P(valley, k - 1, .002), P(r, k, .002), P(r, k, .003)], [P(r, k, .003), P(r, k, .002), P(valley, k + 1, .002), P(valley, k + 1, .008)])], m, solid=False)


def drum(m):
    """Eleven bays: a panel with a patera in each, and reeds between them."""
    n, a0, r = 11, .538, 1.95; B = np.linspace(a0, 2 * PI - a0, n + 1); half, w = .146, (B[1] - B[0]) * r / 2 - .146
    for i in range(n):
        a, b, c = B[i], B[i + 1], (B[i] + B[i + 1]) / 2; near = min(c, 2 * PI - c) < NEAR; k = 6 if near else 2; q = (lambda p: p) if near else thin; g, h = (a if i else .49), (b if i < n - 1 else 2 * PI - .49)
        for prof in (BASE, CROWN): turned(q(prof), g, h, k, m)
        for prof in ([(2.03, 2.501), (1.69, 2.503)], [(1.69, 2.503), (1.33, 2.505)]): turned(prof, g, h, k, m, cell=R.choice(LIGHT))
        put = lambda x, y, z, c=c: ((r + z) * math.sin(c + x / r), 1.70 + y, (r + z) * math.cos(c + x / r))
        bed = [(0, 0), (.048, 0), (.052, -.010), (.060, -.012), (.070, -.015), (.081, -.024), (.087, -.034), (.094, -.036)]; bed = bed if near else [bed[k] for k in (0, 1, 6)]
        frame(put, w, .40, bed, 6 if near else 2, 3 if near else 1, m); e, z = bed[-1]
        lay([[put(x, y, z) for x in np.linspace(e - w, w - e, 7 if near else 3)] for y in np.linspace(e - .40, .40 - e, 4)], m)
        if near: star(m @ T(ry=c) @ T(0, 1.70, r - .036))
        # reeds on the left of the bay, and a plain strip at the two ends, next to the entrance
        put = lambda x, y, z, c=a: ((r + z) * math.sin(c + x / r), y, (r + z) * math.cos(c + x / r)); reeds = [-half] + [-.116 + .086 * f + x for f in range(3) for x in (0, .010, .030, .050, .060)] + [half]; deep = [0] + [0, -.014, -.022, -.014, 0] * 3 + [0]
        if not i: lay([[put(x, y, 0) for x in (-.03, half)] for y in (1.30, 1.70, 2.10)], m)
        elif min(a, 2 * PI - a) > NEAR + .2: lay([[put(x, y, 0) for x in (-half, 0, half)] for y in (1.30, 1.70, 2.10)], m)
        else: lay([[put(x, y, z * f) for x, z in zip(reeds, deep)] for y, f in ((1.30, 0), (1.352, 0), (1.376, 1), (2.024, 1), (2.048, 0), (2.10, 0))], m)
        if i == n - 1: lay([[put(x + (b - a) * r, y, 0) for x in (-half, .03)] for y in (1.30, 1.70, 2.10)], m)


def block_of_statue(m):
    """The smaller drum under her feet."""
    for k in range(8):
        a, b = (k - .5) * PI / 4, (k + .5) * PI / 4; near = k in (0, 1, 2, 6, 7); n = 6 if near else 2; q = (lambda p: p) if near else thin
        for prof in (q(FOOT), [(1.24, 2.76), (1.24, 3.04)], q(HEAD)): turned(prof, a, b, n, m, sink=.006)
        turned([(1.345, 3.30), (.01, 3.30)], a, b, 2, m, sink=0)


# ---------------------------------------------------------------- the entrance
def arch(t, e=0.0):
    """Point of the opening, e outside its edge. t goes from 0 on the right to pi on the left."""
    n = np.array((math.cos(t) / HALF, math.sin(t) / RISE)); return np.array((HALF * math.cos(t), SPRING + RISE * math.sin(t))) + n / np.hypot(*n) * e


def entrance(m):
    """Jambs, an arch of nine stones with its key, and the block that carries the brass plate."""
    back = 1.985                                    # behind the stone door, which slides in front of this
    for s in (-1, 1): block(s * HALF, s * (JAMB + .025), PLAT - .02, 1.13, 1.6, F + .025, .02, m); block(s * HALF, s * JAMB, 1.13, SPRING, 1.6, F, .013, m)
    cuts = [math.radians(a) for a in (0, 24, 47, 67, 81.5)]; roof = 2.06
    def out(t):
        p, d = arch(t), arch(t, 1) - arch(t); return tuple(p + d * min((JAMB - p[0]) / d[0] if d[0] > 1e-6 else 9, (roof - p[1]) / d[1] if d[1] > 1e-6 else 9))
    for a, b in zip(cuts, cuts[1:]):
        A, C = out(a), out(b); p = [A] + ([(JAMB, roof)] if A[1] < roof - 1e-6 and C[1] > roof - 1e-6 else []) + [C] + [tuple(arch(t)) for t in np.linspace(b, a, 5)]; n = len(p)
        q = np.array(p); d = np.roll(q, -1, 0) - q; N = np.stack([-d[:, 1], d[:, 0]], 1) / np.linalg.norm(d, axis=1)[:, None]; M = np.roll(N, 1, 0); q = q + (N + M) / (1 + (N * M).sum(1))[:, None] * .013
        for s in (-1, 1):
            P = lambda k, z, e=0: (s * (q if e else p)[k % n][0], (q if e else p)[k % n][1], z)
            hew([[P(k, F, 1) for k in range(n)]] + [[P(k, F - .013), P(k + 1, F - .013), P(k + 1, F, 1), P(k, F, 1)] for k in range(n)] + [[P(k, 1.6), P(k + 1, 1.6), P(k + 1, F - .013), P(k, F - .013)] for k in (*range(n - 5), n - 1)], m)
            t = np.linspace(a, b, 5)[::s]; lay([[(s * arch(k)[0], arch(k)[1], z) for z in (back, F - .013)] for k in t], m)
    t0, t1 = cuts[-1], PI - cuts[-1]; lay([[(*arch(k), z) for z in (back, F - .05)] for k in np.linspace(t0, t1, 5)], m)
    # the key hangs a little under the arch and reaches up to the block above
    K = lambda e, z: [(x * (1 - e / .1), y + dy * e, zz + z) for x, y, dy, zz in ((-.086, 1.958, 1, F + .045), (.086, 1.958, 1, F + .045), (.114, 2.128, -1, F + .100), (-.114, 2.128, -1, F + .100))]; loops = [K(0, -.010), K(.010, 0), K(.026, 0), K(.034, -.009)]; rear = [(x, y, F - .065) for x, y, _ in loops[0]]; brow = [(x, 2.166, F + .046) for x in (-.108, .108)]
    hew([[a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]] for a, b in zip(loops, loops[1:]) for k in range(4)] + [loops[-1]], m, solid=False); L = loops[0]
    hew([[rear[0], rear[1], L[1], L[0]], [L[1], rear[1], rear[2], L[2]], [rear[0], L[0], L[3], rear[3]], [L[3], L[2], brow[1], brow[0]], [L[2], rear[2], brow[1]], [L[3], brow[0], rear[3]], rear[::-1]], m, solid=False)
    # block of the plate: a bed mould on three sides, then the slope with a line cut around the brass
    path = [(-JAMB, 1.55), (-JAMB, F), (JAMB, F), (JAMB, 1.55)]; x = JAMB - .36
    bite((WIDE, 2.13, F + .07), (1, .5, 1), .055, .030)
    sweep(path, [(-.02, 2.012), (.010, 2.012), (.012, 2.026), (.019, 2.046), (.034, 2.060), (.052, 2.066), (.060, 2.067), (.060, 2.075), (.067, 2.079), (.070, 2.087), (.070, 2.126), (.055, 2.142)], m, .22, [(1, x), (1, 2 * JAMB - x)], [(1, 2 * JAMB - k) for k in (.045, .012)] + [(2, k) for k in (.012, .045)])
    n = np.array((0, math.cos(SLOPE), math.sin(SLOPE))); up = np.array((0, math.sin(SLOPE), -math.cos(SLOPE))); put = lambda x, y, z: tuple(np.array((x, 2.33, F - .135)) + up * y + n * z); H = .2795
    frame(put, WIDE, H, [(0, -.008), (.009, 0), ((WIDE - .895, .030), 0), ((WIDE - .892, .033), -.006), ((WIDE - .884, .041), -.006), ((WIDE - .881, .044), 0), ((WIDE - .84, .085), 0)], 8, 3, m); lay([[put(x, y, 0) for x in np.linspace(-.84, .84, 5)] for y in (.085 - H, H - .085)], m)
    edge = [put(WIDE, y, -.008) for y in np.linspace(-H, H, 4)]
    for s in (-1, 1): g = [[(s * WIDE, 2.105, F + .062), (s * WIDE, 2.105, .86)]] + [[(s * WIDE, y, z), (s * WIDE, y, .86)] for _, y, z in edge]; lay([q[::s] for q in g], m)
    J = lambda x0, x1: [(lambda o, y, x=x: (x, y, o), .012 if x in (x0, x1) else 0) for x in (x0, x0 + .008, (x0 + x1) / 2, x1 - .008, x1)]; _, y, z = edge[-1]
    for x0, x1 in ((-WIDE, -.36), (-.36, .36), (.36, WIDE)): run([(z, y), (z - .009, TOP), (1.36, TOP)], J(x0, x1), m, R.choice(LIGHT))
    for s in (-1, 1): run([(1.36, TOP), (.86, TOP)], J(*sorted((s * .36, s * WIDE))), m, R.choice(LIGHT))


def cheeks(m):
    """Blocks on both sides of the way in: the steps end against them."""
    prof = [(.02, PLAT - .005), (.02, .69), (.014, .700), (0, .706), (0, .902), (.004, .918), (.014, .932), (.028, .940), (.028, .950), (.037, .955), (.043, .969), (.040, .985), (.028, .996), (.012, 1.001), (-.046, 1.005), (-.050, 1.010), (-.050, 1.036), (-.058, 1.043)]
    bite((1.14, .985, 3.10), (1, .8, 1), .095, .055); bite((-.66, .99, 3.10), (1, 1, 1), .05, .022); bite((-1.14, .99, 2.93), (-1, 1, 0), .06, .016)
    corner = (.02, .06, .11)
    for s in (-1, 1):
        x0, x1 = sorted((s * .70, s * 1.10)); sweep([(x0, F - .04), (x0, 3.06), (x1, 3.06), (x1, F - .04)], prof, m, .3, cuts=[(i, abs(e - k)) for i, e in ((1, .4), (2, 0)) for k in corner[:3 if s > 0 else 2]] + ([] if s > 0 else [(0, .77 + k * .06) for k in (-1, -.5, .5, 1)]))
        lay([[(x, 1.043, z) for x in np.linspace(x0 + .058, x1 - .058, 3)] for z in np.linspace(3.06 - .058, F - .04, 4)], m)


# ---------------------------------------------------------------- the passage
def passage(m):
    """Coursed walls, a vault that breaks their joints, and thirteen worn steps."""
    g = .012; hw, a = HALF - g, RISE - g; T_ = np.linspace(0, PI, 181); arc = np.pad(np.hypot(np.diff(hw * np.cos(T_)), np.diff(a * np.sin(T_))).cumsum(), (1, 0)); K, start = arc[-1], F - .208
    def at(s, z, d):
        """s = metres along the section: below 0 the right wall, 0 to K the vault, above K the left wall. d = depth into the stone."""
        if 0 < s < K: t = np.interp(s, arc, T_); n = np.array((math.cos(t) / hw, math.sin(t) / a)); n /= np.hypot(*n); return hw * math.cos(t) + n[0] * d, SPRING + a * math.sin(t) + n[1] * d, z
        return (hw + d, SPRING + s, z) if s <= 0 else (-hw - d, SPRING + K - s, z)
    def stone(s0, s1, z0, z1, k):
        d = R.choice((0, .001, .003, .006)); c, j = .010, g + .004; inner = np.linspace(s0 + c, s1 - c, k + 1); tilt = R.uniform(-.0025, .0025)
        lay([[at(s, z, j if s in (s0, s1) or z in (z0, z1) else d + (tilt if z > z0 + c * 2 else 0)) for z in (z0, z0 + c, z1 - c, z1)] for s in (s0, *inner, s1)], m, 'stone')
    h, L = .36, (start - E) / 6
    for i in range(14):
        z = [start] + [start - (k + (.5 if i % 2 else 1)) * L + R.uniform(-.05, .05) for k in range(7)]; z = [q for q in z if q > E + .12] + [E]
        for z1, z0 in zip(z, z[1:]):
            if SPRING - i * h < PLAT - .07 - .215 * max(0, F - .3 - z0) / .28: continue          # under the lowest step that it meets
            stone(-(i + 1) * h, -i * h, z0, z1, 1); stone(K + i * h, K + (i + 1) * h, z0, z1, 1)
    for i in range(7):
        z = [start] + [start - (k + (1 if i % 2 else .5)) * L + R.uniform(-.05, .05) for k in range(7)]; z = [q for q in z if q > E + .12] + [E]
        for z1, z0 in zip(z, z[1:]): stone(K * i / 7, K * (i + 1) / 7, z0, z1, 2)
    for i in range(13):
        z, y = F - .3 - i * .28, PLAT - .215 * (i + .15); x = R.uniform(-.16, .16); n = 6 if i < 2 else 3 if i < 8 else 2; w = R.uniform(.010, .019); c = R.uniform(-.08, .08)
        prof = [(z, y), (z - .13, y), (z - .262, y), (z - .300, y - .002), (z - .315, y - .010), (z - .320, y - .025), (z - .306, y - .048), (z - .28, y - .24)]
        for x0, x1 in ((-.62, x), (x, .62)):
            if i < 8 and R.random() < .6: q, d = R.uniform(x0 + .08, x1 - .08), R.uniform(.03, .06); bite((q, y - .004, z - .32), (0, 1, -1), d, .015); cuts = [q + k * d for k in (-1.02, -.5, .5, 1.02)]
            else: cuts = []
            X = sorted({x0, x + (.008 if x == x0 else -.008), *np.linspace(x0, x1, n + 1)[1:-1], *(q for q in cuts if x0 + .01 < q < x1 - .01), x1})
            run(prof, [(lambda o, y_, k=k: (k, y_ - w * math.exp(-((k - c) / .27) ** 2) * min(1, max(.25, (z - o) / .3)), o), .012 if k == x else 0) for k in X], m)


def iron(m):
    """What the visitor holds on to, and the lamp that lights the way down."""
    x, k = .535, .215 / .28; fall = lambda z: 1.448 + (z - 1.58) * k
    rail = [(1.852, 1.372), (1.876, 1.392), (1.884, 1.420), (1.872, 1.447), (1.845, 1.460), (1.72, 1.462), (1.635, 1.461), (1.59, 1.448), (1.55, 1.424)] + [(z, fall(z)) for z in np.linspace(1.44, E + .01, 9)]
    tube('obj', 'iron', [(x, y, z) for z, y in rail], .0165, 7, m)
    for z in (1.70, .72, -.28, -1.28):
        y = (1.462 if z > 1.6 else fall(z)) - .012; tube('obj', 'iron', [(x, y, z), (x + .002, y - .045, z), (x + .022, y - .072, z), (x + .076, y - .078, z)], .0085, 5, m)
        lathe('obj', 'iron', [(.030, 0), (.030, .007), (.022, .011), (.004, .012)], 10, m @ T(HALF - .008, y - .078, z, rz=PI / 2), False)
    q = m @ T(-HALF + .013, .62, -.12); A = .118; lathe('obj', 'iron', [(.070, -.004), (.070, .010), (.060, .018), (.030, .020), (.026, .030), (.001, .031)], 14, q @ T(rz=-PI / 2), False)
    tube('obj', 'iron', [(.01, 0, 0), (.05, .004, 0), (.088, .026, 0), (.108, .052, 0), (A, .040, 0), (A, .012, 0)], .0095, 7, q)
    lathe('obj', 'iron', [(.030, -.052), (.076, -.050), (.080, -.046), (.076, -.040), (.046, -.022), (.033, -.004), (.024, .010), (.012, .016), (.001, .017)], 16, q @ T(A), False)
    lathe('light', 'lamp', [(.001, -.168), (.022, -.162), (.036, -.142), (.040, -.105), (.036, -.070), (.028, -.050)], 12, q @ T(A), False)
    for a in range(5): c, s = math.cos(a * PI * .4), math.sin(a * PI * .4); tube('obj', 'iron', [(A + r * c, y, r * s) for r, y in ((.052, -.048), (.054, -.110), (.047, -.150), (.026, -.178), (.004, -.186))], .0032, 4, q)
    tube('obj', 'iron', [(A + .054 * math.cos(t), -.112, .054 * math.sin(t)) for t in np.linspace(0, 2 * PI, 13)], .0030, 4, q)


def growth(m):
    """Moss where the rain that comes through the roof stays, and crumbs of the broken edges."""
    for r, y, a, b in ((2.594, .783, .47, .66), (2.594, .783, .98, 1.12), (2.594, .783, -.80, -.47), (2.594, .783, -1.32, -1.10), (2.12, .964, .53, .70), (2.12, .964, 1.0, 1.22), (2.12, .964, -.92, -.52), (2.974, .602, .44, .62), (2.974, .602, -.72, -.43), (2.974, .602, -1.2, -1.02)):
        moss([((r * math.sin(t), y, r * math.cos(t)), (0, 1, 0), (math.sin(t), 0, math.cos(t))) for t in np.linspace(a, b, max(5, round((b - a) * r / .055)))], m, R.uniform(.022, .042))
    for s, y, z0, z1 in ((1, .783, 2.40, 2.72), (-1, .783, 2.42, 2.66), (1, .603, 2.80, 3.04), (-1, .603, 2.80, 3.06)): moss([((s * 1.10 + s * (.02 if y < .69 else 0), y, z), (0, 1, 0), (s, 0, 0)) for z in np.linspace(z0, z1, 7)][::s], m, .034)
    for a, r, y, s in ((.60, 2.80, .785, .030), (.72, 2.74, .785, .017), (-.55, 2.86, .785, .022), (.50, 3.13, .605, .034), (.62, 3.22, .605, .018), (-.66, 3.14, .605, .045), (-.74, 3.24, .605, .026), (-.60, 3.22, .605, .016), (.88, 2.76, .785, .038), (.80, 2.72, .785, .015), (1.20, 3.15, .605, .040)): rock('obj', 'pale', s, m @ T(r * math.sin(a), y + s * .35, r * math.cos(a), R.uniform(0, 6), R.uniform(-.4, .4)), int(a * 100) + 700)


def pedestal(m=None):
    m = m or T(0, 0, SZ); R.seed(12); HITS.clear()
    steps(m); drum(m); block_of_statue(m); entrance(m); cheeks(m); passage(m); iron(m); growth(m)
    quad('light', 'fog', (-.62, -2.4, E), (.62, -2.4, E), (.62, 2, E), (-.62, 2, E), m=m, to=(0, 0, 9))


def place():
    main = sys.modules['__main__']; hall = main if hasattr(main, 'WARM_SPOTS') else importlib.import_module('station')  # the hall runs as a script: importing it would make a second one
    hall.LAMPS.append(((-HALF + .15, .46, SZ - .12), 7, .05))


REPLACES = {'pedestal': pedestal}


def show(m): pedestal(m @ T(0, -PLAT, 0))          # for the studio (preview.py)
