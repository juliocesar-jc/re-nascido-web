"""Drawings of the plate under the statue: the reliefs of the three medals (a lion, a unicorn and a young woman) and the face of the old brass plate.
Original work, sculpted as height maps: no picture is read.

  python reliefs.py draw [lion unicorn maiden back plate]     quick look -> cache/plaque-<name>-draft.png (numbers only, no Blender)
  python reliefs.py tex                                        heights -> cache/plaque-*.npy, and the textures 'medallion' and 'plaque'

Clay goes on in the order of a sculptor: volumes, features, then locks of hair laid one over the other, each with its own strands.
On a medal one unit is its radius, on the plate it is a metre. A height of 1 is DEPTH units.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ('lion', 'unicorn', 'maiden')
PI = math.pi
HALF, SIZE = 1.06, 1024                 # half of the picture of a medal in radii, and its pixels
KEY = .075                              # half width of the lug on top of the medals, which fits the notch of the socket


# ---------------------------------------------------------------- tools
def canvas(w, h, px, depth):
    """Working area of w x h pixels, px pixels in one unit, with the origin in the middle."""
    global X, Y, RR, AA, PX, DEPTH
    j, i = np.mgrid[0:h, 0:w]; X, Y, PX, DEPTH = (i + .5 - w / 2) / px, (h / 2 - j - .5) / px, px, depth; RR, AA = np.hypot(X, Y), np.arctan2(Y, X)


def st(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def blur(a, r):
    return gaussian_filter(a, r * PX)


def noise(size, seed, octaves=4, tall=1.0, warp=0.0):
    """Cloudy noise from 0 to 1. size = the largest spots, in units; tall stretches them downwards, warp frays their edges."""
    r = np.random.default_rng(seed); out = 0; x, y = X, Y / tall
    if warp: x, y = x + size * warp * (noise(size * .45, seed + 71, 3) - .5), y + size * warp * (noise(size * .45, seed + 72, 3) - .5)
    for o in range(octaves):
        s = size / 2 ** o; u, v = (x - x.min()) / s + 1, (y - y.min()) / s + 1; g = r.random((int(v.max()) + 3, int(u.max()) + 3)); i, j = u.astype(int), v.astype(int); a, b = st(0, 1, u - i), st(0, 1, v - j)
        out = out + .5 ** o * ((g[j, i] * (1 - a) + g[j, i + 1] * a) * (1 - b) + (g[j + 1, i] * (1 - a) + g[j + 1, i + 1] * a) * b)
    return out / (2 - .5 ** (octaves - 1))


def spline(pts, closed=False, n=20):
    """Smooth line through the points (Catmull-Rom)."""
    p = np.array(pts, float); k = len(p); t = np.linspace(0, 1, n, endpoint=False)[:, None]; out = []
    for i in range(k if closed else k - 1):
        a, b, c, d = (p[(i - 1) % k], p[i], p[(i + 1) % k], p[(i + 2) % k]) if closed else (p[i - 1] if i else 2 * p[0] - p[1], p[i], p[i + 1], p[i + 2] if i + 2 < k else 2 * p[-1] - p[-2])
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(out + ([] if closed else [p[-1:]]))


def shape(pts, soft=.004):
    """Mask of a closed outline."""
    h, w = X.shape; im = Image.new('L', (w * 2, h * 2), 0)
    ImageDraw.Draw(im).polygon([(float(x * PX + w / 2) * 2, float(h / 2 - y * PX) * 2) for x, y in spline(pts, True)], fill=255); return blur(np.asarray(im.resize((w, h), Image.BOX)) / 255., soft)


def dome(m, r):
    """Inflates a mask: a round edge r wide, then flat."""
    d = np.clip(distance_transform_edt(m > .5) / (r * PX), 0, 1); return blur((1 - (1 - d) ** 2) ** .5, .006)


def bump(cx, cy, a, b, rot=0.0, x=None):
    """Soft hill. x: use another coordinate, such as abs(X) for both halves of a face."""
    u, v = (X if x is None else x) - cx, Y - cy; c, s = math.cos(rot), math.sin(rot); return np.exp(-((u * c + v * s) / a) ** 2 - ((v * c - u * s) / b) ** 2)


def ball(cx, cy, a, b, rot=0.0, x=None):
    """Cap of an ellipsoid, 1 in the middle and 0 at the edge."""
    u, v = (X if x is None else x) - cx, Y - cy; c, s = math.cos(rot), math.sin(rot); return np.sqrt(np.clip(1 - ((u * c + v * s) / a) ** 2 - ((v * c - u * s) / b) ** 2, 0, 1))


def near(pts, reach, closed=False):
    """Pixels near a line: window, position along it (0..1), signed distance to it (positive on the left), length."""
    c = spline(pts, closed); seg = np.hypot(*np.diff(c, axis=0).T); L = seg.sum(); s = np.concatenate([[0], np.cumsum(seg)]) / L; u = np.linspace(0, 1, max(8, int(L * PX)))
    c = np.stack([np.interp(u, s, c[:, 0]), np.interp(u, s, c[:, 1])], 1); d = np.gradient(c, axis=0); d /= np.maximum(np.hypot(*d.T), 1e-9)[:, None]
    h, w = X.shape; lo, hi = c.min(0) - reach, c.max(0) + reach; j0, j1 = [int(np.clip(h / 2 - v * PX, 0, h)) for v in (hi[1], lo[1])]; i0, i1 = [int(np.clip(v * PX + w / 2, 0, w)) for v in (lo[0], hi[0])]
    k = (slice(j0, j1 + 1), slice(i0, i1 + 1)); f = X[k].shape
    if not f[0] * f[1]: return k, X[k], X[k], L
    q = np.stack([X[k].ravel(), Y[k].ravel()], 1); _, i = cKDTree(c).query(q); e = q - c[i]
    return k, (u[i] + (e * d[i]).sum(1) / L).reshape(f), (d[i, 0] * e[:, 1] - d[i, 1] * e[:, 0]).reshape(f), L


def stroke(h, pts, amp, left, right=None, ends=(.15, .15), closed=False):
    """Adds a ridge (or cuts a groove) along a line. Two widths: one flank can be sharp and the other one soft."""
    right = right or left; w, t, s, _ = near(pts, 3 * max(left, right), closed); k = 1 if closed else st(-1e-6, ends[0], t) * st(-1e-6, ends[1], 1 - t)
    h[w] += amp * np.exp(-(s / np.where(s > 0, left, right)) ** 2) * k


def lock(h, pts, w, z, thick, strands=3, cut=.28, root=.1, tip=2.2, phase=0.0, lean=0.0):
    """Lays a lock of hair: z = heights at the root, middle and tip. It gets narrow at the end, is round, and has its own strands."""
    v, t, s, L = near(pts, w * 1.3); u = np.clip(t, 0, 1); W = w * st(-.02, root, u) ** .6 * (1 - u ** tip) ** .8 + 1e-6; q = s / W
    line = .5 + .5 * np.cos(PI * strands * (q + phase + .12 * np.sin(u * 9 + phase * 7))); body = np.sqrt(np.clip(1 - q * q, 0, 1)) * (1 + lean * q)
    k = z[0] * (1 - u) * (1 - 2 * u) + 4 * z[1] * u * (1 - u) + z[2] * u * (2 * u - 1) + thick * (W / w) ** .6 * body * (1 - cut * line * (1 - q * q))
    np.maximum(h[v], np.where((np.abs(q) < 1) & (t > 0) & (t < 1), k, -9), out=h[v])


def leaf(h, pts, w, z, thick=.13, sign=1):
    """Leaf of laurel with its vein, laid on top. sign -1: cut into the metal."""
    v, u, s, _ = near(pts, w * 1.3); c = np.clip(u, .001, .999); W = w * np.sin(PI * c ** .75) + 1e-6; q = s / W; g = thick * np.sqrt(np.clip(1 - q * q, 0, 1)) - .10 * thick / .13 * np.exp(-(s / (w * .16)) ** 2) * sign
    h[v] = np.where((np.abs(q) < 1) & (u > 0) & (u < 1), np.maximum(h[v], z + g) if sign > 0 else np.minimum(h[v], z - g), h[v])


def flow(p, a, L, bend, wave, turns=1.0, ph=0.0, n=9):
    """Points of a lock that starts at p in the direction a: it bends steadily and waves on the way."""
    out, q = [p], np.array(p, float)
    for i in range(n - 1):
        t = i / (n - 1); b = a + bend * t + wave * math.sin(2 * PI * turns * t + ph); q = q + np.array([math.cos(b), math.sin(b)]) * L / (n - 1); out.append(tuple(q))
    return out


def openness(h):
    """How much of the sky each point of a height map sees: 1 on the high points, near 0 in the deep cuts."""
    out = 0
    for k in range(12):
        a, top = k * PI / 6 + .13, 0
        for r in (1, 2, 4, 7, 12, 20, 34, 56): dx, dy = round(r * math.cos(a)), round(r * math.sin(a)); top = np.maximum(top, (np.roll(h, (dy, dx), (0, 1)) - h) / math.hypot(dx, dy))
        top = top * DEPTH * PX; out = out + 1 - top / np.sqrt(1 + top * top)
    return out / 12


def ramp(t, stops):
    c = np.array([[int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)] for _, s in stops]); return np.stack([np.interp(t, [a for a, _ in stops], c[:, i]) for i in range(3)], -1)


# ---------------------------------------------------------------- the lion
def lion():
    h = np.zeros(X.shape); x = np.sqrt(X * X + 1e-4)
    def ring(n, ex, ey, L, w, z, thick, seed, bow=.34, wave=.55, big=.35):
        """One layer of the mane. Every lock leaves the head, falls with its weight and ends in a curl."""
        q = np.random.default_rng(seed)
        for i in range(n):
            a = PI / 2 - PI * (i + .5) / n
            for sx in (1, -1):
                b = a + q.uniform(-.05, .05); size = 1 + big * (q.random() - .5) * 2; l = L * size * (1 + .12 * math.cos(b)); p0 = (ex * math.cos(b), ey * math.sin(b) - .03); r0 = math.hypot(*p0)
                p = flow(p0, b + bow, l, -.95 * max(0, math.cos(b)) ** .8, wave, 1.0, .5 + q.uniform(-.35, .35), 10); far = max(math.hypot(*k) for k in p)
                if far > .815: p = [(p[0][0] + (k[0] - p[0][0]) * (.815 - r0) / (far - r0), p[0][1] + (k[1] - p[0][1]) * (.815 - r0) / (far - r0)) for k in p]
                lock(h, [(sx * k[0], k[1]) for k in p], w * (.75 + .25 * size), [k + q.uniform(-.04, .04) for k in z], thick, 3, .34, .2, 2.4, q.uniform(0, 1), .15 * sx)
    ring(16, .46, .54, .40, .070, (.08, .14, .05), .22, 1)
    ring(13, .40, .47, .38, .072, (.20, .28, .14), .25, 2)

    # face: skull, then features. sx runs over both halves
    f = .60 * ball(0, -.02, .41, .60) ** .8
    f += .12 * bump(.12, .32, .10, .12, 0, x) - .09 * bump(0, .32, .03, .16) + .13 * bump(.275, -.02, .07, .11, .2, x) - .10 * bump(.265, -.24, .05, .10, 0, x)
    f += .20 * blur(st(.115, .070, x - .030 * st(.12, -.12, Y)) * st(-.26, -.17, Y) * st(.34, .10, Y), .010)
    f -= .09 * bump(.160, .100, .070, .045, .40, x)
    shine = np.zeros(X.shape)
    f += .23 * blur(ball(.085, -.315, .165, .135, -.35, x) ** .8, .010) + .10 * bump(0, -.30, .10, .10)
    f += .17 * blur(ball(0, -.485, .12, .085) ** .8, .012)
    for sx in (1, -1):
        S = lambda *p: [(sx * a, b) for a, b in p]; L = lambda a, b: (a, b) if sx > 0 else (b, a)
        stroke(f, S((.050, .085), (.105, .175), (.195, .238), (.32, .225)), .20, *L(.055, .024), ends=(.3, .35))    # brow, sharp over the eye
        stroke(f, S((.014, .13), (.030, .22), (.085, .31)), -.08, .015)                                              # frown
        stroke(f, S((.112, .045), (.098, -.04), (.122, -.13)), -.11, .015, ends=(.25, .5))                            # tear line
        stroke(f, S((.135, -.16), (.205, -.20), (.262, -.30), (.262, -.40)), -.13, *L(.035, .018))                   # fold of the muzzle
        stroke(f, S((0, -.345), (.030, -.385), (.095, -.425), (.17, -.425), (.235, -.375), (.255, -.33)), -.46, .015, ends=(.12, .35))  # mouth
        stroke(f, S((.0, -.428), (.07, -.452), (.15, -.462)), .09, .020, ends=(.35, .3))                             # lower lip
        # the ball stands out as far as the cheek, or its socket is a black spot from afar; the lids lie over it
        eye = shape(S((.102, .034), (.138, .090), (.194, .124), (.264, .130), (.236, .074), (.172, .036)), .002); f = f * (1 - eye) + eye * (.54 + .17 * ball(sx * .184, .090, .108, .080, sx * .40))
        stroke(f, S((.092, .022), (.129, .095), (.190, .136), (.284, .142)), .17, *L(.026, .009), ends=(.1, .2)); stroke(f, S((.100, .024), (.172, .024), (.242, .068), (.276, .150)), .10, *L(.008, .022), ends=(.15, .2))
        iris = np.hypot(X - sx * .186, Y - .096); f -= .06 * np.exp(-((iris - .040) / .005) ** 2) * eye + .30 * bump(sx * .186, .100, .0155, .0155)     # iris, cut by the upper lid, and a drilled pupil as in old bronzes
        shine += eye * (.55 - .35 * st(.042, .036, iris)) + .45 * bump(sx * .205, -.02, .085, .10)
        for px, py in ((.085, -.285), (.130, -.272), (.175, -.285), (.100, -.325), (.148, -.318), (.193, -.33), (.125, -.365), (.172, -.368)): f -= .10 * bump(sx * px, py, .0085, .0085)
    nose = shape([(0, -.142), (.070, -.136), (.124, -.150), (.128, -.180), (.080, -.222), (.030, -.262), (-.030, -.262), (-.080, -.222), (-.128, -.180), (-.124, -.150), (-.070, -.136)], .004); f += .15 * nose * dome(nose, .05)
    for sx in (1, -1): stroke(f, [(sx * .040, -.222), (sx * .058, -.192), (sx * .092, -.180), (sx * .126, -.196)], -.44, .014, ends=(.2, .3))
    stroke(f, [(0, -.250), (0, -.352)], -.28, .010, ends=(.25, .1)); stroke(f, [(0, -.13), (0, -.25)], -.08, .012)
    m = shape([(0, .47), (.2, .43), (.325, .30), (.34, .10), (.325, -.08), (.31, -.27), (.24, -.46), (.10, -.56), (0, -.57), (-.10, -.56), (-.24, -.46), (-.31, -.27), (-.325, -.08), (-.34, .10), (-.325, .30), (-.2, .43)], .006)
    h = np.maximum(f, 0) * m + h * (1 - m)
    # the front of the mane grows out of the face and hides its edge
    ring(12, .345, .40, .36, .066, (.30, .52, .30), .24, 3, .42, .5, .25)
    ring(11, .300, .40, .27, .042, (.28, .56, .44), .18, 7, .30, .6, .25)
    for sx in (1, -1):  # ears, half buried in the mane
        e = ball(.365 * sx, .475, .100, .135, -.62 * sx); h = np.maximum(h, np.where(e > 0, .42 + .26 * e ** .5 - .46 * bump(.352 * sx, .458, .050, .082, -.62 * sx), 0))
        for i in range(5): lock(h, [(sx * (.265 + .026 * i), .335 + .004 * i), (sx * (.300 + .022 * i), .415), (sx * (.335 + .020 * i), .500 - .012 * i)], .022, (.50, .56, .46), .13, 2, .3, .3, 2, i * .3)
    for i in range(9):  # beard
        a = (i - 4) / 4; lock(h, [(a * .10, -.515 + .03 * a * a), (a * .15 + .014, -.60), (a * .15 - .014, -.69 + .03 * abs(a)), (a * .11, -.785 + .10 * abs(a))], .042, (.42, .56 - .06 * abs(a), .34), .19, 3, .34, .3, 2.2, i * .37)
    for i in range(6):  # forelock, parted in the middle
        for sx in (1, -1): lock(h, [(sx * (.004 + .014 * i), .325 + .016 * i), (sx * (.030 + .036 * i), .45 + .012 * i), (sx * (.075 + .058 * i), .555 - .012 * i), (sx * (.125 + .070 * i), .64 - .060 * i)], .042, (.56 - .02 * i, .68 - .03 * i, .46), .20, 3, .32, .25, 2.2, i * .3)
    return h, None, shine


# ---------------------------------------------------------------- the unicorn
def unicorn():
    h = np.zeros(X.shape); q = np.random.default_rng(4); L = .88; P0 = (-.06, .41)
    U = lambda u, v: (P0[0] + L * (.665 * u + .747 * v), P0[1] + L * (-.747 * u + .665 * v))        # along the head from the poll to the lips, and across it
    crest = [(-.085, .475), (-.25, .43), (-.42, .30), (-.555, .09), (-.645, -.16), (-.69, -.42), (-.70, -.62)]; cr = spline(crest)
    for j, n, z in ((0, 10, .10), (1, 9, .24)):  # loose hair behind the plait, in two layers, as long as the medal has room for
        for i in range(n):
            t = (i + .5 * j) / (n - .5); p = cr[int((.03 + .72 * t) * (len(cr) - 1))]; a = PI * (.84 + .30 * t); k = (.80 - math.hypot(p[0] + .045, p[1])) * (1.45 - .15 * j) * q.uniform(.88, 1.12)
            lock(h, flow(tuple(p + np.array([.06, -.05])), a - .15, k + .10, 1.25, .45, 1.0, .3 + q.uniform(-.2, .2), 10), .068, (z, z + .14, z + .02), .24, 3, .34, .1, 2.0, q.random())
    # neck, with its muscles
    m = shape(crest + [(-.62, -1.0), (.25, -1.0), (.155, -.80), (.085, -.60), (.03, -.40), (-.03, -.20), (-.055, .0), (-.02, .25)], .004); f = .16 + .34 * dome(m, .20)
    stroke(f, [(-.20, .14), (-.26, -.10), (-.265, -.36), (-.20, -.66), (-.10, -.95)], .13, .085, .050, ends=(.35, .1)); stroke(f, [(-.115, .02), (-.125, -.20), (-.085, -.46), (.0, -.74), (.08, -1)], -.15, .020, .050, ends=(.35, .1)); stroke(f, [(-.30, .05), (-.36, -.20), (-.34, -.50), (-.26, -.80)], -.10, .035, .070, ends=(.4, .1))
    f += .07 * bump(-.38, -.50, .13, .30, .15) + .06 * bump(.02, -.66, .08, .22, .3)
    for i in range(3): stroke(f, [(-.20 - .03 * i, .10 - .055 * i), (-.12 - .01 * i, .015 - .06 * i), (-.045 + .008 * i, -.025 - .065 * i)], -.075, .009, .014, ends=(.3, .3))   # skin folded at the throat
    h = np.maximum(h, f * (m > .5))
    # locks that fall over the neck
    for j, n, l in ((0, 11, .56), (1, 14, .38)):
        for i in range(n):
            t = (i + .5 * (1 - j)) / (n - 1); p = cr[int((.08 + .84 * min(1, t)) * (len(cr) - 1))]; a = -PI * (.28 + .16 * t)
            lock(h, flow(tuple(p), a + .30, (l - .14 * t) * q.uniform(.85, 1.15), -.50, .75, 1.15, .6 + q.uniform(-.35, .35), 11), .056, (.46 + .06 * j, .54 + .08 * j, .44 + .04 * j), .20, 3, .34, .12, 2.1, q.random())

    # head
    out = [U(*k) for k in ((-.02, .035), (.06, .10), (.16, .148), (.27, .158), (.40, .132), (.55, .104), (.70, .088), (.83, .086), (.93, .088), (1.0, .064), (1.043, .015), (1.040, -.030), (1.012, -.052), (1.008, -.082), (.965, -.118), (.90, -.126), (.84, -.106),
                          (.74, -.118), (.60, -.150), (.48, -.205), (.38, -.262), (.26, -.292), (.15, -.268), (.07, -.19), (.0, -.09))]
    m = shape(out, .003); f = .42 + .30 * dome(m, .13)
    hb = lambda u, v, a, b, r=0.0: bump(*U(u, v), a, b, r - .843)
    f += .17 * blur(ball(*U(.27, -.125), .160, .150, -.843) ** .8, .008) - .06 * hb(.27, -.13, .07, .06)                     # cheek
    f += .10 * hb(.94, -.02, .10, .075) + .08 * hb(.92, -.105, .035, .03) - .10 * hb(.68, -.045, .13, .04) - .09 * hb(.55, -.13, .10, .03)
    S = lambda *p: [U(*k) for k in p]
    stroke(f, S((.38, -.025), (.50, -.018), (.64, -.022)), .14, .035, .014, ends=(.25, .5))                                    # bone under the eye
    stroke(f, S((.34, .088), (.55, .062), (.80, .045)), .09, .030, .030); stroke(f, S((.12, .10), (.24, .108), (.36, .075)), .12, .03, .016, ends=(.3, .3))
    f -= .13 * hb(.16, .055, .05, .025)                                                                                          # hollow over the eye
    eye = shape(S((.245, .040), (.275, .078), (.320, .082), (.362, .052), (.330, .026), (.285, .022)), .002); f = f * (1 - eye) + eye * (.60 + .20 * ball(*U(.302, .052), .062, .046, -.75))
    stroke(f, S((.225, .028), (.265, .084), (.322, .092), (.385, .048)), .17, .018, .008, ends=(.2, .2)); stroke(f, S((.225, .032), (.280, .012), (.335, .018), (.385, .050)), .09, .008, .018, ends=(.2, .2))
    f -= .32 * bump(*U(.310, .056), .019, .015, -.8); stroke(f, S((.215, .055), (.262, .108), (.325, .116)), -.07, .010)
    stroke(f, S((.885, .046), (.905, .062), (.950, .052), (.968, .020), (.940, -.002)), .15, .014, .020, ends=(.3, .3))        # nostril
    stroke(f, S((.892, .030), (.920, .046), (.950, .032), (.945, .008)), -.42, .013, ends=(.2, .2))
    stroke(f, S((1.045, -.042), (.98, -.044), (.91, -.054), (.845, -.072)), -.30, .010, ends=(.01, .3)); stroke(f, S((.99, -.012), (.93, -.022), (.88, -.034)), .06, .016)
    f -= .05 * hb(.80, -.088, .05, .012)
    h = np.where(m > .5, f * m + h * (1 - m), h)

    # plait along the crest: two rows of lobes that cross
    seg = np.hypot(*np.diff(cr, axis=0).T); s = np.concatenate([[0], np.cumsum(seg)]); K = 25
    def on(t, o):
        t = np.clip(t, 0, s[-1]); p = np.array([np.interp(t, s, cr[:, 0]), np.interp(t, s, cr[:, 1])]); g = np.array([np.interp(t + .01, s, cr[:, 0]), np.interp(t + .01, s, cr[:, 1])]) - np.array([np.interp(t - .01, s, cr[:, 0]), np.interp(t - .01, s, cr[:, 1])]); g /= np.hypot(*g) + 1e-9
        return tuple(p + np.array([-g[1], g[0]]) * o)
    for i in range(K):
        t = (i - .5) * s[-1] / K * 1.06; e = 1 if i % 2 else -1; w = .072
        lock(h, [on(t - .035, -e * w * .35), on(t + .005, e * w * .55), on(t + .055, e * w * .80), on(t + .105, e * w * .25), on(t + .135, -e * w * .25)], .040, (.52, .80, .50), .24, 3, .30, .3, 3, .2)
    # ears and forelock
    for dx, dy, z in ((.085, -.030, .30), (0, 0, .72)):
        e = [(-.115, .415), (-.125, .52), (-.075, .635), (-.008, .720), (.022, .620), (.024, .50), (-.005, .415)]; m = shape([(a + dx, b + dy) for a, b in e], .003); g = z + .20 * dome(m, .05)
        stroke(g, [(-.030 + dx, .43 + dy), (-.038 + dx, .53 + dy), (-.012 + dx, .665 + dy)], -.40, .030, .018, ends=(.25, .25)); h = np.where(m > .5, np.maximum(h, g) if z < .5 else g * m + h * (1 - m), h)
    for i in range(8):
        a = i / 7; d = q.uniform(.85, 1.15); lock(h, [(-.060 + .100 * a, .455 - .020 * a), (-.030 + .110 * a, .405 - .030 * a), (-.075 + .110 * a, .320 - .010 * a), (-.125 + .115 * a - .02 * d, .235 - .060 * a * d), (-.075 + .080 * a, .150 - .035 * a - .03 * d)], .036, (.72, .86 - .10 * abs(a - .6), .64), .20, 3, .34, .15, 1.7, i * .4)
    # the horn breaks the frame of the medal
    a = np.array(U(.165, .118)); b = a + np.array([.53, .848]) * .52; v, t, o, _ = near([tuple(a), tuple((a + b) / 2), tuple(b)], .07); W = .046 * (1 - np.clip(t, 0, 1)) + .006; k = o / W
    g = .52 + .34 * np.sqrt(np.clip(1 - k * k, 0, 1)) * (1 - .30 * np.clip(t, 0, 1)) * (1 - .42 * (.5 + .5 * np.cos(2 * PI * (t * 11 + .42 * k))) ** 2); h[v] = np.where((np.abs(k) < 1) & (t > 0) & (t < 1), np.maximum(g, h[v] * (t < .1)), h[v])
    over = np.zeros(X.shape); over[v] = st(1.15, .9, np.abs(k)) * (t > 0) * (t < 1); return h, over, eye * .6


# ---------------------------------------------------------------- the young woman, drawn towards the right and turned over at the end
def maiden():
    h = np.zeros(X.shape); q = np.random.default_rng(9); K = (-.455, .055)
    for i in range(2): lock(h, [(K[0] + .02, K[1] - .06), (-.545 - .03 * i, -.14), (-.475 - .07 * i, -.30), (-.575 - .04 * i, -.46 + .05 * i)], .040, (.20, .26, .10), .10, 1, .25, .2, 3, .5 * i)   # ends of the ribbon
    face = [(.03, .50), (.17, .485), (.262, .425), (.296, .330), (.304, .255), (.299, .212), (.318, .150), (.350, .090), (.377, .052), (.374, .026), (.348, .006), (.319, -.008), (.317, -.030), (.341, -.052), (.342, -.070), (.319, -.084), (.336, -.104), (.330, -.128),
            (.304, -.146), (.312, -.178), (.306, -.215), (.265, -.243), (.195, -.236), (.135, -.232), (.108, -.300), (.108, -.400), (.150, -.500), (.30, -.60), (.30, -.9), (-.5, -.9), (-.42, -.55), (-.30, -.42), (-.265, -.25), (-.26, .0), (-.25, .3)]
    m = shape(face, .003); f = .26 + .38 * dome(m, .15)
    jaw = shape([(.03, .50), (.17, .49), (.27, .43), (.31, .25), (.36, .05), (.33, -.05), (.33, -.13), (.32, -.22), (.27, -.25), (.17, -.232), (.075, -.165), (.005, -.085), (-.03, .03), (-.12, .3)], .012); f += .15 * jaw                 # the head stands before the neck
    f += .09 * bump(.165, .035, .085, .085, .4) - .05 * bump(.215, -.075, .035, .05) + .07 * bump(.272, -.185, .045, .04) + .07 * bump(.20, .36, .09, .08)
    stroke(f, [(.318, .235), (.27, .262), (.20, .262), (.125, .225)], .10, .014, .024, ends=(.25, .4))                          # brow
    f -= .16 * bump(.222, .182, .055, .028, .1) + .10 * bump(.285, .195, .020, .03)
    eye = shape([(.164, .160), (.194, .184), (.228, .196), (.258, .184), (.252, .162), (.224, .152), (.192, .151)], .002); f = f * (1 - eye) + eye * (.52 + .15 * ball(.215, .172, .058, .038))
    stroke(f, [(.134, .150), (.176, .186), (.226, .206), (.268, .186)], .15, .014, .007, ends=(.3, .15)); stroke(f, [(.142, .154), (.186, .144), (.224, .145), (.254, .158)], .06, .007, .014, ends=(.3, .3)); stroke(f, [(.142, .192), (.186, .218), (.228, .229), (.264, .212)], -.06, .008)
    f -= .21 * bump(.240, .175, .012, .017)
    stroke(f, [(.300, .060), (.292, .032), (.305, .008), (.332, .010)], -.13, .012, .016, ends=(.35, .2)); f += .06 * bump(.330, .040, .024, .022) - .15 * bump(.350, .016, .013, .007)   # wing of the nose
    stroke(f, [(.350, -.078), (.315, -.080), (.285, -.074), (.262, -.082)], -.18, .008, ends=(.01, .3)); f += .07 * bump(.315, -.058, .028, .014, .15) + .09 * bump(.312, -.108, .030, .016); f -= .06 * bump(.252, -.082, .014, .018); f -= .07 * bump(.300, -.143, .03, .012)
    stroke(f, [(-.12, -.06), (-.03, -.24), (.06, -.42), (.10, -.52)], .12, .035, .025, ends=(.3, .15)); f -= .08 * bump(.115, -.52, .03, .03); f += .05 * bump(.085, -.33, .035, .05)
    for y in (-.33, -.405): stroke(f, [(.115, y), (.05, y - .022), (-.03, y - .012)], -.030, .009, ends=(.1, .6))
    h = np.where(m > .5, f * m + h * (1 - m), h)
    # ear, under the hair, with a drop
    e = ball(-.035, .060, .050, .085, -.12); h = np.where(e > 0, np.maximum(h, .72 + .12 * e ** .5), h)
    stroke(h, [(-.005, .095), (-.020, .045), (-.030, .010)], -.26, .016, ends=(.2, .3)); stroke(h, [(-.055, .10), (-.062, .055), (-.045, .015)], -.10, .009); g = ball(-.038, -.058, .022, .028); h = np.maximum(h, np.where(g > 0, .72 + .18 * g, 0))

    # hair: a cap, then waves that go back to the knot
    m = shape([(.275, .43), (.20, .565), (.06, .625), (-.12, .628), (-.29, .545), (-.40, .40), (-.44, .20), (-.40, .02), (-.30, -.04), (-.16, .02), (-.06, .09), (.02, .12), (.085, .20), (.13, .31), (.20, .39)], .004); h = np.maximum(h, (.30 + .40 * dome(m, .16)) * (m > .5))
    A, B = [(.262, .440), (.150, .580), (-.03, .635), (-.225, .570), (-.38, .38), (-.45, .15)], [(.035, .070), (.0, .125), (-.09, .140), (-.21, .075), (-.33, .03), (-.43, .03)]
    line = spline([(.262, .440), (.185, .375), (.125, .285), (.085, .185), (.035, .070)])
    for i in range(11):  # they wave together, each one a little over the next
        t = 1 - i / 10; p = [np.array(a) * t + np.array(b) * (1 - t) for a, b in zip(A, B)]; p[0] = line[int((1 - t) * (len(line) - 1))]; e = .022 * (1 - t ** 4)
        for k in (1, 2, 3, 4): d = p[min(k + 1, 5)] - p[k - 1]; p[k] = p[k] + np.array([-d[1], d[0]]) / np.hypot(*d) * e * (-1) ** k
        lock(h, [tuple(k) for k in p], .046, (.60 + .03 * (i % 2), .72 - .10 * abs(t - .45) + .03 * (i % 2), .56), .24, 3, .30, .07, 6, i * .31, .25)
    for i in range(3): lock(h, [(.255 - .03 * i, .470), (.130, .600 - .012 * i), (-.05, .652 - .016 * i), (-.24, .580 - .018 * i), (-.38, .41 - .01 * i), (-.44, .22)], .026, (.62, .74, .60), .20, 3, .34, .07, 6, i * .4)
    for i in range(3): lock(h, [(-.27 + .03 * i, .0), (-.20 + .02 * i, -.13), (-.29 + .03 * i, -.27 - .02 * i), (-.225 - .04 * i, -.42 + .06 * i), (-.285 - .02 * i, -.52 + .11 * i)], .036, (.62, .64, .46), .20, 3, .34, .15, 2.4, i * .4)      # curls on the nape
    lock(h, [(.055, .115), (.075, .040), (.040, -.020), (.068, -.075), (.050, -.115)], .017, (.72, .76, .66), .12, 2, .3, .2, 2)
    # the knot: locks wound round each other
    for i in range(9):
        a = i * 2 * PI / 9; lock(h, [(K[0] + rr * math.cos(a + d), K[1] + rr * 1.06 * math.sin(a + d)) for rr, d in ((.05, 0), (.105, .45), (.145, 1.05), (.150, 1.75), (.125, 2.35))], .052, (.60, .64, .40), .24, 3, .34, .2, 3, i * .37)
    for i in range(5): a = i * 2 * PI / 5 + .3; lock(h, [(K[0] + rr * math.cos(a + d), K[1] + rr * math.sin(a + d)) for rr, d in ((.012, 0), (.050, .7), (.074, 1.6), (.066, 2.6))], .036, (.78, .74, .62), .20, 3, .3, .2, 3, i * .3)
    # laurel, with pairs of leaves that point to the forehead
    stem = spline([(-.375, .215), (-.335, .385), (-.215, .520), (-.050, .580), (.115, .550), (.240, .460)]); stroke(h, [tuple(k) for k in stem[::20]] + [tuple(stem[-1])], .16, .016)
    for i in range(10):
        t = i / 9; j = int(t * (len(stem) - 8)); p, d = stem[j], stem[j + 6] - stem[j]; a = math.atan2(d[1], d[0])
        for e in (1, -1): leaf(h, flow(tuple(p), a + e * .75, .135 * (1 - .22 * t), -e * .75, 0, n=5), .031, .86 + .02 * t)
        if i % 2: g = ball(p[0] + .02 * math.sin(a), p[1] - .02 * math.cos(a), .017, .017); h = np.maximum(h, np.where(g > 0, .92 + .14 * g, 0))
    # robe: folds that fall round the neck, held by a brooch
    m = shape([(-.27, -.475), (-.12, -.545), (.03, -.585), (.16, -.545), (.29, -.575), (.50, -.66), (.80, -.80), (.8, -1.1), (-.9, -1.1), (-.85, -.72), (-.62, -.57), (-.42, -.50)], .004); g = .42 + .22 * dome(m, .10)
    for i in range(11):  # they leave the brooch and open towards the other shoulder
        t = i / 10; a = .10 - 1.42 * t; l = 1.02 - .36 * t; w = .030 + .018 * q.random(); e = (-.325 + l * math.cos(a), -.49 + l * math.sin(a) * .62)
        c = [(-.31, -.50), (-.31 + (e[0] + .31) * .33, -.50 + (e[1] + .50) * .33 - .075 * (1 - t)), (-.31 + (e[0] + .31) * .68, -.50 + (e[1] + .50) * .68 - .085 * (1 - t)), e]; stroke(g, c, .15 + .08 * q.random(), .011, w, ends=(.25, .02))
    for i in range(6): a = -1.62 - .20 * i; stroke(g, [(-.33, -.50), (-.33 + .16 * math.cos(a), -.50 + .16 * math.sin(a)), (-.35 + .30 * math.cos(a - .12), -.50 + .32 * math.sin(a - .12)), (-.38 + .50 * math.cos(a - .15), -.50 + .52 * math.sin(a - .15))], .18, .028, .010, ends=(.2, .02))
    h = np.where(m > .5, g * m + h * (1 - m), h)
    g = ball(-.325, -.490, .058, .058); h = np.where(g > 0, .74 + .16 * g ** .5 - .12 * np.exp(-((np.hypot(X + .325, Y + .490) - .038) / .006) ** 2), h)
    return h[:, ::-1], None, eye[:, ::-1] * .8


# ---------------------------------------------------------------- the coin around them
def wrap(a):
    return (a + PI) % (2 * PI) - PI


def frame(name):
    """Border: an inner fillet, a band with an ornament of its own for each medal, and an outer rim with the notches of a key."""
    r = np.random.default_rng(len(name)); lug = (np.abs(X) < KEY * 1.3) & (Y > .9); D = np.where(lug, np.minimum(RR, .985), RR)
    f = .30 * np.sqrt(np.clip(1 - ((D - .826) / .017) ** 2, 0, 1)) + .52 * st(.934, .950, D) * (1 - .45 * st(.978, 1.0, D)) + .06 * st(.80, .815, D) * (1 - st(.93, .94, D)); q = (D - .889) / .043; k = np.clip(1 - q * q, 0, 1)
    if name == 'lion': u = AA / (2 * PI) * 66 + .55 * q; f = np.maximum(f, .06 + .40 * np.sqrt(k) * np.abs(np.sin(PI * u)) ** .55 * (1 - .14 * (.5 + .5 * np.cos(6 * PI * u))))      # rope of three strands
    if name == 'unicorn':  # beads and reels
        n = 40; u = (AA / (2 * PI) * n) % 1 - .5; s = u * 2 * PI * .889 / n
        f = np.maximum(f, .10 + .42 * np.sqrt(np.clip(1 - (s / .040) ** 2 - q * q * 1.05, 0, 1))); e = np.abs(np.abs(s) - .058) / .009; f = np.maximum(f, .08 + .28 * np.sqrt(np.clip(1 - e * e, 0, 1)) * np.sqrt(np.clip(1 - (q / .8) ** 2, 0, 1)))
    if name == 'maiden':  # garland that grows from the bow at the bottom to the top
        for sx in (1, -1):
            for i in range(30):
                a = -PI / 2 + sx * (.10 + i * (PI - .16) / 30); c = np.array([math.cos(a), math.sin(a)]) * .889; g = a + sx * PI / 2
                for e in (1, -1): leaf(f, flow(tuple(c), g + e * .55, .118, -e * .75, 0, n=4), .021, .20 + .05 * (i % 2), .20)
        for sx in (1, -1): leaf(f, [(0, -.889), (sx * .045, -.862), (sx * .075, -.885), (sx * .045, -.912), (sx * .002, -.892)], .016, .34, .16)
        g = ball(0, -.889, .022, .030); f = np.where(g > 0, .40 + .18 * g, f)
    for i in range(3): a = (.55, 2.3, 4.4)[i] + len(name) * .7; f -= .34 * np.exp(-(wrap(AA - a) * D / .016) ** 4) * st(.938, .95, D)                                                      # notches
    for i in range(22): a, d, s = r.uniform(0, 2 * PI), r.uniform(.95, 1.0), r.uniform(.012, .04); f -= r.uniform(.03, .10) * bump(d * math.cos(a), d * math.sin(a), s * .5, s, a)                      # knocks
    return f


def coin(name):
    """Heights of a finished medal, and what hands did to it: 1 on the ground that they never reach, down to -1 where they polished it."""
    scale, dx, dy = {'lion': (1, 0, 0), 'unicorn': (1, .045, -.01), 'maiden': (1.10, -.005, .015)}[name]; big = SIZE * 3 // 2
    canvas(big, big, big / 2 / HALF, .1); h, over, shine = globals()[name](); over = np.zeros(h.shape) if over is None else over; canvas(SIZE, SIZE, SIZE / 2 / HALF, .1)
    at = [big / 2 - (Y - dy) / scale * big / 2 / HALF - .5, (X - dx) / scale * big / 2 / HALF + big / 2 - .5]; h, over, shine = [map_coordinates(gaussian_filter(a, .8), at, order=1, mode='nearest') for a in (h, over, shine)]
    ground = (1 - st(.03, .10, h)) * (1 - st(.80, .815, RR)); punch = np.random.default_rng(8).random(h.shape); punch = gaussian_filter(punch, 1.6); punch = (punch - punch.mean()) / punch.std()
    fig = h + ground * (.012 * punch + .05 * RR ** 2); over *= st(.03, .10, h); f = frame(name); keep = (1 - st(.800, .815, RR)) * (1 - over) + over
    out = np.where(over > .5, np.maximum(h, 0), fig * keep + f * (1 - keep)); return out + .010 * (noise(.05, 3) - .5) + .02 * (noise(.4, 4) - .5), ground - shine


def pulse(t):
    """One heartbeat, for t from 0 to 1."""
    return sum(a * np.exp(-((t - c) / w) ** 2) for c, w, a in ((.24, .045, .14), (.375, .016, -.18), (.43, .020, 1), (.49, .020, -.42), (.68, .055, .24)))


def back():
    """Other side of all three: turned rings and a heartbeat."""
    canvas(SIZE, SIZE, SIZE / 2 / HALF, .1); D = np.where((np.abs(X) < KEY * 1.3) & (Y > .9), np.minimum(RR, .985), RR); h = .40 * st(.86, .89, D) * (1 - .4 * st(.975, 1, D)) - .16 * np.exp(-((D - .925) / .010) ** 2) + .015 * np.sin(D * 260) * (D < .50)
    for r in (.80, .52): h += .16 * np.sqrt(np.clip(1 - ((D - r) / .016) ** 2, 0, 1))
    for i in range(48): a = i * PI / 24; h += (.18 if i % 4 else .30) * ball(.66 * math.cos(a), .66 * math.sin(a), .085 if i % 4 else .11, .011 if i % 4 else .020, a)          # rays
    t = np.linspace(0, 1, 400); line = np.stack([(t - .5) * 1.60, .40 * pulse(t) - .06], 1); d, _ = cKDTree(np.concatenate([np.linspace(a, b, 6) for a, b in zip(line, line[1:])])).query(np.stack([X.ravel(), Y.ravel()], 1)); d = d.reshape(X.shape)
    h = np.where(d < .075, np.minimum(h, .02 + .3 * st(.045, .075, d)), h) * (D < 1.03); h = np.maximum(h, .36 * np.sqrt(np.clip(1 - (d / .034) ** 2, 0, 1)))
    r = np.random.default_rng(2)
    for i in range(30): a, q, s = r.uniform(0, 2 * PI), r.uniform(.2, 1), r.uniform(.010, .03); h -= r.uniform(.02, .07) * bump(q * math.cos(a), q * math.sin(a), s, s * .6, a)
    return gaussian_filter(h, .8) + .012 * (noise(.05, 6) - .5), .35 * (h < .05) - .8 * st(.034, .026, d) - .5 * st(.86, .89, D) - .4 * st(.10, .16, h) * (np.abs(D - .66) < .13)


# ---------------------------------------------------------------- metals: from the black of the hollows to the polish of the high points
METALS = {
    'lion': ((0, '#0A0C08'), (.24, '#1C1B11'), (.44, '#40291A'), (.62, '#855632'), (.80, '#CF9A58'), (1, '#FFDFA6')),
    'unicorn': ((0, '#08090B'), (.22, '#1B1E22'), (.42, '#4A5158'), (.62, '#8D979F'), (.82, '#C6CFD5'), (1, '#F6FAFC')),
    'maiden': ((0, '#170C04'), (.22, '#37200B'), (.42, '#81531A'), (.62, '#C38B2B'), (.82, '#EBBB52'), (1, '#FFE6A0')),
    'plate': ((0, '#080705'), (.22, '#1A170F'), (.42, '#3A3020'), (.62, '#665235'), (.82, '#9C7F4C'), (1, '#E2C88F')),
}
RUST = {'lion': ('#3E5A49', .55), 'unicorn': ('#15181C', .5), 'maiden': ('#4A2A10', .4)}


def patina(h, ground, name, unit=1.0, seed=1, rub=.62):
    """Colour and roughness of old metal: what hands touch shines, what they do not reach goes dark. unit = size of the wear."""
    sky = openness(h); fine, wide = h - blur(h, .010 * unit), h - blur(h, .040 * unit); n, m = noise(.35 * unit, seed), noise(.06 * unit, seed + 5)
    t = np.clip(.02 + .62 * sky ** 1.6 + 1.5 * fine + .80 * wide + rub * (np.clip(h - .35, 0, .6) - .10) + .24 * (n - .5) + .10 * (m - .5) + (.20 * st(.93, .95, RR) if rub else 0), 0, 1) * (1 - .52 * np.maximum(ground, 0)) + .26 * np.maximum(-ground, 0); col = ramp(t, METALS[name]); rough = .74 - .52 * st(.15, .95, t) + .16 * (m - .5) + .10 * np.maximum(ground, 0)
    if name in RUST: c, k = RUST[name]; a = k * st(.50, .30, t) * st(.45, .62, noise(.22 * unit, seed + 9)); col = col * (1 - a[..., None]) + ramp(a * 0, ((0, c), (1, c))) * a[..., None] * (.6 + .8 * m[..., None]); rough += .2 * a
    return col, np.clip(rough, .16, .95)


# ---------------------------------------------------------------- the old plate
W, H, GAP, FLOOR, UNIT = .86, .225, .46, .006, .150                        # half width and half height, distance between sockets, bottom of a socket, radius of a medal
EDGE = ((0, .019), (.004, .0245), (.015, .0255), (.017, .0325), (.021, .036), (.026, .036), (.030, .0325), (.032, .028))   # border: distance from the outside, height
RING = ((.184, .028), (.183, .034), (.179, .0385), (.174, .040), (.168, .040), (.157, .031), (.1555, .028))                 # raised ring of a socket: radius, height
SCREWS = [(sx * .79, sy * .156) for sx in (-1, 1) for sy in (-1, 1)]
TILE = (.880, 2048 / 2240)                                                 # the picture holds the plate in two halves, one over the other: where each half starts, and its width


def plate():
    """Large shapes of the plate (as in plaque.py) and what was engraved, scratched and beaten into it. Both in centimetres."""
    canvas(4096, 1024, 2240, .01); r = np.random.default_rng(31); e = np.minimum(W - np.abs(X), H - np.abs(Y)); d = np.min([np.hypot(X - i * GAP, Y) for i in (-1, 0, 1)], 0)
    big = 100 * np.where(d < .184, np.interp(d, [.150] + [a for a, _ in RING[::-1]], [FLOOR] + [b for _, b in RING[::-1]]), np.interp(e, *np.array(EDGE).T))
    f = np.zeros(X.shape); free = st(.1885, .190, d) * st(.034, .036, e)
    f -= .10 * free * np.exp(-((e - .042) / .0009) ** 2) + .05 * free * np.exp(-((e - .046) / .0006) ** 2)                      # engraved frame
    a = np.arctan2(Y, (X + GAP * 1.5) % GAP - GAP / 2) / (2 * PI) * 120; tick = np.abs((a % 1) - .5) * 2 * PI * .1945 / 120; f -= .10 * np.exp(-((d - .1905) / .0008) ** 2) * st(.034, .036, e) + .09 * np.exp(-(tick / .0008) ** 2) * st(.192, .193, d) * st(.198, .197, d) * st(.034, .036, e)
    laurel = np.full(X.shape, -1.)
    def spray(stem, n, l0, l1, w):
        """Branch of laurel, raised from the brass. Every pair of leaves lies over the one before, so each edge catches the light."""
        c = spline(stem); k, u, s, _ = near(stem, .004); laurel[k] = np.maximum(laurel[k], np.where((u > 0) & (u < 1), .11 * np.sqrt(np.clip(1 - (s / .0018) ** 2, 0, 1)), -1))
        for i in range(n):
            t = i / (n - 1); j = int((.10 + .86 * t) * (len(c) - 4)); g = c[j + 3] - c[j]; a = math.atan2(g[1], g[0]); l = l0 + (l1 - l0) * t
            for s in ((1, -1) if i < n - 1 else (0,)): leaf(laurel, flow(tuple(c[j]), a + s * .72, l, -s * .62, 0, n=5), w * l, .01 + .07 * t, .14)
    for sx in (-1, 1):
        for sy in (-1, 1):
            spray([(sx * .23, sy * .016), (sx * .2305, sy * .06), (sx * .2295, sy * .11), (sx * .23, sy * .146)], 8, .042, .030, .165)
            spray([(sx * (GAP + .236 * math.cos(t)), sy * .236 * math.sin(t)) for t in (.07, .25, .45, .60)], 8, .042, .030, .165)
    f = np.where(laurel > 0, laurel, f - .09 * st(.0, .5, blur((laurel > 0) * 1., .0016)))                                    # and a cut round it, where the dirt stays
    for sx in (-1, 1):
        for x, q in ((sx * .23, .0085), (sx * (GAP + .236), .0105)): g = ball(x, 0, q, q); f = np.where(g > 0, .10 * g ** .6 - .06 * np.exp(-((np.hypot(X - x, Y) - q * .55) / .0008) ** 2), f)
        for k in range(24): a = k * PI / 12; g = ball(sx * (GAP + .275) + .014 * math.cos(a), .014 * math.sin(a), .009, .0011, a); f = np.where(g > 0, -.09 * g, f) if k % 2 else f                     # small sun at the ends
    # bottom of the sockets: turned on a lathe, with the heartbeat of the backs sunk into it, as a lock has the shape of its key
    x = (X + GAP * 1.5) % GAP - GAP / 2; low = st(.1465, .1455, d); f += low * (.014 * np.sin(d * 2 * PI / .0062) * st(.012, .02, d) * st(.35, .60, noise(.06, 41)) - .05 * np.exp(-((d - .118) / .0012) ** 2) - .05 * np.exp(-((d - .123) / .0012) ** 2)); u = np.linspace(0, 1, 500); line = np.stack([(.5 - u) * 1.60, .40 * pulse(u) - .06], 1) * UNIT
    k = d < .13; q, _ = cKDTree(np.concatenate([np.linspace(a, b, 5) for a, b in zip(line, line[1:])])).query(np.stack([x[k], Y[k]], 1)); f[k] = np.where(q < .0056, -.13 * (1 - (q / .0056) ** 2), f[k] + .035 * np.exp(-((q - .0066) / .0009) ** 2))
    for x, y in SCREWS: q, a = np.hypot(X - x, Y - y), x * 7 + y * 9; f -= .12 * np.exp(-((q - .0140) / .0010) ** 2) + .28 * np.exp(-(((X - x) * math.sin(a) - (Y - y) * math.cos(a)) / .0013) ** 4) * st(.0115, .0108, q)
    # a hundred years: long scratches, knocks, pits of the casting
    im = Image.new('L', (4096, 1024), 0); p = ImageDraw.Draw(im)
    for i in range(420): x, y, a, l = r.uniform(0, 4096), r.uniform(0, 1024), r.normal(.35, .7), r.exponential(90) + 14; p.line((x, y, x + l * math.cos(a), y + l * math.sin(a)), fill=int(r.uniform(30, 150)), width=1)
    for i in range(16): x, y, a, l = r.uniform(0, 4096), r.uniform(0, 1024), r.normal(-.5, .5), r.uniform(80, 330); p.line((x, y, x + l * .5 * math.cos(a), y + l * .5 * math.sin(a) + 5, x + l * math.cos(a), y + l * math.sin(a)), fill=255, width=2)
    for i in range(46):  # keys and coins tried in the sockets
        c, a, q, s = r.integers(-1, 2) * GAP, r.uniform(0, 6.3), r.uniform(.166, .186) * 2240, r.uniform(.05, .35); x, y = c * 2240 + 2048, 512; p.arc((x - q, y - q, x + q, y + q), math.degrees(a), math.degrees(a + s), fill=int(r.uniform(60, 200)), width=1)
    cut = gaussian_filter(np.asarray(im) / 255., .7); f -= .055 * cut
    for i in range(60): x, y, s = r.uniform(-W, W), r.uniform(-H, H), r.uniform(.0015, .006); w = near([(x - s, y), (x, y), (x + s, y)], 4 * s)[0]; f[w] -= r.uniform(.02, .06) * np.exp(-((X[w] - x) ** 2 + ((Y[w] - y) * r.uniform(.8, 1.6)) ** 2) / s ** 2)
    pits = st(.70, .80, noise(.006, 7, 3)) * st(.40, .62, noise(.12, 8)); f -= .035 * pits; f += .05 * (noise(.05, 9) - .5) + .012 * (noise(.004, 10, 2) - .5)
    return big, f, cut, d, e


def painted():
    """Colour, roughness and relief of the plate."""
    big, f, cut, d, e = plate(); h = big + f; unit = .15; col, rough = patina(h, np.zeros(h.shape), 'plate', unit, 21, 0); old = noise(.20, 33, 6, 1, .6); fine = noise(.010, 34, 4, 1, .8); sky = openness(h)
    dark = st(.36, .62, old) * (1 - .8 * st(3.2, 3.7, big)); col *= ((1 - .55 * dark) * (1 - .62 * st(.02, .10, -f) * (1 - .7 * (d < .13))))[..., None]; rough += .16 * dark                                                     # brown skin of a century, thinner where it is touched
    shine = np.clip(.75 * cut + (.8 * st(3.35, 3.95, big) + .7 * st(.05, .15, f) * (d > .19)) * st(.25, .6, noise(.03, 35)) + .5 * np.exp(-((d - .139) / .005) ** 2) * st(.35, .6, old), 0, 1)[..., None]; col = col * (1 - .6 * shine) + np.array([.86, .67, .37]) * .6 * shine; rough -= .22 * shine[..., 0]
    foot = np.exp(-((d - .1875) / .006) ** 2) + np.exp(-((e - .034) / .005) ** 2) + .9 * np.exp(-(e / .010) ** 2) + np.exp(-((e - .0165) / .003) ** 2) + sum(np.exp(-((np.hypot(X - x, Y - y) - .015) / .004) ** 2) for x, y in SCREWS)
    under = st(.02, .19, -Y) * st(.52, .74, noise(.011, 36, 4, 9, .5)) * st(.44, .62, noise(.16, 37))                       # it ran down with the water
    green = np.clip((foot * st(.47, .64, noise(.06, 38, 5, 1, .9)) + .40 * (1 - sky) * st(.48, .62, old) + .45 * under) * st(.34, .66, fine) * 1.15, 0, 1) * (1 - st(3.5, 3.9, big)); tone = ramp(fine, ((0, '#2C4A3F'), (.5, '#55796A'), (1, '#93B09E')))
    col = col * (1 - green[..., None]) + tone * green[..., None]; rough = rough * (1 - green) + .92 * green; f = f + .05 * green * fine
    wall = st(.1565, .1555, d) * st(.1465, .1475, d); col = col * (1 - wall[..., None]) + np.array([.42, .31, .15]) * (.5 + fine[..., None]) * wall[..., None]; rough = rough * (1 - wall) + .45 * wall; return np.clip(col, 0, 1), np.clip(rough, .2, .98), f, big


def halves(a):
    """The two ends of the plate, one over the other."""
    x = 2048 - round(TILE[0] * 2240); return np.concatenate([a[:, x:x + 2048], a[:, 4096 - x - 2048:4096 - x]])


def edge(name, seed):
    """Milled edge of a medal, a quarter of the way round."""
    canvas(SIZE // 2, SIZE // 6, 2000, .1); u = (np.arange(SIZE // 2) + .5) / (SIZE // 2); h = np.broadcast_to(.10 * np.abs(np.sin(u * PI * 30)) ** .5, X.shape).copy(); v = np.linspace(-1, 1, X.shape[0])[:, None]; h += .10 * st(.62, .70, np.abs(v)) - .05 * (noise(.04, seed) - .5)
    t = np.clip(.12 + 3.2 * h + .3 * (noise(.05, seed + 1) - .5), 0, 1); return ramp(t, METALS[name]), .70 - .40 * t, h * .5


def tex():
    import paint
    S = SIZE; col, ro, he = np.zeros((2 * S, 2 * S, 3)), np.ones((2 * S, 2 * S)), np.zeros((2 * S, 2 * S))
    def put(x, y, c, r, h): j, i = c.shape[:2]; col[y:y + j, x:x + i], ro[y:y + j, x:x + i], he[y:y + j, x:x + i] = c, r, h
    half = lambda a: a.reshape(S // 2, 2, S // 2, 2, *a.shape[2:]).mean((1, 3)); b, bg = back(); low = blur(b, .016); np.save(f'{HERE}/cache/plaque-back.npy', low.astype(np.float32)); bd = half((b - low)) * .5
    for i, n in enumerate(NAMES):
        h, g = coin(n); c, r = patina(h, g, n, seed=i * 40 + 1); low = blur(h, .016); np.save(f'{HERE}/cache/plaque-{n}.npy', low.astype(np.float32)); put(i % 2 * S, i // 2 * S, c, r, h - low)
        canvas(S, S, S / 2 / HALF, .1); c, r = patina(b, bg, n, seed=i * 40 + 20); put(S + i % 2 * S // 2, S + i // 2 * S // 2, half(c), half(r), bd); put(S + S // 2, S + S // 2 + i * (S // 6), *edge(n, i * 40 + 30))
    paint.save('medallion', col, ro, he, 3.4, 1024, 88)
    c, r, f, _ = painted(); paint.save('plaque', halves(c), halves(r), halves(f), 1.6, 1024, 86)


# ---------------------------------------------------------------- output
def look(h, col, rough):
    """Quick look: metal under a warm lamp and the cold window of the hall."""
    gy, gx = np.gradient(h * DEPTH * PX); k = 1 / np.sqrt(1 + gx * gx + gy * gy); n = np.stack([-gx * k, gy * k, k], -1); r = 2 * n[..., 2:] * n - np.array([0, 0, 1]); e = np.zeros(h.shape + (3,)) + .10
    for l, c, w in (((.55, .45, .7), (1.5, 1.05, .62), 1), ((-.6, .7, .35), (.5, .85, 1.05), 1.2), ((-.2, -.3, .93), (.30, .28, .26), 2.5)):
        l = np.array(l) / np.linalg.norm(l); p = 2.5 + 26 * (1 - rough) ** 2.5 / w; e += (np.clip(r @ l, 0, 1) ** p * (.35 + .035 * p))[..., None] * np.array(c)
    c = e * (col ** 2.2) * (.25 + .75 * openness(h))[..., None] * 1.5; return (np.clip(c / (1 + .35 * c), 0, 1) ** (1 / 2.2) * 255).astype('uint8')


def draft(name):
    if name == 'plate': col, ro, f, big = painted(); return Image.fromarray(look(big + f, col, ro)).save(f'{HERE}/cache/plaque-plate-draft.png')
    h, g = back() if name == 'back' else coin(name); col, ro = patina(h, g, 'maiden' if name == 'back' else name); s = look(h, col, ro); s[RR > 1.05] = 24; im = Image.new('RGB', (SIZE + 420, SIZE), (24, 26, 28)); im.paste(Image.fromarray(s), (0, 0))
    for y, k in ((10, 400), (420, 180), (610, 150)): im.paste(Image.fromarray(s).resize((k, k), Image.LANCZOS), (SIZE + 10, y))
    im.save(f'{HERE}/cache/plaque-{name}-draft.png')


if __name__ == '__main__':
    if sys.argv[1] == 'tex': tex()
    else:
        for n in sys.argv[2:] or (*NAMES, 'back', 'plate'): draft(n)
