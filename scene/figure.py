"""A survivor with a flashlight and a handgun: the bots of the game, seen as a dark figure behind the balustrade of the gallery.

  python figure.py shadow <name> <w> <h> <spp>            the figure against a lit wall, from below: nothing but its outline
  python figure.py hall <name> <w> <h> <spp> [state]      the hall with one survivor at every place of the bots, each light on

Body and clothes are distance fields (smooth unions, folds as ripples of the radius) turned into a mesh and reduced; what is made of
straight parts (gun, flashlight, belt, pouches) is built by hand. Origin between the feet, facing +z: its right hand is at -x.
"""
import hashlib
import sys

from scipy.interpolate import PchipInterpolator

import kit
from kit import CACHE, NODES, T, Vector, box, bpy, lathe, math, np, os, part, tube

PI = math.pi
SKIN, CLOTH, HARD, GEAR = 'cardboard', 'soot', 'black', 'leather'
A = lambda *p: np.array(p, np.float32)

# ---------------------------------------------------------------- pose: a short step forward with bent knees, weight on the front leg
def foot(x, z, turn, heel=0.0):
    """Frames of a foot and of its toes: sole on y 0, ankle over the origin. The toes stay flat when the heel comes off the floor."""
    ball = T(x, 0, z, ry=turn); return ball @ T(rx=heel) @ T(0, 0, -.115), ball @ T(0, 0, -.115)


FEET = foot(.141, .364, .14), foot(-.158, -.255, -.2, .68)
HIPS = A(.092, .865, .0), A(-.092, .865, -.035)
SHOULDERS = A(.176, 1.388, .125), A(-.18, 1.38, .02)
GUN, TORCH = T(-.04, 1.33, .565), T(.1, 1.432, .425)  # centre of the grip, centre of the barrel. One higher than the other: in line they look like a rifle
HAND_R = GUN @ T(rx=.24)
HAND_L = TORCH @ T(rz=.35) @ kit.Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # mirrored, little finger towards the lens
HEAD = T(0, 1.572, .122, rx=.05)
LENS = (0, 0, .155)


def reach(a, b, la, lb, pole):
    """Middle joint of a limb that goes from a to b and bends towards the pole."""
    d = b - a; L = min(np.linalg.norm(d), (la + lb) * .995); d = d / np.linalg.norm(d); x = (la * la - lb * lb + L * L) / (2 * L)
    p = A(*pole); p = p - d * p.dot(d); return a + d * x + p / np.linalg.norm(p) * math.sqrt(max(0, la * la - x * x))


at = lambda m, *p: A(*(m @ Vector(p)))
WRISTS = at(HAND_L, -.012, -.006, -.082), at(HAND_R, -.012, -.022, -.082)
ELBOWS = reach(SHOULDERS[0], WRISTS[0], .295, .265, (.5, -1, -.1)), reach(SHOULDERS[1], WRISTS[1], .295, .265, (-.7, -1, 0))
ANKLES = at(FEET[0][0], 0, .1, 0), at(FEET[1][0], 0, .1, 0)
KNEES = reach(HIPS[0], ANKLES[0], .44, .42, (.16, 0, 1)), reach(HIPS[1], ANKLES[1], .44, .42, (-.2, 0, 1))

# ---------------------------------------------------------------- fields: negative inside, metres
norm = lambda q: np.sqrt((q * q).sum(-1))


def join(k, *ds):
    """Smooth union."""
    a = ds[0]
    for b in ds[1:]: h = np.maximum(k - np.abs(a - b), 0) / k; a = np.minimum(a, b) - h * h * k * .25
    return a


