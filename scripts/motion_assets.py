"""Pictures of the home page made from numbers: the three medals, the paper of the floor plan and the wall of the statements.
  $PY scripts/motion_assets.py [medals|paper|wall]   ->  public/medals, public/map, public/ink
The medals come from the same height maps as the ones on the 3D statue (scene/reliefs.py)."""
import os, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur, map_coordinates, zoom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
st = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
srgb = lambda c: np.clip(np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055), 0, 1)
hexa = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2

def fbm(h, w, cell, seed, octaves=5, stretch=1.):
    r = np.random.default_rng(seed); out = np.zeros((h, w)); a = 1.; t = 0.
    for _ in range(octaves):
        gh, gw = int(h / cell) + 3, int(w / (cell * stretch)) + 3
        y, x = np.mgrid[0:h, 0:w]
        out += a * map_coordinates(r.random((gh, gw)), [y / cell + .5, x / (cell * stretch) + .5], order=3, mode='wrap'); t += a; a *= .5; cell = max(1.2, cell / 2)
    return out / t

def save(rgb, path, alpha=None, q=86):
    a = (srgb(rgb) * 255 + np.random.default_rng(1).random(rgb.shape[:2])[..., None]).clip(0, 255).astype('uint8')
    im = Image.fromarray(a)
    if alpha is not None: im.putalpha(Image.fromarray((np.clip(alpha, 0, 1) * 255).astype('uint8')))
    im.save(f'{ROOT}/public/{path}', quality=q, method=6, alpha_quality=90); print(path, im.size, os.path.getsize(f'{ROOT}/public/{path}') // 1024, 'kB')

METAL = {'lion': ('7f5630', '2b2418', '4d6a58', .55), 'unicorn': ('8d959b', '23272b', '3b4650', .3), 'maiden': ('b0822c', '3a270c', '5c4a1c', .3)}   # metal, dirt, tarnish

def medals():
    """The same three medals as the ones under the statue (scene/reliefs.py): bronze, silver and gold."""
    for k, (name, (metal, dirt, tarnish, much)) in enumerate(METAL.items()):
        H = np.load(f'{ROOT}/scene/cache/plaque-{name}.npy').astype(float); H = blur((H - H.min()) / np.ptp(H), 1.5); N = len(H)
        yy, xx = np.mgrid[0:N, 0:N]; X, Y = (xx / (N - 1) - .5) * 2.12, (.5 - yy / (N - 1)) * 2.12; R = np.hypot(X, Y)
        gy, gx = np.gradient(H * 62); wear = fbm(N, N, 60, 40 + k); fine = fbm(N, N, 9, 50 + k, 2)
        gx = gx + (np.gradient(fine)[1]) * .45; gy = gy + (np.gradient(fine)[0]) * .45
        n = np.stack([-gx, gy, np.full_like(H, 1.)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        # cavities: lower than what is around them
        low = np.clip((blur(H, 9) - H) * 5 + (blur(H, 24) - H) * 1.6, 0, 1); high = np.clip((H - blur(H, 5)) * 9, 0, 1)
        patina = np.clip(low * 1.25 + st(.45, .7, wear) * .5, 0, 1)[..., None]
        base = hexa(metal) * (1 - patina) + hexa(dirt) * patina
        green = (st(.52, .68, fbm(N, N, 34, 70 + k)) * low)[..., None] * much; base = base * (1 - green) + hexa(tarnish) * green
        rough = np.clip(.4 + .3 * patina[..., 0] - .12 * high + (fine - .5) * .3, .16, .9)
        out = base * .055
        v = np.array([0, 0, 1.])
        for d, c, s, soft in (((-.52, .68, .62), (1., .86, .66), 1.5, 1), ((.8, -.1, .4), (.28, .62, .72), .75, 1), ((.05, .35, .95), (.95, .9, .82), .3, 1)):
            d = np.array(d) / np.linalg.norm(d); h = (d + v) / np.linalg.norm(d + v); nl = np.clip(n @ d, 0, 1); nh = np.clip(n @ h, 0, 1)
            # shadow of the relief: march towards the light
            sh = np.ones_like(H)
            for t in (3, 6, 10, 15, 22): sh *= 1 - .3 * np.clip((map_coordinates(H, [yy - d[1] * t, xx + d[0] * t], order=1, mode='nearest') - H) * 9 - t * .06, 0, 1)
            p = 2 / rough ** 3; spec = (p + 2) / 8 * nh ** p * nl * .8
            out += (base * nl[..., None] + (base * 1.5 + .02) * np.minimum(spec, 7)[..., None]) * np.array(c) * s * sh[..., None]
        out *= (1 - .55 * low)[..., None]; out += (base * 1.4 + .02) * (high ** 1.5)[..., None] * .16
        out *= (.55 + .6 * st(-1.1, .9, Y - X * .55))[..., None]; out = out * .92; out = out / (1 + out * .38)
        a = 1 - st(.985, .998, R); k2 = 384 / N
        img = np.stack([zoom(blur(out[..., i] * a, .7), k2, order=1) for i in range(3)], -1); al = zoom(blur(a, .7), k2, order=1)
        save(img / np.maximum(al, .02)[..., None], f'medals/{name}.webp', al)

def paper():
    """Old sheet, folded in eight, stained and with worn edges, under one lamp."""
    W, H = 1840, 1160; yy, xx = np.mgrid[0:H, 0:W].astype(float)
    big, mid, fib = fbm(H, W, 420, 1), fbm(H, W, 90, 2), fbm(H, W, 5, 3, 3, 3.5); grain = np.random.default_rng(4).normal(size=(H, W))
    h = .75 * mid + .06 * fib + .5 * big; crease = np.zeros((H, W)); worn = np.zeros((H, W))
    for i, (ax, at) in enumerate((('x', .25), ('x', .5), ('x', .75), ('y', .5))):
        s, L, o = (xx, W, yy) if ax == 'x' else (yy, H, xx)
        d = s - L * at - (map_coordinates(np.random.default_rng(20 + i).random(40), [o / 60], order=3) - .5) * 5
        h += (1 if i % 2 else -1) * .9 * np.exp(-np.abs(d) / 26) ; crease += np.exp(-(d / 1.5) ** 2); worn += np.exp(-np.abs(d) / 9) * st(.42, .7, fbm(H, W, 40, 30 + i))
    rg = np.random.default_rng(12)
    for _ in range(26): # small creases of a sheet that was in a pocket
        x0, y0, a, L = rg.random() * W, rg.random() * H, rg.random() * np.pi, rg.uniform(60, 260); u, v = (xx - x0) * np.cos(a) + (yy - y0) * np.sin(a), -(xx - x0) * np.sin(a) + (yy - y0) * np.cos(a)
        h += rg.uniform(-.3, .3) * np.exp(-np.abs(v + 8 * np.sin(u / 40)) / 7) * (1 - st(L * .3, L * .5, np.abs(u)))
    gy, gx = np.gradient(blur(h, 1.1) * 9); shade = np.clip(1 - gx * 1.0 - gy * 1.15, .45, 1.45)
    edge = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy]); e = edge - 13 - 15 * (fbm(H, W, 46, 6, 5) - .5) * 2 - 5 * (fbm(H, W, 6, 7, 2) - .5)
    e = np.minimum(e, np.hypot(xx - W, yy) - 74 - 22 * (mid - .5) * 2) # a corner is gone
    alpha = st(-1, 1.4, e); burn = np.exp(-np.clip(e, 0, None) / 34)
    c = hexa('aa9a78') * (.82 + .36 * (big[..., None] - .5) + .3 * (fib[..., None] - .5)); stain = st(.5, .7, fbm(H, W, 230, 8)) * .5 + burn * .62 + worn * .3
    c = c * (1 - stain[..., None]) + hexa('54401f') * .8 * stain[..., None]
    r = np.hypot(xx - W * .865, yy - H * .8) # ring of a mug
    ring = 1.3 * np.exp(-((r - 92) / 5) ** 2) * st(.3, .5, fbm(H, W, 60, 9)) + .3 * np.exp(-((r - 84) / 10) ** 2) * st(.4, .7, mid); c *= 1 - .5 * np.clip(ring, 0, 1)[..., None] * np.array([.6, .85, 1.])
    c = c * (1 - .28 * np.clip(crease, 0, 1)[..., None]) + .05 * (np.clip(worn, 0, 1) * (grain > .4))[..., None]
    lamp = .3 + 1.02 * np.exp(-(((xx - W * .43) / (W * .56)) ** 2 + ((yy - H * .4) / (H * .72)) ** 2)); warm = np.stack([np.ones_like(lamp), .93 + .05 * lamp, .8 + .14 * lamp], -1)
    out = c * shade[..., None] * lamp[..., None] * warm * (1 + grain[..., None] * .022) * .92
    save(out, 'map/paper.webp', alpha, 80)

def wall():
    """Scratched plaster seen only where the light falls: grey levels, very dark."""
    W, H = 1600, 900; m, f = fbm(H, W, 300, 61), fbm(H, W, 26, 62, 5); rg = np.random.default_rng(63)
    h = m * 1.6 + f * .7 + fbm(H, W, 3, 64, 2) * .22; crack = np.abs(fbm(H, W, 210, 65, 5) - .5); lost = st(.62, .635, fbm(H, W, 170, 66, 6))
    h -= 1.1 * np.exp(-crack / .0022) + lost * .8
    gy, gx = np.gradient(blur(h, .8) * 7); v = np.clip(.36 - gx * .75 - gy * .85, 0, 1) * (.72 + .5 * (m - .3)) * (1 - .42 * lost) * (1 - .55 * np.exp(-crack / .0026))
    v *= 1 - .35 * st(.5, .75, fbm(H, W, 120, 67, 4, .22)) # damp running down
    save(np.stack([v * .30, v * .30, v * .29], -1), 'ink/wall.webp', None, 72)

for f in sys.argv[1:] or ('medals', 'paper', 'wall'): globals()[f]()
