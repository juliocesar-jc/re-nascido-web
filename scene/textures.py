"""Tileable textures for the hall, made from noise. No image of any kind goes in.
Each texture gives: albedo (sRGB), and a map with R = roughness, G = height-made normal x, B = normal y.
Usage: python textures.py <output folder> <size>"""
import sys, os
import numpy as np
from PIL import Image

OUT, N = sys.argv[1], int(sys.argv[2])
os.makedirs(OUT, exist_ok=True)
yy, xx = np.mgrid[0:N, 0:N] / N

def rng(s): return np.random.default_rng(s)

def value(freq, seed, fy=None):
    """Tileable value noise with `freq` cells across."""
    fx, fy = freq, fy or freq
    g = rng(seed).random((fy, fx))
    u, v = xx * fx, yy * fy
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    a, b = a * a * a * (a * (a * 6 - 15) + 10), b * b * b * (b * (b * 6 - 15) + 10)
    i0, i1, j0, j1 = i % fx, (i + 1) % fx, j % fy, (j + 1) % fy
    return (g[j0, i0] * (1 - a) + g[j0, i1] * a) * (1 - b) + (g[j1, i0] * (1 - a) + g[j1, i1] * a) * b

def fbm(freq, seed, oct=6, fy=None, gain=.5):
    t, amp, tot = 0, 1, 0
    for o in range(oct):
        f = freq * 2 ** o
        if f > N // 2: break
        t = t + amp * value(f, seed + o * 17, (fy or freq) * 2 ** o); tot += amp; amp *= gain
    return t / tot

def step(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def warp(img, dx, dy):
    i = ((xx + dx) % 1 * N).astype(int) % N; j = ((yy + dy) % 1 * N).astype(int) % N
    return img[j, i]

def hexc(h): return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.

def ramp(v, *stops):
    v = np.clip(v, 0, 1)[..., None]; out = np.zeros((N, N, 3)) + hexc(stops[0][1])
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        t = np.clip((v - a) / (b - a), 0, 1); out = np.where(v >= a, hexc(ca) * (1 - t) + hexc(cb) * t, out)
    return out

def save(name, col, rough, height, strength):
    Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype('uint8')).save(f'{OUT}/{name}-color.png')
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength * N / 1024
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength * N / 1024
    nx, ny, nz = -gx, gy, np.ones_like(gx); l = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / l, ny / l, nz / l], -1) * .5 + .5
    Image.fromarray((n * 255 + .5).astype('uint8')).save(f'{OUT}/{name}-normal.png')
    Image.fromarray((np.clip(rough, 0, 1) * 255 + .5).astype('uint8')).save(f'{OUT}/{name}-rough.png')

def grid(nx, ny, half, offset=False):
    """Distance to the joints of a grid, plus one random number per cell."""
    v = yy * ny; row = np.floor(v).astype(int)
    u = xx * nx + (.5 * (row % 2) if offset else 0); col = np.floor(u).astype(int) % nx
    d = np.minimum(np.minimum(u % 1, 1 - u % 1) / nx, np.minimum(v % 1, 1 - v % 1) / ny)
    return step(half, half * 2.2, d), rng(9).random((ny, nx))[row % ny, col], d

# --- marble floor: 2.4 m across, 2x2 checked slabs ------------------------------------------
joint, cell, d = grid(2, 2, .0016)
check = ((np.floor(xx * 2) + np.floor(yy * 2)) % 2)
wx, wy = fbm(3, 1) - .5, fbm(3, 2) - .5
v1 = 1 - np.abs(warp(fbm(4, 3), wx * .5 + cell * .37, wy * .5 + cell * .61) - .5) * 2
v2 = 1 - np.abs(warp(fbm(9, 4), wx * .3 + cell * .7, wy * .3) - .5) * 2
veins = step(.93, 1, v1) * .8 + step(.95, 1, v2) * .35
cloud = fbm(5, 5)
light = ramp(cloud, (0, '#5C5952'), (.5, '#77736A'), (1, '#938E83')) * (1 - .45 * veins[..., None])
dark = ramp(cloud, (0, '#17181A'), (.5, '#242628'), (1, '#33363A')) + veins[..., None] * .16
col = np.where(check[..., None] > .5, light, dark) * (.9 + .2 * cell[..., None])
grime = step(.46, .72, fbm(4, 6, 7)); scuff = step(.62, .75, fbm(30, 7, 3))
col = col * (1 - .35 * grime[..., None]) * (1 - .1 * scuff[..., None])
col = col * (.25 + .75 * joint[..., None])
save('marble', col, .13 + .38 * grime + .12 * scuff + .4 * (1 - joint), joint * .5 + fbm(3, 8) * .35, 5)

