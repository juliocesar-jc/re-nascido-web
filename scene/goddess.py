"""The goddess of the hall, in old marble, and the dust sheet that slid off her: the back, one side of the head and one shoulder are still
covered, and the rest of it lies in a heap on the pedestal. The face and the arm that holds the pole of the flag are free.

  python goddess.py carve     sculpt her as a distance field and turn it into a mesh        -> cache/goddess-full.npz
  python goddess.py sheet     let the cloth fall over her, once (4 minutes), and cut it     -> cache/goddess-cloth.npy, goddess-sheet.npz
  python goddess.py cut       only the last step: thin the cloth out, line it, sew the hem  -> cache/goddess-sheet.npz
  python goddess.py body      drop what the sheet hides, thin the rest out, lay it flat     -> cache/goddess-body.npz
  python goddess.py paint     her marble and its relief, for that body                      -> textures/goddess-*
Each step needs the ones before it. A build only loads the body and the sheet. She is sculpted 1.8 m tall and scaled by S.
Local axes: x right of the viewer, y up, z towards the viewer.
"""
import math
import os
import sys
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')      # the field is split into threads here: numpy must not open more of its own
import numpy as np

import kit

S, BASE = 2.5, .03                       # size of the statue, and the height of the slab under her feet before scaling
GRIP = np.array([.5446, 1.885, .14])     # where the hand meets the pole that centre() plants beside her


# ---------------------------------------------------------------- distance fields. p is (n, 3)
def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25


def smax(a, b, k): return -smin(-a, -b, k)


def ell(p, c, r):
    q = p - np.float32(c); r = np.float32(r); a, b = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / (r * r), axis=1); return a * (a - 1) / np.maximum(b, 1e-6)


def cap(p, a, b, ra, rb=None):
    a, b = np.float32(a), np.float32(b); d = b - a; q = p - a; h = np.clip(q @ d / (d @ d), 0, 1); rb = ra if rb is None else rb
    return np.linalg.norm(q - h[:, None] * d, axis=1) - (ra + (rb - ra) * h)


def spline(pts, n=5):
    """Catmull-Rom through points of any size: the radius goes along with the position."""
    P = np.array([pts[0], *pts, pts[-1]], np.float32); out = []
    for i in range(1, len(P) - 2):
        for t in np.linspace(0, 1, n, endpoint=False): out.append(.5 * (2 * P[i] + (P[i + 1] - P[i - 1]) * t + (2 * P[i - 1] - 5 * P[i] + 4 * P[i + 1] - P[i + 2]) * t * t + (3 * P[i] - P[i - 1] - 3 * P[i + 1] + P[i + 2]) * t ** 3))
    return np.array(out + [P[-2]])


def chain(p, pts, n=4):
    """Smooth rope through (x, y, z, radius)."""
    q = spline(pts, n).astype(np.float32); d = np.full(len(p), 9, np.float32)
    for a, b in zip(q, q[1:]): d = np.minimum(d, cap(p, a[:3], b[:3], a[3], b[3]))
    return d


def rope(p, pts, turns, depth, strands=3, n=4):
    """The same, twisted: grooves as deep as `depth` times the radius run around it."""
    q = spline(pts, n).astype(np.float32); d = np.full(len(p), 9, np.float32); g = np.zeros(len(p), np.float32); at = 0
    for a, b in zip(q, q[1:]):
        w = b[:3] - a[:3]; L = np.linalg.norm(w); w = w / L; u = np.cross(w, (0, 1, 0) if abs(w[1]) < .8 else (1, 0, 0)); u /= np.linalg.norm(u); v = np.cross(w, u); o = p - a[:3]; h = np.clip(o @ w / L, 0, 1)
        k = np.linalg.norm(o - (h * L)[:, None] * w, axis=1) - (a[3] + (b[3] - a[3]) * h); m = k < d; d[m] = k[m]
        t = np.arctan2(o[m] @ v, o[m] @ u) * strands / 2 + (at + h[m] * L) * turns; g[m] = (a[3] + (b[3] - a[3]) * h[m]) * depth * (1 - np.abs(np.sin(t)) ** .7); at += L
    return d + g


def step(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def rot(ry, rx, rz=0):
    cy, sy, cx, sx, cz, sz = math.cos(ry), math.sin(ry), math.cos(rx), math.sin(rx), math.cos(rz), math.sin(rz)
    return np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])


# ---------------------------------------------------------------- head. Unit: half its height. The eyes are at y 0, the chin at -1, the crown at 1
def skin(q):
    x, y, z = q[:, 0], q[:, 1], q[:, 2]; p = np.stack([np.abs(x), y, z], 1); a = p[:, 0]
    d = smin(ell(p, (0, .26, -.10), (.64, .74, .84)), ell(p, (0, -.16, .20), (.53, .80, .62)), .15)
    d = smin(d, ell(p, (0, .38, .22), (.50, .36, .59)), .12)                                                  # forehead
    d = smin(d, ell(p, (.36, -.15, .45), (.18, .16, .20)), .16)                                               # cheekbones
    d = smin(d, cap(p, (.39, -.44, .04), (.08, -.84, .58), .15, .13), .18); d = smin(d, ell(p, (.21, -.45, .44), (.22, .26, .26)), .16)
    d = smin(d, ell(p, (0, -.72, .50), (.25, .24, .29)), .14); d = smin(d, ell(p, (0, -.87, .68), (.13, .125, .165)), .16)
    d = smin(d, ell(p, (0, -.58, .62), (.23, .22, .235)), .12)                                                # mouth stands on a mound
    d = smax(d, -ell(p, (.285, .03, .90), (.20, .135, .24)), .10)                                             # eye sockets
    d = smin(d, chain(p, [(.03, .16, .775, .05), (.15, .205, .77, .045), (.29, .225, .70, .045), (.42, .165, .585, .04), (.50, .05, .46, .03)]), .11)   # brow, one line that runs down into the nose
    # eyes: a ball, and two lids around it, half lowered
    e = np.stack([a - .277, y + .015 + (a - .277) * .03, z], 1); ball = ell(e, (0, 0, .515), (.19, .19, .19))
    cut = lambda w, up, lo: np.maximum(np.hypot(e[:, 0], e[:, 1] + (w * w - up * up) / (2 * up)) - (w * w + up * up) / (2 * up), np.hypot(e[:, 0], e[:, 1] - (w * w - lo * lo) / (2 * lo)) - (w * w + lo * lo) / (2 * lo))
    lid = smax(ell(e, (0, 0, .515), (.232, .226, .228)), -cut(.165, .078, .055), .012); lid = smax(lid, .50 - z, .02)
    d = smin(smin(d, lid, .035), ball, .006)
    d = smin(d, chain(p, [(0, .20, .765, .06), (0, .06, .79, .056), (0, -.14, .87, .056), (0, -.33, .975, .068)]), .07)                                   # nose
    d = smin(d, ell(p, (0, -.345, .99), (.066, .062, .075)), .05); d = smin(d, ell(p, (.078, -.372, .870), (.044, .050, .085)), .085); d = smin(d, cap(p, (0, -.39, .95), (0, -.425, .85), .035), .04)
    d = smax(d, -ell(p, (.046, -.435, .905), (.022, .03, .04)), .02)
    d = smax(d, -cap(p, (0, -.45, .885), (0, -.515, .93), .022), .05); d = smax(d, -ell(p, (0, -.775, .925), (.15, .042, .07)), .09)                    # under the nose, under the lip
    d = smin(d, chain(p, [(0, -.553, .868, .037), (.055, -.538, .868, .039), (.12, -.565, .825, .034), (.19, -.602, .74, .012)]), .03)                    # lips
    d = smin(d, chain(p, [(0, -.668, .852, .050), (.08, -.662, .838, .047), (.14, -.637, .795, .028), (.19, -.606, .74, .010)]), .03)
    d = smax(d, -chain(p, [(0, -.609, .925, .011), (.06, -.601, .91, .011), (.13, -.606, .86, .012), (.205, -.604, .755, .013)]), .02)
    ear = smin(chain(p, [(.60, -.34, .0, .035), (.655, -.18, -.06, .035), (.69, .02, -.10, .035), (.67, .12, -.02, .035), (.625, .02, .05, .03)]), ell(p, (.60, -.12, -.03), (.05, .20, .09)), .05)
    return smin(d, ear, .03)


