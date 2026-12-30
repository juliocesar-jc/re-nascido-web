"""Railings and furniture of the hall: what a grand public building of the 1920s kept when the police moved in.

  python furniture.py          paints the atlas 'halldeco' (boards, sheets, paintings, dial, labels)

board, balusters, upper_rail and bench take the place of the ones of station.py. place() hangs and stands the rest.
"""
import importlib
import math
import random
import sys

import kit
import paint
from kit import T, Vector, box, np, part, tube

PI = math.pi
wood = 'mahogany'
NAVE, PLAT, PIER = 6.0, .6, -5.01                  # wall of the nave, raised floor, front panel of the great piers
EYE = (-2.0, 4.0)                                  # x, z: where the visitor stands, on average. Far pieces only have the sides seen from there
# (side, bay) without a board of station.py: a door, a picture, the hatch, or stairs in front. place() hangs a narrower one at (-1, 2)
SKIP_BOARDS = {(-1, 0), (-1, 2), (-1, 4), (-1, 5), (-1, 6), (1, 0), (1, 3), (1, 5), (1, 6)}


# ---------------------------------------------------------------- shapes
def add(g, mat, v, f, m=None, uv=None, flip=None):
    """flip None: solid, turned outwards. Otherwise the faces stay as they are, or reversed."""
    part(g, mat).add(v, kit.outward(v, f) if flip is None else [tuple(reversed(q)) for q in f] if flip else f, m, uv)


def spin(mat, prof, segs, m, a0=0, a1=2 * PI, g='obj'):
    """Turned piece. The profile goes from the foot, round the outside, to the tip: an open shell has no volume that could tell its outer side."""
    kit.lathe(g, mat, prof, segs, m, False, a0, a1, True)


def run(mat, m, x0, x1, sec, closed=True, step=.5, caps=True, jag=0, g='obj'):
    """Straight moulding along x. sec = [(z, y)]. The grain of the wood follows the length. jag = seed of a splintered end at x1."""
    S = list(sec) + ([sec[0]] if closed else []); k = len(S); n = max(1, math.ceil((x1 - x0) / step - .01)); r = random.Random(jag); L = [(sec[0][0] * 37 + sec[0][1] * 53) % 1.4]
    for p, q in zip(S, S[1:]): L.append(L[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    tear = [r.uniform(-.07, .05) if jag else 0 for _ in S]; tear[-1] = tear[0]
    at = lambda i, j: x0 + (x1 - x0) * i / n + (tear[j] if i == n else 0)
    v = [(at(i, j), y, z) for i in range(n + 1) for j, (z, y) in enumerate(S)]; f = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(n) for j in range(k - 1)]
    turned = kit.outward(v, f) is not f; add(g, mat, v, f, m, [(L[j], at(i, j)) for i in range(n + 1) for j in range(k)], turned)
    if caps and closed:
        for i in (0, n): c = [(at(i, j), S[j][1], S[j][0]) for j in range(k - 1)]; add(g, mat, c, [tuple(range(k - 1))], m, None, turned != (i == 0))


def mirror(half):
    """Section symmetrical about z = 0, from its right half (top to bottom)."""
    return half + [(-z, y) for z, y in reversed(half) if z]


def strap(mat, m, pts, t, x0, x1, taper=None):
    """Flat iron bar bent along [(z, y)], t thick, from x0 to x1 wide."""
    n = len(pts); v = []
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]; l = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; h = (t + ((taper or t) - t) * i / (n - 1)) / 2; nz, ny = -(b[1] - a[1]) / l * h, (b[0] - a[0]) / l * h
        v += [(x0, p[1] + ny, p[0] + nz), (x1, p[1] + ny, p[0] + nz), (x1, p[1] - ny, p[0] - nz), (x0, p[1] - ny, p[0] - nz)]
    f = [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(n - 1) for j in range(4)] + [(3, 2, 1, 0), tuple(range(n * 4 - 4, n * 4))]
    q = [Vector(v[i]) for i in f[0]]; add('obj', mat, v, f, m, None, (q[1] - q[0]).cross(q[3] - q[0]).dot((q[0] + q[1] + q[2] + q[3]) / 4 - Vector(((x0 + x1) / 2, (pts[0][1] + pts[1][1]) / 2, (pts[0][0] + pts[1][0]) / 2))) < 0)


def scroll(cz, cy, r0, r1, a0, a1, n):
    return [(cz + (r0 + (r1 - r0) * i / n) * math.cos(a0 + (a1 - a0) * i / n), cy + (r0 + (r1 - r0) * i / n) * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def curve(pts, step=3):
    """Points of a smooth line through pts."""
    P = [Vector(p) for p in pts]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]; out += [tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)) for t in (j / step for j in range(step))]
    return out + [tuple(pts[-1])]