# --- dressed stone: 2.4 m across, 3 x 6 courses ----------------------------------------------
joint, cell, d = grid(3, 6, .0022, True)
base = fbm(6, 21, 7); pits = step(.68, .8, fbm(48, 22, 3)); stain = fbm(3, 23, 6, 1)
col = ramp(base, (0, '#4F493E'), (.45, '#736B5B'), (1, '#948B78')) * (.84 + .3 * cell[..., None])
col = col * (1 - .3 * pits[..., None]) * (1 - .45 * step(.5, .8, stain)[..., None]) * (.4 + .6 * joint[..., None])
chip = step(.7, .74, fbm(7, 24, 5)) * (1 - step(.004, .03, d))
col = col * (1 - .4 * chip[..., None])
save('stone', col, .78 + .15 * base, joint * 1.1 + base * .6 - pits * .5 - chip, 9)

# --- plaster: 3 m across, damp and flaking ----------------------------------------------------
base = fbm(5, 31, 7); flake = step(.63, .645, fbm(4, 32, 7)); drip = fbm(14, 33, 5, 2)
col = ramp(base, (0, '#5E594D'), (.5, '#7D7767'), (1, '#979180')) * (1 - .4 * step(.5, .85, drip)[..., None])
under = ramp(fbm(20, 34, 4), (0, '#4A4237'), (1, '#6E6353'))
col = col * (1 - flake[..., None]) + under * flake[..., None]
save('plaster', col, .86 + .1 * base, (1 - flake) * .9 + base * .3 + fbm(40, 35, 3) * .15, 8)

# --- oak: 1.2 m across, grain runs along v ----------------------------------------------------
planks = np.floor(xx * 6); pr = rng(41).random(6)[planks.astype(int) % 6]
seam = step(.0012, .003, np.minimum(xx * 6 % 1, 1 - xx * 6 % 1) / 6)
g = warp(fbm(64, 42, 4, 2), (fbm(4, 43, 3) - .5) * .05, pr); rings = .5 + .5 * np.sin((fbm(6, 44, 3, 1) + pr) * 60)
t = .55 * g + .25 * rings + .2 * pr
col = ramp(t, (.1, '#1E110A'), (.5, '#3B2313'), (.95, '#5E3B20')) * (.35 + .65 * seam[..., None])
wear = step(.6, .8, fbm(5, 45, 6)); col = col * (1 - .25 * wear[..., None]) + .02 * wear[..., None]
save('oak', col, .34 + .22 * g + .25 * wear, seam * 1.2 + g * .35, 5)

# --- dust sheet: 1 m across -------------------------------------------------------------------
w = np.sin(xx * 2 * np.pi * 128) * np.sin(yy * 2 * np.pi * 128); b = fbm(4, 51, 6)
col = ramp(b, (0, '#7F796B'), (.5, '#A39C8C'), (1, '#BDB6A5')) * (1 - .3 * step(.55, .8, fbm(3, 52, 6))[..., None]) * (.96 + .04 * w[..., None])
save('sheet', col, .92 + .06 * b, w * .18 + fbm(10, 53, 5) * .8, 3)

# --- macro dirt, sampled in world space -------------------------------------------------------
m = np.stack([fbm(3, 61, 7), fbm(5, 62, 6, 2), fbm(24, 63, 5)], -1)
m = (m - m.min((0, 1))) / (m.max((0, 1)) - m.min((0, 1)))
Image.fromarray((m * 255).astype('uint8')).save(f'{OUT}/dirt.png')
print('ok')

# ============================== the police station ==============================
def dist_line(u, at, half, soft=.0012):
    return 1 - step(half, half + soft, np.abs(u - at))