def limb(P, a, b, ra, rb, fold=0.0, joints=(), lam=.07, seed=0.0, inner=(0, .3, 1)):
    """Rounded cone. fold: height of the wrinkles, that gather around the joints (0..1 along the limb), on the inner side of the bend."""
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32); ba = b - a; L = np.linalg.norm(ba); q = P - a; t = np.clip(q @ ba / (L * L), 0, 1); c = q - t[..., None] * ba; d = norm(c); r = ra + (rb - ra) * t
    if fold:
        u = A(*inner); u = u - ba * (u @ ba) / (L * L); u = (u / np.linalg.norm(u)).astype(np.float32); v = np.cross(ba / L, u).astype(np.float32); g = np.arctan2(c @ v, c @ u); s = t * L / lam
        w = np.sqrt(np.sin(PI * (s + .3 * np.sin(1.7 * s + seed) + .4 * np.sin(g + seed) + .16 * np.sin(2 * g + seed * 2.3) + seed)) ** 2 + .03)  # round ridges, narrow valleys
        r = r + fold * (w * 1.7 - 1.1) * (.15 + sum(np.exp(-((t - j) / .28) ** 2) for j in joints)) * (.75 + .45 * np.cos(g))
    return d - r


def ball(P, c, r):
    q = (P - A(*c)) / A(*r); return (norm(q) - 1) * min(r)


# jacket over the body: height, middle z, half width, depth in front, depth behind, turn
SECTIONS = np.array([
    (.775, -.03, .196, .142, .158, -.1), (.86, -.027, .19, .136, .154, -.1), (.925, -.022, .169, .118, .136, -.11), (.965, -.014, .166, .118, .13, -.13), (1.015, .0, .181, .134, .136, -.16),
    (1.12, .02, .183, .138, .137, -.21), (1.22, .042, .188, .142, .146, -.26), (1.3, .058, .182, .132, .148, -.28), (1.37, .068, .155, .105, .13, -.28), (1.43, .078, .105, .08, .098, -.25), (1.5, .09, .066, .06, .07, -.2)])
SECTION = PchipInterpolator(SECTIONS[:, 0], SECTIONS[:, 1:])


def chest(P):
    """Coordinates of the trunk: x and z around the spine, that leans and turns, and the size of the section at that height."""
    cz, w, f, b, turn = np.moveaxis(SECTION(np.clip(P[..., 1], .775, 1.5)).astype(np.float32), -1, 0); z = P[..., 2] - cz; c, s = np.cos(turn), np.sin(turn)
    x, z = c * P[..., 0] - s * z, s * P[..., 0] + c * z; return x, z, w, np.where(z > 0, f, b)


def trunk(P, folds=True):
    x, z, w, d = chest(P); y = P[..., 1]; k = (np.abs(x / w) ** 2.4 + np.abs(z / d) ** 2.4) ** (1 / 2.4); r = 0
    if folds:  # the cloth gathers at the belt, and is pulled from the armpits
        g = np.arctan2(x, z); r = .011 * (np.abs(np.sin(5.5 * g + 9 * y + 1.2 * np.sin(2 * g + 4))) * 1.6 - 1) * (np.exp(-((y - 1.0) / .05) ** 2) + .8 * np.exp(-((y - .84) / .06) ** 2)) + .005 * np.sin(38 * y + 3 * np.sin(g * 2) + 2 * g)
    s = [limb(P, (side * .03, 1.462, .075), SHOULDERS[i] + A(0, .002, 0), .046, .062) for i, side in enumerate((1, -1))]
    return join(.05, np.maximum((k - 1) * np.minimum(w, d) - r, y - 1.47), *s)


def jacket(P):
    d = trunk(P)
    for i in (0, 1):
        s, e, w = SHOULDERS[i], ELBOWS[i], WRISTS[i]; c = w + (e - w) * .1
        n = (s + w) / 2 - e; arm = join(.03, limb(P, s, e, .067, .057, .015, (.1, 1), .085, 1.3 + i, n), limb(P, e, c, .058, .046, .014, (0, .95), .075, 2.1 + i, n))
        d = join(.045, d, join(.008, arm, limb(P, c, c + (e - w) * .13, .0475, .049)))  # with a cuff
    d = join(.04, d, *[np.maximum(limb(P, HIPS[i], KNEES[i], .104, .098), P[..., 1] - .86) for i in (0, 1)]); x, z, _, _ = chest(P); y = P[..., 1]  # the skirt lies on the thighs
    return np.maximum(np.maximum(d, .785 + .012 * np.sin(np.arctan2(x, z) * 3) - y), np.minimum(.42 * (.9 - y) - np.abs(x + .01), z))  # hem, open in front below the belt