def frame(mat, m, w, h, sec, step=.5, region=None):
    """Mitred frame round w x h, centred. sec = [(distance from the outer edge, z)]. region: a strip of the atlas that runs along the sides."""
    k, L = len(sec), [0]
    for p, q in zip(sec, sec[1:]): L.append(L[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    for a in range(4):
        W, H = (w, h) if a % 2 == 0 else (h, w); n = max(1, round(W / step)); v, uv = [], []
        for i in range(n + 1):
            for j, (d, z) in enumerate(sec): x = (W / 2 - d) * (2 * i / n - 1); v.append((x, d - H / 2, z)); uv.append(spot(region, (x + W / 2) / 1.6, L[j] / L[-1]) if region else (L[j], x))
        add('obj', mat, v, [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(n) for j in range(k - 1)], m @ T(rz=a * PI / 2), uv, False)


def print_(name, m, w, h, nu=1, nv=1, lift=None, back=False):
    """A picture of the atlas on a sheet facing +z, centred. lift(u, v) = how far it leaves the wall."""
    v = [((i / nu - .5) * w, (j / nv - .5) * h, lift(i / nu, j / nv) if lift else 0) for j in range(nv + 1) for i in range(nu + 1)]; uv = [spot(name, i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    f = []  # triangles: both sides of a curled sheet must fold along the same lines, and none may lie on the border with its three corners
    for j in range(nv):
        for i in range(nu): a, b = j * (nu + 1) + i, (j + 1) * (nu + 1) + i; f += [(a, a + 1, b), (a + 1, b + 1, b)] if (i, j) in ((0, nv - 1), (nu - 1, 0)) else [(a, a + 1, b + 1), (a, b + 1, b)]
    add('obj', 'halldeco', v, f, m, uv, False)
    if back:  # joined to the front all round
        inner = lambda k: 0 < k % (nu + 1) < nu and nu < k < len(v) - nu - 1
        add('obj', 'halldeco', [(x, y, z - .0014 * inner(k)) for k, (x, y, z) in enumerate(v)], f, m, [spot('back', i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)], True)


# ---------------------------------------------------------------- railings
# half profile of the turned part: foot, cove, belly, long neck, collar, cove, head. Four versions, from near to far
TURNED = ([(.047, .08), (.053, .092), (.029, .12), (.046, .16), (.069, .215), (.075, .265), (.065, .33), (.043, .43), (.0275, .545), (.041, .566), (.028, .588), (.047, .612)],
          [(.047, .079), (.029, .122), (.067, .21), (.072, .28), (.041, .43), (.0275, .55), (.047, .612)],
          [(.046, .08), (.031, .12), (.073, .25), (.0275, .55), (.046, .612)],
          [(.04, .08), (.072, .25), (.0275, .55), (.046, .612)])
HAND = (mirror([(0, 0), (.042, -.004), (.072, -.018), (.09, -.042), (.086, -.06), (.07, -.068), (.062, -.086), (.052, -.092), (.052, -.12)]),
        mirror([(0, 0), (.06, -.01), (.09, -.044), (.068, -.07), (.052, -.12)]), mirror([(.062, -.004), (.09, -.044), (.05, -.12)]))
SILL = tuple([(z, y) for z, y in reversed(q)] + [(-z, y) for z, y in q] for q in ([(.052, .09), (.07, .082), (.074, .066), (.09, .058), (.09, 0)], [(.058, .09), (.09, .06), (.09, 0)]))


def balusters(a, b, ya, yb, gap=.3, h=.86, mat=wood, g='obj', broken=()):
    """Turned balusters between a moulded handrail and a base rail, from a to b (x, z). broken = places where they are gone, and the rail snapped."""
    A, B = Vector((a[0], ya, a[1])), Vector((b[0], yb, b[1])); L = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(L / gap)); k = h / .86
    ang, pitch, S = math.atan2(-(b[1] - a[1]), b[0] - a[0]), math.atan2(yb - ya, L), (B - A).length; mid = (A + B) / 2
    # 0: the ramps by the desk. 1: the stairs, and the gallery one looks from. 2: across the hall. 3: deep in the hall, or outside of every frame
    high = min(ya, yb) > 3; near = high and mid.x < 0 and -7 < mid.z < 0; lod = 0 if min(ya, yb) < .3 else 1 if near or not high else 3 if mid.z < -11.5 or mid.z > (6.4 if mid.x > 0 else 2) else 2
    segs, da = (11, 2 * PI / 11) if near else (8, .59) if lod == 0 else (5, .61)
    grow = k / math.cos(pitch); sink = .05 * math.tan(abs(pitch)) + .004; e, c = .05, .009; y0 = .09 / math.cos(pitch)
    foot = [(e - c, -e), (e, -e + c), (e, e - c), (e - c, e), (-e + c, e), (-e, e - c), (-e, -e + c), (-e + c, -e)] if lod == 0 else [(e, -e), (e, e), (-e, e), (-e, -e)]; N = len(foot)
    def baluster(q, prof=TURNED[lod], top=True, loose=False):
        p = q @ Vector((0, 0, 0)); look = Vector((EYE[0] - p.x, 0, EYE[1] - p.z)).normalized(); local = q.to_3x3().inverted() @ look; t = math.atan2(local.x, local.z)
        spin(mat, [(r, y * grow) for r, y in prof], segs, q, *((0, 2 * PI) if near else (t - da * segs / 2, t + da * segs / 2)), g)
        for lo, hi, up in ((-sink, .08 * grow, 1), (.612 * grow, .672 * grow + sink, 0))[:2 if top else 1]:  # square blocks: only the faces that can be seen
            w = q @ T(ry=ang); v = [(x, y, z) for y in (lo, hi) for x, z in foot]; f = []
            for i in range(N):
                j = (i + 1) % N; n_ = Vector((foot[i][0] + foot[j][0], 0, foot[i][1] + foot[j][1])).normalized()
                if lod == 0 or near or (w.to_3x3() @ n_).dot(look) > -.2: f.append((i, N + i, N + j, j))
            add(g, mat, v, f + [c_ for c_, on in ((tuple(range(2 * N - 1, N - 1, -1)), up and lod < 2 or loose), (tuple(range(N)), not up or loose)) if on], w, None, False)
    for i in range(n):
        p = A.lerp(B, (i + .5) / n)
        if i not in broken: baluster(T(p.x, p.y + y0, p.z))
    m = T(*A) @ T(ry=ang) @ T(rz=pitch); top = h + .02; hand = [(z, top + y) for z, y in HAND[min(lod, 2)]]
    if lod < 2: run(mat, m, 0, S, SILL[lod], near, .5, near, g=g)  # the others lie on something: open below
    else: s = 1 if (m.to_3x3() @ Vector((0, 0, 1))).dot(Vector((EYE[0] - mid.x, 0, EYE[1] - mid.z))) > 0 else -1; run(mat, m, 0, S, [(s * .09, 0), (s * .09, .066), (s * .045, .09)], False, .5, False, g=g)
    if not broken: return run(mat, m, 0, S, hand, caps=False, g=g)
    x0, x1 = min(broken) / n * S, (max(broken) + 1) / n * S
    run(mat, m, 0, x0 + .12, hand, jag=3, g=g); run(mat, m @ T(x0 + .16, h - .12, .03, rz=-.66, ry=.16) @ T(0, -h, 0), 0, min(1.05, (x1 - x0) * .9), hand, jag=5, g=g)
    if x1 < S - .05: run(mat, m @ T(S, 0, 0, ry=PI), 0, S - x1 + .06, hand, jag=8, g=g)
    for i in list(broken)[::2]: p = A.lerp(B, (i + .5) / n); baluster(T(p.x, p.y + y0, p.z), [q for q in TURNED[1] if q[1] < .3] + [(.02, .37), (0, .34)], False)
    p = A.lerp(B, (min(broken) + 1.5) / n); baluster(T(p.x, p.y + .155, p.z, ry=1.1, rx=PI / 2 - .12) @ T(0, -.34, 0), loose=True)


def ridge(mat, sx, x, line, w, d, closed=False):
    """Bar with a ridge towards the nave, along [(z, y)]: two faces, and it still has a light and a dark side."""
    n = len(line); v = []
    for i, p in enumerate(line):
        a, b = line[i - 1] if i or closed else p, line[(i + 1) % n] if i < n - 1 or closed else p; l = math.hypot(b[0] - a[0], b[1] - a[1]); nz, ny = -(b[1] - a[1]) / l * w, (b[0] - a[0]) / l * w
        v += [(sx * x, p[1] + ny, p[0] + nz), (sx * (x - d), p[1], p[0]), (sx * x, p[1] - ny, p[0] - nz)]
    f = [(i * 3 + j, i * 3 + j + 1, (i + 1) % n * 3 + j + 1, (i + 1) % n * 3 + j) for i in range(n if closed else n - 1) for j in (0, 1)]
    q = [Vector(v[i]) for i in f[0]]; add('obj', mat, v, f, None, None, (q[1] - q[0]).cross(q[3] - q[0]).x * -sx < 0)


def upper_rail(sx):
    """Third level: wrought iron in crossed bars and rings, under a bronze handrail. It is always seen from the nave, from below."""
    x, z0, z1, y0, y1, n, R = NAVE - .03, 13.0, -20.5, 9.03, 9.82, 30, .185; w = (z0 - z1) / n; yc = (y0 + y1) / 2; m = T(sx * x, 0, z0, ry=PI / 2)
    run('bronze', m, 0, z0 - z1, [(-.04, 9.88), (-.062, 9.852), (-.03, 9.818), (.03, 9.818), (.062, 9.852), (.04, 9.88)], False, 1.15, False)
    run('bronze', m, 0, z0 - z1, [(-sx * .022, y0 + .016), (-sx * .022, y0 - .016), (sx * .022, y0 - .016)], False, 1.15, False)
    for i in range(n):
        z = z0 - (i + .5) * w; l = math.hypot(w / 2, yc - y0)
        v = [(sx * (x + a), y, z + w / 2 + b) for y in (8.9, 9.84) for a, b in ((.02, -.02), (-.026, -.02), (-.026, .02), (.02, .02))]; add('obj', 'iron', v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)] + [(3, 2, 1, 0)] * (z < (6.4 if sx > 0 else 2)), None, None, sx < 0)
        if z > (6.4 if sx > 0 else 2): ridge('iron', sx, x, [(z, y0), (z, y1)], .012, .014); continue  # outside of every frame
        ridge('iron', sx, x, [(z + R * math.sin(a * PI / 4), yc + R * math.cos(a * PI / 4)) for a in range(8)], .014, .018, True)
        for a in (-1, 1):
            for b in (-1, 1): ridge('iron', sx, x, [(z + a * R * .96 * w / 2 / l, yc + b * R * .96 * (yc - y0) / l), (z + a * w / 2, yc + b * (yc - y0))], .013, .017)
        h = [(sx * (x + .002), yc + .05 * math.cos(a * PI / 3), z + .05 * math.sin(a * PI / 3)) for a in range(6)] + [(sx * (x - .034), yc, z)]; add('obj', 'bronze', h, [(a, (a + 1) % 6, 6) for a in range(6)], None, None, sx > 0)
        for a in (-1, 1): ridge('iron', sx, x, [(z + a * R, yc), (z + a * .045, yc)], .009, .012)


# ---------------------------------------------------------------- on the walls
PINS = ('red', 'brass', 'navy', 'yellow')


def board(m, w, h, seed):
    """Cork board in a moulded frame. Most of it is one drawing of the atlas; the sheets that curl are real."""
    c = m @ T(0, h / 2, 0); k = seed // 7 % 2; r = random.Random(seed); X, Y = w - .15, h - .15
    frame(wood, c, w, h, [(0, 0), (0, .03), (.012, .046), (.034, .052), (.044, .042), (.056, .042), (.064, .034), (.078, .012)])
    print_('board' + 'AB'[k], c @ T(0, 0, .014), X, Y, 5, 3)
    loose = (((-.4, .2, 0, 'corner'), (.03, .31, 5, 'roll'), (.37, -.2, 2, 'hang'), (-.1, -.27, 6, 'corner'), (.44, .3, 3, 'roll')), ((-.36, .26, 1, 'roll'), (.05, -.2, 4, 'hang'), (.41, .22, 7, 'corner'), (-.2, -.26, 3, 'roll'), (.24, .3, 0, 'corner')))[k]
    for i, (x, y, s, how) in enumerate(loose):
        a, b, turn = .21, .297, r.uniform(-.07, .07); px, py = x * X, y * Y + .12
        if how == 'hang': q = c @ T(px, py, .019, rz=-.62 - r.uniform(0, .25)) @ T(a * .44, -b * .46, 0); print_(f's{s}', q, a, b, 3, 4, lambda u, v: .012 + .075 * (1 - v) ** 2 * (.4 + u) + .03 * u * u, True)
        elif how == 'roll': print_(f's{s}', c @ T(px, py - .12, .017, rz=turn), a, b, 2, 4, lambda u, v: .004 + .07 * max(0, .62 - v) ** 1.6 * (1 + .5 * u), True)
        else: print_(f's{s}', c @ T(px, py - .12, .017, rz=turn), a, b, 4, 4, lambda u, v: .003 + .085 * max(0, u - v - .22) ** 1.7 + .02 * max(0, v - .72) * (1 - u), True)
        spin(PINS[(i + seed) % 4], [(.0095, .004), (.011, .019), (0, .027)], 6, c @ T(px + (.0 if how != 'hang' else .004), py + .012, .012) @ T(rx=PI / 2))


FRAMES = ('lake', 'ship', 'portrait', 'manor')


def picture(m, w, h, seed):
    """Oil painting in a gilded frame, centred on m. seed: 0 lake, 1 ship, 2 portrait, 3 manor; 4 more and the canvas is torn."""
    name, torn, f = FRAMES[seed % 4], seed > 3, .062 + .045 * min(w, h)
    frame('gold', m, w, h, [(0, 0), (0, f * .3), (f * .1, f * .52), (f * .24, f * .56), (f * .32, f * .44)], .7)
    frame('halldeco', m, w, h, [(f * .32, f * .44), (f * .46, f * .3), (f * .66, f * .22), (f * .8, f * .24)], .5, 'strip')
    frame('gold', m, w, h, [(f * .8, f * .24), (f * .84, f * .32), (f * .93, f * .3), (f, f * .1)], .7)
    for sx in (-1, 1):
        for sy in (-1, 1): block(m @ T(sx * (w / 2 - f * .56), sy * (h / 2 - f * .56), f * .2), f * .62, f * .3)
    W, H = w - 2 * f, h - 2 * f
    if not torn: return print_(name, m @ T(0, 0, f * .12), W, H, 3, 2)
    # torn across the shoulder: a flap hangs forward from the lower edge of the hole, with the bare linen of its back in sight
    P = [(0, 0), (1, 0), (1, 1), (0, 1), (.7, .67), (.57, .35), (.87, .31), (.645, .5), (.765, .47)]; at = lambda p, z=0.0: ((p[0] - .5) * W, (p[1] - .5) * H, z); q = m @ T(0, 0, f * .12)
    add('obj', 'halldeco', [at(p, .004 * (i > 3)) for i, p in enumerate(P)], [(0, 1, 6, 5), (1, 2, 6), (2, 8, 6), (2, 4, 8), (2, 3, 4), (3, 0, 5, 7, 4)], q, [spot(name, *p) for p in P], False)
    add('obj', 'black', [at((.713 + (x - .713) * 1.24, .443 + (y - .443) * 1.24), -.012) for x, y in P[4:7]], [(0, 1, 2)], q, None, False)
    flap = [((.57, .35), .004), ((.645, .215), .024), ((.74, .055), .008), ((.812, .19), .026), ((.87, .31), .004)]
    add('obj', 'cardboard', [at(*p) for p in flap], [(0, 1, 3, 4), (1, 2, 3)], q, None, False); add('obj', 'halldeco', [at(p, z - .0006) for p, z in flap], [(0, 1, 3, 4), (1, 2, 3)], q, [spot(name, x, .66 - y) for (x, y), _ in flap], True)


def block(m, a, h):
    """Carved block on the corner of a frame, a wide and h high."""
    b = a * .88; v = [(x * k, y * k, z) for k, z in ((a / 2, 0), (b / 2, h)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; add('obj', 'gold', v, [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], m, None, False); print_('corner', m @ T(0, 0, h), b, b)


def clock(m, r=.42):
    """Station clock, centred on m: black iron case, brass bezel, and a dial under bulged glass that stopped at 6:29."""
    k = r / .42; q = m @ T(rx=PI / 2, s=k); N = 40; R = .348
    spin('iron', [(.44, -.03), (.44, .014), (.405, .03), (.405, .085), (.42, .097), (.42, .114), (.404, .12)], N, q)
    spin('brass', [(.405, .118), (.406, .138), (.39, .154), (.368, .15), (.358, .128), (.346, .106)], N, q)
    v, uv = [(0, 0, .15)], [spot('dial', .5, .5)]
    for a, z in ((.4, .143), (.75, .127), (1, .108)): v += [(R * a * math.sin(2 * PI * i / N), R * a * math.cos(2 * PI * i / N), z) for i in range(N)]; uv += [spot('dial', .5 + .497 * a * math.sin(2 * PI * i / N), .5 + .497 * a * math.cos(2 * PI * i / N)) for i in range(N)]
    add('obj', 'halldeco', v, [(0, 1 + (i + 1) % N, 1 + i) for i in range(N)] + [(1 + j * N + i, 1 + j * N + (i + 1) % N, 1 + (j + 1) * N + (i + 1) % N, 1 + (j + 1) * N + i) for j in (0, 1) for i in range(N)], m @ T(s=k), uv, False)
    for s in (-1, 1):  # iron scrolls under and over the case
        w = m @ T(ry=PI / 2 if s > 0 else -PI / 2, s=k); strap('iron', w, curve([(.0, -.6), (.07, -.55), (.13, -.47), (.24, -.41), (.33, -.3)], 3), .022, -.075 * s, -.02 * s)
        strap('iron', w, scroll(.105, .468, .014, .058, 6.6, .1, 14), .012, -.07 * s, -.025 * s, .018)
    spin('brass', [(.0, -.66), (.022, -.645), (.03, -.62), (.016, -.6), (.034, -.585), (.034, -.57), (0, -.565)], 11, m @ T(0, 0, .05 * k, s=k)); spin('brass', [(0, .42), (.075, .42), (.075, .45), (.03, .475), (.02, .5), (.036, .53), (.03, .56), (0, .6)], 11, m @ T(0, 0, .055 * k, s=k))
    # its own lamp, on a brass arm: the only way to read it in the dark
    spin('brass', [(.045, 0), (.045, .012), (.02, .024), (0, .026)], 11, m @ T(0, .78 * k, -.012) @ T(rx=PI / 2)); tube('obj', 'brass', curve([(0, .78, 0), (0, .83, .16), (0, .84, .34), (0, .77, .45)], 3), .011, 6, m); w = m @ T(0, .745, .47, rx=.62)
    spin('brass', [(.02, .03), (.07, -.018), (.08, -.045), (.085, -.045), (.078, -.02), (.034, .035), (.016, .05), (0, .053)], 14, w); spin('lamp', [(0, -.046), (.022, -.036), (.03, -.012), (.014, .02)], 8, w, g='light')


def directory(m, w=.62, h=.86):
    """Directory of the building in a brass frame: floors, arrows and pictograms."""
    frame('brass', m, w, h, [(0, 0), (0, .022), (.01, .032), (.026, .032), (.032, .022), (.042, .022), (.048, .01)], .5); print_('directory', m @ T(0, 0, .011), w - .09, h - .09, 2, 2)
    for s in (-1, 1):
        for t in (-1, 1): spin('brass', [(.009, -.001), (.008, .004), (0, .006)], 7, m @ T(s * (w / 2 - .018), t * (h / 2 - .018), .032) @ T(rx=PI / 2))


def extinguisher(m):
    """Red fire extinguisher on its bracket: the back of m is the wall, y 0 is the bottom."""
    c = m @ T(0, 0, .115); box('obj', 'iron', -.045, .045, .06, .5, 0, .014, m, .004)
    spin('red', [(.0, .0), (.07, 0), (.083, .014), (.086, .04), (.086, .4), (.079, .45), (.056, .49), (.032, .506), (.028, .53)], 14, c @ T(ry=PI / 14))
    for y in (.13, .375): spin('steel', [(.0862, y - .014), (.0895, y - .008), (.0895, y + .008), (.0862, y + .014)], 11, c, -PI * 11 / 14, PI * 11 / 14); box('obj', 'steel', -.018, .018, y - .014, y + .014, .084, .098, c, .003); box('obj', 'iron', -.03, .03, y - .012, y + .012, .01, .04, m)
    v = [(.0868 * math.sin(a), y, .0868 * math.cos(a)) for y in (.165, .345) for a in np.linspace(-PI * 5 / 14, PI * 5 / 14, 6)]; add('obj', 'halldeco', v, [(i, i + 1, i + 7, i + 6) for i in range(5)], c, [spot('label', i / 5, j) for j in (0, 1) for i in range(6)], False)
    spin('brass', [(.034, .515), (.034, .528), (.024, .534), (.022, .575), (.028, .58), (.028, .598), (0, .604)], 11, c)
    spin('brass', [(.0, 0), (.026, .0), (.026, .016), (.022, .019)], 12, c @ T(0, .553, .018) @ T(rx=PI / 2)); v = [(.0225 * math.sin(a), .0225 * math.cos(a), .0195) for a in np.linspace(0, 2 * PI, 13)[:-1]]; add('obj', 'halldeco', v, [tuple(range(11, -1, -1))], c @ T(0, .553, .018), [spot('gauge', .5 + x / .046, .5 + y / .046) for x, y, z in v])
    h = c @ T(ry=.5 + PI / 2); strap('red', h, [(-.021, .604), (.012, .622), (.055, .63), (.131, .617)], .015, -.012, .012, .011); strap('steel', h, [(.02, .577), (.066, .577), (.126, .554)], .013, -.009, .009, .009)
    tube('obj', 'black', curve([(-.02, .557, 0), (-.075, .562, .012), (-.122, .5, .03), (-.128, .36, .034), (-.118, .2, .04), (-.104, .115, .045)], 2), .0105, 6, c); spin('black', [(0, .03), (.018, .0), (.022, .0), (.012, .06), (.0135, .1), (.012, .12)], 11, c @ T(-.103, .0, .045, rx=.06)); spin('brass', [(0, .116), (.0155, .12), (.0155, .14), (0, .144)], 9, c @ T(-.104, 0, .045))
    tube('obj', 'steel', [(.026, .592, .012), (.044, .57, .02), (.036, .54, .026), (.028, .55, .026)], .0022, 4, c); box('obj', 'yellow', .026, .05, .5, .535, .027, .029, c)


def telephone(m):
    """Wooden wall telephone on an enamelled plate that shows where it is. The back of m is the wall, y 0 is the bottom of the box."""
    p = m @ T(0, .42, .004); print_('plate', p, .4, 1, 1, 2); frame('brass', p, .42, 1.02, [(0, -.006), (0, .004), (.008, .006), (.014, 0)], 1.1)
    box('obj', 'oak', -.125, .125, -.02, .62, 0, .022, m, .008); box('obj', 'oak', -.105, .105, .08, .53, .02, .125, m, .008); box('obj', 'oak', -.122, .122, .53, .552, .015, .142, m, .007); box('obj', 'oak', -.122, .122, .062, .084, .015, .142, m, .007)
    run('oak', m, -.115, .115, [(.02, .035), (.215, .0), (.218, .012), (.02, .062)])  # writing shelf
    for s in (-1, 1): spin('brass', [(.043, 0), (.0425, .012), (.037, .025), (.026, .035), (.012, .041), (0, .0425)], 11, m @ T(s * .05, .485, .125) @ T(rx=PI / 2))
    tube('obj', 'brass', [(0, .43, .125), (0, .436, .15), (0, .462, .156)], .004, 5, m); spin('brass', [(0, -.012), (.011, 0), (0, .012)], 7, m @ T(0, .468, .156))
    print_('card', m @ T(0, .15, .1262), .1, .06); frame('brass', m @ T(0, .15, .125), .112, .072, [(0, 0), (0, .004), (.007, .003)], 1)
    spin('iron', [(.03, 0), (.03, .008), (.016, .014), (.013, .05)], 11, m @ T(0, .3, .125) @ T(rx=PI / 2)); box('obj', 'iron', -.012, .012, .288, .312, .165, .195, m, .004)
    spin('black', [(.016, 0), (.018, .02), (.026, .045), (.043, .068), (.047, .072), (.044, .075), (0, .05)], 11, m @ T(0, .3, .182) @ T(rx=PI / 2 - .2))
    tube('obj', 'brass', [(-.105, .4, .075), (-.15, .4, .075), (-.165, .41, .075), (-.165, .41, .055)], .006, 5, m); tube('obj', 'brass', [(-.15, .4, .075), (-.165, .41, .095)], .005, 5, m)
    spin('black', [(0, -.17), (.012, -.168), (.017, -.15), (.015, -.06), (.018, -.045), (.018, -.025), (.034, .0), (.034, .012), (0, .006)], 11, m @ T(-.163, .4, .076))
    tube('obj', 'iron', curve([(-.163, .23, .076), (-.165, .12, .085), (-.13, -.03, .09), (-.07, .0, .06), (-.05, .064, .06)], 2), .0045, 5, m)
    tube('obj', 'brass', [(.105, .33, .075), (.145, .33, .075), (.15, .335, .075), (.15, .4, .075)], .005, 5, m); spin('black', [(0, 0), (.009, .003), (.011, .014), (.007, .032), (0, .034)], 7, m @ T(.146, .4, .075) @ T(rz=-PI / 2))


# ---------------------------------------------------------------- on the floor
SLATS = [(.262, .392), (.215, .436), (.148, .44), (.08, .43), (.012, .419), (-.056, .414), (-.142, .5), (-.172, .578), (-.199, .656), (-.226, .734), (-.262, .81)]


def bench(m, L=1.9):
    """Waiting bench: slats that follow the back, held by cast iron ends with scrolls."""
    p = m @ Vector((0, 0, 0)); seen = p.z < 3; pts = SLATS
    for i, (z, y) in enumerate(pts):
        a, b = pts[max(i - 1, 0)] if i != 6 else pts[6], pts[min(i + 1, 10)] if i != 5 else pts[5]; t = math.atan2(b[1] - a[1], b[0] - a[0]) + PI  # slope of the slat
        w, d, c = .029, .011, .006; sec = [(-w, -d), (w, -d), (w, d - c), (w - c, d), (-w + c, d), (-w, d - c)] if seen else [(-w, -d), (w, -d), (w, d), (-w, d)]
        r = [(z + u * math.cos(t) + v * math.sin(t), y + u * math.sin(t) - v * math.cos(t)) for u, v in sec]; run(wood, m, -L / 2, L / 2, r)
    seat = [(.268, .366), (.21, .41), (.08, .406), (-.062, .39), (-.12, .42)]; back = [(-.12, .42), (-.158, .49), (-.24, .73), (-.292, .845)]
    for s in (-1, 1):
        x = s * (L / 2 - .13); a, b = x - .02, x + .02; k = 2 if seen else 1; B = lambda q, t=.022, taper=None: strap('iron', m, q, t, a, b, taper)
        B(seat + back[1:]); B(curve([(.2, .405), (.232, .28), (.196, .13), (.262, .0)], k), .026); B(curve([(-.1, .4), (-.13, .25), (-.2, .11), (-.3, .0)], k), .026); [box('obj', 'iron', x - .03, x + .03, 0, .014, z - .035, z + .035, m) for z in (.262, -.3)]
        B([(-.222, .67), (-.08, .668), (.08, .652)] + (scroll(.205, .607, .053, .016, 1.75, -4.2, 12) if seen else [(.2, .66), (.25, .61), (.212, .43)]), .02, .014)
        if seen: B(scroll(.1, .295, .08, .016, 1.35, 7.2, 12), .017, .011); B(scroll(.035, .545, .085, .016, 1.4, 7, 12), .014, .01); B([(.196, .13), (.06, .165), (-.06, .17), (-.18, .14)], .016); B([(.21, .56), (.228, .5), (.212, .43)], .018)


def radiator(m, n=10):
    """Cast iron radiator against the wall: every section is a rounded rib that goes over the top."""
    p, W, c = .066, n * .066, (.133, .645); line = [(.218, .132, 0)] + [(c[0] + .085 * math.cos(a), c[1] + .085 * math.sin(a), a) for a in (0, .55, 1.1, 1.65, 2.3, 3.0)]
    rib = [(.034 * math.sin(a), .034 * math.cos(a) - .034) for a in (-1.4, -.87, -.3, .3, .87, 1.4)]
    for i in range(n):
        v = [((i + .5) * p - W / 2 + a, y + math.sin(t) * o, z + math.cos(t) * o) for z, y, t in line for a, o in rib]
        uv = [spot('enamel', (i + .5 + a / p) / n, (0, .62, .68, .75, .82, .91, 1)[k]) for k in range(7) for a, _ in rib]; add('obj', 'halldeco', v, [(k * 6 + j, k * 6 + j + 1, k * 6 + j + 7, k * 6 + j + 6) for k in range(6) for j in range(5)], m, uv, False)
    for s in (-1, 1):  # the ends show the columns
        x = s * W / 2; o = [(z + math.cos(t) * rib[0][1], y + math.sin(t) * rib[0][1]) for z, y, t in line]; o += [(o[-1][0], .132)]; e = lambda q, x=x: ([(x, y, z) for z, y in q], [spot('enamel', .1 + z, (y - .1) / .7) for z, y in q])
        S = [(z, y) for y in (.2, .61) for z in (.094, .114, .152, .172)]; v, uv = e(o + S); n = len(o)
        add('obj', 'halldeco', v, [(0, 1, n + 7, n + 3), (n + 3, n + 2, n - 1, 0), (n + 2, n + 1, n - 1), (n + 1, n, n - 1), (n + 1, n + 2, n + 6, n + 5), (n, n + 4, n - 2, n - 1), (1, 2, 3, n + 7), (n + 7, 3, n + 6), (n + 6, 3, 4, n + 5), (n + 5, 4, n + 4), (n + 4, 4, 5, 6)], m, uv, s > 0)
        for i in (0, 2): j = [n + i, n + i + 1, n + i + 5, n + i + 4]; g = [v[k] for k in j]; add('obj', 'soot', g + [(x - s * .03, y, z) for _, y, z in g], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], m, None, s > 0)  # gaps between the columns
        for z0, z1 in ((.15, .205), (.06, .1)): box('obj', 'iron', x - s * .055, x - s * .012, 0, .15, z0, z1, m)
        for y in (.165, .655): spin('iron', [(.034, 0), (.034, .012), (.014, .024), (0, .024)], 8, m @ T(x, y, .135) @ T(rz=-s * PI / 2))
    tube('obj', 'iron', [(W / 2, .165, .135), (W / 2 + .1, .165, .135), (W / 2 + .115, .15, .135), (W / 2 + .115, 0, .135)], .015, 7, m); spin('brass', [(0, .098), (.02, .1), (.026, .13), (.02, .165), (.01, .19)], 11, m @ T(W / 2 + .115, .03, .135)); spin('black', [(0, .189), (.026, .19), (.03, .2), (.026, .215), (0, .218)], 8, m @ T(W / 2 + .115, .03, .135))


def ashtray(m):
    """Brass floor ashtray of a waiting room."""
    spin('brass', [(.13, 0), (.13, .012), (.115, .026), (.05, .042), (.018, .075), (.022, .114), (.0115, .13), (.0115, .3), (.024, .318), (.0115, .336), (.0125, .515), (.045, .53), (.1, .556), (.115, .592), (.104, .588), (.09, .57)], 12, m)
    spin('soot', [(.094, .574), (0, .584)], 10, m); r = random.Random(3)
    for i in range(3): a = r.uniform(0, 6); tube('obj', 'white' if i % 2 else 'folder', [(.03 * math.sin(a), .586, .03 * math.cos(a)), (.03 * math.sin(a) + .04 * math.cos(a * 3), .598, .03 * math.cos(a) + .04 * math.sin(a * 3))], .0042, 4, m)
    tube('obj', 'brass', curve([(0, .57, -.108), (0, .65, -.102), (0, .715, 0), (0, .65, .102), (0, .57, .108)], 2), .0055, 5, m)


def place():
    main = sys.modules['__main__']; hall = main if hasattr(main, 'WARM_SPOTS') else importlib.import_module('station')  # the hall runs as a script: importing it would make a second one
    wall = lambda sx, y, z, rz=0.0, out=0.0: T(sx * (NAVE - out), y, z, ry=-sx * PI / 2) @ T(rz=rz)
    # the bay on the left of the title
    board(wall(-1, 1.45, .6), 2.0, 1.25, 2); picture(wall(-1, 2.2, -1.3, -.075, .012) @ T(rx=.03), 1.18, .9, 1); bench(T(-5.62, 0, .5, ry=PI / 2), 1.7); radiator(wall(-1, 0, -1.68), 9); ashtray(T(-5.3, PLAT, -6.55, ry=.4)); extinguisher(T(-5.725, 1.05, -2.5, ry=PI / 2))
    # on the two great piers
    clock(T(4.15, 3.9, PIER)); hall.WARM_SPOTS.append(((4.15, 4.62, PIER + .5), (4.15, 3.8, PIER + .05), 42)); telephone(T(4.15, 1.44, PIER)); directory(T(-4.15, 2.12, PIER))
    # the other bays
    picture(wall(-1, 2.9, -9.25, .05, .012), 1.3, .98, 3); picture(wall(1, 2.3, 8.9, .06, .012), 1.2, .92, 0); picture(wall(1, 0, 2.62, 0, .36) @ T(0, .585, 0, rx=-.26, rz=.06), .92, 1.18, 6); extinguisher(T(5.725, 1.05, 2, ry=-PI / 2))


REPLACES = {'board': board, 'balusters': balusters, 'upper_rail': upper_rail, 'bench': bench}

# ---------------------------------------------------------------- the atlas
SIZE = 2048
RECT = {  # x, y, w, h in pixels, from the top left
    'boardA': (0, 0, 1020, 578), 'boardB': (1028, 0, 1020, 578), **{f's{i}': (i * 204, 588, 196, 277) for i in range(8)}, 'portrait': (1640, 588, 380, 490),
    'lake': (0, 876, 500, 370), 'ship': (508, 876, 500, 370), 'manor': (1016, 876, 500, 370), 'dial': (1528, 1090, 512, 512), 'strip': (0, 1256, 1512, 80),
    'label': (0, 1346, 240, 300), 'gauge': (250, 1346, 110, 110), 'card': (370, 1346, 200, 120), 'back': (250, 1476, 320, 170), 'directory': (580, 1346, 480, 680), 'enamel': (1080, 1620, 640, 420),
    'plate': (1730, 1612, 172, 428), 'corner': (1080, 1346, 140, 140),
}


def spot(name, u, v):
    """u, v from 0 to 1, v up -> texture coordinates. Half a pixel of margin on every side."""
    x, y, w, h = RECT[name]; return (x + 1 + u * (w - 2)) / SIZE, 1 - (y + 1 + (1 - v) * (h - 2)) / SIZE


def textures():
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    C = paint.Canvas(SIZE); D = paint.Canvas(512); smooth, rgb = paint.smooth, paint.rgb
    F = lambda s, n='SairaSemiCondensed': ImageFont.truetype(f'{kit.HERE}/fonts/{n}.ttf', s)
    col, hgt, rgh = Image.new('RGB', (SIZE, SIZE), '#6b6455'), Image.new('L', (SIZE, SIZE), 128), Image.new('L', (SIZE, SIZE), 215)
    INK, FADED, RED, PAPER = '#34332f', '#6c685c', '#8e1c22', ('#bdb399', '#b3a98f', '#c4bba4', '#aea287', '#b9ae96')
    pic = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8'))
    arr = lambda im: np.asarray(im, float) / 255

    # ------------------------------------------------------------------ sheets: believable layout, no words
    def sheet(w, h, c, r):
        n = D.fbm(4, r.randint(0, 999))[:, :, None]; t = Image.fromarray((np.clip(rgb(c) * (.86 + .24 * n), 0, 1) * 255).astype('uint8')).resize((w, h)); return t, ImageDraw.Draw(t)

    def lines(d, x, y, w, rows, step, r, c=FADED, th=2, end=True):
        """Grey rows made of words of different lengths."""
        for k in range(rows):
            q, stop = x, x + w * (r.uniform(.35, .8) if end and k % 6 == 5 else r.uniform(.9, 1))
            while q < stop: a = min(stop - q, r.uniform(2.5, 9) * th); d.rectangle((q, y + k * step, q + a, y + k * step + th - 1), fill=c); q += a + th * 1.6

    def sign(d, x, y, w, r, c='#27375f', th=2): p = r.uniform(0, 6); d.line([(x + w * t, y + w * .11 * (math.sin(t * 31 + p) * (1 - t * .7) + .6 * math.sin(t * 13 + p))) for t in np.linspace(0, 1, 40)], fill=c, width=th, joint='curve')

    def stamp(t, x, y, s, r, c=(142, 28, 34, 190)):
        q = Image.new('RGBA', (120, 60), (0, 0, 0, 0)); d = ImageDraw.Draw(q); d.rounded_rectangle((3, 3, 116, 56), 7, outline=c, width=5); d.text((60, 30), 'RE:NASCIDO', font=F(15, 'Cutive-Regular'), fill=c, anchor='mm'); q = q.rotate(r.uniform(-18, 18), expand=True, resample=Image.BICUBIC).resize((s, s // 2)); t.paste(q, (int(x), int(y)), q)

    def photo(w, h, r, kind=0):
        """Dark print: 0 a person against the light, with no face; 1 a corridor with a light at the end; 2 a car at night."""
        W, H = w * 3, h * 3; a = Image.new('L', (W, H), 52); d = ImageDraw.Draw(a); s = r.uniform(-.05, .05)
        if kind == 0:
            d.rectangle((0, 0, W, H), fill=r.randint(88, 128)); d.ellipse((W * .1, -H * .2, W * 1.1, H * .7), fill=r.randint(135, 170)); a = a.filter(ImageFilter.GaussianBlur(W * .12)); d = ImageDraw.Draw(a); cx = W * (.5 + s)
            d.polygon([(cx - W * .42, H), (cx - W * .36, H * .8), (cx - W * .12, H * .69), (cx + W * .12, H * .69), (cx + W * .36, H * .8), (cx + W * .42, H)], fill=34); d.rectangle((cx - W * .085, H * .55, cx + W * .085, H * .74), fill=44); d.ellipse((cx - W * .17, H * .2, cx + W * .17, H * .63), fill=56); d.ellipse((cx - W * .19, H * .15, cx + W * .19, H * .43), fill=24)
        elif kind == 1:
            for k in range(7): q = .5 * .72 ** k; d.rectangle((W * (.5 - q), H * (.5 - q), W * (.5 + q), H * (.5 + q)), fill=30 + k * 9, outline=20, width=3)
            d.rectangle((W * .45, H * .42, W * .55, H * .58), fill=225); d.polygon([(W * .45, H * .58), (W * .55, H * .58), (W * .8, H), (W * .2, H)], fill=84)
        else:
            d.rectangle((0, H * .62, W, H), fill=70); d.rounded_rectangle((W * .12, H * .5, W * .88, H * .74), 14, fill=26); d.polygon([(W * .27, H * .52), (W * .36, H * .34), (W * .66, H * .34), (W * .76, H * .52)], fill=30); [d.ellipse((W * x - 13, H * .58 - 13, W * x + 13, H * .58 + 13), fill=235) for x in (.2, .8)]
        a = arr(a.filter(ImageFilter.GaussianBlur(3)).resize((w, h))) + np.random.default_rng(r.randint(0, 999)).normal(0, .03, (h, w)); return pic(a[..., None] * rgb('#cfbf9f') + .02)

    def memo(w, h, r):
        t, d = sheet(w, h, r.choice(PAPER), r); u = w / 196; d.rectangle((14 * u, 16 * u, w * .55, 25 * u), fill=INK); d.line((14 * u, 34 * u, w - 14 * u, 34 * u), fill=INK, width=max(1, int(2 * u))); lines(d, 14 * u, 48 * u, w - 30 * u, int((h / u - 110) / 9), 9 * u, r, th=max(2, int(3 * u))); sign(d, w * .5, h - 34 * u, w * .36, r); stamp(t, 10 * u, h - 62 * u, int(84 * u), r); return t

    def report(w, h, r):
        t, d = sheet(w, h, r.choice(PAPER), r); u = w / 196; d.rectangle((12 * u, 12 * u, w - 12 * u, 26 * u), fill='#3b4a55'); t.paste(photo(int(62 * u), int(78 * u), r), (int(14 * u), int(38 * u))); lines(d, 88 * u, 42 * u, w - 104 * u, 7, 11 * u, r, INK, max(2, int(3 * u)))
        for k in range(6): y = (130 + k * 18) * u; d.rectangle((14 * u, y, w - 14 * u, y + 18 * u), outline=FADED, width=1); d.line((70 * u, y, 70 * u, y + 18 * u), fill=FADED, width=1); lines(d, 20 * u, y + 7 * u, 40 * u, 1, 9, r, INK, max(2, int(3 * u)), False); lines(d, 78 * u, y + 7 * u, r.uniform(40, 90) * u, 1, 9, r, '#27375f', max(2, int(3 * u)), False)
        sign(d, w * .45, h - 20 * u, w * .4, r); return t

    def missing(w, h, r):
        t, d = sheet(w, h, '#c6bea9', r); u = w / 196; d.rectangle((12 * u, 12 * u, w - 12 * u, 40 * u), fill=RED); lines(d, 24 * u, 22 * u, w - 50 * u, 1, 9, r, '#c6bea9', max(3, int(8 * u)), False); t.paste(photo(int(116 * u), int(132 * u), r), (int(40 * u), int(50 * u)))
        d.rectangle((22 * u, 192 * u, w - 22 * u, 203 * u), fill=INK); lines(d, 22 * u, 212 * u, w - 44 * u, 3, 10 * u, r, INK, max(2, int(3 * u))); d.text((w / 2, h - 16 * u), f'{r.randint(100, 999)}-{r.randint(1000, 9999)}', font=F(int(24 * u)), fill=RED, anchor='mm'); return t

    def table(w, h, r):
        t, d = sheet(w, h, r.choice(PAPER), r); nx, ny = 8, 9; x0, y0 = w * .07, h * .16; cw, ch = (w - 2 * x0) / nx, (h - y0 - h * .06) / ny; d.rectangle((x0, h * .05, w * .5, h * .1), fill=INK); d.rectangle((x0, y0, w - x0, y0 + ch), fill='#8fa0a3')
        for j in range(1, ny):
            for i in range(1, nx):
                if r.random() < .55: d.rectangle((x0 + i * cw + 2, y0 + j * ch + 2, x0 + (i + 1) * cw - 2, y0 + (j + 1) * ch - 2), fill=r.choice(('#7d8f73', '#a7793f', '#7a8d9a', '#97514a', '#8a8268')))
            lines(d, x0 + 3, y0 + (j + .45) * ch, cw - 6, 1, 5, r, INK, 2, False)
        for i in range(nx + 1): d.line((x0 + i * cw, y0, x0 + i * cw, y0 + ny * ch), fill=INK, width=1)
        for j in range(ny + 1): d.line((x0, y0 + j * ch, w - x0, y0 + j * ch), fill=INK, width=1)
        return t

    def calendar(w, h, r):
        t, d = sheet(w, h, '#c2b9a2', r); t.paste(FRAMED['lake'].resize((int(w - 20), int(h * .42))), (10, 10)); d.text((w * .5, h * .5), '1998', font=F(int(h * .09), 'Cutive-Regular'), fill=RED, anchor='mm')
        for k in range(1, 31): i, j = (k + 1) % 7, (k + 1) // 7; x, y = w * (.12 + i * .127), h * (.6 + j * .082); d.text((x, y), str(k), font=F(int(h * .055)), fill=RED if i == 0 else INK, anchor='mm'); k < 29 and d.line((x - w * .035, y + h * .025, x + w * .035, y - h * .025), fill='#27375f', width=1)
        k = 29; x, y = w * (.12 + ((k + 1) % 7) * .127), h * (.6 + ((k + 1) // 7) * .082); d.ellipse((x - w * .06, y - w * .055, x + w * .06, y + w * .055), outline=RED, width=3); return t

    def beat(d, x, y, w, h, n, c, th):
        q = []
        for i in range(400): t = i / 399 * n; k = t % 1; q.append((x + w * i / 399, y - h * sum(a * math.exp(-((k - p) / s) ** 2) for p, s, a in ((.18, .035, .13), (.285, .012, -.16), (.32, .015, 1), (.355, .014, -.34), (.55, .05, .22)))))
        d.line(q, fill=c, width=th, joint='curve')

    def ecg(w, h, r):
        t, d = sheet(w, h, '#cdbba6', r)
        for i in range(0, w, 7): d.line((i, 0, i, h), fill='#b98d7c' if i % 35 == 0 else '#c5a593')
        for j in range(0, h, 7): d.line((0, j, w, j), fill='#b98d7c' if j % 35 == 0 else '#c5a593')
        n = max(1, h // 80)
        for k in range(n): beat(d, 4, h * (k + .72) / n, w - 8, h / n * .5, 5, '#1d1d20', 3)
        return t

    def news(w, h, r):
        t, d = sheet(w, h, '#a89f88', r); d.rectangle((8, 8, w - 8, 9), fill=INK); lines(d, 8, 16, w - 16, 2, 15, r, '#25241f', 9, False); d.line((8, 48, w - 8, 48), fill=INK); t.paste(photo(int(w * .5), int(h * .34), r, 1), (8, 56)); lines(d, w * .5 + 16, 58, w * .5 - 26, int(h * .34 / 6), 6, r, '#4b483f')
        for k in range(3): lines(d, 8 + k * (w - 10) / 3, 64 + h * .34, (w - 34) / 3, int((h * .66 - 72) / 6), 6, r, '#4b483f')
        return t

    def plan(w, h, r):
        """Blueprint of a floor."""
        t, d = sheet(w, h, '#2f5068', r); c = '#a9bcc0'; d.rectangle((10, 10, w - 10, h - 10), outline=c, width=2); q = lambda x0, y0, x1, y1, k=3: d.rectangle((w * x0, h * y0, w * x1, h * y1), outline=c, width=k)
        q(.08, .1, .92, .82); q(.34, .1, .66, .82); q(.08, .1, .34, .34); q(.08, .34, .34, .6); q(.66, .1, .92, .42); q(.66, .42, .92, .62); d.ellipse((w * .5 - h * .11, h * .28, w * .5 + h * .11, h * .5), outline=c, width=2); d.arc((w * .5 - h * .2, h * .52, w * .5 + h * .2, h * .74), 0, 180, fill=c, width=3)
        for k in range(8): d.line((w * (.36 + k * .012), h * .12, w * (.36 + k * .012), h * .26), fill=c); d.line((w * (.64 - k * .012), h * .12, w * (.64 - k * .012), h * .26), fill=c)
        for x, y in ((.34, .22), (.34, .47), (.66, .26), (.66, .52), (.5, .82)): d.rectangle((w * x - 7, h * y - 7, w * x + 7, h * y + 7), fill='#2f5068'); d.arc((w * x - 14, h * y - 14, w * x + 14, h * y + 14), 0, 90, fill=c)
        lines(d, w * .1, h * .88, w * .4, 1, 5, r, c, 3, False); d.ellipse((w * .78, h * .68, w * .84, h * .68 + w * .06), outline=RED, width=3); return t

    def street(w, h, r):
        """Street map: blocks, a river, a park."""
        s = 3; t = Image.new('RGB', (w * s, h * s), '#c9c0a4'); d = ImageDraw.Draw(t); W, H = t.size; a = .16; g = 27 * s
        for j in range(-6, H // g + 8):
            for i in range(-6, W // g + 8):
                ww, hh = g * r.choice((.8, .8, .86)), g * r.choice((.78, .84)); x, y = i * g, j * g; p = [(x + u * ww, y + v * hh) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
                d.polygon([(px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)) for px, py in p], fill=r.choice(('#a59b80', '#9d937a', '#aea489', '#a59b80', '#94967a')))
        d.line([(0, H * .7), (W * .2, H * .62), (W * .42, H * .74), (W * .66, H * .58), (W * .82, H * .66), (W, H * .5)], fill='#68838b', width=20 * s, joint='curve'); d.line([(W * .08, 0), (W * .3, H * .45), (W * .52, H)], fill='#d9d1b8', width=8 * s, joint='curve'); d.line([(0, H * .3), (W * .5, H * .36), (W, H * .16)], fill='#c79a5a', width=6 * s, joint='curve'); d.ellipse((W * .66, H * .2, W * .86, H * .46), fill='#83906a')
        d.rectangle((0, 0, W - 1, H - 1), outline='#8b8269', width=3 * s); t = t.resize((w, h), Image.LANCZOS); d = ImageDraw.Draw(t)
        for k in (1, 2): d.line((w * k / 3, 0, w * k / 3, h), fill='#b7ad92', width=2)
        d.line((0, h / 2, w, h / 2), fill='#b7ad92', width=2); d.rectangle((w - 66, h - 40, w - 8, h - 8), fill='#c9c0a4', outline=INK); lines(d, w - 60, h - 34, 46, 4, 6, r); return t

    def prints(w, h, r):
        """Fingerprint card."""
        t, d = sheet(w, h, '#bfb59c', r); d.rectangle((6, 6, w - 6, 16), fill=INK)
        for k in range(10):
            x, y = w * (.03 + (k % 5) * .19), h * (.2 if k < 5 else .6); d.rectangle((x, y, x + w * .18, y + h * .36), outline=FADED); cx, cy = x + w * .09, y + h * .18
            for q in range(6, 0, -1): d.ellipse((cx - q * w * .0125, cy - q * h * .026, cx + q * w * .0125, cy + q * h * .026), outline='#2c2b2a', width=2)
        return t

    def note(w, h, r):
        t, d = sheet(w, h, r.choice(('#c2a63f', '#c2a63f', '#b9805f', '#8fa06a')), r); d.rectangle((0, 0, w, h * .16), fill='#a78e35' if r.random() < .6 else '#a5745a')
        for k in range(3): sign(d, w * .14, h * (.36 + k * .2), w * r.uniform(.45, .7), r, INK)
        return t

    def polaroid(w, h, r): t, d = sheet(w, h, '#c3bdad', r); k = int(w * .08); t.paste(photo(w - 2 * k, int(h * .76), r, r.choice((0, 0, 1, 2))), (k, k)); return t

    def kraft(w, h, r): t, d = sheet(w, h, '#8a6a42', r); d.line((0, 0, w / 2, h * .45, w, 0), fill='#6d5232', width=2); d.ellipse((w / 2 - 8, h * .4, w / 2 + 8, h * .4 + 16), fill=RED); d.rectangle((w * .12, h * .62, w * .6, h * .84), fill='#b7ab8d'); lines(d, w * .16, h * .68, w * .38, 2, 8, r, INK); return t

    # ------------------------------------------------------------------ oil paintings
    def warp(f, s, sx=1.0, sy=1.0, w=500, h=370): a = D.fbm(f, s, 6); return a[(np.arange(h) * sy).astype(int) % 512][:, (np.arange(w) * sx).astype(int) % 512]
    def ramp(v, *stops):
        t = np.clip(v, 0, 1)[..., None]; out = np.zeros(v.shape + (3,)); p = np.linspace(0, 1, len(stops)); out[:] = rgb(stops[0])
        for a, b, x, y in zip(p, p[1:], stops, stops[1:]): k = np.clip((t - a) / (b - a), 0, 1); out = np.where(t >= a, rgb(x) * (1 - k) + rgb(y) * k, out)
        return out
    def oil(im, s, age=1.0):
        """Brush, varnish and cracks. Gives the colour and the relief."""
        w, h = im.size; q = im.quantize(96, dither=Image.Dither.NONE); idx = Image.fromarray(np.asarray(q)).filter(ImageFilter.ModeFilter(5)); a = np.array(q.getpalette()[:288]).reshape(-1, 3)[np.minimum(np.asarray(idx), 95)] / 255; a = .72 * a + .28 * arr(im); y, x = np.mgrid[0:h, 0:w]; b = warp(24, s, .35, 1.6, w, h); a = a * (.74 + .52 * b[..., None])
        crack = smooth(.978, .996, 1 - np.abs(warp(9, s + 5, 1.3, 1.3, w, h) - .5) * 2.4) * smooth(.4, .6, warp(5, s + 7, 1, 1, w, h)); edge = np.minimum(np.minimum(x, w - x) / w, np.minimum(y, h - y) / h); a = a * (.5 + .5 * smooth(0, .22, edge))[..., None] * (1 - age * .22 + age * .22 * rgb('#e2b765')); a = a * (1 - .5 * crack[..., None])
        return pic(a), pic(.5 + .022 * (b - .5) + .05 * (arr(im.filter(ImageFilter.GaussianBlur(1.5))).mean(-1) - .3) - .012 * crack)
    y, x = np.mgrid[0:370, 0:500]; y, x = y / 370, x / 500
    ridge_ = lambda base, amp, f, s: base - amp * D.fbm(f, s, 6)[40][(np.arange(500) * .9).astype(int)] * 1.0

    def lake():
        c = warp(3, 11, .8, 2.2); a = ramp(y / .56 + (c - .5) * .5, '#33434e', '#5f6f72', '#b98f62', '#e6b46c', '#f0cf8f'); a = np.where((c > .56)[..., None], a * .72 + rgb('#c98a5c') * .28 * smooth(.2, .5, y)[..., None], a)
        for base, amp, f, s, k0, k1 in ((.55, .5, 3, 21, '#7b8287', '#a79a8c'), (.6, .34, 4, 22, '#4c5a5e', '#7e7a6e'), (.62, .2, 7, 23, '#2c3a36', '#4c5242')):
            r = ridge_(base, amp, f, s)[None, :]; m = (y > r)[..., None]; a = np.where(m, ramp((y - r) / .3 + (warp(12, s) - .5) * .7, k0, k1), a)
        w = np.clip(1.2 - y, 0, 1); src = a[(np.clip(w - .02 * np.sin(y * 260) * (y - .6), 0, .6) * 369).astype(int), np.clip((x * 499 + 9 * np.sin(y * 190 + x * 9)), 0, 499).astype(int)]; a = np.where((y > .6)[..., None], src * (.72 + .28 * smooth(.42, .7, warp(30, 5, .4, 3)))[..., None], a)
        im = pic(a); d = ImageDraw.Draw(im); r = random.Random(4)
        d.polygon([(0, 370), (0, 292), (90, 300), (190, 322), (280, 344), (330, 370)], fill='#1c2019')
        for k in range(17):
            tx, b, H = 8 + k * 15 + r.uniform(-7, 7), 300 + k * 2.6, r.uniform(70, 190) * (1 - k / 26)
            for q in range(9): t = q / 9; ww = H * .17 * (1 - t) + 2; d.polygon([(tx - ww, b - H * t * .95), (tx + ww, b - H * t * .95), (tx, b - H * (t + .2))], fill=('#151a14', '#20271c', '#2a2f20')[(q + k) % 3])
        d.polygon([(372, 222), (396, 206), (420, 222)], fill='#3a2a22'); d.rectangle((376, 222, 416, 238), fill='#5b4a3a'); d.rectangle((392, 226, 399, 233), fill='#f0c070'); return im

    def ship():
        c = warp(3, 31, .7, 1.7); a = ramp(y / .6 + (c - .5) * 1.1, '#1d2729', '#38484a', '#7c8478', '#c8b88c'); a += smooth(.32, .0, np.hypot((x - .67) * 1.3, y - .4))[..., None] * rgb('#e9cf94') * .55
        w = (y - .56) / .44; wave = np.sin(x * 14 + 5 * warp(4, 33) + w * 20) * .5 + np.sin(x * 31 - w * 34 + 6 * warp(5, 34)) * .3; sea = ramp(.42 + .4 * wave - .15 * w, '#0d1719', '#1d3537', '#3f5f5b', '#8ca093'); foam = smooth(.84, 1.08, wave + warp(26, 35, .7, 6) * .66)[..., None] * smooth(.4, .62, warp(40, 37, .6, 5))[..., None]; sea = sea * (1 - foam) + rgb('#c9c9b6') * foam; glow = smooth(.3, 0, np.abs(x - .66))[..., None] * smooth(1.1, 0, w)[..., None]; a = np.where((w > .05 * np.sin(x * 21))[..., None], sea + glow * rgb('#a98f56') * .35, a)
        im = pic(a); S = 3; o = Image.new('RGBA', (500 * S, 370 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(o); P = lambda q: [(px * S, py * S) for px, py in q]; mixed = lambda p, q, t: tuple(int(255 * v) for v in rgb(p) * (1 - t) + rgb(q) * t)
        def sail(tl, tr, br, bl, belly, foot):
            """Canvas full of wind, dark on the side away from the light: strips from the left edge to the right one."""
            at = lambda u, v: ((tl[0] * (1 - u) + tr[0] * u) * (1 - v) + (bl[0] * (1 - u) + br[0] * u) * v + belly * abs(math.sin(PI * v)) ** .8, (tl[1] * (1 - u) + tr[1] * u) * (1 - v) + (bl[1] * (1 - u) + br[1] * u) * v - foot * math.sin(PI * u) * v * v)
            for i in range(18): u, u1 = i / 18, (i + 1.15) / 18; [d.polygon(P([at(u, v), at(u1, v), at(u1, v + .14), at(u, v + .14)]), fill=mixed('#4a4133', '#d9c69a', min(1, max(0, u * 1.15 + .12 * math.sin(v * PI) - .06 * (i % 6 == 0) - .1 * (v < .1))))) for v in np.linspace(0, .86, 8)]
        for x0, y0, x1, y1 in ((330, 186, 292, 70), (344, 177, 292, 70), (358, 169, 290, 104)): sail((x1, y1), (x1 + 1, y1 + 1), (x0, y0), (x0 - 27, y0 + 3), 5, 6)  # jibs
        d.polygon(P([(130, 186), (140, 214), (152, 236), (176, 249), (284, 247), (312, 230), (332, 192), (300, 203), (240, 208), (172, 204)]), fill='#17100c'); d.polygon(P([(240, 208), (300, 203), (332, 192), (312, 230), (284, 247), (262, 247)]), fill='#2b1e15')
        d.line(P([(134, 198), (172, 215), (240, 219), (302, 214), (326, 204)]), fill='#a07d45', width=3 * S, joint='curve'); [d.rectangle((x_ * S, 224 * S, (x_ + 5) * S, 229 * S), fill='#070504') for x_ in range(168, 300, 14)]; d.line(P([(328, 194), (378, 158)]), fill='#1a120d', width=3 * S); d.ellipse((131 * S, 176 * S, 139 * S, 186 * S), fill='#e8b45a')
        for mx, top, k in ((180, 78, .8), (232, 42, 1), (284, 66, .88)):
            d.line(P([(mx, 206), (mx - 3, top)]), fill='#1a120d', width=3 * S); L = 200 - top
            for y0, y1, w0, w1 in ((.07, .27, 15, 21), (.31, .58, 23, 30), (.62, .9, 32, 36)):
                y0, y1 = top + L * y0, top + L * y1; sail((mx - w0 * k, y0 + 2), (mx + w0 * k, y0 - 2), (mx + w1 * k, y1 - 2), (mx - w1 * k, y1 + 2), 9 * k, 8 * k); d.line(P([(mx - w0 * k - 3, y0 + 2), (mx + w0 * k + 3, y0 - 2)]), fill='#241a13', width=2 * S)
            d.polygon(P([(mx - 3, top), (mx + 17, top - 3), (mx + 11, top + 2), (mx + 18, top + 5), (mx - 3, top + 6)]), fill='#7a2420')
        for p in ([(177, 78), (136, 190)], [(229, 42), (178, 200)], [(281, 66), (232, 200)], [(281, 66), (330, 194)], [(281, 66), (376, 160)], [(229, 42), (281, 100)]): d.line(P(p), fill='#241a13', width=S)
        o = o.rotate(7, center=(235 * S, 220 * S), resample=Image.BICUBIC).resize((500, 370), Image.LANCZOS); im.paste(o, (0, 0), o); b = arr(im); f = smooth(.55, .8, warp(20, 36, .6, 1.6))[..., None] * ((y > .64) & (y < .72) & (x > .22) & (x < .72))[..., None]; return pic(b * (1 - f) + rgb('#b9beae') * f)

    def manor():
        c = warp(3, 41, .7, 1.9); a = ramp(y / .6 + (c - .5) * .8, '#20262f', '#3f4650', '#8c6f5c', '#c98f58'); m = np.hypot((x - .24) * 1.35, y - .2); a += smooth(.075, .055, m)[..., None] * rgb('#e9dcae') * .75 + smooth(.3, .05, m)[..., None] * .13
        hill = .7 - .2 * np.exp(-((x - .62) / .3) ** 2) + .02 * np.sin(x * 15); a = np.where((y > hill)[..., None], ramp((y - hill) / .45 + (warp(14, 43, .6, 1.4) - .5) * .8, '#39352a', '#4c4430', '#2c2a20', '#191913'), a); im = pic(a); d = ImageDraw.Draw(im); r = random.Random(9); k = '#17171a'
        d.rectangle((236, 128, 384, 196), fill=k); d.polygon([(226, 130), (250, 98), (370, 98), (394, 130)], fill='#1e1d21'); d.rectangle((288, 84, 332, 196), fill='#1b1b1f'); d.polygon([(280, 86), (310, 38), (340, 86)], fill=k); d.rectangle((246, 82, 256, 110), fill=k); d.rectangle((362, 80, 372, 110), fill=k)
        for wx, wy in ((250, 142), (268, 142), (346, 142), (364, 142), (250, 168), (346, 168), (364, 168), (305, 104), (305, 140)): d.rectangle((wx, wy, wx + 8, wy + 13), fill='#e0a850' if r.random() < .55 else '#2c2d33')
        d.polygon([(302, 170), (318, 170), (318, 198), (302, 198)], fill='#e9b35c'); d.polygon([(302, 198), (318, 198), (352, 300), (300, 370), (214, 370), (286, 288)], fill='#6b5a3d')
        def branch(x0, y0, a, l, w):
            x1, y1 = x0 + l * math.sin(a), y0 - l * math.cos(a); d.line((x0, y0, x1, y1), fill='#0f0f10', width=max(1, int(w)))
            if l > 7: [branch(x1, y1, a + s * r.uniform(.25, .6), l * r.uniform(.68, .82), w * .68) for s in (-1, 1)]
        branch(70, 340, .06, 66, 10); branch(452, 330, -.1, 54, 8); return im

    def portrait():
        w, h, S = 380, 490, 2; yy, xx = np.mgrid[0:h, 0:w]; yy, xx = yy / h, xx / w; b = warp(3, 51, 1, 1, w, h); a = ramp(.75 - np.hypot(xx - .3, yy - .35) + (b - .5) * .5, '#120d09', '#2b1f15', '#5a432a', '#7a5f3c'); o = pic(a).resize((w * S, h * S)); d = ImageDraw.Draw(o); P = lambda q: [(px * w * S, py * h * S) for px, py in q]
        E = lambda x0, y0, x1, y1, c: d.ellipse((x0 * w * S, y0 * h * S, x1 * w * S, y1 * h * S), fill=c)
        d.polygon(P([(.04, 1), (.08, .74), (.2, .645), (.38, .59), (.62, .59), (.8, .645), (.92, .74), (.97, 1)]), fill='#16202b'); d.polygon(P([(.04, 1), (.08, .74), (.2, .645), (.38, .59), (.42, .62), (.3, .8), (.27, 1)]), fill='#26394a')  # coat, lit from the left
        d.polygon(P([(.36, .6), (.42, .49), (.58, .49), (.64, .6), (.5, .68)]), fill='#5a4030'); d.polygon(P([(.355, .59), (.4, .545), (.5, .63), (.5, .7)]), fill='#33475a'); d.polygon(P([(.645, .59), (.6, .545), (.5, .63), (.5, .7)]), fill='#1b2733')
        E(.33, .215, .67, .555, '#3a281d'); d.polygon(P([(.335, .36), (.36, .47), (.44, .545), (.46, .4), (.4, .3)]), fill='#8a6446'); E(.3, .37, .355, .44, '#6b4c36')  # head, turned to the dark
        E(.24, .1, .76, .28, '#141b24'); d.polygon(P([(.29, .2), (.71, .2), (.7, .29), (.3, .29)]), fill='#1d2833'); d.polygon(P([(.29, .285), (.71, .285), (.75, .345), (.5, .385), (.27, .34)]), fill='#07080a'); d.line(P([(.3, .285), (.7, .285)]), fill='#a8843f', width=5 * S); E(.47, .19, .53, .235, '#c19a4e')
        for k in range(5):
            for s in (-1, 1): bx, by = .5 + s * (.085 + .012 * k), .73 + k * .062; E(bx - .014, by - .011, bx + .014, by + .011, '#b8924a' if s < 0 else '#7a5f30')
        for s, c in ((-1, '#b08c46'), (1, '#6a5229')): d.polygon(P([(.5 + s * .27, .655), (.5 + s * .4, .72), (.5 + s * .42, .75), (.5 + s * .26, .69)]), fill=c)
        d.polygon(P([(.24, .68), (.3, .655), (.8, .98), (.8, 1), (.7, 1)]), fill='#5c1a1c'); im = o.resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6)); d = ImageDraw.Draw(im); r = random.Random(6)
        for k in range(9): x0, y0 = r.uniform(.36, .56) * w, r.uniform(.36, .46) * h; d.line((x0, y0, x0 + r.uniform(20, 58), y0 + r.uniform(18, 46)), fill=('#9c835c', '#0d0906', '#6f5638')[k % 3], width=r.choice((1, 2, 2)))  # somebody scratched the face out
        return im
    FRAMED = {'lake': lake(), 'ship': ship(), 'manor': manor(), 'portrait': portrait()}
    for k, (n, im) in enumerate(FRAMED.items()): x0, y0, w, h = RECT[n]; a, b = oil(im, 60 + k * 9); col.paste(a, (x0, y0)); hgt.paste(b, (x0, y0)); rgh.paste(118, (x0, y0, x0 + w, y0 + h))

    # ------------------------------------------------------------------ the two boards
    n = C.value(1024, 1)[:578, :1020] * .62 + C.value(680, 2)[:578, :1020] * .38; big = C.fbm(5, 3)[:578, :1020]; chips = smooth(.6, .78, n); pits = smooth(.34, .2, n); cork = rgb('#7d5a36') * (.78 + .44 * big[..., None]) * (1 + .15 * chips[..., None]) * (1 - .3 * pits[..., None])
    yy, xx = np.mgrid[0:578, 0:1020]; edge = np.minimum(np.minimum(xx, 1020 - xx), np.minimum(yy, 578 - yy)); cork = cork * (.45 + .55 * smooth(0, 40, edge))[..., None]
    bump = (.45 + .025 * chips - .035 * pits)
    BOARDS = {
        'boardA': ([(street, 325, 172, 310, 236, -1), (missing, 688, 146, 132, 186, 2), (news, 838, 148, 132, 186, -3), (table, 142, 428, 216, 168, 1), (ecg, 646, 304, 236, 70, -2), (plan, 640, 462, 246, 158, 1.5), (kraft, 812, 498, 150, 98, -5), (prints, 952, 308, 122, 92, 3), (memo, 60, 262, 84, 118, -4),
                    (polaroid, 262, 356, 62, 76, -5), (polaroid, 340, 366, 62, 76, 4), (polaroid, 512, 318, 62, 76, -3), (polaroid, 574, 230, 62, 76, 6), (polaroid, 786, 316, 62, 76, 3), (note, 756, 404, 46, 46, 5), (note, 806, 392, 46, 46, -7), (note, 540, 48, 46, 46, 3), (note, 964, 404, 46, 46, 8), (note, 286, 470, 46, 46, -4), (note, 486, 402, 46, 46, 6), (memo, 966, 500, 78, 108, 4)],
                   [((262, 332), (262, 214)), ((340, 342), (356, 236)), ((512, 294), (430, 214)), ((574, 206), (404, 120)), ((262, 214), (404, 120)), ((404, 120), (430, 214)), ((430, 214), (356, 236))]),
        'boardB': ([(plan, 392, 160, 340, 232, 1), (street, 826, 424, 300, 236, -2), (table, 612, 132, 124, 172, -2), (missing, 92, 438, 128, 180, 2), (missing, 222, 452, 112, 158, -3), (news, 432, 432, 136, 190, 3), (report, 620, 440, 104, 146, -2), (memo, 260, 122, 84, 118, 3), (kraft, 860, 238, 150, 96, 4), (prints, 700, 262, 124, 94, -3),
                    (ecg, 118, 296, 208, 66, 2), (polaroid, 540, 288, 62, 76, 5), (polaroid, 612, 292, 62, 76, -4), (polaroid, 968, 300, 62, 76, 5), (polaroid, 460, 306, 62, 76, -3), (note, 316, 306, 46, 46, 6), (note, 366, 302, 46, 46, -5), (note, 830, 52, 46, 46, 5), (note, 520, 530, 46, 46, -6), (note, 42, 210, 46, 46, 4), (note, 700, 340, 46, 46, 3)],
                   [((540, 264), (756, 396)), ((612, 268), (826, 450)), ((968, 276), (900, 380)), ((756, 396), (826, 450)), ((900, 380), (826, 450))]),
    }
    for name, (items, strings) in BOARDS.items():
        x0, y0, w, h = RECT[name]; r = random.Random(name); t = pic(cork if name[-1] == 'A' else cork[:, ::-1]); th = pic(bump); tr = Image.new('L', (w, h), 236)
        for k in range(16): cx, cy = r.uniform(40, w - 40), r.uniform(40, h - 40); ImageDraw.Draw(t).ellipse((cx - 2, cy - 2, cx + 2, cy + 2), fill='#2a1c10')
        for i, (fn, cx, cy, a, b, turn) in enumerate(items):
            s = fn(a, b, random.Random(i * 7 + len(name) * ord(name[-1]))); mask = Image.new('L', (a + 24, b + 24), 0); ImageDraw.Draw(mask).rectangle((12, 12, 11 + a, 11 + b), fill=255); big_ = Image.new('RGB', mask.size, '#8a806a'); big_.paste(s, (12, 12))
            mask, big_ = [q.rotate(turn, resample=Image.BICUBIC, expand=True) for q in (mask, big_)]; at = (int(cx - mask.width / 2), int(cy - mask.height / 2)); shade = mask.filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * .62)); t.paste('#0f0a06', (at[0] + 4, at[1] + 7), shade); t.paste(big_, at, mask)
            level = 132 + (i % 3) * 6; th.paste(level, at, mask); tr.paste(205 if fn not in (polaroid,) else 90, at, mask)
            if fn is not note: px, py = int(cx + math.sin(math.radians(turn)) * -b * .44), int(cy - b * .44); d = ImageDraw.Draw(t); d.ellipse((px - 3, py - 1, px + 9, py + 9), fill='#1a120b'); c = r.choice(('#a3222a', '#a3222a', '#b89038', '#2c4f7a', '#3f6b45')); d.ellipse((px - 5, py - 5, px + 5, py + 5), fill=c); d.ellipse((px - 3, py - 4, px, py - 1), fill='#d8c8b8'); ImageDraw.Draw(th).ellipse((px - 5, py - 5, px + 5, py + 5), fill=190)
        d = ImageDraw.Draw(t)
        for a, b in strings: d.line((a[0] + 4, a[1] + 7, b[0] + 4, b[1] + 7), fill='#3a2c1e', width=2)
        for a, b in strings: d.line((*a, *b), fill='#a81f26', width=3); [d.ellipse((q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6), fill='#c02a30', outline='#5a1014') for q in (a, b)]
        col.paste(t, (x0, y0)); hgt.paste(th.filter(ImageFilter.GaussianBlur(.8)), (x0, y0)); rgh.paste(tr, (x0, y0))
    for i, fn in enumerate((memo, report, missing, table, report, memo, calendar, ecg)): x0, y0, w, h = RECT[f's{i}']; col.paste(fn(w, h, random.Random(300 + i)), (x0, y0))
    x0, y0, w, h = RECT['back']; t, d = sheet(w, h, '#a39a82', random.Random(1)); lines(d, 20, 24, w - 40, 14, 10, random.Random(2), '#958c75'); col.paste(t, (x0, y0))

    # ------------------------------------------------------------------ dial: aged enamel under glass, stopped at 6:29
    x0, y0, w, _ = RECT['dial']; S = 3; W = w * S; c = W / 2; t = Image.new('RGB', (W, W), '#ded2b0'); d = ImageDraw.Draw(t); K = '#1c1a17'
    ci = lambda r, f=None, o=None, k=1: d.ellipse((c - r * c, c - r * c, c + r * c, c + r * c), fill=f, outline=o, width=k)
    ci(.985, '#ded2b0'); ci(.95, None, K, 9); ci(.885, None, K, 5); at = lambda a, r: (c + r * c * math.sin(a), c - r * c * math.cos(a))
    for k in range(60): a = k * PI / 30; d.line((*at(a, .885), *at(a, .95)), fill=K, width=20 if k % 5 == 0 else 7)
    for k, s in enumerate(('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')):
        f = F(int(W * .092), 'Cutive-Regular'); g = Image.new('L', (int(W * .3), int(W * .2)), 0); q = ImageDraw.Draw(g); q.text((g.width / 2, g.height / 2), s, font=f, fill=255, anchor='mm', stroke_width=7); g = g.crop(g.getbbox()); g = g.resize((int(g.width * .72), int(W * .115))); p = Image.new('L', (W // 3, W // 3), 0); p.paste(g, ((p.width - g.width) // 2, (p.height - g.height) // 2)); a = k * PI / 6; p = p.rotate(-math.degrees(a), resample=Image.BICUBIC); q = at(a, .735); t.paste(K, (int(q[0] - p.width / 2), int(q[1] - p.height / 2)), p)
    d.text((c, c * .66), 'RE:NASCIDO', font=F(int(W * .04), 'Cutive-Regular'), fill='#4a4337', anchor='mm'); ci(.55, None, '#5d5444', 3)
    def hand(im, a, l, wide, f, off=(0, 0), tail=.16):
        q = ImageDraw.Draw(im); u, n_ = (math.sin(a), -math.cos(a)), (math.cos(a), math.sin(a)); p = [(-tail, .7), (0, 1), (l * .55, 1.35), (l * .72, .8), (l * .74, 1.7), (l * .8, 1.5), (l, .1), (l, -.1), (l * .8, -1.5), (l * .74, -1.7), (l * .72, -.8), (l * .55, -1.35), (0, -1), (-tail, -.7)]; q.polygon([(c + off[0] + c * (r * u[0] + s * wide * n_[0]), c + off[1] + c * (r * u[1] + s * wide * n_[1])) for r, s in p], fill=f)
    H6, M29 = math.radians((6 + 29 / 60) * 30), math.radians(29 * 6); sh = Image.new('L', (W, W), 0); hand(sh, H6, .56, .034, 255, (26, 34)); hand(sh, M29, .86, .024, 255, (30, 40)); t.paste('#5a4c34', (0, 0), sh.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * .7)))
    hand(t, H6, .56, .034, '#121110'); hand(t, M29, .86, .024, '#121110'); d = ImageDraw.Draw(t); ci(.052, '#121110'); ci(.02, '#8a6a34'); t = arr(t.resize((w, w), Image.LANCZOS)); yy, xx = np.mgrid[0:w, 0:w] / w - .5; rr = np.hypot(xx, yy) * 2
    n = D.fbm(4, 71); spots = smooth(.62, .8, D.fbm(18, 72)); t = t * (.86 + .26 * n[..., None]) * (1 - .22 * spots[..., None] * rgb('#406080')) * (1 - .3 * smooth(.8, 1.02, rr))[..., None]; dust = smooth(.1, .5, yy + .35 * n - .1); t = t * (1 - .18 * dust[..., None]) + rgb('#7b7468') * .16 * dust[..., None]
    im = pic(t); d = ImageDraw.Draw(im); r = random.Random(14); hub = (w * .7, w * .3)  # crack in the glass
    for a in (.4, 1.5, 2.5, 3.6, 4.4, 5.5):
        px, py = hub; a0 = a
        for q in range(r.randint(3, 6)): a0 += r.uniform(-.35, .35); l = r.uniform(16, 46); nx, ny = px + l * math.cos(a0), py + l * math.sin(a0); d.line((px + 1, py + 1, nx + 1, ny + 1), fill='#4e4636', width=1); d.line((px, py, nx, ny), fill='#e6dcc0', width=1); px, py = nx, ny
    col.paste(im, (x0, y0)); rgh.paste(pic(.07 + .13 * dust + .06 * n), (x0, y0))

    # ------------------------------------------------------------------ gilded carving of the frames: egg and dart
    x0, y0, w, h = RECT['strip']; yy, xx = np.mgrid[0:h, 0:w]; v, u = yy / h, (xx % 63) / 63; e = np.hypot((u - .5) / .3, (v - .46) / .4); dart = np.minimum(u, 1 - u)
    z = np.maximum(np.sqrt(np.clip(1 - e * e, 0, 1)), .72 * np.exp(-((e - 1.32) / .15) ** 2)); z = np.maximum(z, .8 * smooth(.1, .02, dart + .1 * np.abs(v - .55)) * smooth(.98, .7, v) * smooth(.0, .3, v)); z = np.maximum(z, .6 * smooth(.93, .97, np.maximum(v, 1 - v))); n = C.fbm(14, 81)[:h, :w]; bare = smooth(.6, .72, C.fbm(40, 82)[:h, :w]) * smooth(.5, .8, z)
    g = ramp(z * .85 + (n - .5) * .35, '#1a0f07', '#4d3414', '#96702f', '#d4a852'); g = g * (1 - bare[..., None]) + rgb('#5c2618') * bare[..., None]; col.paste(pic(g), (x0, y0)); hgt.paste(pic(.2 + .5 * z), (x0, y0)); rgh.paste(pic(.36 + .3 * (1 - z) + .2 * bare), (x0, y0))

    # ------------------------------------------------------------------ radiator: old enamel, chipped down to rust
    x0, y0, w, h = RECT['enamel']; yy = (np.mgrid[0:h, 0:w][0] / h); a, b, st = C.fbm(9, 85)[:h, :w], C.fbm(46, 86)[:h, :w], np.repeat(C.fbm(60, 87)[7:8, :w], h, 0); chip = smooth(.6, .635, .55 * a + .45 * b + .06 * smooth(.6, 1, yy)); halo_ = smooth(.55, .62, .55 * a + .45 * b + .06 * smooth(.6, 1, yy)); streak = smooth(.52, .7, st) * smooth(.25, .95, yy + .3 * (a - .5))
    g = rgb('#7f8170') * (.72 + .5 * a[..., None]); g = g * (1 - .5 * streak[..., None]) + rgb('#5a3018') * .5 * streak[..., None]; g = g * (1 - .6 * halo_[..., None]) + rgb('#6a3a1c') * .6 * halo_[..., None]; g = g * (1 - chip[..., None]) + rgb('#241812') * (.7 + .8 * b[..., None]) * chip[..., None]
    col.paste(pic(g), (x0, y0)); hgt.paste(pic(.55 - .16 * chip), (x0, y0)); rgh.paste(pic(.42 + .4 * np.maximum(chip, streak) + .12 * a), (x0, y0))

    x0, y0, w, h = RECT['plate']; S = 4; t = Image.new('RGB', (w * S, h * S), '#b3a988'); d = ImageDraw.Draw(t); u = w * S / 100; N_ = '#1c2c4c'; d.rounded_rectangle((3 * u, 3 * u, 97 * u, h * S - 3 * u), 5 * u, outline=N_, width=int(2.4 * u)); d.rounded_rectangle((8 * u, 8 * u, 92 * u, 64 * u), 3 * u, fill=N_)
    g = Image.new('L', (int(80 * u), int(80 * u)), 0); q = ImageDraw.Draw(g); q.arc((14 * u, 25 * u, 66 * u, 77 * u), 205, 335, fill=255, width=int(9 * u)); [q.rounded_rectangle(((k - 9.5) * u, 37 * u, (k + 9.5) * u, 54 * u), 4 * u, fill=255) for k in (17, 63)]; g = g.rotate(38, resample=Image.BICUBIC).resize((int(66 * u), int(66 * u))); t.paste('#c9bf9f', (int(17 * u), int(-1 * u)), g)  # handset
    t = arr(t.resize((w, h), Image.LANCZOS)); yy, xx = np.mgrid[0:h, 0:w]; edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)); a, b = C.fbm(16, 95)[:h, :w], C.fbm(60, 96)[:h, :w]; k = .6 * a + .4 * b + .1 * smooth(12, 0, edge); chip, halo_ = smooth(.655, .67, k), smooth(.59, .66, k); drip = np.repeat(C.fbm(120, 97)[9:10, :w], h, 0); drip = smooth(.5, .72, drip) * smooth(.2, .9, yy / h + .5 * (a - .5))
    t = t * (.8 + .36 * a[..., None]); t = t * (1 - .35 * drip[..., None]) + rgb('#6a4526') * .35 * drip[..., None]; t = t * (1 - .55 * halo_[..., None]) + rgb('#6a3a1c') * .55 * halo_[..., None]; t = t * (1 - chip[..., None]) + rgb('#1f1510') * (.7 + .8 * b[..., None]) * chip[..., None]; col.paste(pic(t), (x0, y0)); hgt.paste(pic(.55 - .1 * chip), (x0, y0)); rgh.paste(pic(.24 + .5 * chip + .14 * a + .2 * drip), (x0, y0))
    x0, y0, w, h = RECT['corner']; yy, xx = (np.mgrid[0:h, 0:w] + .5) / h * 2 - 1; r_, t_ = np.hypot(xx, yy), np.arctan2(yy, xx); petal = lambda n, off: np.abs(np.cos(n * (t_ + off) / 2))
    leaf = lambda n, off, r1, z0: z0 * np.sqrt(np.clip(1 - (r_ / (r1 * (.62 + .38 * petal(n, off)))) ** 6, 0, 1)) * (.62 + .38 * petal(n, off) ** 1.5) * (.55 + .45 * smooth(0, r1, r_)) - .1 * smooth(.1, .0, 1 - petal(n, off)) * (r_ < r1 * .8)
    z = np.maximum.reduce([leaf(4, 0, 1.3, .74), leaf(8, 0, .74, .98), np.sqrt(np.clip(1 - (r_ / .24) ** 2, 0, 1)), .7 * smooth(.9, .95, np.maximum(np.abs(xx), np.abs(yy)))]); n = C.fbm(14, 83)[:h, :w]; g = ramp(z * .9 + (n - .5) * .35, '#1a0f07', '#4d3414', '#96702f', '#d4a852'); col.paste(pic(g), (x0, y0)); hgt.paste(pic(.2 + .45 * z), (x0, y0)); rgh.paste(pic(.36 + .3 * (1 - z)), (x0, y0))

    # ------------------------------------------------------------------ labels
    x0, y0, w, h = RECT['label']; t, d = sheet(w, h, '#c4b896', random.Random(5)); d.rectangle((0, 0, w, 58), fill=RED); d.text((w / 2, 30), 'RE:NASCIDO', font=F(26, 'Cutive-Regular'), fill='#d8ccaa', anchor='mm'); r = random.Random(3)
    def flame(cx, cy, s, c=RED): d.polygon([(cx + px * s, cy + py * s) for px, py in ((0, -1.1), (.28, -.45), (.45, -.62), (.62, .1), (.45, .62), (0, .8), (-.45, .62), (-.62, .1), (-.35, -.3), (-.2, -.15))], fill=c)
    for k in range(3): bx = 10 + k * 75; d.rectangle((bx, 72, bx + 70, 148), outline=INK, width=3)
    d.ellipse((30, 84, 54, 108), outline=INK, width=5); d.line((42, 108, 42, 138), fill=INK, width=5); d.line((42, 138, 62, 138), fill=INK, width=4); d.polygon([(96, 104), (124, 92), (124, 126)], fill=INK); d.line((124, 109, 146, 109), fill=INK, width=4); flame(197, 118, 24)
    flame(48, 204, 34); d.rectangle((96, 172, w - 12, 184), fill=INK); lines(d, 96, 194, w - 110, 4, 12, r, INK, 4); d.rectangle((0, 254, w, h), fill='#2a2a2a'); d.text((w / 2, 278), '1998', font=F(34), fill='#c4b896', anchor='mm'); col.paste(t, (x0, y0)); rgh.paste(110, (x0, y0, x0 + w, y0 + h))
    x0, y0, w, h = RECT['gauge']; t, d = sheet(w, h, '#cfc8b4', random.Random(6)); d.arc((14, 14, w - 14, h - 14), 200, 262, fill=RED, width=14); d.arc((14, 14, w - 14, h - 14), 262, 318, fill='#4f7a48', width=14); d.arc((14, 14, w - 14, h - 14), 318, 340, fill='#b8963a', width=14); d.line((w / 2, h / 2, w * .2, h * .4), fill=INK, width=6); d.ellipse((w / 2 - 8, h / 2 - 8, w / 2 + 8, h / 2 + 8), fill=INK); col.paste(t, (x0, y0)); rgh.paste(40, (x0, y0, x0 + w, y0 + h))
    x0, y0, w, h = RECT['card']; t, d = sheet(w, h, '#c4b896', random.Random(7)); d.rectangle((6, 6, w - 6, h - 6), outline=INK, width=2); d.text((w / 2, 46), '08-1998', font=F(34, 'Cutive-Regular'), fill=INK, anchor='mm'); lines(d, 26, 84, w - 52, 2, 13, random.Random(8), FADED, 4); col.paste(t, (x0, y0))
    # directory: white pictograms pressed into black felt
    x0, y0, w, h = RECT['directory']; f = C.value(1000, 9)[:h, :w]; q = pic(rgb('#1a1d1f') * (.8 + .5 * f[..., None])); d = ImageDraw.Draw(q); L = '#c9c0a6'; G = '#b08a42'; r = random.Random(2)
    d.text((w / 2, 46), 'RE:NASCIDO', font=F(54, 'Cutive-Regular'), fill=G, anchor='mm'); d.line((30, 86, w - 30, 86), fill=G, width=4)
    def icon(k, cx, cy):
        R = lambda a, b, c_, e, **o: d.rectangle((cx + a, cy + b, cx + c_, cy + e), **({'fill': L} | o)); O = lambda a, b, s, **o: d.ellipse((cx + a - s, cy + b - s, cx + a + s, cy + b + s), **({'fill': L} | o)); Q = lambda *p, c_=L: d.polygon([(cx + a, cy + b) for a, b in p], fill=c_)
        if k == 'desk': O(0, -18, 9); Q((-15, 6), (-9, -8), (9, -8), (15, 6)); R(-26, 6, 26, 24)
        elif k == 'key': O(-14, 0, 13, fill=None, outline=L, width=6); R(-2, -4, 28, 4); R(14, 4, 19, 14); R(23, 4, 28, 12)
        elif k == 'star': Q(*[((26 if i % 2 == 0 else 10.5) * math.sin(PI * i / 5), -(26 if i % 2 == 0 else 10.5) * math.cos(PI * i / 5)) for i in range(10)])
        elif k == 'phone': Q((-26, -6), (-18, -20), (18, -20), (26, -6), (14, -4), (10, -11), (-10, -11), (-14, -4)); Q((-20, 20), (-10, -4), (10, -4), (20, 20)); O(0, 8, 6, fill='#1a1d1f')
        elif k == 'aid': R(-8, -24, 8, 24); R(-24, -8, 24, 8)
        elif k == 'stairs': Q((-26, 24), (-26, 12), (-12, 12), (-12, 0), (2, 0), (2, -12), (16, -12), (16, -24), (28, -24), (28, 24))
        elif k == 'men': O(0, -20, 8); R(-10, -10, 10, 10); R(-9, 10, -2, 28); R(2, 10, 9, 28)
        elif k == 'books': R(-22, -20, -10, 22); R(-7, -14, 3, 22); Q((6, -16), (15, -20), (26, 18), (17, 22))
    def arrow(cx, cy, a): d.polygon([(cx + 24 * (px * math.cos(a) - py * math.sin(a)), cy + 24 * (px * math.sin(a) + py * math.cos(a))) for px, py in ((1, 0), (.1, -.8), (.1, -.28), (-1, -.28), (-1, .28), (.1, .28), (.1, .8))], fill=G)
    for j, (floor, ks, a) in enumerate((('3', ('books', 'key'), -PI / 2), ('2', ('star', 'phone'), -PI / 2), ('1', ('desk', 'aid'), 0), ('1', ('stairs', 'men'), PI), ('0', ('key',), PI / 2))):
        y = 150 + j * 112; d.text((62, y), floor, font=F(84, 'Cutive-Regular'), fill=L, anchor='mm'); [icon(k, 164 + i * 92, y) for i, k in enumerate(ks)]; lines(d, 304, y - 12, 90, 2, 20, r, L, 6, False); arrow(432, y, a); d.line((30, y + 56, w - 30, y + 56), fill='#4c4a42', width=2)
    col.paste(q, (x0, y0)); hgt.paste(q.convert('L').point(lambda v: 110 + v // 3), (x0, y0)); rgh.paste(pic(.95 - .4 * arr(q.convert('L'))), (x0, y0))

    # ------------------------------------------------------------------ years of dust, damp and cigarettes over everything
    c = arr(col); n, m = C.fbm(6, 91), C.fbm(22, 92); stain = smooth(.56, .74, n); c = c * (1 - .26 * stain[..., None] * (1 - rgb('#c49a5c'))) * (.88 + .24 * m[..., None])
    paint.save('halldeco', c, arr(rgh), arr(hgt.filter(ImageFilter.GaussianBlur(.7))) + .006 * C.value(900, 93) * (arr(rgh) > .5), 2.2, web=1024, quality=84)


if __name__ == '__main__': textures()