def hair(q):
    """Parted in the middle, waved back over the ears and tied in a knot, under a diadem."""
    x, y, z = q[:, 0], q[:, 1], q[:, 2]; p = np.stack([np.abs(x), y, z], 1); a = p[:, 0]
    phi = np.arctan2(y + .18, z + .46); wave = phi + .09 * np.sin(a * 11 + 1.2) * step(.05, .3, a)
    lock = np.abs(np.sin(wave * 10)) ** .6; fine = np.abs(np.sin(wave * 30 + 1)) ** .8
    d = ell(p, (0, .27, -.12), (.70, .79, .92)); d = smin(d, chain(p, [(.03, .80, .62, .10), (.25, .70, .65, .125), (.45, .44, .52, .14), (.58, .13, .26, .14), (.60, -.10, -.08, .12), (.44, -.26, -.50, .10)]), .10)
    d += .022 - .046 * lock - .014 * fine; d = smax(d, -cap(p, (0, .97, .9), (0, 1.1, -.6), .05), .06)
    d = smax(d, -ell(p, (0, -.02, .86), (.47, .64, .62)), .05)                                                # keep it off the face
    d = smin(d, rope(p, [(.55, .03, .18, .06), (.63, -.12, -.12, .10), (.58, -.16, -.45, .12), (.38, -.04, -.80, .12), (.16, .10, -.98, .10)], 9, .16), .03)   # a twist on each side
    k = q - np.float32((0, .16, -1.02)); t = np.arctan2(k[:, 1], k[:, 0]); r = np.hypot(k[:, 0], k[:, 1])
    knot = ell(k, (0, 0, 0), (.33, .31, .27)) + .012 - .034 * np.abs(np.sin(t * 2.5 + r * 9)) ** .8
    return smin(d, knot, .05)


def diadem(q):
    """Crown of stone leaves on a band: high over the forehead, nothing at the ears."""
    p = np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1); c, s = math.cos(.40), math.sin(.40); y, z = (p[:, 1] - .40) * c - (p[:, 2] + .1) * s, (p[:, 2] + .1) * c + (p[:, 1] - .40) * s
    ang = np.arctan2(p[:, 0], z); rad = (np.hypot(p[:, 0] / .74, z / .97) - 1 - y * .10) * .85; k = ang * 6.2 / math.pi; leaf = np.abs((k + .5) % 1 - .5) * 2        # 0 in the middle of a leaf, 1 between two
    up = (.30 * np.maximum(np.cos(ang), 0) ** 1.3 + .07) * (1 - .42 * leaf ** 1.8); f = np.clip(y / up, 0, 1); up = np.where((q[:, 0] < 0) & (np.floor(k + .5) == 1), np.minimum(up, .13 + .10 * leaf + .015 * np.sin(ang * 60)), up)      # one leaf is broken
    band = smax(np.abs(rad + .012) - .030 - .034 * (1 - leaf) ** .8 * step(1.1, .5, f) - .012 * (leaf < .10), smax(y - up, -.02 - y, .02), .015); band = smax(band, ang - 1.55, .03)
    rim = np.maximum(np.minimum(np.hypot(rad - .030, y - .015), np.hypot(rad - .034, y - .075)) - .030, ang - 1.60); return smin(band, rim, .015)


HEAD, HALF, HROT = np.array([-.006, 1.668, .034]), .1165, rot(-.36, .20, .06)


def head(p):
    q = ((p - np.float32(HEAD)) @ np.float32(HROT)) / HALF; return np.minimum(smin(skin(q), hair(q), .015), diadem(q)) * HALF


# ---------------------------------------------------------------- body, in metres of a 1.8 m woman. The weight is on the leg at -x, the arm at +x goes up
LOW = (-.228, .905, .030)                                              # wrist of the arm that hangs
SH = ((-.158, 1.418, -.012), (.166, 1.468, -.008))                      # shoulders
HAND = rot(0, 0, .30)                                                   # columns: along the fingers, towards the thumb, out of the palm
WRIST = GRIP + HAND @ np.array([-.092, -.010, -.030])


def elbow(a, b, la, lb, to):
    """Joint of two bones between a and b, bent towards `to`."""
    a, b, to = np.array(a, float), np.array(b, float), np.array(to, float); d = b - a; L = np.linalg.norm(d); d /= L; t = (la * la - lb * lb + L * L) / (2 * L); to -= d * (to @ d)
    return a + d * t + to / np.linalg.norm(to) * math.sqrt(max(0, la * la - t * t))


ELBOW = elbow(SH[1], WRIST, .285, .25, (.8, -.6, -.1))


def trunk(p):
    """Neck, chest, waist, hips."""
    m = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], 1)
    d = smin(ell(p, (.002, 1.285, -.012), (.132, .185, .094)), ell(p, (-.012, 1.11, -.002), (.108, .13, .080)), .08); d = smin(d, ell(p, (-.026, .965, -.006), (.158, .135, .108)), .09)
    d = smin(d, cap(p, (-.148, 1.420, -.014), (.150, 1.455, -.014), .044, .046), .06); d = smin(d, cap(m, (.03, 1.525, -.035), (.13, 1.455, -.02), .028, .034), .05)      # shoulders
    d = smin(d, ell(m, (.070, 1.295, .068), (.062, .064, .055)), .035); d = smin(d, ell(m, (.075, .945, -.062), (.085, .09, .068)), .05)
    n = smin(cap(p, (.002, 1.44, -.022), (-.004, 1.60, .006), .056, .049), cap(p, (.045, 1.585, -.012), (.008, 1.452, .040), .012, .010), .03); n = smin(n, cap(p, (-.058, 1.585, .0), (-.006, 1.450, .040), .012, .010), .03)   # neck, and the two cords down to the collar bones
    d = smin(d, n, .045); d = smin(d, chain(p, [(.012, 1.452, .046, .009), (.06, 1.466, .040, .009), (.13, 1.484, .012, .010)]), .025); d = smin(d, chain(p, [(-.012, 1.450, .046, .009), (-.06, 1.455, .040, .009), (-.13, 1.450, .012, .010)]), .025)
    return smax(d, -ell(p, (0, 1.466, .064), (.010, .013, .012)), .016)


def arm(p, a, e, w):
    a, e, w = np.array(a), np.array(e), np.array(w); P = [(*(a + (e - a) * t), r) for t, r in ((0, .049), (.25, .0455), (.5, .043), (.78, .0365), (.97, .0335))] + [(*(e + (w - e) * t), r) for t, r in ((.16, .0355), (.34, .036), (.62, .030), (.86, .0238), (1, .0225))]
    out = (e - (a + w) / 2); out /= np.linalg.norm(out); return smin(chain(p, P, 3), ell(p, e + out * .014, (.023, .023, .023)), .03)


def fist(p):
    """The hand around the pole. Two fingers are gone: a stump, and one without its tip."""
    q = (p - np.float32(GRIP)) @ np.float32(HAND); d = smin(cap(q, (-.092, -.010, -.030), (-.055, .0, -.029), .021, .024), ell(q, (-.040, .012, -.030), (.040, .030, .016)), .02); d = smin(d, ell(q, (-.028, -.016, -.030), (.040, .026, .015)), .02)
    for i, (u, r, end) in enumerate(((.031, .0092, 5), (.0105, .0098, 5), (-.0100, .0094, 4), (-.0290, .0082, 2))):
        t = u * .92; path = [(-.010, u, -.031, r * 1.12), (.016, t, -.031, r * 1.08), (.0335, t, -.012, r), (.0325, t, .0125, r * .96), (.012, t, .0285, r * .92), (-.008, t, .0270, r * .86)][:end + 1]; f = chain(q, path)
        if end < 5: n = np.float32((.35, .25, 1) if i == 2 else (1, -.3, .5)); n /= np.linalg.norm(n); f = np.maximum(f, (q - np.float32(path[-1][:3])) @ n + .0013 * np.sin(q[:, 0] * 370 + 3 * np.sin(q[:, 1] * 230)))   # broken, not cut
        d = smin(d, f, .008)
    return smin(d, chain(q, [(-.066, .016, -.022, .0135), (-.050, .038, -.006, .0125), (-.031, .046, .020, .0108), (-.008, .041, .0395, .0102), (.012, .034, .0425, .0085)]), .006)