# --- pale floor tiles with an inlaid ring: one big tile per repeat (1.6 m) --------------------
edge = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy)); r = np.hypot(xx - .5, yy - .5)
joint = step(.0012, .004, edge)
border = step(.055, .058, edge) * (1 - step(.085, .088, edge))                       # dark band
inner = step(.115, .118, edge) * (1 - step(.123, .126, edge))                        # thin line
ring = (step(.285, .288, r) * (1 - step(.302, .305, r))) + (step(.318, .32, r) * (1 - step(.325, .327, r)))
disc = 1 - step(.285, .287, r)
crack = .0 * step(.965, .99, 1 - np.abs(warp(fbm(3, 71, 7), (fbm(6, 72) - .5) * .1, (fbm(6, 73) - .5) * .1) - .5) * 2)
cloud = fbm(6, 74, 7); grime = step(.42, .75, fbm(3, 75, 7)); wear = step(.55, .8, fbm(9, 76, 6))
base = ramp(cloud, (0, '#6F7069'), (.5, '#8C8D84'), (1, '#A3A398')); darkc = ramp(cloud, (0, '#23282B'), (1, '#3B4245'))
mid = ramp(cloud, (0, '#7D7E76'), (1, '#B3B3A8'))
ink = np.clip(border + inner * .8 + ring, 0, 1) * (1 - .45 * wear)
col = base * (1 - disc[..., None] * .5) + mid * disc[..., None] * .5
col = col * (1 - ink[..., None]) + darkc * ink[..., None]
col = col * (1 - .22 * grime[..., None]) * (.3 + .7 * joint[..., None])
save('tile', col, .24 + .4 * grime + .15 * wear + .3 * (1 - joint), joint * .8 + fbm(3, 77) * .3 - crack * .8 - ink * .08, 5)

# --- pale dressed wall: 2.8 m across, 3 x 7 courses, fine joints, plaster repairs -------------
joint, cell, d = grid(3, 7, .0011, True)
base = fbm(7, 81, 7); stain = fbm(4, 82, 6, 1); flake = step(.66, .675, fbm(3, 83, 7)); fine = fbm(60, 84, 3)
col = ramp(base, (0, '#77776D'), (.5, '#96968A'), (1, '#AEAD9F')) * (.9 + .16 * cell[..., None])
col = col * (1 - .42 * step(.48, .82, stain)[..., None]) * (.55 + .45 * joint[..., None])
under = ramp(fbm(18, 85, 4), (0, '#4B463D'), (1, '#6A6255'))
col = col * (1 - flake[..., None]) + under * flake[..., None]
save('pale', col, .8 + .14 * base, joint * .9 + base * .35 + (1 - flake) * .7 + fine * .12, 7)

# --- polished mahogany: 1.4 m across, grain along v, no plank joints ---------------------------
g = warp(fbm(90, 91, 4, 2), (fbm(3, 92, 4) - .5) * .06, 0); rings = .5 + .5 * np.sin((fbm(4, 93, 4, 1)) * 85)
t = .5 * g + .35 * rings + .15 * fbm(2, 94, 4)
col = ramp(t, (.1, '#160A06'), (.5, '#34170C'), (.95, '#5C2E17'))
scr = step(.75, .8, fbm(120, 95, 2, 3)) * step(.5, .7, fbm(6, 96, 4)); dust = step(.5, .85, fbm(5, 97, 6))
col = col * (1 - .2 * scr[..., None]) + dust[..., None] * .025 + scr[..., None] * .03
save('mahogany', col, .2 + .12 * g + .3 * dust + .15 * scr, g * .3 - scr * .25, 4)

# --- glazed dado tiles, blue-grey: 1.2 m across, 6 x 12 -----------------------------------------
joint, cell, d = grid(6, 12, .0011, True)
base = fbm(8, 101, 5); chip = step(.7, .73, fbm(14, 102, 5)) * (1 - step(.004, .02, d)); grime = step(.45, .8, fbm(4, 103, 6))
col = ramp(base * .5 + cell * .5, (0, '#26343C'), (.5, '#33454F'), (1, '#435A65'))
col = col * (1 - .5 * grime[..., None]) * (.35 + .65 * joint[..., None]); col = col * (1 - chip[..., None]) + hexc('#7C7A70') * chip[..., None]
save('dado', col, .16 + .5 * grime + .4 * (1 - joint) + .3 * chip, joint * 1.2 + base * .1 - chip, 7)

