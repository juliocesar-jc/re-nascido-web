"""The puzzle at the foot of the statue: an old brass plate with three sockets, the three medals that go in them, and the stone door they open.

The drawings (reliefs, engraving, wear) are in reliefs.py, which has to run once before this:   SCRIPT=reliefs.py scene/run.sh tex
Plate and medals are built flat, x to the right, y up the slope and z out of it, and share their numbers with the painting.
"""
import math
import random

from mathutils.geometry import delaunay_2d_cdt
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import Delaunay

import kit
from kit import NODES, T, Vector, box, lathe, np, part, quad
from reliefs import EDGE, FLOOR, GAP, HALF, KEY, NAMES, RING, SCREWS, SIZE, TILE, UNIT as R, H, W

PI = math.pi
PLAT, SZ = .6, -12.2                                # as in station.py: raised floor, and the middle of the pedestal
FZ, TILT = SZ + 2.2, math.atan2(.38, .41)           # front of the pedestal, and the slope of the block that carries the plate
GROUND = .012                                       # height of the ground of the medals. One unit of theirs is R metres
LOCK = KEY * R + .0015                              # half width of the notch: the lug of a medal, and some play
FRONT_TRIS, BACK_TRIS = 6100, 520


# ---------------------------------------------------------------- tools
def strips(rows, n, closed=True):
    """Faces between rows of n points. Rows go inwards and points counter-clockwise: the faces look at the viewer."""
    return [(k * n + i, k * n + (i + 1) % n, k * n + n + (i + 1) % n, k * n + n + i) for k in range(rows - 1) for i in range(n if closed else n - 1)]


def area(p, a, b, c):
    return (p[b][0] - p[a][0]) * (p[c][1] - p[a][1]) - (p[b][1] - p[a][1]) * (p[c][0] - p[a][0])


def inside(p, loop):
    q, k = np.asarray(p, float), np.asarray(loop, float); a, b = k, np.roll(k, -1, 0); x, y = q[:, :1], q[:, 1:]; dy = b[:, 1] - a[:, 1]
    return (((a[:, 1] > y) != (b[:, 1] > y)) & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / np.where(dy == 0, 1e-12, dy) + a[:, 0])).sum(1) % 2 == 1


def panel(lines, dots, outer, holes=()):
    """Triangles of a face with the given lines [(points (x, y, z), closed)] as edges, and loose points in between."""
    v, e = [], []
    for pts, closed in lines: o, n = len(v), len(pts); v += pts; e += [(o + i, o + (i + 1) % n) for i in range(n if closed else n - 1)]
    v += dots; p, _, f, src, _, _ = delaunay_2d_cdt([Vector(q[:2]) for q in v], e, [], 0, 1e-6)
    out = [(q[0], q[1], v[s[0]][2] if s else 0) for q, s in zip(p, src)]; f = [t if area(out, *t) > 0 else t[::-1] for t in map(tuple, f) if abs(area(out, *t)) > 1e-10]; c = [(sum(out[i][0] for i in t) / 3, sum(out[i][1] for i in t) / 3) for t in f]
    keep = inside(c, [q[:2] for q in outer])
    for k in holes: keep &= ~inside(c, [q[:2] for q in k])
    return out, [t for t, k in zip(f, keep) if k]


def scatter(weight, n):
    """About n points of a square picture, closer to each other where the weight is higher (error diffusion). Pixels, as (column, row)."""
    w = weight * n / weight.sum(); k = w.shape[0]; e = np.pad(w, 1).tolist(); out = []
    for j in range(1, k + 1):
        s = 1 if j % 2 else -1
        for i in range(1, k + 1)[::s]:
            v = e[j][i]; on = v > .5; d = v - on
            if on: out.append((i - 1, j - 1))
            e[j][i + s] += d * .4375; e[j + 1][i - s] += d * .1875; e[j + 1][i] += d * .3125; e[j + 1][i + s] += d * .0625
    return out