def plates(P):
    x, z, _, _ = chest(P); y = P[..., 1]; return np.maximum(np.maximum(np.abs(x) - .14 + np.maximum(y - 1.21, 0) * .4, y - 1.325), 1.015 - y)


def vest(P):
    """Plates over the chest and the back, straps over the shoulders and a band around the ribs, all of it following the jacket."""
    x, y, plate = np.abs(chest(P)[0]), P[..., 1], plates(P); strap = np.maximum(np.abs(x - .091) - .025, 1.2 - y); band = np.abs(y - 1.1) - .055
    return np.maximum(trunk(P, False) - .011 - .016 * np.clip(-plate / .014, 0, 1), np.minimum(np.minimum(plate, strap), band))


def trousers(P):
    d = ball(P, (0, .9, -.02), (.155, .12, .115)); back = (0, 0, -1)
    for i in (0, 1):
        h, k, a = HIPS[i], KNEES[i], ANKLES[i]; up = lambda t: a + (k - a) * t
        leg = join(.05, limb(P, h, k, .096, .07, .008, (0, 1), .11, 3.3 + i, back), limb(P, k, up(.42), .07, .066, .009, (0, 1), .1, .7 + i, back))
        d = join(.05, d, join(.025, leg, limb(P, up(.42), up(.33), .067, .074), limb(P, up(.33), up(.22), .073, .05)))  # the end is tucked into the boot and falls over it
    return d


def boot(P, i):
    """The sole is in parts, so that it can bend with the toes: heel block, arch, ball, toes."""
    m, toes = FEET[i]; q, t = [P @ np.array(f.to_3x3(), np.float32) + A(*f.inverted().translation) for f in (m, toes)]; slab = lambda p, c, h, *s: np.maximum(join(.02, *s), np.abs(p[..., 1] - c) - h)
    upper = join(.035, limb(q, (0, .056, -.05), (0, .06, -.03), .041, .043), limb(q, (0, .075, .01), (.002, .05, .1), .047, .041), limb(t, (.003, .049, .1), (.007, .042, .155), .044, .038), limb(P, ANKLES[i], ANKLES[i] + (KNEES[i] - ANKLES[i]) * .4, .05, .058, .003, (0, .4), .05))
    heel = slab(q, .015, .015, limb(q, (0, .015, -.052), (0, .015, -.028), .047, .046)); arch = slab(q, .022, .008, limb(q, (0, .022, -.03), (.002, .022, .09), .04, .045))
    return np.minimum(np.minimum(upper, np.minimum(heel, arch)), np.minimum(np.maximum(slab(q, .014, .014, limb(q, (.002, .014, .075), (.003, .014, .115), .046, .05)), q[..., 2] - .118), np.maximum(slab(t, .014, .014, limb(t, (.003, .014, .115), (.008, .014, .16), .05, .045)), .112 - t[..., 2])))


# ---------------------------------------------------------------- head, in its own frame: the middle of the skull, face towards +z
skull = lambda q: join(.03, ball(q, (0, .024, -.014), (.074, .09, .095)), ball(q, (0, -.03, .032), (.06, .078, .062)))


def head(q):
    s = q * A(1, 1, 1); s[..., 0] = np.abs(q[..., 0]); d = skull(q)
    d = join(.026, d, limb(s, (.05, -.05, .004), (.012, -.103, .07), .019, .0185), limb(s, (.046, -.016, .05), (.035, -.03, .062), .016, .018))  # jaw, cheekbones
    d = join(.012, d, limb(s, (.012, .02, .089), (.042, .02, .072), .0095, .0085))  # brow
    d = -join(.016, -d, ball(s, (.031, -.003, .099), (.017, .012, .017)))  # eye sockets
    d = join(.01, d, limb(q, (0, .01, .089), (0, -.027, .107), .0065, .0095), ball(s, (.0105, -.031, .096), (.008, .0075, .011)), limb(s, (0, -.056, .0885), (.02, -.059, .078), .0068, .004), limb(s, (0, -.07, .0865), (.017, -.068, .077), .0075, .004))
    d = join(.008, d, np.maximum(ball(s, (.0785, -.006, -.008), (.0095, .031, .02)), -ball(s, (.0895, -.002, -.003), (.009, .019, .0115))))  # ears
    return join(.03, d, limb(q, (0, -.05, -.02), (0, -.2, -.05), .055, .06), limb(s, (.055, -.045, -.022), (.02, -.17, .0), .012, .012))