# --- broken concrete: 2 m -------------------------------------------------------------------------
base = fbm(5, 111, 8); agg = step(.6, .72, fbm(40, 112, 3)); holes = step(.72, .8, fbm(22, 113, 4))
col = ramp(base, (0, '#46463F'), (.5, '#65645B'), (1, '#838175')) * (1 - .25 * agg[..., None]) * (1 - .5 * holes[..., None])
save('concrete', col, .88 + .1 * base, base * 1.4 + agg * .25 - holes * .7, 11)

# --- blue painted doors, restored: 1.6 m -----------------------------------------------------------
base = fbm(6, 121, 7); brush = fbm(80, 122, 3, 3); chip = step(.8, .815, fbm(9, 123, 6)); drip = step(.6, .85, fbm(26, 124, 5, 2))
col = ramp(base * .7 + brush * .3, (0, '#0C2C4C'), (.5, '#134069'), (1, '#1D5585')) * (1 - .3 * drip[..., None])
col = col * (1 - chip[..., None]) + hexc('#3A2A1E') * chip[..., None]
save('bluepaint', col, .26 + .16 * base + .4 * chip + .1 * drip, brush * .18 + base * .12 - chip * .5, 5)

# --- wet asphalt and paving: 3 m ---------------------------------------------------------------------
base = fbm(6, 131, 8); agg = fbm(160, 132, 2); pud = step(.52, .6, fbm(3, 133, 6))
col = ramp(base, (0, '#121416'), (1, '#2B2E30')) * (.75 + .5 * agg[..., None]) * (1 - .35 * pud[..., None])
save('asphalt', col, .62 * (1 - pud) + .05 + .2 * base * (1 - pud), (agg * .6 + base * .8) * (1 - pud), 8)

# ============================== drawings: our own badge, floor mosaic and flags ==============================
from PIL import ImageDraw, ImageFont, ImageFilter
import math
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'Cutive-Regular.ttf')
NAVY, GOLD, CREAM, INK = '#16314F', '#A9803A', '#B9B3A0', '#20262B'
beat = lambda t: sum(h * math.exp(-((t - a) / w) ** 2) for a, w, h in ((.18, .035, .13), (.285, .012, -.16), (.32, .013, 1), (.352, .014, -.34), (.55, .05, .22)))

def star(d, cx, cy, r0, r1, n, rot, fill):
    d.polygon([(cx + (r0 if k % 2 == 0 else r1) * math.sin(rot + math.pi * k / n), cy - (r0 if k % 2 == 0 else r1) * math.cos(rot + math.pi * k / n)) for k in range(2 * n)], fill=fill)

def ring_text(im, s, cx, cy, r, size, mid, step_, fill, flip=False):
    f = ImageFont.truetype(FONT, size)
    for i, ch in enumerate(s):
        a = mid + (i - (len(s) - 1) / 2) * step_ * (-1 if flip else 1)
        g = Image.new('L', (size * 2, size * 2), 0); ImageDraw.Draw(g).text((size, size), ch, font=f, fill=255, anchor='mm')
        g = g.rotate(-math.degrees(a) + (180 if flip else 0), resample=Image.BICUBIC)
        im.paste(Image.new('RGB', g.size, fill), (int(cx + r * math.sin(a) - size), int(cy - r * math.cos(a) - size)), g)

def badge(im, cx, cy, R, text=True):
    """Round badge of the project: eight-point star, heartbeat, and the name around it."""
    d = ImageDraw.Draw(im); c = lambda r, f: d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=f)
    c(R, INK); c(R * .985, GOLD); c(R * .95, NAVY); c(R * .7, GOLD); c(R * .68, CREAM); c(R * .645, NAVY)
    if text:
        ring_text(im, 'RE:NASCIDO', cx, cy, R * .822, int(R * .2), 0, .2, CREAM)
        ring_text(im, 'O MULTIPLAYER DE VOLTA', cx, cy, R * .822, int(R * .13), math.pi, .098, CREAM, True)
        for a in (-1.28, 1.28): star(d, cx + R * .822 * math.sin(a), cy - R * .822 * math.cos(a), R * .055, R * .022, 5, 0, GOLD)
    star(d, cx, cy, R * .58, R * .22, 8, 0, GOLD); star(d, cx, cy, R * .5, R * .2, 8, 0, CREAM); c(R * .235, NAVY)
    p = [(cx - R * .62 + R * 1.24 * k / 300, cy + R * .06 - beat(k / 300 * 1.25 - .13) * R * .3) for k in range(301)]
    d.line(p, fill=NAVY, width=max(4, int(R * .05)), joint='curve'); d.line(p, fill=GOLD, width=max(2, int(R * .02)), joint='curve')