def pleat(s, w=.62):
    """Round ridges with sharp valleys between them, 0 to 1, one for each whole number."""
    return np.abs(np.sin(np.pi * s)) ** w


def legs(p):
    d = smin(cap(p, (-.105, .94, .0), (-.100, .50, .022), .088, .058), cap(p, (-.100, .50, .022), (-.080, .07, -.015), .056, .036), .03)
    return d, smin(cap(p, (.062, .92, .005), (.118, .505, .135), .086, .058), cap(p, (.118, .505, .135), (.135, .09, -.04), .056, .034), .03)


def feet(p):
    """Bare toes under the hem, on a thin sole."""
    d = np.full(len(p), 9, np.float32)
    for x, z, ry, side in ((-.092, .062, -.16, -1), (.150, .098, .30, 1)):
        q = (p - np.float32((x, 0, z))) @ np.float32(rot(ry, 0)); f = smin(ell(q, (0, .026, -.005), (.043, .030, .080)), ell(q, (-.004 * side, .045, -.06), (.034, .045, .06)), .03); f = smax(f, -q[:, 1], .004)
        for i, (u, l, w) in enumerate(((-.030, .106, .0155), (-.0085, .108, .0115), (.0095, .101, .0108), (.0260, .091, .0100), (.0410, .078, .0092))): u *= side; f = smin(f, chain(q, [(u * .92, .022, .045, w * 1.05), (u, .021, l - .028, w), (u, .0125, l - .008, w * 1.02)]), .006)
        d = np.minimum(d, smin(f, smax(np.hypot(q[:, 0] / .052, (q[:, 2] - .025) / .098) * .052 - .052, np.abs(q[:, 1] - .003) - .003, .002), .003))
    return d


def robe(p, core, body):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]; L0, L1 = legs(p)
    # skirt: what hangs from the hips, pushed out by the bent knee
    hull = smin(smin(L0, L1, .10), ell(p, (-.026, .965, -.006), (.160, .150, .110)), .08)
    hull = smin(hull, cap(p, (-.10, .86, .035), (-.112, .05, .045), .092, .118), .07); hull = smin(hull, cap(p, (.118, .47, .120), (.140, .05, .085), .052, .080), .06)
    hull = smin(hull, cap(p, (.01, .80, -.035), (.02, .04, -.075), .11, .175), .08)
    cx, cz = -.01 + .03 * step(1, 0, y), .012; t = np.arctan2(x - cx, z - cz) / (2 * math.pi)
    s = t * 23 + .55 * np.sin(t * 19 + 1.1) + .35 * np.sin(t * 43 + y * 1.3) + .10 * np.sin(y * 9 + t * 25)
    free = 1 - (1 - step(.012, .075, L1)) * step(.36, .50, y); low = step(1.05, .25, y)                                                      # the thigh and the knee stretch the cloth flat
    deep = (.012 + .030 * low) * (.22 + .78 * free) * (.72 + .28 * np.sin(np.floor(s) * 12.9898 + 1)); fine = .006 * (1 - low) * pleat(s * 2 + .5)
    pull = .0065 * (1 - free) * pleat(((y - .55) * .8 + (x - .10) * 1.5 + 9 * (x - .10) ** 2) * 11, .9) * step(.17, .05, x)     # thin folds drawn from the hip to the inside of the knee
    knee = .020 * pleat((x - .118) * 25 + .5 + .5 * np.sin(y * 7), .75) * step(.47, .22, y) * step(.0, .09, z) * step(.02, .06, x); skirt = hull - .004 - np.maximum(deep * pleat(s), knee) - fine - pull; hem = -.004 + .012 * pleat(s + .5) + .040 * step(.04, .16, z) * step(.03, .12, x) + .022 * step(.08, .15, z) * step(-.02, -.08, x); skirt = smax(skirt, hem - y, .012)
    skirt = smax(skirt, y - 1.10, .02)
    # overfold: a second layer from the shoulder to the hip, with a hem in points
    ho = smin(core, ell(p, (-.026, .98, .0), (.168, .15, .118)), .06); so = t * 27 + .5 * np.sin(t * 17 + .4) + .3 * np.sin(t * 41) + .12 * np.sin(y * 14 + t * 30)
    lay = ho - .024 - (.007 + .024 * step(1.08, .82, y)) * pleat(so) * (.75 + .25 * np.sin(np.floor(so) * 7.1)); edge = .845 - .05 * np.sin(t * 6.283 * 2 + .8) + .045 * np.abs(((so * .5) % 1) * 2 - 1)
    lay = smax(lay, edge - y, .008); lay = smax(lay, y - 1.112, .012); skirt = np.minimum(skirt, lay)
    # bodice: folds fan out from the clasp on the shoulder, one breast to the belt. The neck line runs from there to the other armpit
    neck = .547 * x + .837 * y - 1.190; ang = np.arctan2(x + .115, 1.50 - y); fan = ang * 10.5 + .5 * np.sin(ang * 9) + .25 * np.sin(y * 22 + x * 9); drop = np.hypot(x + .115, 1.50 - y)
    back = step(-.01, -.05, z); f1 = pleat(fan) * (1 - back) + pleat(x * 34) * back
    top = body - .012 - .014 * step(.02, .20, drop) * f1 * step(1.115, 1.16, y) - .016 * step(1.115, 1.14, y) * step(1.22, 1.15, y)     # it bags a little over the belt
    top = smax(top, neck, .008); top = smax(top, 1.10 - y, .01); top = np.minimum(top, np.hypot(np.maximum(body - .012, -.004), neck + .004) - .0085)            # rolled border
    top = smin(top, ell(p, (-.112, 1.462, .012), (.020, .020, .014)), .006)                                    # clasp
    belt = smax(np.abs(core - .020) - .010, np.abs(y - 1.112 + .03 * x) - .0165, .006); belt = np.minimum(belt, np.hypot(core - .031, np.abs(y - 1.112 + .03 * x) - .0135) - .004)
    belt = smin(belt, ell(p, (.004, 1.112, .104), (.024, .022, .014)), .005)                                   # and its brooch
    return np.minimum(np.minimum(skirt, top), belt)


def lower(p):
    """The other arm hangs at rest, and the hand gathers a fold of the robe."""
    d = arm(p, SH[0], (-.222, 1.135, -.035), LOW); q = p - np.float32(LOW); d = smin(d, smin(ell(q, (-.002, -.045, .008), (.017, .045, .036)), chain(q, [(.0, -.03, .038, .011), (.010, -.062, .042, .010), (.028, -.078, .030, .009)]), .012), .014)
    for i in range(4): z = .030 - i * .019; d = smin(d, chain(q, [(-.006, -.075, z, .0100), (.006, -.104, z + .004, .0096), (.028, -.104, z + .006, .0090), (.036, -.086, z + .006, .0082)]), .006)
    return d


def slab(p):
    """Rough piece of the block she was cut from."""
    q = np.stack([p[:, 0] - .01, p[:, 1] + .015, p[:, 2] - .015], 1); a = np.arctan2(q[:, 2], q[:, 0]); r = np.hypot(q[:, 0] / 1.12, q[:, 2]); return smax(r - .255 - .010 * np.sin(a * 5 + 1) - .006 * np.sin(a * 13), np.abs(q[:, 1]) - .015, .008)


def only(p, m, f):
    """f where it matters: far from the surface the value has no use, and the field is slow."""
    d = np.full(len(p), 9, np.float32)
    if m.any(): d[m] = f(p[m])
    return d


CHIPS = []                               # (centre, radius) of the balls that wear() bites out of her