def gaze():
    """Eyebrows and eyes: dark patches that lie on the face."""
    z = np.linspace(.13, .04, 181, dtype=np.float32); v, f = [], []
    for s in (-1, 1):
        for row in ([(.01, .015), (.01, .024), (.029, .022), (.029, .03), (.047, .017), (.048, .021)], [(.018, -.005), (.018, -.001), (.032, -.009), (.031, .005), (.045, -.004), (.045, 0)]):
            o = len(v); f += [[o + k for k in (q if s > 0 else q[::-1])] for q in ((0, 2, 3), (0, 3, 1), (2, 4, 5), (2, 5, 3))]
            for x, y in row: d = head(np.stack([np.full_like(z, x), np.full_like(z, y), z], -1)); v.append(at(HEAD, s * x, y, float(z[np.argmax(d < 0)]) + .0015))
    return np.array(v), np.array(f)


def locks():
    """Short hair combed back and to one side, as thick strands that lie on the skull and lift at the tip: root, middle, tip, radius"""
    r = np.random.default_rng(11); C, R = A(0, .024, -.013), A(.0765, .108, .099); on = lambda q, k: C + q / np.linalg.norm(q) * R * k
    out = [(A(x, .068 + d, .057 - abs(x) * .3), A(x + .012, .1 + d, .044 - abs(x) * .3 + d), on(A(x * 8 + .35, 1, .3), 1.05 + d * 4), .0105) for x, d in ((-.054, .003), (-.031, -.007), (-.008, .006), (.016, -.006), (.04, .005))]
    for up, n in ((.5, 10), (.82, 9), (1.12, 6), (1.42, 3)):
        for a in np.linspace(-PI, PI, n, False) + r.uniform(-.2, .2, n) + up * 2:
            p = A(math.sin(a) * math.cos(up), math.sin(up), math.cos(a) * math.cos(up))
            if p[2] > (.25 if up < .7 else .5): continue  # the forehead
            flow = A(.45, 0, -1) if up > .7 else A(.1, -1, -.55); flow = flow - p * flow.dot(p); flow *= r.uniform(.42, .56) / np.linalg.norm(flow); lift = r.uniform(.02, .06) + .05 * (up > 1)
            out.append((on(p, .97), on(p + flow * .55, 1), on(p + flow * 1.1, 1 + lift), .0115 if up > .7 else .0095))
    return out


def hair(q):
    x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]; ease = lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))
    inside = np.maximum(y - .063 + 1.2 * np.maximum(.045 - z, 0), np.minimum(.012 - z, .8 * (y - np.maximum(.028 + .9 * z, -.056))))  # how far from the hairline, at the forehead and at the nape
    d = skull(q) - (-.007 + .012 * ease((inside + .003) / .016) + .011 * ease((y - .045) / .07) * (.8 + 2.2 * z))
    return join(.007, d, *[join(.004, limb(q, a, b, .005, r), limb(q, b, c, r, .0045)) for a, b, c, r in locks()])