def finish(name, im, rough, relief=2.0, age=.5, crack=True):
    """Same wear as the floor around it, so that a drawing looks laid and walked on."""
    global N, xx, yy
    keep = N, xx, yy; w, h = im.size; N = w; yy, xx = np.mgrid[0:N, 0:N] / N
    a = np.asarray(im.resize((N, N), Image.LANCZOS)).astype(float) / 255
    g = step(.42, .78, fbm(4, 141, 7)); m = fbm(90, 142, 3); ck = step(.968, .99, 1 - np.abs(warp(fbm(3, 143, 7), (fbm(6, 144) - .5) * .1, 0) - .5) * 2) * crack
    lum = a.mean(-1)
    col = a * (1 - age * .6 * g[..., None]) * (.86 + .22 * m[..., None]) * (1 - .7 * ck[..., None])
    save(name, col, rough + .35 * g * age + .1 * m, lum * .25 + m * .25 - ck, relief)
    N, xx, yy = keep

# floor mosaic, 4 : 3 drawn on a square
W, H = 2048, 1536
im = Image.new('RGB', (W, H), CREAM); d = ImageDraw.Draw(im)
for m, c in ((0, INK), (26, CREAM), (44, NAVY), (150, GOLD), (162, CREAM), (190, INK), (200, CREAM)): d.rectangle((m, m, W - m, H - m), fill=c)
for x0, y0, x1, y1 in ((44, 44, W - 44, 150), (44, H - 150, W - 44, H - 44), (44, 150, 150, H - 150), (W - 150, 150, W - 44, H - 150)):  # interlaced border
    L, hor = (x1 - x0, True) if x1 - x0 > y1 - y0 else (y1 - y0, False); n = round(L / 106)
    for k in range(n):
        c = (k + .5) * L / n; px, py = (x0 + c, (y0 + y1) / 2) if hor else ((x0 + x1) / 2, y0 + c)
        d.regular_polygon((px, py, 40), 4, rotation=45, fill=GOLD); d.regular_polygon((px, py, 31), 4, rotation=45, fill=NAVY); d.ellipse((px - 11, py - 11, px + 11, py + 11), fill=CREAM)
for sx in (0, 1):
    for sy in (0, 1):
        px, py = (330 if sx == 0 else W - 330), (330 if sy == 0 else H - 330); star(d, px, py, 90, 34, 4, 0, NAVY); star(d, px, py, 60, 20, 4, math.pi / 4, GOLD)
badge(im, W / 2, H / 2, 545); finish('crest', im, .24, 2.5, .9)

# navy flag with the badge, and an old striped flag
im = Image.new('RGB', (1024, 1536), '#10253D'); d = ImageDraw.Draw(im); d.rectangle((0, 0, 1024, 36), fill=GOLD); d.rectangle((0, 1500, 1024, 1536), fill=GOLD); badge(im, 512, 700, 400, False); finish('flag', im, .9, 1, 1, False)
im = Image.new('RGB', (1024, 1536), '#A9A28F'); d = ImageDraw.Draw(im)
for k in range(0, 13, 2): d.rectangle((k * 1024 / 13, 0, (k + 1) * 1024 / 13, 1536), fill='#6A1C1E')
d.rectangle((0, 0, 7 * 1024 / 13, 620), fill='#16263F')
for i in range(6):
    for j in range(8): star(d, 50 + i * 90, 42 + j * 76, 24, 10, 5, 0, '#A9A28F')
finish('banner', im, .9, 1, 1, False)
print('station ok')