# ---------------------------------------------------------------- the medals
def tile(x, y, px, py, size, flip=1):
    """Place in the atlas of a point of a medal, for a drawing whose corner is at px, py and that has size pixels."""
    k = SIZE * 2; return (px + (flip * x / HALF * .5 + .5) * size) / k, 1 - (py + (.5 - y / HALF * .5) * size) / k


def outline():
    """Edge of a medal, in radii: a disc with a lug on top."""
    n, a = 92, math.asin(KEY); return [(KEY, math.cos(a)), (KEY * .9, 1.043), (-KEY * .9, 1.043)] + [(math.cos(PI / 2 + a + (2 * PI - 2 * a) * i / n), math.sin(PI / 2 + a + (2 * PI - 2 * a) * i / n)) for i in range(n)]


def relief(name, tris, rim):
    """Triangles over a height map: many where it curves, few where it is flat. Heights of the map, in radii."""
    h = np.load(f'{kit.CACHE}/plaque-{name}.npy'); at = lambda x, y: map_coordinates(h, [(.5 - np.asarray(y) / HALF * .5) * SIZE - .5, (np.asarray(x) / HALF * .5 + .5) * SIZE - .5], order=1, mode='nearest')
    k = 256; g = gaussian_filter(h, 2)[SIZE // k // 2::SIZE // k, SIZE // k // 2::SIZE // k]; gy, gx = np.gradient(g); bend = sum(np.abs(a) for q in (gx, gy) for a in np.gradient(q)); bend = gaussian_filter(bend, .8)
    y, x = np.mgrid[0:k, 0:k]; x, y = ((x + .5) / k * 2 - 1) * HALF, (1 - (y + .5) / k * 2) * HALF; w = (np.minimum(bend, np.percentile(bend, 97)) ** .75 + .05 * bend.max() ** .75) * (np.hypot(x, y) < .975)
    p = [tuple(q) for q in rim] + [(((i + .5) / k * 2 - 1) * HALF, (1 - (j + .5) / k * 2) * HALF) for i, j in scatter(w, (tris + len(rim)) // 2)]
    f = np.array([t if area(p, *t) > 0 else t[::-1] for t in Delaunay(np.array(p)).simplices.tolist()]); f = f[inside(np.array(p)[f].mean(1), rim)]; return p, at(*np.array(p).T), [tuple(t) for t in f.tolist()]


def medal(g, i, m):
    """Medal i lying on its back at the origin of m: the relief, the milled edge, and the other side."""
    o = outline(); n = len(o); q = part(g, 'medallion'); inset = lambda k: [(x * k, y * k) for x, y in o]
    p, z, f = relief(NAMES[i], FRONT_TRIS, inset(.988)); z = GROUND + z * .1 * R; q.add([(x * R, y * R, c) for (x, y), c in zip(p, z)], f, m, [tile(x, y, i % 2 * SIZE, i // 2 * SIZE, SIZE) for x, y in p])
    rim = z[:n]; v = [(x * .988 * R, y * .988 * R, c) for (x, y), c in zip(o, rim)] + [(x * R, y * R, c - .0016) for (x, y), c in zip(o, rim)] + [(x * R, y * R, .0016) for x, y in o] + [(x * .988 * R, y * .988 * R, 0) for x, y in o]
    # the picture of the edge goes round eight times, forwards and backwards, so that it has no seam
    turn = lambda k: abs((k * 8 / n) % 2 - 1); top = 1.5 + i / 6
    q.add(v + [v[k * n] for k in range(4)], [(a, b, c, d) for k in range(3) for j in range(n) for a, b, c, d in [(k * n + n + j, k * n + n + (j + 1) % n, k * n + (j + 1) % n, k * n + j)]], m,
          [(.75 + .25 * (.02 + .96 * turn(j)), 1 - (top + (.008, .030, .140, .160)[k]) / 2) for k in range(4) for j in range(n)] + [(.75, 0)] * 4)
    p, z, f = relief('back', BACK_TRIS, inset(.988)); z = np.clip(.40 - z, -.02, .5) * .045 * R; z[:n] = 0; q.add([(x * R, y * R, c) for (x, y), c in zip(p, z)], [t[::-1] for t in f], m, [tile(x, y, SIZE + i % 2 * SIZE // 2, SIZE + i // 2 * SIZE // 2, SIZE // 2, -1) for x, y in p])


# ---------------------------------------------------------------- the plate
def skin(v, f, m, uv=None):
    """Adds faces of the plate. Its picture is cut in two halves, so the faces of each half get their own points."""
    uv = uv or [q[:2] for q in v]; k = TILE[1]
    for s in (-1, 1):
        use = [t for t in f if sum(v[i][0] for i in t) * s > 0]; ids = sorted({i for t in use for i in t}); new = {a: b for b, a in enumerate(ids)}; x0 = -TILE[0] if s < 0 else TILE[0] - k
        part('obj', 'plaque').add([v[i] for i in ids], [tuple(new[i] for i in t) for t in use], m, [((uv[i][0] - x0) / k, (.75 if s < 0 else .25) + uv[i][1] / k) for i in ids])


def border(e, z, wear):
    """Rounded rectangle, e inside the edge of the plate. Even number of points on every side: one falls on the middle."""
    w, h, r = W - e, H - e, max(.0015, .016 - e); out = []
    for q, (sx, sy, n) in enumerate(((1, 1, 14), (-1, 1, 4), (-1, -1, 14), (1, -1, 4))):
        c = [(sx * (w - r) + r * math.cos(PI / 2 * (q + i / 3)), sy * (h - r) + r * math.sin(PI / 2 * (q + i / 3))) for i in range(4)]; out += c; a = c[-1]
        b = {0: (-a[0], a[1]), 1: (a[0], -a[1]), 2: (-a[0], a[1]), 3: (a[0], -a[1])}[q]; out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n)]
    return [(x * (1 - a), y * (1 - a * 3), z - b) for (x, y), (a, b) in zip(out, wear)]


def socket(cx, m):
    """Raised ring, deep bore with the notch of the key, and the bottom. Gives back the outline that the face of the plate has to leave free."""
    a = LOCK / .1555; A = sorted([2 * PI * i / 48 for i in range(48)] + [PI / 2 + s * k for s in (-1, 1) for k in (a, a + .012)]); n = len(A); key = [abs(t - PI / 2) < a + .001 for t in A]
    rows = [[(r, z)] * n for r, z in RING[:5]] + [[(.1665, .0387) if k else RING[5] for k in key], [(.1655, .036) if k else RING[6] for k in key], [(.1655, FLOOR) if k else (.1555, FLOOR) for k in key]]
    P = lambda r, t: (cx + r * math.cos(t), r * math.sin(t)); v = [(*P(r, t), z) for row in rows for (r, z), t in zip(row, A)]; paint = [r for r, _ in RING] + [.1485]
    skin(v, strips(8, n), m, [P(r, t) for r in paint for t in A])
    rr = (None, .125, .07); v = [(*P((.1655 if k else .1555) if r is None else r, t), FLOOR) for r in rr for k, t in zip(key, A)]; f = strips(3, n)
    skin(v + [(cx + s * 1e-6, 0, FLOOR) for s in (-1, 1)], f + [(2 * n + i, 2 * n + (i + 1) % n, 3 * n + (math.cos(A[i] + .01) > 0)) for i in range(n)], m, [P(r or .1455, t) for r in rr for t in A] + [(cx, 0)] * 2)
    return [(*P(RING[0][0], t), RING[0][1]) for t in A]


def plate(m=None):
    """Thick cast plate on the slope of the pedestal, with its three medals. The site brings the medals here one by one."""
    m = m or T(0, 2.33, FZ - .13, rx=-(PI / 2 - TILT)); r = random.Random(4); wear = [(r.uniform(0, .0007), r.choice((0, 0, 0, .0004, .0012))) for _ in range(48)]
    rows = [border(0, -.006, [(0, 0)] * 48)] + [border(e, z, wear) for e, z in EDGE[:-1]] + [border(*EDGE[-1], [(0, 0)] * 48)]
    skin([p for q in rows for p in q], strips(len(rows), 48), m, [p[:2] for q in [border(.025, 0, wear)] + rows[1:] for p in q])          # the sides show the picture of the border again: straight down it would be one stretched line
    holes = [socket((i - 1) * GAP, m) for i in range(3)]; z = EDGE[-1][1]; edge = rows[-1]; free = lambda x, y: abs(x) < W - .045 and abs(y) < H - .045 and min(math.hypot(x - c, y) for c in (-GAP, 0, GAP)) > .190
    dots = [(c + q * math.cos(t), q * math.sin(t), z) for c in (-GAP, 0, GAP) for q, n in ((.198, 40), (.222, 32)) for t in np.linspace(0, 2 * PI, n + 1)[:-1]] + [(sx * x, y, z) for sx in (-1, 1) for x in (.70, .745, .79) for y in np.linspace(-.17, .17, 8)]
    dots = [d for d in dots if free(*d[:2])]; seam = [([(0, s * .184, z), (0, s * (H - EDGE[-1][0]), z)], False) for s in (-1, 1)]; v, f = panel([(edge, True)] + [(k, True) for k in holes] + seam, dots, edge, holes); skin(v, f, m)
    for x, y in SCREWS: k = 14; v = [(x + q * math.cos(2 * PI * i / k), y + q * math.sin(2 * PI * i / k), z + d) for q, d in ((.0125, -.001), (.0118, .0022), (.0085, .0042), (.0001, .0050)) for i in range(k)]; skin(v, strips(4, k), m)
    for i, name in enumerate(NAMES): p = m @ Vector(((i - 1) * GAP, 0, FLOOR + .015)); NODES[name] = [p.x, p.y, p.z, TILT - PI / 2]; medal(f'obj@{name}', i, m @ T((i - 1) * GAP, 0, FLOOR + .0006))


# ---------------------------------------------------------------- the stone door
def arch(e=0.0, y0=PLAT - .02):
    """Outline of the door, e inside its edge."""
    n = 26; w, a = .612 - e, .492 - e; y0 += e
    return [(-w + 2 * w * i / 10, y0) for i in range(10)] + [(w, y0 + (1.5 - y0) * i / 8) for i in range(8)] + [(w * math.cos(PI * i / n), 1.5 + a * math.sin(PI * i / n)) for i in range(n + 1)] + [(-w, 1.5 - (1.5 - y0) * i / 8) for i in range(1, 8)]


def dressed(v):
    """The door is one stone and takes the clean part of a texture that has no joints. Metres, with some depth for the sides."""
    return [(x + z + 1.86, y + z - .26) for x, y, z in v]


def slab(m=None):
    """The stone that closes the passage, cut from one piece. Its emblem is carved into it, so it can slide down into the floor: nothing stands out."""
    NODES['passage'] = [0, PLAT, FZ - .12]; m = m or T(0, 0, FZ - .085); r = random.Random(6); lines, dots, cuts, cx, cy = [], [], [], 0, 1.27
    def ring(q, z, n=72, a=0.0): lines.append(([(cx + q * math.cos(a + 2 * PI * i / n), cy + q * math.sin(a + 2 * PI * i / n), z) for i in range(n)], True))
    edge = arch(.010); n = len(edge); chip = [r.choice((0, 0, 0, .2, .6, 1)) * r.uniform(.006, .022) for _ in range(n)]; c = (0, 1.3)
    edge = [(x + (c[0] - x) * k * 1.6, y + (c[1] - y) * k * 1.6, 0) for (x, y), k in zip(edge, chip)]; lines.append((edge, True))
    for e, z in ((.052, 0), (.058, -.008), (.064, -.008), (.070, 0)): lines.append(([(x, y, z) for x, y in arch(e)], True))      # line that follows the edge
    # sunk disc: ring, star of eight rays with a ridge, and a boss with a heartbeat
    for q, z in ((.455, 0), (.441, -.032), (.414, -.032), (.404, -.006), (.374, -.006), (.362, -.034)): ring(q, z)
    B, D = .142, -.034; ring(B, -.003, 64); root = [D] * 64; rays = []
    for k in range(16):  # long, short and thin rays. Their roots rise out of the foot of the boss
        i, L, w, top = k * 4, (.350, .200, .275, .200)[k % 4], 2 - k % 2, .015 if k % 2 else .028; a = 2 * PI * i / 64; q = B + .008
        for e in range(-w, w + 1): root[(i + e) % 64] = D + top * (1 - abs(e) / w)
        P = lambda r_, t: (cx + r_ * math.cos(a + t), cy + r_ * math.sin(a + t))
        for e in (-w, 0, w): b, tip = (*P(q, e * 2 * PI / 64), D + (0 if e else top)), (*P(L, 0), D); rays.append(([tuple(b[j] + (tip[j] - b[j]) * t for j in range(3)) for t in np.linspace(.03, 1 if e == 0 else .97, 7 if k % 2 == 0 else 4)], False))
    lines.append(([(cx + (B + .008) * math.cos(2 * PI * i / 64), cy + (B + .008) * math.sin(2 * PI * i / 64), z) for i, z in enumerate(root)], True)); lines += rays
    beat = [(-.122, 0), (-.064, 0), (-.046, .024), (-.030, 0), (-.018, -.020), (.004, .092), (.028, -.062), (.044, 0), (.122, 0)]; h = .0085; sides = {-1: [], 1: []}
    for i, p in enumerate(beat):
        ds = [np.subtract(b, a) for a, b in ((beat[max(i - 1, 0)], p), (p, beat[min(i + 1, len(beat) - 1)])) if a != b]; ns = [np.array([-d[1], d[0]]) / np.hypot(*d) for d in ds]; q = ns[0] if len(ns) == 1 else (ns[0] + ns[1]) / max(.42, 1 + ns[0] @ ns[1])
        for s in (-1, 1): sides[s].append((cx + p[0] + q[0] * h * s, cy + p[1] + q[1] * h * s, -.003))
    lines += [(sides[1] + sides[-1][::-1], True), ([(cx + x, cy + y, -.020) for x, y in beat], False)]
    for pts in ([(.262, 1.838), (.300, 1.808), (.291, 1.776), (.338, 1.736), (.331, 1.700), (.352, 1.664)], [(-.535, .90), (-.470, .868), (-.452, .822), (-.372, .790), (-.340, .742), (-.262, .716)]):        # cracks: they open across their own direction, or the steep ones close up
        k = len(pts); d = np.subtract(pts[-1], pts[0]); nx, ny = np.array([-d[1], d[0]]) / np.hypot(*d) * .0035; o = [math.sin(PI * i / (k - 1)) for i in range(k)]
        cuts.append([(x - nx * q, y - ny * q, 0) for (x, y), q in zip(pts, o)] + [(x + nx * q, y + ny * q, 0) for (x, y), q in list(zip(pts, o))[-2:0:-1]]); lines += [(cuts[-1], True), ([(x, y, -.005) for x, y in pts[1:-1]], False)]
    # loose points for the light: close to the edges of the carving, wide on the flat stone
    dots += [(cx + q * math.cos(2 * PI * i / k), cy + q * math.sin(2 * PI * i / k), z) for q, k, z in ((.472, 60, 0), (.510, 48, 0), (.355, 48, D), (.325, 40, D)) for i in range(k)] + [(x + r.uniform(-.01, .01), y + r.uniform(-.01, .01), 0) for x in np.linspace(-.50, .50, 13) for y in np.linspace(PLAT + .10, 1.86, 16)]
    flat = [d[:2] for d in dots]; ok = inside(flat, arch(.082))
    for k in cuts: ok &= ~inside(flat, [q[:2] for q in k])
    def clear(d):
        q, t = math.hypot(d[0] - cx, d[1] - cy), (math.atan2(d[1] - cy, d[0] - cx) - PI / 2) % (PI / 4); t = min(t, PI / 4 - t)
        return q > .466 if d[2] == 0 else t > .06
    dots = [d for d, k in zip(dots, ok) if k and clear(d)]; v, f = panel(lines, dots, edge)
    # the dirt of a century stays in the deepest parts: they take a dark patch of the same texture, and the star reads from afar
    for deep, uv in ((False, dressed), (True, lambda p: [(.896 + (x - cx) * .95, 2.314 + (y - cy) * .95) for x, y, _ in p])):
        t = [q for q in f if all(v[i][2] < D + .003 for i in q) == deep]; ids = sorted({i for q in t for i in q}); new = {a: b for b, a in enumerate(ids)}; p = [v[i] for i in ids]
        part('obj@passage', 'plaster').add(p, [tuple(new[i] for i in q) for q in t], m, uv(p))
    o = arch(); back = -.115; rows = [[(x, y, back) for x, y in arch(.006)], [(x, y, back + .006) for x, y in o], [(x, y, -.010 - k * .6) for (x, y), k in zip(o, chip)], edge]
    v = [p for q in rows for p in q]; part('obj@passage', 'plaster').add(v, strips(4, n), m, dressed(v)); part('obj@passage', 'plaster').add(rows[0], [tuple(range(n))[::-1]], m, dressed(rows[0]))


def place():
    """The slot in the floor: a worn brass sill in front of it, and stone down its sides."""
    x0, y0 = .612, PLAT + .004; m = T(0, 0, FZ)
    prof = [(.020, y0 - .012), (.020, y0 - .002), (.018, y0), (-.004, y0), (-.006, y0 - .002), (-.010, y0 - .002), (-.012, y0), (-.048, y0), (-.050, y0 - .002), (-.054, y0 - .002), (-.056, y0), (-.076, y0 - .0005), (-.080, y0 - .004), (-.080, y0 - .03)]
    k, n = len(prof), 14; r = random.Random(3); v = [(-x0 + 2 * x0 * i / n, y - (r.uniform(0, .0016) if 1 < j < k - 2 else 0) * math.cos(PI * (i / n - .5)), z) for i in range(n + 1) for j, (z, y) in enumerate(prof)]
    part('obj', 'brass').add(v, [(i * k + j, i * k + k + j, i * k + k + j + 1, i * k + j + 1) for i in range(n) for j in range(k - 1)], m)
    for x in (-.50, -.17, .17, .50): lathe('obj', 'bronze', [(.0075, 0), (.0070, .0012), (0, .0016)], 12, m @ T(x, y0 - .0008, -.030), False)
    deep = PLAT - .78                               # lower than the shoulders of the door when it is down
    box('obj', 'concrete', -.66, .66, deep, PLAT - .001, FZ - .079, FZ - .030)
    x, y, z = .6195, PLAT - .003, FZ - .212         # the far side of the slot is the first stone of the passage: one course of the masonry, so that its joint goes over the edge
    for (ya, za), (yb, zb), h in (((deep, z), (y - .008, z), .385), ((y - .008, z), (y, z - .008), .011), ((y, z - .008), (y, z - .09), .082)): quad('obj', 'pale', (-x, ya, za), (x, ya, za), (x, yb, zb), (-x, yb, zb), 4, 2 if h > .3 else 1, uv=(2 * x, h))
    for s in (-1, 1): box('obj', 'concrete', s * .618, s * .66, deep, PLAT - .001, FZ - .30, FZ - .04)


REPLACES = {'plate': plate, 'medal': medal, 'slab': slab}


# ---------------------------------------------------------------- for the studio (preview.py)
def show_plate(m): plate(m @ T(0, .30, 0, rx=-.25))


def show_medals(m):
    for i, n in enumerate(NAMES): medal('obj', i, m @ T((i - 1) * .36, .20, 0, rx=-.12)); medal('obj', i, m @ T((i - 1) * .36, .56, 0, ry=PI))


def show_slab(m): slab(m @ T(0, -PLAT + .02, 0))


def show_lion(m): medal('obj', 0, m @ T(0, .20, 0, rx=-.12))


def show_unicorn(m): medal('obj', 1, m @ T(0, .20, 0, rx=-.12))


def show_maiden(m): medal('obj', 2, m @ T(0, .20, 0, rx=-.12))