# ---------------------------------------------------------------- hands, in the frame of what they hold: the bar goes along y, the forearm comes from -z
def hand(P, m, rx, rz, trigger=False):
    inv = m.inverted(); q = P @ np.array(inv.to_3x3(), np.float32).T + A(*inv.translation); w = (-.012, -.022 if trigger else -.006, -.082); palm, tips = [], []
    ring = lambda g, y, o: (-math.cos(g) * (rx + o), y, math.sin(g) * (rz + o))
    for i, (y, s) in enumerate(((.032, .97), (.011, 1), (-.01, .97), (-.03, .88))):
        k = ring(-.42, y, .014); palm.append(limb(q, (w[0], w[1] + y * .35, w[2]), k, .0185, .0145))
        path = [k, (-.021, y + .006, rz + .016), (-.019, y + .012, rz + .042), (-.017, y + .012, rz + .06)] if trigger and not i else [k, ring(.75, y - .001, .016 * s), ring(1.95, y - .003, .0105), ring(2.95, y - .004, .009)]
        tips.append(join(.004, *[limb(q, path[j], path[j + 1], (.0118 - .0008 * j) * s, (.011 - .0008 * j) * s) for j in range(3)]))
    thumb = join(.006, limb(q, (.0, w[1] + .016, -.058), (rx + .008, .024, -rz * .5 - .012), .0165, .014), limb(q, (rx + .008, .024, -rz * .5 - .012), (rx + .0115, .037, rz * .4), .0135, .0115), limb(q, (rx + .0115, .037, rz * .4), (rx + .0095, .041, rz * .4 + .026), .0115, .0095))
    return join(.007, join(.012, *palm, thumb), *tips)


def glove(P, i):
    w, e = WRISTS[i], ELBOWS[i]; return join(.02, hand(P, (HAND_L, HAND_R)[i], *((.0145, .0145), (.0135, .025))[i], i == 1), limb(P, w, w + (e - w) * .2, .031, .036))


# ---------------------------------------------------------------- from fields to triangles
def skin(field, lo, hi, h, n, hidden=None):
    """Surface nets on a grid of step h, without what is hidden by another field, reduced to about n triangles."""
    P = np.stack(np.meshgrid(*[np.arange(a, b + h, h, np.float32) for a, b in zip(lo, hi)], indexing='ij'), -1); d = field(P).astype(np.float32); s = d < 0
    C = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]; cut = lambda a, c: a[tuple(slice(o, o + z - 1) for o, z in zip(c, a.shape))]
    S = sum(cut(s, c).astype(np.int8) for c in C); cell = np.argwhere((S > 0) & (S < 8)); number = np.full(S.shape, -1); number[tuple(cell.T)] = np.arange(len(cell))
    v, c = np.zeros((len(cell), 3)), np.zeros(len(cell))
    for a in C:
        for x in range(3):
            if a[x]: continue
            b = list(a); b[x] = 1; da, db = d[tuple((cell + a).T)], d[tuple((cell + b).T)]; k = (da < 0) != (db < 0)
            p = np.tile(np.array(a, float), (len(cell), 1)); p[k, x] = (da / np.where(k, da - db, 1))[k]; v += p * k[:, None]; c += k
    v = (cell + v / c[:, None]) * h + np.array(lo); f = []
    for x in range(3):
        y, z = (x + 1) % 3, (x + 2) % 3; e = np.eye(3, dtype=int)[x]; q = [slice(None)] * 3; q[x] = slice(0, -1); r = q.copy(); r[x] = slice(1, None)
        g = np.argwhere(s[tuple(q)] != s[tuple(r)]); g = g[(g[:, y] > 0) & (g[:, z] > 0) & (g[:, y] < s.shape[y] - 1) & (g[:, z] < s.shape[z] - 1)]
        Y, Z = np.eye(3, dtype=int)[y], np.eye(3, dtype=int)[z]; w = np.stack([number[tuple((g + o).T)] for o in (-Y - Z, -Z, 0 * Y, -Y)], 1); out = s[tuple(g.T)]; f.append(np.where(out[:, None], w, w[:, ::-1]))
    f = np.concatenate(f)
    if hidden: f = f[~(hidden(v.astype(np.float32)) < 0)[f].all(1)]
    me = bpy.data.meshes.new('s'); me.from_pydata(v.tolist(), [], f.tolist()); o = bpy.data.objects.new('s', me); bpy.context.collection.objects.link(o)
    k = o.modifiers.new('d', 'DECIMATE'); k.ratio, k.use_collapse_triangulate = n / (2 * len(f)), True; e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    used = np.unique([i for p in e.polygons for i in p.vertices]); new = {int(i): k for k, i in enumerate(used)}
    out = np.array([tuple(e.vertices[int(i)].co) for i in used]), np.array([[new[i] for i in p.vertices] for p in e.polygons])
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me); bpy.data.meshes.remove(e); return out