def figure(p):
    x, y, z = p[:, 0], p[:, 1], p[:, 2]; low = y < 1.56
    core = only(p, (y > .75) & (np.abs(x) < .33), trunk); body = smin(core, only(p, (x < -.05) & low & (y > .70), lower), .035)
    cloth = np.full(len(p), 9, np.float32); cloth[low] = robe(p[low], core[low], body[low]); up = only(p, (x > .05) & (y > 1.3), lambda q: smin(arm(q, SH[1], ELBOW, WRIST), ell(q, (.170, 1.462, -.010), (.050, .050, .050)), .03))
    d = smin(smin(body, up, .035), cloth, .004); d = np.minimum(np.minimum(d, only(p, y < .2, feet)), only(p, y < .1, slab))
    d = smin(d, only(p, (y > 1.48) & (np.abs(x) < .3), head), .02); d = smin(d, only(p, np.linalg.norm(p - np.float32(GRIP), axis=1) < .17, fist), .012)
    for c, r in CHIPS:
        o = np.linalg.norm(p - c, axis=1); m = o < r + .02; d[m] = np.maximum(d[m], r + .0012 * np.sin(p[m] @ np.float32((300, 210, 170))) - o[m])
    return d


def wear(count=46):
    """Chips on the edges that stick out: folds, elbow, hem, slab. A chip of marble is a shallow bowl, so each one is the bite of a larger ball."""
    r = np.random.default_rng(5); p = (r.random((60000, 3)) * (np.array(BOX[1]) - BOX[0]) + BOX[0]).astype(np.float32); p = p[np.abs(figure(p)) < .03]; e = np.float32(.004) * np.eye(3, dtype=np.float32)
    slope = lambda p: np.stack([figure(p + a) - figure(p - a) for a in e], 1)
    for _ in range(5): g = slope(p); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9; p = p - g * np.clip(figure(p), -.02, .02)[:, None]
    ok = np.abs(figure(p)) < .001; p, g = p[ok], g[ok]; t = np.cross(g, (.31, .9, .3)).astype(np.float32); t /= np.linalg.norm(t, axis=1)[:, None]; b = np.cross(g, t); sharp = sum(figure(p + a * .012) for a in (t, -t, b, -b)); calm = np.linalg.norm(p - np.float32(HEAD), axis=1) > .24; at = []      # never on the face
    for i in np.argsort(-sharp * (r.random(len(p)) ** .5))[:4000]:
        if calm[i] and len(CHIPS) < count and all(np.linalg.norm(p[i] - q) > .11 for q in at): at.append(p[i]); w = r.uniform(.016, .045); CHIPS.append((p[i] + g[i] * w * r.uniform(.72, .86), w))



def sample(f, lo, hi, h, block=8):
    """The field on a grid of step h, worked out in full only near the surface. Far away it is a constant with the right sign."""
    n = np.ceil((np.array(hi) - lo) / h / block).astype(int); lo = np.float32(lo); w = block * h
    c = lo + (np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3) + .5) * w; far = f(c.astype(np.float32))
    G = np.repeat(np.repeat(np.repeat(np.sign(far).reshape(n).astype(np.float32) * w * 1.9, block, 0), block, 1), block, 2)
    o = (np.stack(np.meshgrid(*[np.arange(block)] * 3, indexing='ij'), -1).reshape(-1, 3) * h).astype(np.float32); at = np.argwhere(np.abs(far.reshape(n)) < w * 1.9)      # the folds make the field steeper than a true distance
    def work(i):
        part = at[i:i + 384]; v = f(((part[:, None] * w + lo) + o).reshape(-1, 3).astype(np.float32)).reshape(-1, block, block, block)
        for (a, b, c), t in zip(part * block, v): G[a:a + block, b:b + block, c:c + block] = t
    with ThreadPoolExecutor(int(os.environ.get('CORES', '2'))) as pool: list(pool.map(work, range(0, len(at), 384)))
    return G


FIELD, BOX = figure, ((-.40, -.04, -.34), (.64, 2.0, .40))


def mesh(name, v, f):
    import bpy
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o


def solid(o):
    """Vertices and triangles of an object with its modifiers applied."""
    import bpy
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); f = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', f)
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); return v.reshape(-1, 3), f.reshape(-1, 3)


FAR = GRIP + (GRIP - HEAD) / np.linalg.norm(GRIP - HEAD) * .17         # where the hand goes when the head swells


def swell(p, back=False):
    """The face and the hand are carved and thinned out twice as large as the rest, so that they keep smaller triangles."""
    for c, R, g in ((HEAD, .17, 2.0), (FAR, .10, 1.8))[::-1 if back else 1]:
        c = np.float32(c); o = p - c; l = np.linalg.norm(o, axis=1)[:, None] + 1e-9; p = c + o * (np.where(l < g * R, 1 / g, 1 - R * (g - 1) / l) if back else np.where(l < R, g, 1 + R * (g - 1) / l))
    return p


def carve(h=.0025):
    """Mesh of the field, as it is."""
    import glob; sys.path += glob.glob(f'{sys.prefix}/lib/python3*/site-packages/bpy/*/python/lib/python3*/site-packages')
    import openvdb
    wear(); print('chips', len(CHIPS), flush=True)
    c = swell(np.stack(np.meshgrid(*[np.linspace(a, b, 24) for a, b in zip(*BOX)]), -1).reshape(-1, 3)); lo = c.min(0)
    G = sample(lambda p: FIELD(swell(p, True)), lo, c.max(0), h); print('field', G.shape, flush=True)
    grid = openvdb.FloatGrid(G.max()); grid.copyFromArray(G); v, _, q = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0); f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); a, b, c = v[f].transpose(1, 0, 2)
    np.savez(f'{kit.CACHE}/goddess-full.npz', v=swell(v * h + lo, True).astype(np.float32), f=f if (np.cross(b, c) * a).sum() > 0 else f[:, ::-1], chips=[(*c, r) for c, r in CHIPS]); print('surface', len(v), len(f), flush=True)


EYES = [(-2.5, 2.3 - 3.3, 5.7), (-2.4, -1.4, 8.6), (0, -1.6, 23), (-7.2, 3.6, 10.7), (3.5, -1.6, 14), (2.5, -.5, 5.7), (0, 1.4, 4.4), (-1.6, 3, 5), (6, 2, 9), (-5, 4, 6), (0, 9, 9)]   # places a camera can look from