def sculpt():
    """The soft parts, as {name-material: (vertices, triangles)}. They take a while, so they are kept in the cache until this file changes."""
    file, key = f'{CACHE}/figure-mesh.npz', hashlib.md5(open(__file__, 'rb').read()).hexdigest()
    if not os.path.exists(file) or str(np.load(file)['key']) != key:
        J, H = lambda P: jacket(P) + .014, np.array(HEAD.inverted().to_3x3(), np.float32).T; to_head = lambda f: lambda P: f(P @ H + A(*HEAD.inverted().translation))
        S = {f'jacket-{CLOTH}': skin(jacket, (-.48, .76, -.2), (.5, 1.54, .56), .0065, 1360, lambda P: np.maximum(plates(P) + .03, vest(P) + .012)),
             f'vest-{HARD}': skin(vest, (-.25, .99, -.18), (.25, 1.56, .27), .006, 270, J),
             f'trousers-{CLOTH}': skin(trousers, (-.32, .1, -.45), (.32, 1.0, .45), .0075, 600, J),
             f'head-{SKIN}': skin(to_head(head), (-.12, 1.36, -.01), (.12, 1.7, .26), .0036, 370, lambda P: np.minimum(J(P), to_head(hair)(P) + .003)),
             f'hair-{CLOTH}': skin(to_head(hair), (-.13, 1.46, -.03), (.13, 1.74, .26), .004, 440, lambda P: to_head(head)(P) + .004)}
        S[f'gaze-{CLOTH}'] = gaze()
        for i in (0, 1):
            w = WRISTS[i]; S[f'glove{i}-{GEAR}'] = skin(lambda P: glove(P, i), w - .13, w + A(.12, .15, .19), .0034, 235, J)
            c = at(FEET[i][0], 0, .1, .04); S[f'boot{i}-{HARD}'] = skin(lambda P: boot(P, i), c - A(.14, .18, .26), c + A(.14, .3, .24), .005, (185, 235)[i], lambda P: trousers(P) + .008)
        np.savez(file, key=key, **{f'{k}/{x}': a for k, p in S.items() for x, a in zip('vf', p)})
    d = np.load(file); return {k[:-2]: (d[k], d[k[:-1] + 'f']) for k in d.files if k.endswith('/v')}


# ---------------------------------------------------------------- the hard parts
def on(y, a, out=0.0, lean=0.0):
    """A place on the trunk at the height y and the angle a (0 in front, towards its left): z comes out of the cloth."""
    cz, w, f, b, turn = SECTION(y); s, c = math.sin(a), math.cos(a); k = (abs(s / w) ** 2.4 + abs(c / (f if c > 0 else b)) ** 2.4) ** (-1 / 2.4) + out
    return T(0, y, cz, ry=turn) @ T(s * k, 0, c * k, ry=a, rx=lean)


def loft(g, mat, rings, m):
    """A closed solid through rings of points."""
    n, k = len(rings[0]), len(rings) - 1; v = [p for r in rings for p in r]
    part(g, mat).add(v, kit.outward(v, [tuple(range(n - 1, -1, -1)), tuple(range(k * n, k * n + n))] + [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for j in range(k) for i in range(n)]), m)


def strap(g, mat, m, field, frame, half, out, n):
    """A belt pulled tight around a field, in the plane y 0 of the frame."""
    a, t = np.arange(n) * 2 * PI / n, np.arange(.03, .3, .001, np.float32); v = []
    for y in (-half, half):
        r = t[np.argmax(field((np.stack([np.sin(a)[:, None] * t, np.full((n, len(t)), y), np.cos(a)[:, None] * t], -1) @ np.array(frame.to_3x3()).T + A(*frame.translation)).astype(np.float32)) > 0, 1)]; r = np.maximum(r, (np.roll(r, 1) + np.roll(r, -1)) / 2)
        v.append([[(math.sin(b) * (q + o), y, math.cos(b) * (q + o)) for o in ((-.006, out) if y < 0 else (out, -.006))] for b, q in zip(a, r)])
    v = [p for low, high in zip(*v) for p in low + high]
    part(g, mat).add(v, kit.outward(v, [(i * 4 + k, (i + 1) % n * 4 + k, (i + 1) % n * 4 + k + 1, i * 4 + k + 1) for i in range(n) for k in range(3)]), m @ frame)


def pouch(g, m, w, h, d):
    """Pocket with a flap, hanging from y 0 down, its back on z 0, a little narrower in front."""
    loft(g, GEAR, [[(s * (w / 2 - .12 * z), y, z) for z, y in ((0, 0), (d * .8, .002), (d + .005, -.007), (d + .005, -h * .38), (d, -h * .42), (d, -h + .012), (d - .012, -h), (0, -h))] for s in (-1, 1)], m)


def handgun(g, m):
    """Origin in the middle of the grip, the barrel looks at +z."""
    box(g, HARD, -.0135, .0135, .052, .084, -.05, .142, m, .004); box(g, HARD, -.0115, .0115, .034, .053, -.036, .128, m)  # slide, frame
    loft(g, HARD, [[(x, y, z) for x, z in ((-.0135, a + .009), (-.0135, b - .009), (-.007, b), (.007, b), (.0135, b - .009), (.0135, a + .009), (.007, a), (-.007, a))] for y, a, b in ((.04, -.036, .018), (.012, -.036, .014), (-.066, -.05, -.004))], m)  # grip
    tube(g, HARD, [(0, .036, .064), (0, .012, .06), (0, .006, .04), (0, .012, .02)], .0036, 4, m)  # trigger guard
    for z, w in ((-.042, .009), (.132, .003)): box(g, HARD, -w, w, .083, .0905, z, z + .008, m)


def flashlight(g, m):
    """Origin in the middle of the barrel, the lens looks at +z."""
    lathe(g, 'steel', [(.0125, -.104), (.0152, -.098), (.0152, -.076), (.0138, -.07), (.0138, .072), (.0235, .104), (.0248, .112), (.0248, .154), (.0205, .148)], 10, m @ T(rx=PI / 2))


def collar(g, mat, m):
    """Turned up at the back, open at the throat. Two sides and an edge."""
    n = 12; v, f = [], []
    for i in range(n + 1):
        a = PI + (i / n - .5) * 2 * PI * .83; k = abs(i / n - .5) * 2; s, c = math.sin(a), math.cos(a); h = .062 - .014 * k ** 2 + .004 * math.sin(i * 2.1)
        for r, y in ((.074, -.03), (.078, .02), (.087, h), (.081, h + .004), (.069, .02), (.066, -.03)): v.append((s * r * 1.02, 1.455 - .035 * max(0, c) + y, .083 + c * r * 1.05 + .16 * y))
    f = [(i * 6 + k, (i + 1) * 6 + k, (i + 1) * 6 + k + 1, i * 6 + k + 1) for i in range(n) for k in range(5)] + [tuple(range(6)), tuple(range(n * 6 + 5, n * 6 - 1, -1))]
    part(g, mat).add(v, kit.outward(v, f), m)


def figure(m, g='obj'):
    for k, (v, f) in sculpt().items(): part(g, k.split('-')[1]).add(v.tolist(), f.tolist(), m)
    handgun(g, m @ GUN); flashlight(g, m @ TORCH); collar(g, CLOTH, m)
    strap(g, GEAR, m, trunk, T(0, .945, SECTION(.945)[0], ry=SECTION(.945)[4]), .021, .009, 18); box(g, 'steel', -.026, .026, -.022, .022, .01, .022, m @ on(.945, 0), .003)
    for a, w, h, d in ((.72, .06, .1, .036), (1.2, .06, .1, .036), (2.55, .13, .1, .052), (-2.5, .08, .12, .045)): pouch(g, m @ on(.962, a, .008), w, h, d)
    for a in (-.5, 0, .5): pouch(g, m @ on(1.15, a, .024, -.05), .066, .115, .03)
    r = m @ on(1.27, 2.5, .024); loft(g, HARD, [[(x, y, z) for z, y in ((0, .05), (.026, .05), (.036, .04), (.036, -.08), (.028, -.09), (0, -.09))] for x in (-.03, .03)], r); tube(g, HARD, [(.016, .045, .018), (.017, .1, .016), (.019, .19, .01)], .0062, 5, r, .0042)  # radio
    h, k = Vector(HIPS[1].tolist()), Vector(KNEES[1].tolist()); y = (h - k).normalized(); x = Vector((-1, 0, -.12)); x = (x - y * x.dot(y)).normalized(); z = y.cross(x); o = h.lerp(k, .45)  # holster on the right thigh
    t = m @ kit.Matrix([(z[i], y[i], x[i], o[i]) for i in range(3)] + [(0, 0, 0, 1)])
    loft(g, GEAR, [[(x * s, (y + .02) * s - .02, z) for x, y in ((-.05, .085), (.045, .085), (.05, .03), (.03, .012), (.026, -.12), (-.016, -.125), (-.04, 0))] for z, s in ((.07, 1), (.103, 1), (.113, .84))], t); box(g, GEAR, -.022, .022, .06, .26, .09, .1, t @ T(rx=-.06))
    for y in (.045, -.075): strap(g, GEAR, m, trousers, m.inverted() @ t @ T(0, y, 0), .014, .006, 10)