def seen(v, f):
    """Triangles that some camera can see: what the sheet hides for good is not worth a triangle. The head and the arm stay whole."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    from scipy.spatial import cKDTree
    d = np.load(f'{kit.CACHE}/goddess-sheet.npz'); w = (v + (0, BASE, 0)) * S; c = w[f].mean(1); n = np.cross(w[f[:, 1]] - w[f[:, 0]], w[f[:, 2]] - w[f[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; keep = c[:, 1] > 3.5
    cloth = BVHTree.FromPolygons(d['v'].tolist(), d['f'].tolist()); key = (np.floor(c / .05).astype(int) * (73856093, 19349663, 83492791)).sum(1) * 64 + ((n > .3) * (1, 2, 4) + (n < -.3) * (8, 16, 32)).sum(1); _, first, inv = np.unique(key, return_index=True, return_inverse=True)
    show = np.zeros(len(first), bool)
    for i, k in enumerate(first):  # a few rays for each patch of 5 cm
        p = Vector(c[k] + n[k] * .03)
        show[i] = any(to.dot(Vector(n[k])) > -.25 * to.length and cloth.ray_cast(p, to.normalized(), to.length)[0] is None for to in (Vector(e) - p for e in EYES))
    near = cKDTree(c[first[show]]).query(c[first], distance_upper_bound=.14)[0] < .14      # and what is next to it, or the edge would be full of holes
    return keep | near[inv.ravel()]


# Three charts share her texture: the body around the vertical, the head around its own axis, the raised arm along its bones. x0, y0, width, height in the atlas
CHARTS = (0, 0, .62, 1), (.64, .41, .36, .59), (.64, 0, .17, .39)
HEM = (.83, 0, .17, .39)                 # and the hem of the sheet, four times side by side
BONES = spline([SH[1] - (ELBOW - SH[1]) * .3, SH[1], ELBOW, WRIST, GRIP + HAND @ np.array([.045, 0, 0])], 16).astype(float)


def chart(k, p):
    """Where points of the stone lie in the atlas, taken as part of the body, the head or the arm: once around, and along. Both from 0 to 1."""
    if k == 0:  # a cylinder that leans in at the shoulders and out at the slab, or what looks up would be smeared
        r = np.hypot(p[:, 0], p[:, 2]); y = p[:, 1]; return np.arctan2(p[:, 0], p[:, 2]) / (2 * math.pi) + .5, (y - .5 * np.maximum(r - .06, 0) * step(1.1, 1.5, y) - .5 * np.maximum(r - .1, 0) * step(.12, 0, y) + .13) / 1.68
    if k == 1:
        q = (p - HEAD) @ HROT / HALF; r, y = np.hypot(q[:, 0], q[:, 2]), q[:, 1] + .1; return (np.where(y > 0, np.arctan2(y, r), y + .4 * (r - .5) * step(-.5, -.9, y)) + 1.5) / 3.1, np.arctan2(q[:, 0], q[:, 2] + .05) / (2 * math.pi) + .5
    d = np.gradient(BONES, axis=0); L = np.linalg.norm(d, axis=1); d /= L[:, None]; b = np.cross(d, (0, .5, -1)); b /= np.linalg.norm(b, axis=1)[:, None]; i = np.argmin(((p[:, None] - BONES) ** 2).sum(-1), 1); q = p - BONES[i]
    return np.arctan2((q * b[i]).sum(1), (q * np.cross(b, d)[i]).sum(1)) / (2 * math.pi) + .5, (np.concatenate([[0], np.cumsum(L)[:-1]])[i] + (q * d[i]).sum(1)) / L.sum()


def unwrap(v, f):
    """Splits her into the charts. A vertex can only have one place in the texture, so the light would break along the seams: each chart keeps
    the next ring of faces of its neighbour, tucked in a little under the real ones, and both sides of the seam shade the same."""
    c = v[f].mean(1); n = np.zeros_like(v); k = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for i in range(3): np.add.at(n, f[:, i], k)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; w = ELBOW - SH[1]; w /= np.linalg.norm(w); of = np.where(((c - SH[1]) @ w > .05) & (c[:, 0] > .15) & (c[:, 1] > 1.3), 2, np.where(c[:, 1] > 1.505, 1, 0)); P, U, key = [], [], []
    for k, (x, y, a, b) in enumerate(CHARTS):
        rim = np.zeros(len(v), bool); rim[f[of == k]] = True; other = np.zeros(len(v), bool); other[f[of != k]] = True; rim &= other
        for q, under in ((f[(of != k) & rim[f].any(1)], True), (f[of == k], False)):
            down = under & ~rim[q]; t, s = [e.reshape(-1, 3) for e in chart(k, v[q].reshape(-1, 3))]; r = s if k == 1 else t; turn = (np.ptp(r, axis=1) > .5)[:, None] & (r < .5); r += turn; U.append(np.stack([x + a * (.01 + .98 * np.minimum(t, 1.02)), y + b * (.01 + .98 * np.minimum(s, 1.02))], -1)); P.append(v[q] - n[q] * .0016 * down[..., None]); key.append(np.stack([q, 0 * q + k, down, turn], -1))
    key = np.concatenate(key).reshape(-1, 4); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); return np.concatenate(P).reshape(-1, 3)[first], inv.reshape(-1, 3), np.concatenate(U).reshape(-1, 2)[first]


def body(count=27000):
    """Thinned out, without what is under the sheet or under the slab, and laid out in the atlas."""
    kit.reset(); d = np.load(f'{kit.CACHE}/goddess-full.npz'); v, f = d['v'], d['f']; f = f[(v[f][:, :, 1] > -.029).any(1)]
    if os.path.exists(f'{kit.CACHE}/goddess-sheet.npz'): f = f[seen(v, f)]
    used, f = np.unique(f, return_inverse=True); f = f.reshape(-1, 3); o = mesh('b', swell(v[used]), f); o.modifiers.new('d', 'DECIMATE').ratio = count / len(f); v, f = solid(o); v, f, uv = unwrap(swell(v, True).astype(float), f)
    import bpy
    o = mesh('n', v, f); me = o.data; me.shade_smooth(); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_auto_smooth(angle=.62)       # the normals that kit.assemble() will give her: the relief is painted against them
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); n = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', n); assert len(me.polygons) == len(f)
    np.savez_compressed(f'{kit.CACHE}/goddess-body.npz', v=v.astype(np.float32), f=f, uv=uv, n=n.reshape(-1, 3, 3)); print('body', len(f), 'in the head', (v[f].mean(1)[:, 1] > 1.56).sum(), flush=True)


def noise(p, f, seed, octaves=3):
    """Noise in space, 0 to 1. The stone is painted through and through, so no seam and no stretch shows on it."""
    g = np.random.default_rng(seed).random((32, 32, 32), np.float32); out = 0
    for o in range(octaves):
        q = p * np.float32(f) * 2 ** o + 7.3 * o; i = np.floor(q).astype(int); t = q - i; t = t * t * (3 - 2 * t); (a, b, c), (u, v, w) = i.T % 32, t.T; at = lambda x, y, z: g[(a + x) % 32, (b + y) % 32, (c + z) % 32]
        out = out + .5 ** o * sum(at(x, y, z) * (u if x else 1 - u) * (v if y else 1 - v) * (w if z else 1 - w) for x in (0, 1) for y in (0, 1) for z in (0, 1))
    return out / sum(.5 ** o for o in range(octaves))


def flat(uv, f, N):
    """Which triangle covers each texel, and where in it. Later triangles win."""
    who = np.full((N, N), -1); at = np.zeros((N, N, 3), np.float32)
    for i, t in enumerate(uv[f] * N - .5):
        lo = np.maximum(np.ceil(t.min(0) - .5).astype(int), 0); hi = np.minimum(np.floor(t.max(0) + .5).astype(int), N - 1)
        if (hi < lo).any(): continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1)); (a, b), (c, d) = t[1] - t[0], t[2] - t[0]; k = a * d - b * c
        if abs(k) < 1e-9: continue
        p, q = x - t[0, 0], y - t[0, 1]; r, s = (p * d - q * c) / k, (q * a - p * b) / k; m = (r > -.02) & (s > -.02) & (r + s < 1.02); who[y[m], x[m]] = i; at[y[m], x[m]] = np.stack([1 - r - s, r, s], -1)[m]
    return who, at


def paint_(N=1024):
    """Marble that stood for years under a broken roof: washed pale where the rain runs, grey and brown where it does not reach, dust on what looks up.
    The relief is the stone as it was carved, seen against the thinned out faces, so the folds and the curls stay crisp."""
    import paint
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, map_coordinates
    CHIPS[:] = [(c, r) for *c, r in np.load(f'{kit.CACHE}/goddess-full.npz')['chips']]; d = np.load(f'{kit.CACHE}/goddess-body.npz'); v, f, uv, n = d['v'], d['f'], d['uv'], d['n']
    turn = np.argsort(np.hypot(*v[f].mean(1)[:, ::2].T)); who, at = flat(uv, f[turn], N); on = who >= 0; w, a = turn[who[on]], at[on][..., None]       # what lies further out hides what is behind it
    p, m = (v[f[w]] * a).sum(1), (n[w] * a).sum(1); (e, g), (h, k) = [[q[f[w, i]] - q[f[w, 0]] for i in (1, 2)] for q in (v, uv)]
    unit = lambda q: q / (np.linalg.norm(q, axis=1)[:, None] + 1e-12); s = np.sign(h[:, :1] * k[:, 1:] - k[:, :1] * h[:, 1:]); m = unit(m); T = (e * k[:, 1:] - g * h[:, 1:]) * s; T = unit(T - m * (T * m).sum(1)[:, None]); B = (g * h[:, :1] - e * k[:, :1]) * s; B = unit(B - m * (B * m).sum(1)[:, None])
    def field(q):
        q = q.astype(np.float32); out = np.empty(len(q), np.float32)
        def work(i): out[i:i + 60000] = FIELD(q[i:i + 60000])
        with ThreadPoolExecutor(int(os.environ.get('CORES', '2'))) as pool: list(pool.map(work, range(0, len(q), 60000)))
        return out
    slope = lambda q, e: unit(np.stack([field(q + a) - field(q - a) for a in np.eye(3) * e], 1))
    for _ in range(2): p = p - slope(p, .002) * np.clip(field(p), -.01, .01)[:, None]
    real = slope(p, .0016); real = np.where(((real * m).sum(1) > .2)[:, None], real, m); G = sample(FIELD, *BOX, .005); near = lambda q: map_coordinates(G, ((q - BOX[0]) / .005).T, order=1, mode='nearest')
    shut = lambda l, q: 1 - np.clip(near(p + q * l) / l, 0, 1); deep = (shut(.008, real) + shut(.02, real) + shut(.05, real)) / 3; under = sum(shut(l, unit(real * .6 + (0, 1, 0))) for l in (.03, .07, .14)) / 3; edge = np.clip(-near(p - real * .009) / .009, 0, 1); edge = paint.smooth(.75, .35, edge); top = np.clip(real[:, 1], 0, 1)
    run = noise(p * (1, .045, 1), 42, 4); big = noise(p, 3, 5); fine = noise(p, 60, 6); vein = paint.smooth(.030, 0, np.abs(noise(p + .06 * noise(p, 9, 8)[:, None], 4.5, 7, 4) - .5)) * paint.smooth(.42, .62, noise(p, 3.5, 9)); face = np.exp(-np.sum((p - HEAD - HROT @ np.array([0, -.02, .09])) ** 2, 1) / .0055)
    crust = np.clip(paint.smooth(.30, .85, deep + .25 * (fine - .5)) * .85 + under * paint.smooth(.35, .70, run) * .55 * (1 - .7 * face), 0, 1); wash = paint.smooth(.52, .74, run) * (1 - under) * (1 - top) * paint.smooth(.35, .6, big) * (1 - face); dust = paint.smooth(.45, .95, top) * (.35 + .65 * fine); foot = paint.smooth(.30, .0, p[:, 1]) * (.4 + .6 * big)
    c = paint.rgb('#dcd8cd') * (.94 + .12 * (big - .5) + .05 * (fine - .5))[:, None]; mix = lambda c, h, t: c + (paint.rgb(h) - c) * np.clip(t, 0, 1)[:, None]
    c = mix(c, '#c9b994', .35 * paint.smooth(.5, .75, noise(p, 5, 11))); c = mix(c, '#8f9698', .55 * vein); c = mix(c, '#a29a88', .55 * wash); c = mix(c, '#b3aa96', .45 * dust); c = mix(c, '#7d7a66', .45 * foot); c = mix(c, '#4a4437', .92 * crust); c = mix(c, '#eeebe2', .5 * edge * (1 - crust)); pit = paint.smooth(.70, .82, noise(p, 150, 12, 2)) * (1 - face); c = c * (1 - .12 * pit)[:, None] * 1.1      # as bright on the whole as the plain white she had: she has to stand out from the sheet
    grain = lambda q: .55 * noise(q, 210, 13, 2) + noise(q, 65, 14, 2) - .5 * paint.smooth(.70, .82, noise(q, 150, 12, 2)); g = np.stack([grain(p + a) - grain(p - a) for a in np.eye(3) * .0012], 1) * .16 * (1 - .6 * face)[:, None]; real = unit(real - g + real * (g * real).sum(1)[:, None])
    tan = np.stack([(real * a).sum(1) for a in (T, B, m)], 1); rough = np.clip(.46 + .10 * fine + .35 * crust + .22 * dust + .10 * wash, 0, 1)
    # the hem, sewn from cotton of the colour of the sheet: from the lining over the edge to the outside, and along
    y, x = np.mgrid[0:int(HEM[3] * N), 0:int(HEM[2] * N)]; o = x * 4 / x.shape[1]; q = np.stack([o * 1.3, y / 90, 0 * o], -1).reshape(-1, 3); a, b = noise(q, 1.6, 21, 4).reshape(x.shape), noise(q * (6, 60, 1), 1, 22, 2).reshape(x.shape); o = np.abs(o % 1 - .5) / .44; cotton = np.asarray(Image.open(f'{kit.TEX}/sheet-color.png').convert('RGB')).reshape(-1, 3).mean(0) / 255
    stitch = (np.abs(o - .78) < .05) & (y % 6 < 4) & (a > .36); hem = cotton * (1.06 + .5 * (a - .5) + .22 * (b - .5) - .30 * stitch - .22 * paint.smooth(.9, 1, o) + .10 * paint.smooth(.30, .05, o))[..., None]; hem = hem + (paint.rgb('#4d463a') - hem) * (.55 * paint.smooth(.55, .75, a))[..., None]
    fill = distance_transform_edt(~on, return_distances=False, return_indices=True)
    def spread(q): out = np.zeros((N, N, q.shape[1])); out[on] = q; return out[tuple(fill)][::-1]
    u8 = lambda q: (np.clip(q, 0, 1) * 255 + .5).astype('uint8'); c, tan, rough = u8(spread(c)), u8(spread(tan) * .5 + .5), u8(spread(rough[:, None]))
    i, j = N - int(HEM[1] * N) - len(hem), int(HEM[0] * N); at = slice(i, i + len(hem)), slice(j, j + hem.shape[1]); c[at], tan[at], rough[at] = u8(hem[::-1]), (128, 128, 255), 235
    for q, name in ((c, 'color'), (tan, 'normal'), (rough[..., 0], 'rough')): Image.fromarray(q).save(f'{kit.TEX}/goddess-{name}.png')
    for q, name in ((c, 'color'), (np.concatenate([tan[..., :2], rough], -1), 'nr')): Image.fromarray(q).save(f'{kit.OUT}/goddess-{name}.webp', quality=82, method=6)
    print('painted', round(on.mean(), 2), 'of the atlas', flush=True)


def goddess(m):
    d = np.load(f'{kit.CACHE}/goddess-body.npz'); kit.part('obj', 'goddess').add(((d['v'] + (0, BASE, 0)) * S).tolist(), d['f'].tolist(), m, d['uv'].tolist())


def cover(m):
    """The sheet, its lining where a camera sees it, and the sewn edge."""
    d = np.load(f'{kit.CACHE}/goddess-sheet.npz'); kit.part('obj', 'sheet').add(d['v'].tolist(), d['f'].tolist(), m, d['uv'].tolist()); kit.part('obj', 'goddess').add(d['hv'].tolist(), d['hf'].tolist(), m, d['huv'].tolist())


def statue():
    """What stands on the pedestal of the hall."""
    from station import SX, SY, SZ
    m = kit.T(SX, SY, SZ); goddess(m); cover(m)


def studio(m): goddess(m); cover(m)


REPLACES = {'statue': statue}


# ---------------------------------------------------------------- the sheet
WIDE, DEEP = 8.2, 4.3                    # size in metres: the edge that crosses her head, and from there down her back
OVER = 2.8                               # metres of that edge on the far side of the head
FEET = 3.3                               # height of the pedestal in the hall
PLINTH = [(1.36, .0, -.12), (1.26, -.1, -.7), (1.40, -.7, -.8), (2.11, -.8, -2.3)]      # radius, top and bottom of the drums under her feet. As in pedestal.py


class Solid:
    """Distance and direction to the statue, read from a grid, and to her pedestal and the pole of the flag. In metres."""

    def __init__(self, h=.006):
        g = sample(FIELD, *BOX, h); self.g = (g * S / np.maximum(np.sqrt(sum(a * a for a in np.gradient(g, h))), .6)).ravel(); self.step = g.shape[1] * g.shape[2], g.shape[2]; self.h, self.lo, self.n = h * S, np.float32((np.array(BOX[0]) + (0, BASE, 0)) * S), np.array(g.shape) - 2

    def stone(self, p):
        q = (p - self.lo) / self.h; i = q.astype(np.int32); out = ((i < 0) | (i > self.n)).any(1); i = np.clip(i, 0, self.n); a, b, c = (q - i).T; X, Y = self.step; k = i[:, 0] * X + i[:, 1] * Y + i[:, 2]; g = lambda o: self.g[k + o]
        d = ((g(0) * (1 - a) + g(X) * a) * (1 - b) + (g(Y) * (1 - a) + g(X + Y) * a) * b) * (1 - c) + ((g(1) * (1 - a) + g(X + 1) * a) * (1 - b) + (g(Y + 1) * (1 - a) + g(X + Y + 1) * a) * b) * c; d[out] = 1; return d

    def __call__(self, p, turn=False):
        """Distance, and with `turn` the direction away from the surface too."""
        d = self.stone(p); n = np.stack([self.stone(p + a) - self.stone(p - a) for a in np.eye(3, dtype=np.float32) * self.h], 1) if turn else None; (x, y, z), r = p.T, np.hypot(p[:, 0], p[:, 2])
        for R, y1, y0 in PLINTH:  # round edges of 3 cm
            u, v = r - R + .03, np.maximum(y - y1, y0 - y) + .03; c = (u > 0) & (v > 0); k = np.where(c, np.hypot(u, v), np.maximum(u, v)) - .03; m = k < d; d = np.where(m, k, d)
            if turn: a, b = np.where(c, u, u >= v), np.where(c, v, v > u); n[m] = np.stack([x / (r + 1e-6) * a, b, z / (r + 1e-6) * a], 1)[m]
        k = np.maximum(np.maximum(np.abs(x) - 1.08, np.abs(z - 1.36) - .5), y + .78); m = k < d; d = np.where(m, k, d)        # the block of the plate
        if turn: n[m] = 0, 1, 0
        a, b = x - 1.12 - .03 * (y + FEET), z - .35; k = np.hypot(a, b); m = k - .038 < d; d = np.where(m, k - .038, d)
        if turn: n[m] = np.stack([a, 0 * a, b], 1)[m]; return d, n / (np.linalg.norm(n, axis=1)[:, None] + 1e-6)
        return d


def links(P, i, j):
    """Both ends of every link that goes i rows down and j columns along: views of P, in groups where no point comes twice."""
    if i and j: return [(P[:, c:-1:2, :-1], P[:, c + 1::2, 1:]) if j > 0 else (P[:, c:-1:2, 1:], P[:, c + 1::2, :-1]) for c in (0, 1)]
    k = i or j; out = []
    for c in range(2 * k): a, b = (P[:, c::2 * k], P[:, c + k::2 * k]) if i else (P[:, :, c::2 * k], P[:, :, c + k::2 * k]); out.append((a[:, :b.shape[1], :b.shape[2]], b))
    return out


def fall(solid, X, u, v, seconds, sub, thick=.045, slack=1., soft=4e-5, grip=1.1, ways=(), held=.95):
    """Position based cloth: links keep their length, the statue pushes it out and holds it by friction, and it does not go through itself.
    X (rows, columns, 3) starts at rest. u, v: its own coordinates. ways: corners that hands lead for a while. held: half the width that stays caught on the clasp of the shoulder."""
    from scipy.spatial import cKDTree
    nv, nu, _ = X.shape; n, l, dt = nv * nu, u[0, 1] - u[0, 0], 1 / 60 / sub; P = np.ascontiguousarray(X.transpose(2, 0, 1), np.float32); V = np.zeros_like(P); caught = (((np.abs(u) < .3) | (np.abs(u - 1.9) < held)) & (v < .35)).ravel(); L = l * slack
    net = [(0, 1, L, 0, 0), (1, 0, L, 0, 0), (1, 1, L * 2 ** .5, 2e-7, 0), (1, -1, L * 2 ** .5, 2e-7, 0), (0, 2, 2 * L, soft, 0), (2, 0, 2 * L, soft, 0), (0, 4, 4 * L, 0, 1), (4, 0, 4 * L, 0, 1)]      # rows, columns, length, how soft, 1 = only pulls
    hands = [(d < .12, np.unravel_index(np.argmin(d), d.shape), way) for k, way in ways for d in (np.hypot(u - k[0], v - k[1]),)]
    for s in range(int(seconds * 60) * sub):
        t = s / 60 / sub; V[1] -= 9.8 * dt; V *= (1 - 1.1 * dt) * np.minimum(1, 6 / np.maximum(np.sqrt((V * V).sum(0)), 1e-6)); Q = (P + V * dt).astype(np.float32)
        for i, j, k, c, only in net:
            for a, b in links(Q, i, j): e = a - b; r = np.sqrt((e * e).sum(0)); q = (r - np.float32(k)) / (np.float32(2 + c / dt ** 2) * r + 1e-9); e *= np.maximum(q, 0) if only else q; a -= e; b += e
        for near, i, way in hands:
            if t < way[-1][0]: T, *G = zip(*way); Q[:, near] += ((np.float32([np.interp(t, T, g) for g in G]) - Q[(slice(None), *i)]) * .5)[:, None]
        q = np.ascontiguousarray(Q.reshape(3, -1).T)
        if s % 4 == 0: a, b = cKDTree(q).query_pairs(l * .95, output_type='ndarray').T; k = (np.abs(a // nu - b // nu) > 1) | (np.abs(a % nu - b % nu) > 1); A, B = a[k], b[k]; close = np.flatnonzero(solid(q) < thick + 30 * dt)
        e = q[A] - q[B]; k = np.sqrt((e * e).sum(1)); m = k < l * .95; a, b = A[m], B[m]; e = e[m] * (.35 * (l * .95 - k[m]) / (k[m] + 1e-9))[:, None]; r = np.sqrt(np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1))
        for c in range(3): q[:, c] += (np.bincount(a, e[:, c], n) - np.bincount(b, e[:, c], n)) / r
        i = close[solid(q[close]) < thick]; d, N = solid(q[i], True); D = (thick - d)[:, None]; p = q[i] + N * D; go = p - P.reshape(3, -1).T[i]; go -= N * (go * N).sum(1)[:, None]; k = np.linalg.norm(go, axis=1)[:, None]
        q[i] = p - go * np.minimum(1, (np.where(caught[i], 5, grip)[:, None] * D + .00004) / np.maximum(k, 1e-9)); Q = np.ascontiguousarray(q.T, np.float32).reshape(3, nv, nu); V = (Q - P) / np.float32(dt); P = Q
    return P.transpose(1, 2, 0)


CROWN, TURN = np.array((0, 4.72, -.02)), .28
ALONG, DOWN = np.array((-math.cos(TURN), 0, math.sin(TURN))), np.array((-math.sin(TURN), 0, -math.cos(TURN)))     # how the sheet is held out over her at first
WAYS = {(0, .05): [(0, 0, 4.72, -.02), (.6, -.01, 4.60, -.02), (99, -.01, 4.60, -.02)],                      # caught on the diadem
        **{(u, .05): [(0, -u, 4.7, .05), (.7, -.6 - u * .3, 4.2, z), (1.5, x, y + .06, z), (3.3, x, y, z)] for u, x, y, z in ((1.15, -.43, 3.62, -.22), (1.65, -.40, 3.66, -.08), (2.15, -.36, 3.68, .04), (2.65, -.29, 3.62, .17))},   # laid on the shoulder
        (5.3, .1): [(0, -5.2, 4.7, .6), (.9, -2.6, 3.6, 2.4), (1.9, -.3, 2.0, 1.9), (2.8, .30, .9, 1.35), (3.4, .30, .75, 1.1)],     # a corner slides off in front of her
        (5.35, 4.2): [(0, *(CROWN + 5.35 * ALONG + 4.2 * DOWN)), (.9, -3.4, 2.2, 2.4), (1.9, -1.5, .9, 2.2), (2.8, -.95, .4, 1.3), (3.4, -.80, .05, .95)], (4.5, 4.2): [(0, *(CROWN + 4.5 * ALONG + 4.2 * DOWN)), (.9, -3.2, 2.1, 1.0), (1.9, -1.8, .8, 1.5), (2.8, -1.3, .2, 1.0), (3.4, -1.05, -.02, .75)]}      # and the other end is dropped in a heap on the pedestal


def sheet():
    """Let it fall as a coarse net, then again at twice the detail and 4% wider, so that the slack breaks into folds."""
    from scipy.interpolate import RectBivariateSpline as Spline
    solid = Solid(); l = WIDE / 175; u, v = np.meshgrid(np.arange(176) * l - OVER, np.arange(round(DEEP / l) + 1) * l); X = CROWN + u[..., None] * ALONG + v[..., None] * DOWN; X[..., 1] += .02 * np.sin(u * 3) * np.sin(v * 2.3); X = fall(solid, X, u, v, 6, 14, ways=WAYS.items()); print('fell', flush=True)
    i, j = np.arange(X.shape[0]), np.arange(176); fine = lambda a: Spline(i, j, a)(np.linspace(0, i[-1], i[-1] * 2 + 1), np.linspace(0, 175, 351)); X, u, v = np.stack([fine(X[..., c]) for c in range(3)], -1), fine(u), fine(v)
    np.save(f'{kit.CACHE}/goddess-cloth.npy', fall(solid, X, u, v, 3, 20, .03, 1.04, 1e-5, 5).astype(np.float32)); print('settled', flush=True); cut()


def thin(v, f, uv, count):
    """Fewer triangles where the cloth is flat."""
    o = mesh('t', v, f.tolist()); l = o.data.uv_layers.new(); l.uv.foreach_set('vector', uv[f].astype(np.float32).ravel()); o.modifiers.new('d', 'DECIMATE').ratio = count / len(f) / 2; a, b = solid(o); import bpy
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); k = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', k); t = np.empty(len(k) * 2, np.float32); me.uv_layers[0].uv.foreach_get('vector', t); out = np.zeros((len(a), 2), np.float32); out[k] = t.reshape(-1, 2); return a.astype(float), b, out


def crisp(v, f):
    """kit.assemble() smooths every sheet. Moves the points so that the folds come out of it as they went in."""
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1), axis=0); w = np.bincount(e.ravel(), minlength=len(v)); x = v
    def soft(x):
        for _ in range(4): m = (x[e[:, 0]] + x[e[:, 1]]) / 2; x = x / 2 + np.stack([np.bincount(e[:, 0], m[:, c], len(v)) + np.bincount(e[:, 1], m[:, c], len(v)) for c in range(3)], 1) / w[:, None] / 2
        return x
    for _ in range(12): x = x + v - soft(x)
    return x


def cut(count=30500):
    """From the net to what the hall needs: the outside, the lining only where a camera looks into it, and the hem. -> cache/goddess-sheet.npz"""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from scipy.ndimage import binary_dilation
    kit.reset(); X = np.load(f'{kit.CACHE}/goddess-cloth.npy').astype(float); nv, nu, _ = X.shape; l = WIDE / (nu - 1); q = np.arange(nv * nu).reshape(nv, nu); q = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1); v = X.reshape(-1, 3); n = np.zeros_like(v); k = np.cross(v[q[..., 2]] - v[q[..., 0]], v[q[..., 3]] - v[q[..., 1]])
    for i in range(4): np.add.at(n, q[..., i], k)
    n /= np.linalg.norm(n, axis=1)[:, None]; uv = np.stack(np.meshgrid(np.arange(nu) * l, np.arange(nv) * l), -1).reshape(-1, 2); cloth = BVHTree.FromPolygons(v.tolist(), q.reshape(-1, 4).tolist())
    def shows(i, side):      # a few rays for each patch of 9 cm
        p, d = Vector(v[i] + n[i] * side * .02), Vector(n[i] * side); return any(d.dot(to) > 0 and cloth.ray_cast(p, to.normalized(), to.length)[0] is None for to in (Vector(e) - p for e in EYES))
    open_ = [binary_dilation([[shows(j * nu + i, side) for i in range(2, nu - 1, 4)] for j in range(2, nv - 1, 4)], np.ones((3, 3))).repeat(4, 0).repeat(4, 1)[:nv - 1, :nu - 1] for side in (1, -1)]; open_ = [np.pad(a, ((0, nv - 1 - a.shape[0]), (0, nu - 1 - a.shape[1])), 'edge') for a in open_]
    edge = np.minimum(np.minimum(uv[:, 0], WIDE - uv[:, 0]), np.minimum(uv[:, 1], uv[:, 1].max() - uv[:, 1])); V, F, U, at = [], [], [], 0; parts = (open_[0], 1), (open_[1], -1), (~open_[0] & ~open_[1], 1); size = [a.sum() * (.12 if i == 2 else 1) for i, (a, _) in enumerate(parts)]
    for (a, side), k in zip(parts, size):
        used, f = np.unique(q[a], return_inverse=True); f = f.reshape(-1, 4); a, b, c = thin((v - n * (side < 0) * (.004 + .008 * step(0, .08, edge))[:, None])[used], f if side > 0 else f[:, ::-1], uv[used], count * k / sum(size)); V.append(crisp(a, b)); F.append(b + at); U.append(c); at += len(a)
    hv, hf, hu, piece = [], [], [], 0; grid = np.arange(nv * nu).reshape(nv, nu); both = open_[0] | open_[1]; walk = lambda p, i, j: [i] if j - i < 2 or (d := np.linalg.norm(np.cross(p[i + 1:j] - p[i], p[j] - p[i]), axis=1) / (np.linalg.norm(p[j] - p[i]) + 1e-9)).max() < .013 and np.linalg.norm(p[j] - p[i]) < .5 else walk(p, i, m := i + 1 + (int(d.argmax()) if d.max() >= .013 else (j - i) // 2 - 1)) + walk(p, m, j)      # the points that a line needs to stay within 13 mm
    for line, inner, show in ((grid[0], grid[2], both[0]), (grid[-1], grid[-3], both[-1]), (grid[:, 0], grid[:, 2], both[:, 0]), (grid[:, -1], grid[:, -3], both[:, -1])):
        p = v[line]; o = v[inner] - p; o -= n[line] * (o * n[line]).sum(1)[:, None]; o /= np.linalg.norm(o, axis=1)[:, None]; way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); show = np.concatenate([show, show[-1:]]); flip = -1 if (np.cross(o, n[line]) * np.gradient(p, axis=0)).sum() > 0 else 1
        for a in range(0, len(line) - 1, 58):      # pieces of 1.35 m, each on its own column of the atlas
            b = min(a + 58, len(line) - 1)
            if not show[a:b + 1].any(): continue
            i = a + np.array(walk(p[a:b + 1], 0, b - a) + [b - a]); k = len(hv); ring = np.array([(.036, -.002), (.004, -.011), (-.008, 0), (.004, .011), (.036, .002)][::flip])
            hv += [tuple(p[j] + o[j] * x + n[line[j]] * y) for j in i for x, y in ring]; hu += [(HEM[0] + HEM[2] * (piece % 4 + .06 + .22 * c) / 4, HEM[1] + HEM[3] * (.01 + .98 * (way[j] - way[a]) / 1.6)) for j in i for c in range(5)]; hf += [(k + r * 5 + c, k + r * 5 + c + 1, k + r * 5 + c + 6, k + r * 5 + c + 5) for r in range(len(i) - 1) for c in range(4)]; piece += 1
    print('seen', [round(float(a.mean()), 2) for a in open_], 'triangles', [len(f) for f in F], 'hem', len(hf) * 2, flush=True); np.savez_compressed(f'{kit.CACHE}/goddess-sheet.npz', v=np.concatenate(V), f=np.concatenate(F), uv=np.concatenate(U), hv=hv, hf=hf, huv=hu)


if __name__ == '__main__': {'body': body, 'carve': carve, 'sheet': sheet, 'cut': cut, 'paint': paint_}[sys.argv[1]]()