def place():
    x, y, z = TORCH @ Vector(LENS); NODES['bot'] = [0, -60, 0]; NODES['botlamp'] = [x, y - 60, z]; figure(T(0, -60, 0), 'obj@bot')


# ---------------------------------------------------------------- pictures
def shadow(name, w, h, spp):
    """The figure in front of a lit wall, in the dark: three turns, seen from below."""
    kit.reset(); [figure(T(x, 0, 0, ry=a)) for x, a in ((-1.25, -.75), (0, -1.6), (1.25, .35))]; kit.quad('shell', 'white', (-9, -4, -3), (9, -4, -3), (9, 6, -3), (-9, 6, -3), 4, 4); kit.assemble()
    kit.light('AREA', (0, 1.2, -1.6), 700, (.6, .82, 1), .1, (0, 1.4, -3), shape='RECTANGLE', size=7, size_y=3); kit.world((.36, .72, .92), .02); kit.photo(name, w, h, spp, ((0, -1.6, 8.6), (0, 1.02, 0), 16, (.5, .5)))


# Where the site puts them (WIDE in src/scene/patrol.ts): feet x, y, z, where they look in degrees and the height of what they look at
SPOTS = [(6.42, 4.62, -4.1, -74, 1.5), (4.7, .36, -3.8, -128, 4.4), (4.5, 2.44, -12, -20, .8), (6.42, 4.62, -13.1, -66, 2), (5.7, 4.62, -18.2, -14, 1.2)]


def hall(name, w, h, spp, state='storm'):
    """The hall as the page shows it while the text speaks of the bots: one survivor at each place, all in one dark material, and what their lights reach."""
    import figure as piece
    import station
    M = [T(x, y, z, ry=math.radians(a), rx=max(-.14, min(.16, math.atan2(y + 1.45 - to, 9)))) for x, y, z, a, to in SPOTS]; lens = TORCH @ Vector(LENS); home = piece.place

    def crowd():
        home(); [figure(m, 'x') for m in M]
        for k in [k for k in kit.PARTS if k[0] == 'x']: q = kit.PARTS.pop(k); part('obj', CLOTH).add(q.v, q.f)
    piece.place = crowd; station.build()
    for m in M: kit.light('SPOT', m @ (lens + Vector((0, 0, .02))), 2500, (.86, .94, 1), .02, m @ (lens + Vector((0, 0, 9))), spot_size=.34, spot_blend=.5)
    station.state(state); eye = (-2.7, 1.62, 4.1); kit.photo(name, w, h, spp, (eye, (3.3, 5.1, -9), 38, (.62, .56)))
    for k, i in (('gallery', 0), ('ramp', 1), ('stairs', 2)): kit.photo(f'{name}-{k}', w * 2 // 3, h, spp, (eye, (SPOTS[i][0], SPOTS[i][1] + .95, SPOTS[i][2]), 13, (.5, .5)))


if __name__ == '__main__':
    a = sys.argv[1:]
    {'shadow': shadow, 'hall': hall}[a[0]](a[1], *map(int, a[2:5]), *a[5:])
