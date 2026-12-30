"""The police computer of the front desk, close up: the launcher runs on it.

  python terminal.py tex                                    textures of this set (plastic and printed things)
  python terminal.py hall <width> <spp>                     the ruined hall seen from the desk, out of focus -> backdrop and reflections
  python terminal.py photo <name> <w> <h> <spp> [state] [view]
  python terminal.py desk <name> <w> <h> <spp>              the whole police desk of station.py, with this computer on it
  python terminal.py bake <light map size> <spp>            then     python terminal.py pack

The top of the desk is y = 0, the screen faces +z, everything in metres.
"""
import json
import math
import random
import sys

import kit
from kit import NODES, T, V, Vector, bpy, box, emit, lathe, light, np, os, part, text, tube

import station

PI = math.pi
SCREEN = (0, .3395, .0665)                        # centre of the glass
OPEN_W, OPEN_H, TILT = .338, .2535, -.045         # opening of the bezel, and how far the monitor leans back
FRAME = T(0, SCREEN[1], .055, rx=TILT)            # the monitor: origin at the centre of the screen
ARC = (0, -3.4)                                   # centre of the curved desk
R0, R1 = 2.98, 3.93

kit.MATS.update({
    'case': ('plastic', .32, None, None, 0), 'case2': ('plasticdark', .32, None, None, 0), 'decal': ('print', 0, None, None, 0), 'top': ('mahogany', 1.4, None, None, 0), 'trim': ('mahogany', 1.4, None, None, 0),
    'leather': (None, 1, (.05, .02, .009), .42, 0), 'rubber': (None, 1, (.018, .018, .019), .62, 0), 'enamel': (None, 1, (.62, .6, .55), .22, 0), 'ceramic': (None, 1, (.52, .5, .45), .16, 0), 'manila': (None, 1, (.42, .3, .15), .85, 0),
    'coffee': (None, 1, (.018, .007, .003), .06, 0), 'led': 'emit', 'amber': 'emit',
})
kit.SMOOTH |= {'case', 'case2', 'rubber', 'enamel', 'ceramic', 'decal', 'manila', 'coffee', 'led', 'amber', 'black', 'navy', 'red', 'white', 'iron'}


# ---------------------------------------------------------------- shapes for close views
def rr(w, h, r, n=5, cx=0.0, cy=0.0):
    """Rounded rectangle, counter-clockwise, 4 (n + 1) points."""
    r = max(1e-5, min(r, w / 2 - 1e-5, h / 2 - 1e-5)); out = []
    for q, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(n + 1):
            a = PI / 2 * (q + i / n); out.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)))
    return out


def loft(g, mat, rings, m=None, loop=False, cap=True, uv=None):
    """Skin over closed rings with the same number of points. loop: the last ring meets the first one."""
    n = len(rings[0]); v = [p for r in rings for p in r]; k = len(rings)
    f = [(a * n + i, a * n + (i + 1) % n, b * n + (i + 1) % n, b * n + i) for a, b in [(j, (j + 1) % k) for j in range(k if loop else k - 1)] for i in range(n)]
    if cap and not loop: f += [tuple(range(n - 1, -1, -1)), tuple(range(len(v) - n, len(v)))]
    part(g, mat).add(v, kit.outward(v, f), m, uv(v) if uv else None)


def slab(g, mat, w, d, h, m=None, r=.006, e=.0015, k=2, n=4, uv=None):
    """Rounded box lying on y = 0: r = corners seen from above, e = radius of the edges."""
    e = min(e, h * .49); rings = []
    for side in (0, 1):
        for j in range(k + 1):
            a = PI / 2 * (j / k if not side else 1 - j / k); q = e * (1 - math.sin(a)); y = e * (1 - math.cos(a))
            rings.append([(x, y if not side else h - y, z) for x, z in rr(w - 2 * q, d - 2 * q, max(r - q, .0002), n)])
    loft(g, mat, rings, m, uv=uv)


def plate(g, mat, cx, cy, w, h, t, m, z=0.0, r=.002, e=.0006, k=2, n=3):
    """The same, standing up and facing +z."""
    slab(g, mat, w, h, t, m @ T(cx, cy, z) @ T(rx=PI / 2), r, e, k, n)


def wire(g, mat, pts, r, m=None, segs=7, step=6):
    """Cable through the points, with a soft bend."""
    P = [Vector(p) for p in pts]; P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for j in range(step):
            t = j / step; out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    tube(g, mat, out + [tuple(P[-2])], r, segs, m)


def screw(m, r=.0036, mat='steel'):
    lathe('obj', mat, [(r, 0), (r, r * .25), (r * .75, r * .5), (0, r * .55)], 12, m @ T(rx=PI / 2)); box('obj', 'black', -r * .75, r * .75, -r * .14, r * .14, r * .4, r * .575, m); box('obj', 'black', -r * .14, r * .14, -r * .75, r * .75, r * .4, r * .575, m)


def vents(m, w, l, n, mat='case', fill=.55, h=.0022):
    """Slots on a surface: y is out of it, the slots run along z."""
    slab('obj', 'black', w, l, .0006, m, .002, .0001, 1, 2); p = w / n
    for i in range(n + 1): box('obj', mat, -w / 2 + i * p - p * (1 - fill) / 2, -w / 2 + i * p + p * (1 - fill) / 2, 0, h, -l / 2, l / 2, m, .0006)
    for s in (-1, 1): box('obj', mat, -w / 2 - .002, w / 2 + .002, 0, h, s * l / 2 - .0015, s * l / 2 + .0015, m, .0006)
    if l > .07: box('obj', mat, -w / 2, w / 2, 0, h * .9, -.0014, .0014, m, .0004)


# ---------------------------------------------------------------- printed things: one drawing with all of them
SIZE = 2048
KEYS_PX = SIZE / 23.0  # pixels of one key unit
RECT = {  # x, y, w, h in pixels, from the top left
    'keys': (0, 0, 2048, 560), 'crest': (0, 576, 512, 512), 'pad': (528, 576, 620, 496), 'plate': (1164, 576, 420, 280), 'form': (1600, 576, 440, 600), 'ecg': (0, 1104, 1580, 250), 'note1': (0, 1370, 260, 260), 'note2': (276, 1370, 260, 260), 'note3': (552, 1370, 260, 260),
    'disk1': (828, 1370, 300, 240), 'disk2': (1144, 1370, 300, 240), 'disk3': (1460, 1370, 120, 240), 'mug': (0, 1646, 900, 390), 'tab1': (916, 1626, 300, 70), 'tab2': (916, 1712, 300, 70), 'tab3': (916, 1798, 300, 70), 'list': (1240, 1626, 340, 410), 'letter': (1600, 1192, 440, 600), 'cd': (1164, 872, 420, 90), 'port': (1164, 978, 420, 94), 'badge': (916, 1884, 300, 152), 'tag': (1600, 1808, 440, 228),
}


def in_rect(name, u, v):
    """u, v from 0 to 1, v up -> texture coordinates."""
    x, y, w, h = RECT[name]; return (x + u * w) / SIZE, 1 - (y + (1 - v) * h) / SIZE


def printed(g, name, w, h, m, curl=None, nu=1, nv=1):
    """Flat print facing +z, centred. curl(u, v) = how far it lifts."""
    v, uv = [], []
    for j in range(nv + 1):
        for i in range(nu + 1): a, b = i / nu, j / nv; v.append(((a - .5) * w, (b - .5) * h, curl(a, b) if curl else 0)); uv.append(in_rect(name, a, b))
    part(g, 'decal').add(v, [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)], m, uv)


L_, D_, F8_ = '#CBC2AB', '#989080', '#8E1420'


def layout():
    """Keys of a 101-key keyboard: x, row, width, height in key units, legend, colour."""
    K = []
    def row(y, x, items):
        for it in items:
            if isinstance(it, (int, float)): x += it; continue
            s, w, c = it if isinstance(it, tuple) else (it, 1, L_); K.append((x, y, w, 1, s, c)); x += w
    d = lambda s, w=1: (s, w, D_)
    row(0, 0, [d('Esc'), 1, 'F1', 'F2', 'F3', 'F4', .5, d('F5'), d('F6'), d('F7'), ('F8', 1, F8_), .5, 'F9', 'F10', 'F11', 'F12', .5, d('PrtSc'), d('ScrLk'), d('Pause')])
    row(1.25, 0, ['`', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '=', d('Backspace', 2), .5, d('Ins'), d('Home'), d('PgUp'), .5, d('Num'), d('/'), d('*'), d('-')])
    row(2.25, 0, [d('Tab', 1.5), *'QWERTYUIOP', '[', ']', ('\\', 1.5, L_), .5, d('Del'), d('End'), d('PgDn'), .5, '7', '8', '9'])
    row(3.25, 0, [d('Caps', 1.75), *'ASDFGHJKL', ';', "'", d('Enter', 2.25), 4, '4', '5', '6'])
    row(4.25, 0, [d('Shift', 2.25), *'ZXCVBNM', ',', '.', '/', d('Shift', 2.75), 1.5, d('^'), 1.5, '1', '2', '3'])
    row(5.25, 0, [d('Ctrl', 1.5), 1, d('Alt', 1.5), ('', 7, L_), d('Alt', 1.5), 1, d('Ctrl', 1.5), .5, d('<'), d('v'), d('>'), .5, ('0', 2, L_), '.'])
    K.append((22, 2.25, 1, 2, '+', D_)); K.append((22, 4.25, 1, 2, 'Enter', D_))
    return K


def textures():
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    N = 1024; yy, xx = np.mgrid[0:N, 0:N] / N
    def value(f, s):
        g = np.random.default_rng(s).random((f, f)); u, v = xx * f, yy * f; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); i1, j1 = (i + 1) % f, (j + 1) % f
        return (g[j, i] * (1 - a) + g[j, i1] * a) * (1 - b) + (g[j1, i] * (1 - a) + g[j1, i1] * a) * b
    def fbm(f, s, o=5): return sum(value(f * 2 ** k, s + k * 13) * .5 ** k for k in range(o) if f * 2 ** k <= N // 2) / sum(.5 ** k for k in range(o) if f * 2 ** k <= N // 2)
    st = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
    hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
    def save(name, col, rough, height, k, web=0):
        Image.fromarray((np.clip(col, 0, 1) * 255 + .5).astype('uint8')).save(f'{kit.TEX}/{name}-color.png'); S = height.shape[0] / 1024
        gx, gy = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * k * S, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * k * S; l = np.sqrt(gx * gx + gy * gy + 1); n = np.stack([-gx / l, gy / l, 1 / l], -1) * .5 + .5
        Image.fromarray((n * 255 + .5).astype('uint8')).save(f'{kit.TEX}/{name}-normal.png'); ro = (np.clip(rough, 0, 1) * 255 + .5).astype('uint8'); Image.fromarray(ro).save(f'{kit.TEX}/{name}-rough.png')
        if web:
            q = lambda a, w: Image.fromarray(a).resize((web, web), Image.LANCZOS).save(f'{kit.OUT}/{name}-{w}.webp', quality=84, method=6)
            q((np.clip(col, 0, 1) * 255 + .5).astype('uint8'), 'color'); q(np.stack([(n[..., 0] * 255).astype('uint8'), (n[..., 1] * 255).astype('uint8'), ro], -1), 'nr')

    # old plastic: fine grain, yellowed in patches, rubbed and dusty
    grain = value(384, 1) * .6 + value(200, 9) * .4; big = fbm(3, 2, 6); spot = st(.78, .86, fbm(34, 3, 4)); hair = st(.985, .998, 1 - np.abs(fbm(5, 4, 6) - .5) * 2) * st(.45, .6, fbm(4, 5, 4)); grime = st(.5, .85, fbm(6, 6, 6))
    for name, a, b, c in (('plastic', '#AFA58C', '#BEB59E', '#C9BE9F'), ('plasticdark', '#625C50', '#6E685B', '#787162')):
        t = big[..., None]; col = np.where(t < .5, hx(a) * (1 - t * 2) + hx(b) * t * 2, hx(b) * (2 - t * 2) + hx(c) * (t * 2 - 1)) * (.97 + .06 * grain[..., None])
        col = col * (1 - .16 * grime[..., None]) * (1 - .16 * spot[..., None]) + hair[..., None] * .05
        save(name, col, .43 + .16 * grime + .1 * spot - .1 * hair + .05 * grain, grain * .5 - hair * .3, 1, 512)

    # ------------------------------------------------------------------ prints
    im = Image.new('RGB', (SIZE, SIZE), '#8F8871'); d = ImageDraw.Draw(im); ro = Image.new('L', (SIZE, SIZE), 200); dr = ImageDraw.Draw(ro)
    F = lambda s, n='SairaSemiCondensed': ImageFont.truetype(f'{kit.HERE}/fonts/{n}.ttf', s)
    INK, NAVY, GOLD, CREAM, RED = '#23262A', '#16314F', '#A9803A', '#C9C2AE', '#9A1626'
    def area(n, c, rough=200): x, y, w, h = RECT[n]; d.rectangle((x, y, x + w, y + h), fill=c); dr.rectangle((x, y, x + w, y + h), fill=rough); return x, y, w, h
    def ecg(x, y, w, h, beats, col, width=3, flat=0.0):
        """Heartbeat along x: a flat line first, then it comes back."""
        q = []
        for i in range(600):
            t = i / 599; u = (t - flat) / (1 - flat) * beats if t > flat else -1; k = u % 1 if u >= 0 else -1; s = min(1, max(0, u) / 1.5)
            b = sum(hh * math.exp(-((k - a) / ww) ** 2) for a, ww, hh in ((.18, .035, .13), (.285, .012, -.16), (.32, .013, 1), (.352, .014, -.34), (.55, .05, .22))) if k >= 0 else 0
            q.append((x + w * t, y - b * h * (.35 + .65 * s)))
        d.line(q, fill=col, width=width, joint='curve')
    def hand(pts, x, y, s, col=INK, w=7):
        for stroke in pts: d.line([(x + a * s, y + b * s) for a, b in stroke], fill=col, width=w, joint='curve')

    # keyboard, one cell for each key
    area('keys', D_, 120); u = KEYS_PX; mix = lambda c, k: tuple(int(min(255, int(c[i:i + 2], 16) * k)) for i in (1, 3, 5))
    for x, y, w, h, s, c in layout():
        d.rectangle((x * u, y * u, (x + w) * u, (y + h) * u), fill=c); d.rounded_rectangle((x * u + 13, y * u + 5, (x + w) * u - 13, (y + h) * u - 20), 9, fill=mix(c, 1.04)); ink = '#EDE6D8' if c == F8_ else '#2B2A28'
        if s in '^<v>' and s and w == 1 and y >= 4.25 and 15 < x < 19:
            cx, cy, a = (x + .5) * u, (y + .42) * u, {'^': 0, '>': 90, 'v': 180, '<': 270}[s]; p = [(0, -13), (10, 5), (-10, 5)]; q = math.radians(a); d.polygon([(cx + px * math.cos(q) - py * math.sin(q), cy + px * math.sin(q) + py * math.cos(q)) for px, py in p], fill=ink)
        elif s: f = F(34 if len(s) == 1 else 23 if len(s) < 4 else 19); d.text((x * u + 21, y * u + (7 if len(s) == 1 else 13)), s, font=f, fill=ink)
    d.rectangle((0, 6.25 * u, 2048, 560), fill=D_)

    # round badge of the project, cut out of the floor mosaic
    m = Image.new('RGB', (1024, 1024), INK); q = ImageDraw.Draw(m); C = 512; ci = lambda r, f: q.ellipse((C - r, C - r, C + r, C + r), fill=f)
    def around(s, r, f, mid, step, flip):
        for i, ch in enumerate(s):
            a = mid + (i - (len(s) - 1) / 2) * step * (-1 if flip else 1); z = f.size; g = Image.new('L', (z * 2, z * 2), 0); ImageDraw.Draw(g).text((z, z), ch, font=f, fill=255, anchor='mm'); g = g.rotate(-math.degrees(a) + (180 if flip else 0), resample=Image.BICUBIC); m.paste(Image.new('RGB', g.size, CREAM), (int(C + r * math.sin(a) - z), int(C - r * math.cos(a) - z)), g)
    def points(r0, r1, n, f, cx=C, cy=C): q.polygon([(cx + (r0 if k % 2 == 0 else r1) * math.sin(PI * k / n), cy - (r0 if k % 2 == 0 else r1) * math.cos(PI * k / n)) for k in range(2 * n)], fill=f)
    ci(510, INK); ci(503, '#C79B4E'); ci(486, '#1B3E63'); ci(358, '#C79B4E'); ci(348, '#D8D2C0'); ci(330, '#1B3E63'); around('RE:NASCIDO', 420, F(102, 'Cutive-Regular'), 0, .2, False); around('RE:NASCIDO', 420, F(102, 'Cutive-Regular'), PI, .2, True)
    for a in (-1.5708, 1.5708): points(30, 12, 5, '#C79B4E', C + 420 * math.sin(a), C - 420 * math.cos(a))
    points(300, 112, 8, '#C79B4E'); points(258, 102, 8, '#D8D2C0'); ci(118, '#1B3E63'); k = d; d = q; ecg(195, 540, 634, 150, 1, '#1B3E63', 30); ecg(195, 540, 634, 150, 1, '#E0B565', 13); d = k; disc = Image.new('L', m.size, 0); ImageDraw.Draw(disc).ellipse((3, 3, 1021, 1021), fill=255)
    def crest(cx, cy, r): im.paste(m.resize((2 * r, 2 * r), Image.LANCZOS), (int(cx - r), int(cy - r)), disc.resize((2 * r, 2 * r), Image.LANCZOS))
    x, y, w, h = area('crest', INK, 90); crest(x + 256, y + 256, 254)
    x, y, w, h = area('pad', '#142338', 235); d.rounded_rectangle((x + 14, y + 14, x + w - 14, y + h - 14), 20, outline=GOLD, width=3); crest(x + w / 2, y + h / 2, 178)
    for k in (-1, 1): ecg(x + w / 2 + (190 if k > 0 else -290), y + h / 2 + 4, 100, 46, 1, GOLD, 3)
    # data plate of the back
    x, y, w, h = area('plate', '#2A2B2C', 110); crest(x + 62, y + 66, 44); d.text((x + 124, y + 22), 'RE:NASCIDO', font=F(33, 'Cutive-Regular'), fill='#D8D2C2'); d.text((x + 124, y + 76), 'TERMINAL  1998', font=F(24), fill='#A9A495'); d.line((x + 18, y + 124, x + w - 18, y + 124), fill='#8A8576', width=2)
    for i, s in enumerate(('100-240 V ~  50/60 Hz  2.0 A', 'MODEL RN-1000', 'SERIAL 0008 1998 0120')): d.text((x + 18, y + 136 + i * 32), s, font=F(23), fill='#C2BCAC')
    r = random.Random(3); t = x + 270
    while t < x + w - 20: b = r.choice((2, 3, 5)); d.rectangle((t, y + 176, t + b, y + 256), fill='#C9C2AE'); t += b + r.choice((3, 4, 6))
    # typed sheets
    PAPER = '#CDC6B2'
    said = json.load(open(f'{kit.HERE}/../messages/pt-BR.json', encoding='utf-8'))  # the sheets quote the site itself
    def lines(x, y, w, n, step, texts, size=15):
        f = F(size, 'Cutive-Regular'); out = []
        for t in texts:
            q = ''
            for a in t.split():
                if d.textlength(f'{q} {a}'.strip(), font=f) > w: out.append(q); q = a
                else: q = f'{q} {a}'.strip()
            out += [q, '']
        for i, t in enumerate(out[:n]): d.text((x, y + i * step), t, font=f, fill='#3E3C37')
    x, y, w, h = area('form', PAPER); crest(x + 52, y + 54, 34); d.text((x + 100, y + 26), 'RE:NASCIDO', font=F(32, 'Cutive-Regular'), fill=INK); d.line((x + 100, y + 68, x + w - 24, y + 68), fill=INK, width=2)
    for i in range(6): d.rectangle((x + 24, y + 108 + i * 34, x + w - 24, y + 142 + i * 34), outline='#6B675B', width=2); d.line((x + 170, y + 108 + i * 34, x + 170, y + 142 + i * 34), fill='#6B675B', width=2)
    [d.text((x + (34 if k == 0 else 182), y + 113 + i * 34), t, font=F(17, 'Cutive-Regular'), fill='#3E3C37') for i, q in enumerate((('Bots', '5'), ('Dificuldade', 'Pesadelo'), ('Mapa', 'Delegacia'), ('Duração', '5 minutos'), ('Painel', 'F8'), ('Servidor', 'ligado'))) for k, t in enumerate(q)]; lines(x + 24, y + 336, w - 48, 8, 20, [said['walk']['botsText'], said['friends']['note']]); d.line([(x + 250 + i * 6, y + 556 + 10 * math.sin(i * .9) * (1 - i / 40)) for i in range(24)], fill='#1B2C5E', width=4); d.line((x + 240, y + 574, x + w - 24, y + 574), fill=INK, width=2)
    st_ = Image.new('RGBA', (240, 90), (0, 0, 0, 0)); q = ImageDraw.Draw(st_); q.rounded_rectangle((4, 4, 236, 86), 8, outline=(154, 22, 38, 210), width=6); q.text((120, 45), 'RE:NASCIDO', font=F(25, 'Cutive-Regular'), fill=(154, 22, 38, 210), anchor='mm'); st_ = st_.rotate(9, expand=True, resample=Image.BICUBIC); im.paste(st_, (x + 20, y + 490), st_)
    x, y, w, h = area('letter', '#C6BFAC'); d.text((x + 28, y + 26), '1998', font=F(26, 'Cutive-Regular'), fill=INK); lines(x + 28, y + 80, w - 56, 22, 23, [said['walk']['off'], said['walk']['on'], said['friends']['text'], said['f8']['text']]); d.ellipse((x + 250, y + 420, x + 400, y + 570), outline='#A98F68', width=7)
    x, y, w, h = area('list', PAPER); d.text((x + 20, y + 16), 'BOTS  1-5', font=F(28, 'Cutive-Regular'), fill=INK)
    for i in range(5): d.rectangle((x + 22, y + 70 + i * 62, x + 50, y + 98 + i * 62), outline=INK, width=3); d.text((x + 66, y + 66 + i * 62), f'BOT {i + 1}', font=F(28, 'Cutive-Regular'), fill=INK); d.line((x + 170, y + 98 + i * 62, x + w - 20, y + 98 + i * 62), fill='#7A7567', width=2); i < 3 and hand([[(.1, .5), (.4, .9), (1, -.1)]], x + 24, y + 70 + i * 62, 28, '#1B2C5E', 6)
    # strip of a heart monitor: flat, then alive again
    x, y, w, h = area('ecg', '#D9CDBB')
    for i in range(0, w, 10): d.line((x + i, y, x + i, y + h), fill='#CDAE9C' if i % 50 else '#BB8B78', width=1 if i % 50 else 2)
    for i in range(0, h, 10): d.line((x, y + i, x + w, y + i), fill='#CDAE9C' if i % 50 else '#BB8B78', width=1 if i % 50 else 2)
    ecg(x, y + h * .66, w, h * .5, 6, '#1C1D20', 5, .42)
    # sticky notes, folders, disks
    for n, c in (('note1', '#D9C35A'), ('note2', '#D9C35A'), ('note3', '#C98F6E')): area(n, c, 225)
    x, y, w, h = RECT['note1']; hand([[(0, 1), (.02, 0), (.55, -.03)], [(.01, .48), (.42, .45)], [(1.12, .46), (.86, .3), (.9, .04), (1.2, 0), (1.36, .16), (1.1, .46), (.84, .72), (.94, .98), (1.24, 1), (1.42, .78), (1.12, .46)]], x + 52, y + 62, 108); d.line((x + 48, y + 200, x + 216, y + 194), fill=RED, width=7)
    x, y, w, h = RECT['note2']; ecg(x + 22, y + 160, 216, 100, 2, INK, 7)
    x, y, w, h = RECT['note3']; hand([[(0, .1), (.3, -.05), (.3, 1)], [(-.02, 1), (.6, 1)], [(.95, .95), (.97, 1)], [(1.5, 0), (1.25, .2), (1.2, .7), (1.45, 1), (1.7, .8), (1.75, .3), (1.5, 0)], [(2.05, .95), (2.07, 1)], [(2.6, 0), (2.35, .2), (2.3, .7), (2.55, 1), (2.8, .8), (2.85, .3), (2.6, 0)]], x + 24, y + 84, 74, INK, 7)
    for n, c, s in (('disk1', RED, 'RE:NASCIDO'), ('disk2', '#1F4468', 'BACKUP'), ('disk3', '#3D5A45', '')):
        x, y, w, h = area(n, '#D2CCBA', 190); d.rectangle((x, y, x + w, y + 46), fill=c)
        if s: d.text((x + 16, y + 5), s, font=F(28, 'Cutive-Regular'), fill='#EDE6D8')
        for i in range(4): d.line((x + 14, y + 88 + i * 40, x + w - 14, y + 88 + i * 40), fill='#97907E', width=2)
        if s: hand([[(k / 30 * 3, .3 * math.sin(k * .9 + len(s)) * (1 - .3 * math.sin(k * .31))) for k in range(31)]], x + 24, y + 116, 60, '#1B2C5E', 4)
    x, y, w, h = area('mug', '#CFC8B4', 60); d.rectangle((x, y + 26, x + w, y + 44), fill=NAVY); d.rectangle((x, y + h - 44, x + w, y + h - 26), fill=NAVY); crest(x + w / 2, y + h / 2, 138); ecg(x + 30, y + h / 2 + 30, 250, 110, 2, NAVY, 7); ecg(x + w - 280, y + h / 2 + 30, 250, 110, 2, NAVY, 7)
    for n, s in (('tab1', 'SERVIDOR'), ('tab2', '1998'), ('tab3', 'RE:NASCIDO')): x, y, w, h = area(n, '#D6D0BD'); d.rectangle((x, y, x + w, y + 9), fill=RED); d.text((x + w / 2, y + h / 2 + 4), s, font=F(34, 'Cutive-Regular'), fill=INK, anchor='mm')
    x, y, w, h = area('cd', '#A79E87', 110); d.text((x + 14, y + 26), 'CD-ROM', font=F(38), fill='#3C3930'); d.text((x + w - 14, y + 30), '24x', font=F(32), fill='#3C3930', anchor='ra')
    x, y, w, h = area('port', '#9A9179', 110)
    for i, s in enumerate(('POWER', 'HDD', 'TURBO')): d.text((x + 10 + i * 140, y + 30), s, font=F(30), fill='#3C3930')
    x, y, w, h = area('badge', '#8F6E33', 90); d.text((x + w / 2, y + h / 2), 'RE:NASCIDO', font=F(36, 'Cutive-Regular'), fill='#1C1D20', anchor='mm')
    x, y, w, h = area('tag', NAVY, 120); d.rectangle((x + 8, y + 8, x + w - 8, y + h - 8), outline=GOLD, width=4); d.text((x + w / 2, y + h / 2), 'RE:NASCIDO', font=F(48, 'Cutive-Regular'), fill=GOLD, anchor='mm')
    # age: prints are never clean
    N = SIZE; yy, xx = np.mgrid[0:N, 0:N] / N; g = st(.45, .8, fbm(5, 21, 7)); f = fbm(200, 22, 2); sp = st(.74, .8, fbm(40, 23, 4)); a = np.asarray(im).astype(float) / 255; keep = np.ones((N, N)); keep[:560] = .5
    a = a * (1 - .22 * (g * keep)[..., None]) * (.94 + .12 * f[..., None]) * (1 - .25 * (sp * keep)[..., None])
    save('print', a, np.asarray(ro).astype(float) / 255 + .08 * g, f * .3 + np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(1))) / 255 * .25, 1.2)
    Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')).save(f'{kit.OUT}/print-color.webp', quality=80, method=6)
    n = np.asarray(Image.open(f'{kit.TEX}/print-normal.png').resize((1024, 1024), Image.LANCZOS)).copy(); n[..., 2] = np.asarray(Image.open(f'{kit.TEX}/print-rough.png').resize((1024, 1024), Image.LANCZOS)); Image.fromarray(n).save(f'{kit.OUT}/print-nr.webp', quality=72, method=6)
    print('textures ok')


# ---------------------------------------------------------------- the computer
def monitor(m):
    """17 inch monitor. m = centre of the screen."""
    big = 'shell'; W, H, cy = .418, .374, -.0135; ring = lambda w, h, r, z, c=0.0: [(x, y, z) for x, y in rr(w, h, r, 7, 0, c)]
    o, h = OPEN_W, OPEN_H
    loft(big, 'case', [ring(W, H, .022, -.014, cy), ring(W, H, .022, .026, cy), ring(W - .0016, H - .0016, .0215, .0318, cy), ring(W - .006, H - .006, .02, .0358, cy), ring(W - .0125, H - .0125, .018, .0375, cy), ring(W - .02, H - .02, .016, .038, cy),
                       ring(o + .046, h + .046, .027, .038), ring(o + .042, h + .042, .026, .0375), ring(o + .038, h + .038, .025, .0358), ring(o + .004, h + .004, .017, .0135), ring(o, h, .016, .0115), ring(o, h, .016, -.014)], m, loop=True)
    loft('obj', 'black', [ring(o + .001, h + .001, .016, .012), ring(o - .001, h - .001, .0155, .0125), ring(o - .005, h - .005, .0145, .0105), ring(o - .005, h - .005, .0145, -.004), ring(o + .001, h + .001, .016, -.004)], m, loop=True)
    n = (28, 21); g = [((i / n[0] - .5) * o, (j / n[1] - .5) * h) for j in range(n[1] + 1) for i in range(n[0] + 1)]  # bulged glass
    part('light', 'screen').add([(x, y, -.003 + .0115 * (1 - (x / o * 2) ** 2) * (1 - (y / h * 2) ** 2) + .003 * (1 - (x / o * 2) ** 2)) for x, y in g], [(j * (n[0] + 1) + i, j * (n[0] + 1) + i + 1, (j + 1) * (n[0] + 1) + i + 1, (j + 1) * (n[0] + 1) + i) for j in range(n[1]) for i in range(n[0])], m, [(x / o + .5, y / h + .5) for x, y in g])
    # the seam, then the shell that narrows to the back
    loft('obj', 'black', [ring(W - .007, H - .007, .02, z, cy) for z in (-.01, -.021)], m)
    B = [(W - .004, H - .004, .024, -.018), (W - .0015, H - .0015, .025, -.0195), (W - .0015, H - .0015, .025, -.15), (W - .004, H - .006, .028, -.158), (W - .02, H - .028, .034, -.185), (W - .098, H - .1, .036, -.31), (W - .106, H - .108, .036, -.322), (W - .108, H - .11, .034, -.38), (W - .114, H - .116, .03, -.3875), (W - .126, H - .128, .024, -.39)]
    loft(big, 'case', [ring(w, k, r, z, cy) for w, k, r, z in B], m)
    top, side = cy + (H - .0015) / 2, (W - .0015) / 2
    vents(m @ T(0, top, -.088), .30, .092, 38)
    for s in (-1, 1):
        q = m @ T(s * side, cy, -.088) @ T(rz=-s * PI / 2); vents(q @ T(s * -.055), .18, .085, 22)
        a = math.atan2(.039, .125); vents(m @ T(s * (W - .02 - .039) / 2, cy + .0, -.247) @ T(ry=s * a) @ T(rz=-s * PI / 2), .20, .085, 24)
    a = math.atan2(.036, .125); vents(m @ T(0, cy + (H - .028 - .036) / 2, -.247) @ T(rx=-a), .26, .09, 34)
    # back: vents, data plate, sockets and their cables
    b = m @ T(0, cy, -.39) @ T(ry=PI); vents(b @ T(0, .078, 0) @ T(rx=PI / 2), .21, .058, 28)
    printed('obj', 'plate', .105, .07, b @ T(-.042, .002, .0006)); plate('obj', 'steel', -.042, .002, .108, .073, .0005, b, 0, .002, .0002)
    for x, w in ((.052, .046), (.052, .0)):
        if w: plate('obj', 'black', x, -.012, w, .034, .003, b, 0, .003); plate('obj', 'rubber', x, -.012, .03, .021, .024, b, .001, .004, .002); wire('obj', 'rubber', [(x, -.012, .022), (x, -.016, .05), (x + .02, -.09, .085), (x + .07, -.2, .075), (x + .14, -.285, .04), (x + .3, -.335, .01), (x + .42, -.3375, -.10)], .0042, b)
    plate('obj', 'steel', -.05, -.085, .05, .018, .004, b, 0, .003); plate('obj', 'white', -.05, -.085, .038, .015, .03, b, .003, .004, .002)
    for s in (-1, 1): lathe('obj', 'rubber', [(.0034, 0), (.0038, .004), (.0038, .014), (.003, .016)], 10, b @ T(-.05 + s * .025, -.085, .006) @ T(rx=PI / 2));
    wire('obj', 'white', [(-.05, -.085, .03), (-.05, -.09, .06), (-.066, -.15, .08), (-.1, -.21, .04), (-.115, -.262, .0), (-.11, -.29, -.05), (-.105, -.297, -.152)], .0045, b); lathe('obj', 'rubber', [(.0045, 0), (.0085, .002), (.009, .02), (.0085, .038), (.0045, .04)], 14, b @ T(-.066, -.15, .08) @ T(rx=.7) @ T(0, -.02, 0))
    for sx in (-1, 1):
        for sy in (-1, 1): lathe('obj', 'black', [(.0055, 0), (.0055, .0008)], 12, b @ T(sx * .125, sy * .098, 0) @ T(rx=PI / 2)); screw(b @ T(sx * .125, sy * .098, .0004), .003)
    # chin: badge, name, buttons, light
    y, z = -.1665, .038
    lathe('obj', 'brass', [(.0098, 0), (.0098, .0012), (.009, .0018)], 28, m @ T(-.157, y, z) @ T(rx=PI / 2)); q = [(0, 0)] + [(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * PI, 29)[:-1]]
    part('obj', 'decal').add([(x * .009, k * .009, .0019) for x, k in q], [(0, i + 1, (i + 1) % 28 + 1) for i in range(28)], m @ T(-.157, y, z), [in_rect('crest', .5 + x * .5, .5 + k * .5) for x, k in q])
    text('obj', 'gold', 'RE:NASCIDO', .0136, .0012, m @ T(-.104, y, z + .0005), 'Cutive-Regular')
    plate('obj', 'black', .068, y, .086, .0125, .0004, m, z, .003, .0001)
    for i in range(5): plate('obj', 'case2', .036 + i * .016, y, .0125, .0078, .0022, m, z, .0018, .0007)
    lathe('obj', 'black', [(.0108, 0), (.0108, .0004)], 28, m @ T(.171, y, z) @ T(rx=PI / 2)); lathe('obj', 'case2', [(.0094, 0), (.0094, .0028), (.0086, .0036), (.007, .0038), (0, .0032)], 28, m @ T(.171, y, z) @ T(rx=PI / 2))
    plate('light', 'led', .148, y, .0075, .0034, .0012, m, z, .0012, .0004)


def tower(m):
    """Desktop case under the monitor: drives, buttons, screws, and the back with its ports. m = its base, on the desk."""
    W, H, D, z1 = .436, .112, .405, .185; big = 'shell'; Z0 = z1 - D
    for sx in (-1, 1):
        for sz in (.03, D - .06): lathe('obj', 'rubber', [(.014, 0), (.0145, .004), (.012, .007)], 16, m @ T(sx * (W / 2 - .035), 0, Z0 + sz))
    b = m @ T(0, .006, 0); slab(big, 'case', W, D - .022, H, b @ T(0, 0, (Z0 + z1 - .022) / 2), .004, .0025, 2, 3)  # painted steel
    for s in (-1, 1):
        box('obj', 'black', s * W / 2 - .0002, s * W / 2 + .0003, .0085, .0096, Z0 + .004, z1 - .024, b); vents(b @ T(s * W / 2, .045, .04) @ T(rz=-s * PI / 2) @ T(ry=PI / 2), .12, .042, 14); [screw(b @ T(s * W / 2, .02, Z0 + z) @ T(ry=s * PI / 2), .0042) for z in (.022, D * .52)]
    box('obj', 'black', -W / 2 + .003, W / 2 - .003, .003, H - .003, z1 - .024, z1 - .018, b)
    # front, a moulded piece with its own radius
    ring = lambda q, z: [(x, y, z) for x, y in rr(W + .006 - 2 * q, H + .006 - 2 * q, max(.002, .012 - q), 5, 0, H / 2)]
    loft(big, 'case', [ring(.001, z1 - .02), ring(0, z1 - .019), ring(0, z1 - .008), ring(.0012, z1 - .003), ring(.004, z1 - .0005), ring(.008, z1)], b)
    f = b @ T(0, 0, z1); bay = -.03
    for i, y in enumerate((.079, .0345)):  # 5.25 inch bays
        plate('obj', 'black', bay, y, .1505, .0435, .0005, f, 0, .0015, .0001); plate('obj', 'case', bay, y, .148, .0412, .004, f, 0, .0015, .0012)
        if i: [box('obj', 'case2', bay - .06, bay + .06, y - .012 + k * .006, y - .0105 + k * .006, .0038, .0044, f) for k in range(5)]; continue
        plate('obj', 'black', bay, y + .0075, .133, .0185, .0002, f, .004, .001, .0001); plate('obj', 'case', bay, y + .0075, .1312, .0166, .0012, f, .004, .001, .0006); printed('obj', 'cd', .036, .0077, f @ T(bay - .043, y + .0075, .0054))
        lathe('obj', 'black', [(.0036, 0), (.0036, .0009), (.0022, .001), (.0018, .0002)], 14, f @ T(bay - .06, y - .0125, .004) @ T(rx=PI / 2), False); lathe('obj', 'case2', [(.0055, -.002), (.0058, 0), (.0055, .002)], 18, f @ T(bay - .042, y - .0125, .0045) @ T(rz=PI / 2)); plate('light', 'amber', bay + .034, y - .0125, .0052, .0022, .0008, f, .004, .0008, .0002)
        plate('obj', 'case2', bay + .055, y - .0125, .017, .006, .002, f, .004, .001, .0006)
    fl, y = .117, .0835  # 3.5 inch drive with a disk left in it
    plate('obj', 'black', fl, y, .1045, .0285, .0005, f, 0, .0015, .0001); plate('obj', 'case', fl, y, .102, .026, .004, f, 0, .0015, .001); plate('obj', 'black', fl, y + .0045, .0935, .0046, .0004, f, .004, .0008, .0001); plate('obj', 'black', fl, y + .0015, .03, .006, .0002, f, .004, .003, .0001)
    disk(f @ T(fl, y + .0029, .012), 'black', 'disk1', half=True)
    plate('obj', 'case2', fl + .036, y - .0078, .015, .0052, .0035, f, .004, .001, .0006); plate('light', 'led', fl - .038, y - .0078, .005, .002, .0006, f, .004, .0006, .0002)
    plate('obj', 'black', .1, .038, .026, .0165, .0006, f, 0, .003, .0001); plate('obj', 'case2', .1, .038, .0236, .0142, .005, f, 0, .0025, .0014); plate('obj', 'black', .133, .038, .011, .0085, .0006, f, 0, .002, .0001); plate('obj', 'case2', .133, .038, .009, .0066, .003, f, 0, .0015, .0009)
    for i in range(3): plate('light', 'led' if i < 1 else 'amber', .153 + i * .0135, .0435, .006, .0025, .0008, f, 0, .0008, .0002)
    printed('obj', 'port', .044, .0098, f @ T(.1665, .0345, .0004))
    for i in range(9): box('obj', 'black', -.206, -.122, .012 + i * .0062, .0142 + i * .0062, -.0005, .0004, f, .0004); box('obj', 'case', -.207, -.121, .0142 + i * .0062, .0182 + i * .0062, 0, .0022, f, .0008)
    plate('obj', 'brass', -.164, .087, .078, .025, .0012, f, 0, .002, .0005); printed('obj', 'badge', .074, .0215, f @ T(-.164, .087, .0013))
    # back
    k = b @ T(0, 0, Z0) @ T(ry=PI); plate('obj', 'steel', 0, H / 2, W - .012, H - .012, .0012, k, 0, .002, .0003)
    plate('obj', 'steel', .13, H / 2, .15, .086, .001, k, .001, .002, .0003); lathe('obj', 'black', [(.036, 0), (.036, .0004), (0, .0004)], 28, k @ T(.16, H / 2, .0022) @ T(rx=PI / 2), False)
    for r_ in (.008, .016, .024, .032): tube('obj', 'steel', [(.16 + r_ * math.cos(a), H / 2 + r_ * math.sin(a), .005) for a in np.linspace(0, 2 * PI, 25)], .0009, 5, k)
    for a in range(4): tube('obj', 'steel', [(.16, H / 2, .0062), (.16 + .037 * math.cos(a * PI / 2 + .78), H / 2 + .037 * math.sin(a * PI / 2 + .78), .0048)], .0011, 5, k); screw(k @ T(.16 + .04 * math.cos(a * PI / 2 + .78), H / 2 + .04 * math.sin(a * PI / 2 + .78), .002), .003)
    for y in (.033, .076): plate('obj', 'black', .09, y, .032, .024, .003, k, .002, .002)
    plate('obj', 'rubber', .09, .033, .027, .019, .026, k, .003, .003, .002); wire('obj', 'rubber', [(.09, .033, .025), (.092, .03, .06), (.12, .002, .1), (.2, -.002, .12), (.33, -.0025, .14)], .0042, k)
    for i in range(5):  # expansion slots
        x = -.02 - i * .0205; plate('obj', 'steel', x, .052, .0165, .084, .0012, k, .0012, .001, .0004); screw(k @ T(x, .1, .0022), .0028)
    plate('obj', 'steel', -.02, .056, .0125, .034, .004, k, .002, .002); plate('obj', 'navy', -.0405, .06, .011, .03, .005, k, .002, .002); plate('obj', 'white', -.105, .0, .0, .0, .0001, k) if False else None
    for y, c in ((.092, 'green'), (.074, 'navy')): lathe('obj', c, [(.0062, 0), (.0062, .0025), (.0045, .003)], 16, k @ T(-.155, y, .001) @ T(rx=PI / 2)); lathe('obj', 'rubber', [(.0052, .002), (.0058, .006), (.0058, .02), (.003, .028)], 14, k @ T(-.155, y, .001) @ T(rx=PI / 2))
    plate('obj', 'steel', -.155, .038, .024, .044, .004, k, .001, .003)
    for x, y in ((-.205, .015), (-.205, .097), (.205, .015), (.205, .097)): screw(k @ T(x, y, .0012), .004)
    # keyboard and mouse cables, from the back around the side
    a = m.inverted(); P = lambda x, y, z: tuple(a @ (k @ Vector((x, y, z))))
    wire('obj', 'white', [P(-.155, .092, .027), P(-.165, .085, .05), P(-.2, .03, .07), (.245, .004, Z0 - .03), (.262, .0035, -.06), (.252, .0035, .08), (.225, .0035, .19), (.12, .0035, .235)], .0032, m); wire('obj', 'rubber', [P(-.155, .074, .027), P(-.17, .06, .06), P(-.22, .008, .08), (.268, .003, Z0 + .02), (.285, .003, .02), (.305, .0028, .14), (.352, .006, .222)], .0028, m)


def stand(m, y0):
    """Swivel foot between case and monitor."""
    for mat, prof in (('case', [(.128, 0), (.131, .002), (.131, .006), (.127, .0095), (.09, .0125), (.082, .015)]), ('black', [(.08, .0145), (.08, .0165)]), ('case', [(.086, .0162), (.09, .0185), (.092, .024), (.097, .034), (.104, .041)])): lathe('obj', mat, prof, 48, m @ T(0, y0, -.045) @ kit.Matrix.Diagonal((1.12, 1, .94, 1)))


def keyboard(m):
    big = 'shell'; W, D, u = .462, .172, .0189; ox, oz = -23 * u / 2, -D / 2 + .026
    ys = lambda z: .0265 - (z + D / 2) * .068  # it slopes to the front
    def skin(q, dy): return [(x, dy if dy < .004 else ys(z) + dy - .02, z) for x, z in rr(W - 2 * q, D - 2 * q, max(.003, .011 - q), 6)]
    loft(big, 'case', [skin(.004, .001), skin(.001, .0022), skin(0, .0038), skin(0, .0125), skin(.0012, .0158), skin(.0035, .0178), skin(.007, .0185)], m)
    tilt = math.atan(.068); s = m @ T(0, ys(0) - .0015, 0) @ T(rx=tilt)
    for x0, x1, z0, z1 in ((0, 15, 0, 1), (0, 15, 1.25, 6.25), (15.5, 18.5, 0, 1), (15.5, 18.5, 1.25, 3.25), (15.5, 18.5, 4.25, 6.25), (19, 23, 1.25, 6.25)): slab('obj', 'black', (x1 - x0) * u + .002, (z1 - z0) * u + .002, .0004, s @ T(ox + (x0 + x1) / 2 * u, 0, oz + (z0 + z1) / 2 * u), .002, .0001, 1, 2)
    r = random.Random(2)
    for x, z, w, h, name, c in layout():
        cx, cz, a, b = ox + (x + w / 2) * u, oz + (z + h / 2) * u, w * u - .0011, h * u - .0011; dy = r.uniform(-.0002, .0002); n = 2
        ring = lambda ia, ib, y, sh: [(px, y, pz + sh) for px, pz in rr(a - 2 * ia, b - 2 * ib, .0016, n)]
        R_ = [ring(0, 0, .0006, 0), ring(.0008, .0008, .0025, -.0003), ring(.0027, .0026, .0078, -.0011), ring(.0033, .0032, .0084, -.0012), ring(.0045, .0044, .0084, -.0012)]
        v = [p for q in R_ for p in q]; N = len(R_[0]); long = min(1, .0135 / a); v.append((0, .0084 if name == '' else .0076, -.0012)); f = [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(4) for i in range(N)] + [(4 * N + i, 4 * N + (i + 1) % N, 5 * N) for i in range(N)]
        f = [tuple(reversed(q)) for q in f]; at = [((px + cx - ox) / u * KEYS_PX, (pz + cz - oz) / u * KEYS_PX) for px, _, pz in v]
        part('obj', 'decal').add(v, f, s @ T(cx, dy, cz), [(px / SIZE, 1 - min(6.22 * KEYS_PX, pz) / SIZE) for px, pz in at])
    for i in range(3): plate('light', 'led', 0, 0, .006, .0025, .0006, s @ T(ox + (19.6 + i * 1.4) * u, .0005, oz + .45 * u) @ T(rx=-PI / 2), 0, .0008, .0002) if i == 0 else plate('obj', 'black', 0, 0, .006, .0025, .0006, s @ T(ox + (19.6 + i * 1.4) * u, .0005, oz + .45 * u) @ T(rx=-PI / 2), 0, .0008, .0002)
    printed('obj', 'badge', .03, .0088, s @ T(ox + 1.3 * u, .0009, oz - .0125) @ T(rx=-PI / 2))


def mouse(m):
    """Two-button ball mouse. It points to -z."""
    ring = lambda t, k: (lambda w, d, y, z: [(x, y + max(0, .004 * (1 - (x / .03) ** 2)) * (t > .45), pz + z) for x, pz in rr(w, d, min(w, d) * .42, 7)])(*k)
    K = [(.054, .1, .0015, 0), (.0585, .106, .0035, 0), (.0605, .109, .008, 0), (.061, .109, .014, 0), (.058, .104, .021, .002), (.05, .092, .0265, .006), (.036, .07, .0305, .009), (.018, .038, .0325, .011)]
    loft('shell', 'case', [ring(i / 7, k) for i, k in enumerate(K)], m)
    tube('obj', 'black', [(0, y, z) for z, y in ((-.0545, .012), (-.052, .0192), (-.045, .026), (-.034, .0306), (-.02, .0335), (-.008, .0352))], .0006, 5, m); tube('obj', 'black', [(.03 * math.sin(a), .0356 - .0035 * (abs(math.sin(a)) ** 2) * 2.6, -.008 + .002 * math.cos(a)) for a in np.linspace(-1.1, 1.1, 13)], .0006, 5, m)
    lathe('obj', 'rubber', [(.0028, 0), (.0045, .002), (.004, .012), (.0028, .016)], 10, m @ T(0, .0095, -.054) @ T(rx=-PI / 2))


def disk(m, mat, label, half=False):
    """3.5 inch disk lying flat, its shutter to -z."""
    slab('obj', mat, .09, .094, .0033, m, .0025, .0005, 1, 2)
    printed('obj', label, .068 if label != 'disk3' else .03, .054, m @ T(0, .00335, .0175) @ T(rx=-PI / 2))
    if not half: box('obj', 'steel', -.026, .026, -.0002, .0036, -.0475, -.0165, m, .0003); box('obj', 'black', .004, .014, .0034, .0037, -.043, -.02, m); box('obj', 'black', -.042, -.038, .0032, .0034, .037, .042, m)


def computer(m):
    """All of it, standing on the desk. m = the point under the centre of the monitor, the screen faces +z."""
    tower(m); stand(m, .118); monitor(m @ FRAME)
    NODES['screen'] = list(m @ FRAME @ Vector((0, 0, .008)))
    for name, w, x, y, rz, lift in (('note1', .05, .1985, .098, -.05, .012), ('note2', .046, -.196, -.02, .07, .009)):
        printed('obj', name, w, w, m @ FRAME @ T(x, y, .0388, rz=rz), lambda a, b, lift=lift: lift * max(0, .75 - b) ** 2 * (1 + .4 * a), 6, 6)
    keyboard(m @ T(-.012, 0, .325, ry=.025)); pad(m @ T(.352, 0, .315, ry=-.06)); mouse(m @ T(.352, .003, .30, ry=-.16))


def pad(m):
    slab('obj', 'rubber', .235, .19, .0028, m, .012, .0008, 1, 5); printed('obj', 'pad', .23, .184, m @ T(0, .003, 0) @ T(rx=-PI / 2), None, 10, 8)


# ---------------------------------------------------------------- what is on the desk
def gooseneck(m, bulb=True):
    """Brass lamp with a ribbed neck. It bends to +z."""
    lathe('obj', 'rubber', [(.081, 0), (.081, .003)], 48, m); lathe('obj', 'brass', [(.084, .002), (.087, .005), (.087, .011), (.083, .0165), (.074, .0195), (.071, .0225), (.05, .0275), (.026, .031), (.0175, .036), (.0165, .046), (.013, .049), (.0118, .06)], 56, m)
    lathe('obj', 'brass', [(.0052, 0), (.0052, .007), (.0068, .008), (.0068, .0135), (.005, .015), (0, .0152)], 16, m @ T(0, .023, .055))
    P = [Vector(p) for p in ((0, .055, 0), (0, .16, -.002), (0, .27, -.008), (0, .355, .008), (0, .415, .055), (0, .425, .118), (0, .398, .165))]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; path = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for j in range(12): t = j / 12; path.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    path.append(P[-1]); v, n = [], 12
    for k, p in enumerate(path):  # rings of the flexible neck
        d = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized(); a = Vector((1, 0, 0)); u = d.cross(a).normalized(); r = .0064 if k % 2 else .0079
        v += [tuple(p + (a * math.cos(2 * PI * i / n) + u * math.sin(2 * PI * i / n)) * r) for i in range(n)]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(path) - 1) for i in range(n)]; part('obj', 'brass').add(v, kit.outward(v, f), m)
    s = m @ T(0, .388, .181, rx=-.42)  # the shade looks at the keyboard
    lathe('obj', 'brass', [(.0085, .052), (.0125, .05), (.0135, .03), (.0185, .026), (.0215, .012), (.022, .002), (.03, -.004), (.047, -.018), (.061, -.038), (.0695, -.062), (.0735, -.082), (.0752, -.0855), (.0745, -.0885)], 56, s, False)
    lathe('obj', 'enamel', [(.0735, -.088), (.0728, -.082), (.0683, -.062), (.0597, -.0385), (.0455, -.0195), (.029, -.006), (0, -.004)], 56, s, False)
    for i in range(8): a = i * PI / 4; box('obj', 'black', -.0012, .0012, .006, .018, .0212, .0225, s @ T(ry=a), .0003)
    lathe('light', 'lamp', [(.001, -.079), (.012, -.077), (.0215, -.067), (.0245, -.054), (.021, -.04), (.013, -.028), (.012, -.012)], 24, s, False)
    p = s @ Vector((0, -.058, 0)); t = s @ Vector((0, -1, 0)); NODES['lamp'], NODES['aim'] = list(p), list((t - p).normalized()); return tuple(p), tuple(t)


def mug(m):
    lathe('obj', 'ceramic', [(.028, .002), (.031, 0), (.0355, .002), (.0395, .008), (.0405, .02), (.0408, .092), (.0415, .0955), (.0405, .0972), (.0385, .096), (.0372, .09), (.037, .012), (.03, .007), (0, .0065)], 48, m, False)
    lathe('obj', 'coffee', [(.0371, .0735), (.0355, .0728), (0, .0726)], 40, m, False); n, a0 = 28, 1.25; v, uv = [], []
    for j in range(2):
        for i in range(n + 1): a = -a0 + 2 * a0 * i / n; v.append((.0411 * math.sin(a), .017 + j * .069, .0411 * math.cos(a))); uv.append(in_rect('mug', i / n, j))
    part('obj', 'decal').add(v, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)], m, uv)
    tube('obj', 'ceramic', [(.039 + .031 * math.sin(a), .05 + .03 * math.cos(a), 0) for a in np.linspace(.12, PI - .12, 15)], .0058, 10, m)


def folder(m, seed, tab, thick=.012, mat='manila'):
    """Card folder with a pile of sheets that never line up."""
    r = random.Random(seed); slab('obj', mat, .232, .312, .0011, m, .004, .0003, 1, 2); n = max(3, int(thick / .0016))
    for i in range(n): slab('obj', 'paper', .21, .297, thick / n * .92, m @ T(r.uniform(-.004, .005), .0012 + i * thick / n, r.uniform(-.004, .004), ry=r.uniform(-.014, .014)), .0008, .0002, 1, 1)
    slab('obj', mat, .230, .312, .0011, m @ T(-.116, .0012 + thick, 0, rz=r.uniform(.005, .022)) @ T(.115, 0, 0), .004, .0003, 1, 2)
    slab('obj', mat, .078, .024, .0011, m @ T(r.choice((-.06, 0, .06)), .0002, .164), .004, .0003, 1, 2)
    printed('obj', tab, .07, .0165, m @ T(-.0, .0016 + thick + .0022, .138, rz=.012) @ T(rx=-PI / 2))


def cup(m):
    """Pens in a dented metal cup."""
    lathe('obj', 'iron', [(.036, 0), (.038, .002), (.038, .098), (.0392, .1), (.0378, .101), (.036, .099), (.036, .004), (0, .004)], 32, m, False); lathe('obj', 'brass', [(.0384, .012), (.0388, .013), (.0388, .018), (.0384, .019)], 32, m, False); r = random.Random(5)
    for i, c in enumerate(('navy', 'red', 'black', 'green', 'white', 'manila', 'black')):
        a = i * .9; p, q = Vector((.024 * math.cos(a), .006, .024 * math.sin(a))), Vector((.034 * math.cos(a + 2.6 + r.uniform(-.4, .4)) * -1, r.uniform(.15, .185), .034 * math.sin(a + 2.6) * -1)); tube('obj', c, [tuple(p), tuple(p.lerp(q, .93))], .0037, 6 if c in ('red', 'manila', 'green') else 10, m)
        if c in ('red', 'manila', 'green'): tube('obj', 'manila', [tuple(p.lerp(q, .93)), tuple(p.lerp(q, 1.02))], .0036, 6, m, .0008)
        else: tube('obj', 'steel', [tuple(p.lerp(q, .93)), tuple(q)], .0032, 10, m, .0026); tube('obj', c, [tuple(p.lerp(q, .7) + Vector((.0045, 0, 0))), tuple(p.lerp(q, .93) + Vector((.0045, 0, 0)))], .0011, 6, m)


def star(m):
    """Badge of the station on its leather holder: eight points and a heartbeat, our own."""
    slab('obj', 'leather', .092, .118, .006, m, .01, .0022, 2, 4); slab('obj', 'leather', .092, .118, .005, m @ T(-.094, 0, .002, rz=.05), .01, .0022, 2, 4)
    tube('obj', 'folder', [(x, .0062, z) for x, z in [(px, pz) for px, pz in rr(.083, .109, .008, 3)] + [(.0415, .0545 - .008)]], .0005, 4, m); q = m @ T(0, .006, -.004); P = []
    for i in range(16): a = i * PI / 8; r = .037 if i % 2 == 0 else .0205; P.append((r * math.sin(a), 0, r * math.cos(a)))
    v = P + [(x * .97, .0022, z * .97) for x, _, z in P] + [(0, .0085, 0)]; f = [(i, (i + 1) % 16, 16 + (i + 1) % 16, 16 + i) for i in range(16)] + [(16 + i, 16 + (i + 1) % 16, 32) for i in range(16)] + [tuple(range(15, -1, -1))]
    part('obj', 'gold').add(v, kit.outward(v, f), q); lathe('obj', 'gold', [(.0185, .003), (.0185, .0078), (.0172, .0092), (.016, .0088)], 36, q, False); c = [(0, 0)] + [(math.cos(a), math.sin(a)) for a in np.linspace(0, 2 * PI, 33)[:-1]]
    part('obj', 'decal').add([(x * .0163, .0089, -y * .0163) for x, y in c], [(0, i + 1, (i + 1) % 32 + 1) for i in range(32)], q, [in_rect('crest', .5 + x * .5, .5 + y * .5) for x, y in c])


def telephone(m):
    """Desk phone with a keypad, and the handset on it. It faces +z."""
    ring = lambda q, y0, k: [(x, max(.001, y0 + (.034 - (z + .105) * .13) * k), z) for x, z in rr(.176 - 2 * q, .215 - 2 * q, max(.004, .016 - q), 5)]
    loft('obj', 'black', [ring(.004, .001, 0), ring(.0005, .003, 0), ring(0, .005, 0), ring(0, .008, .85), ring(.0018, .0085, .97), ring(.005, .009, 1.03)], m); s = m @ T(.026, .0365, .026, rx=.13)
    slab('obj', 'iron', .096, .112, .0012, s @ T(0, -.001, 0), .005, .0004, 1, 3)
    for j in range(4):
        for i in range(3): slab('obj', 'white', .019, .0145, .0052, s @ T((i - 1) * .0265, 0, -.036 + j * .0235), .003, .0012, 2, 3)
    for i in range(4): slab('obj', 'iron', .017, .007, .004, s @ T(-.072, 0, -.036 + i * .0235), .002, .0008, 1, 2)
    h = m @ T(-.0, .049, -.062)
    P = [(-.098, .012, .019, .026), (-.093, .0165, .0225, .03), (-.07, .017, .0225, .03), (-.056, .021, .0145, .0235), (-.03, .0265, .012, .021), (0, .0285, .0115, .0205), (.03, .0265, .012, .021), (.056, .021, .0145, .0235), (.07, .017, .0225, .03), (.093, .0165, .0225, .03), (.098, .012, .019, .026)]
    loft('obj', 'black', [[(x, y + b, a) for a, b in rr(dz * 1.9, dy * 1.5, min(dy, dz) * .55, 4)] for x, y, dy, dz in P], h)
    wire('obj', 'black', [(-.1, .055, -.055), (-.125, .03, -.05), (-.135, .006, -.03)], .002, m); n = 210
    tube('obj', 'black', [(-.135 + .0042 * math.cos(k * .62) - .05 * math.sin(k / n * PI), .0062 + .0042 * math.sin(k * .62), -.03 + k / n * .155) for k in range(n)], .0013, 4, m)


def radio(m):
    """Base radio of the desk, with its microphone."""
    slab('obj', 'iron', .27, .20, .088, m @ T(0, .008, 0), .008, .003, 2, 4); f = m @ T(0, .052, .1)
    for x in (-.11, .11):
        for z in (-.08, .08): lathe('obj', 'rubber', [(.011, 0), (.011, .009)], 12, m @ T(x, 0, z))
    plate('obj', 'black', 0, 0, .262, .08, .006, f, -.001, .006, .002); plate('obj', 'steel', 0, 0, .254, .072, .0012, f, .005, .005, .0004); vents(f @ T(-.068, 0, .0062) @ T(rx=PI / 2), .095, .054, 15, 'iron')
    plate('obj', 'black', .038, .016, .066, .02, .0008, f, .006, .002, .0002); [plate('light', 'amber', .018 + i * .0125, .016, .0075, .0115, .0004, f, .0066, .0008, .0001) for i in range(3)]
    for i in range(5): plate('obj', 'white' if i else 'red', .012 + i * .0135, -.014, .0105, .0075, .003, f, .006, .0015, .0008)
    for x, y, r_ in ((.097, .012, .0135), (.09, -.02, .0085), (.112, -.02, .0085)): lathe('obj', 'black', [(r_ * 1.15, 0), (r_ * 1.15, .001), (r_, .0015), (r_ * .94, .012), (r_ * .8, .0135), (0, .013)], 24, f @ T(x, y, .006) @ T(rx=PI / 2)); box('obj', 'white', -.0006, .0006, r_ * .3, r_ * .85, .0128, .0138, f @ T(x, y, .006, rz=-.6))
    b = m @ T(0, .052, -.1) @ T(ry=PI)  # heat sink and connectors
    for i in range(17): box('obj', 'iron', -.125 + i * .0085, -.1225 + i * .0085, -.036, .036, -.001, .016, b, .0008)
    lathe('obj', 'steel', [(.007, 0), (.007, .004), (.005, .005), (.005, .016)], 14, b @ T(.09, .018, 0) @ T(rx=PI / 2)); lathe('obj', 'black', [(.012, 0), (.012, .012), (.01, .014)], 14, b @ T(.055, .018, 0) @ T(rx=PI / 2)); wire('obj', 'rubber', [(.055, .018, .012), (.056, .01, .05), (.075, -.049, .08), (.16, -.05, .1)], .0035, b)
    tube('obj', 'steel', [(-.1, .096, -.07), (-.12, .3, -.09), (-.145, .52, -.115)], .0022, 7, m, .0010); lathe('obj', 'black', [(.007, 0), (.007, .012), (.004, .016)], 14, m @ T(-.1, .095, -.07))
    q = m @ T(-.02, .0, .17, ry=.5); loft('obj', 'black', [[(x, y, z) for x, z in rr(a, c, a * .4, 5)] for a, c, y in ((.05, .068, .001), (.054, .072, .004), (.054, .072, .018), (.048, .066, .024), (.036, .05, .026))], q); [box('obj', 'steel', -.014, .014, .0255, .0265, -.012 + i * .005, -.010 + i * .005, q) for i in range(5)]
    wire('obj', 'rubber', [(-.02, .012, .135), (-.0, .012, .115), (.05, .004, .15), (.09, .004, .13), (.1, .02, .108)], .0024, m)


def strip(m, name, w, pts):
    """Paper ribbon that follows a side view [(z, y)]."""
    P = [Vector((0, y, z)) for z, y in pts]; Q = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; path = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for j in range(8): t = j / 8; path.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    path.append(P[-1]); L = [0]
    for a, b in zip(path, path[1:]): L.append(L[-1] + (b - a).length)
    v = [(s * w / 2, p.y, p.z) for p in path for s in (1, 0, -1)]; uv = [in_rect(name, l / L[-1], .5 - s * .5) for l in L for s in (1, 0, -1)]
    part('obj', 'decal').add(v, [(k * 3 + i, k * 3 + i + 1, k * 3 + i + 4, k * 3 + i + 3) for k in range(len(path) - 1) for i in (0, 1)], m, uv)


def surface(span=.42):
    """The curved piece of mahogany, with its mouldings and brass lines."""
    C, N = ARC, 56; P = lambda r, t, y: (C[0] + r * math.sin(t), y, C[1] + r * math.cos(t))
    def arc(prof, mat, g='shell', closed=True):
        n = len(prof); v = [P(r, -span + 2 * span * i / N, y) for i in range(N + 1) for r, y in prof]; d = [0]
        for a, b in zip(prof, prof[1:]): d.append(d[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(N) for k in range(n if closed else n - 1)]
        uv = [(d[k] + .13, R1 * 2 * span * i / N) for i in range(N + 1) for k in range(n)]  # the grain runs along the desk
        part(g, mat).add(v, kit.outward(v, f) if closed else f, None, uv)
    arc([(R0 + .012, 0), (R0 + .25, 0), (R0 + .47, 0), (R0 + .7, 0), (R1 - .016, 0)], 'top', closed=False)
    arc([(R1 - .016, -.0002), (R1 - .008, -.002), (R1 - .0025, -.0065), (R1, -.013), (R1 - .001, -.021), (R1 - .006, -.0275), (R1 - .015, -.031), (R1 - .017, -.036), (R1 - .024, -.0385), (R1 - .034, -.05), (R1 - .05, -.058), (R1 - .07, -.061), (R1 - .15, -.061), (R0 + .02, -.05), (R0 + .002, -.045), (R0 - .001, -.03), (R0, -.009), (R0 + .004, -.0025), (R0 + .012, -.0002)], 'trim')
    ob = lambda p, mat: arc(p, mat, 'obj')
    ob([(R1 - .1, -.066), (R1 - .072, -.066), (R1 - .069, -.069), (R1 - .069, -.081), (R1 - .072, -.084), (R1 - .1, -.084)], 'gold'); ob([(3.3, -.061), (R1 - .085, -.061), (R1 - .085, -.12), (R1 - .1, -.13), (R1 - .1, -.86), (3.3, -.86)], 'trim'); ob([(3.3, -.82), (R1 - .06, -.82), (R1 - .045, -.835), (R1 - .045, -.9), (3.3, -.9)], 'trim')
    for i in range(8):
        a = -span + 2 * span * (i + .5) / 8; q = T(*P(R1 - .1, a, 0), ry=a); box('obj', 'trim', -.17, .17, -.77, -.18, -.01, .02, q, .02); box('obj', 'trim', -.13, .13, -.73, -.22, .015, .032, q, .014); box('obj', 'gold', -.138, .138, -.738, -.733, .018, .024, q); box('obj', 'gold', -.138, .138, -.217, -.212, .018, .024, q)
    ob([(R0 - .5, -.36), (R0 + .06, -.36), (R0 + .06, -.32), (R0 - .5, -.32)], 'trim')  # work surface on the inner side
    return P


def props():
    r = random.Random(11); flat = T(rx=-PI / 2)
    lamp = gooseneck(T(.47, 0, .0, ry=-.62) @ T(ry=0)); mug(T(-.335, 0, .345, ry=.35)); mg = T(-.47, 0, .03, ry=.16)
    y = 0
    for i, (tab, th) in enumerate((('tab2', .016), ('tab1', .011), ('tab3', .014))): folder(mg @ T(r.uniform(-.008, .008), y, r.uniform(-.01, .01), ry=(-.05, .06, -.02)[i]), i + 3, tab, th); y += th + .0035
    star(mg @ T(.045, y + .0035, .02, ry=.32))
    disk(T(-.305, 0, .235, ry=.5), 'navy', 'disk2'); disk(T(-.298, .0036, .238, ry=.22), 'black', 'disk1'); disk(T(-.31, .0072, .232, ry=-.18), 'red', 'disk3'); cup(T(-.325, 0, -.125)); telephone(T(-.80, 0, -.02, ry=.32))
    for name, x, z, ry, w, h, k in (('form', .155, .43, -.22, .21, .286, 0), ('letter', -.19, .455, .3, .21, .286, 1), ('list', .60, .26, -.42, .148, .18, 2), ('letter', .74, .12, .5, .21, .286, 3), ('form', -.72, .29, -.3, .21, .286, 4), ('form', .1, -.33, 1.2, .21, .286, 5), ('letter', -.2, -.32, -.5, .21, .286, 6)):
        printed('obj', name, w, h, T(x, .0004 + k * .0003, z, ry=ry) @ flat, lambda a, b, k=k: .006 * max(0, a + b - 1.45) ** 1.5 * (k % 3) + .004 * max(0, .3 - a) ** 2 * k, 6, 6)
    strip(T(-.60, 0, 0, ry=.16), 'ecg', .078, [(.06, .0012), (.2, .0014), (.34, .0016), (.42, .003), (.478, .0036), (.508, -.004), (.516, -.03), (.514, -.09), (.522, -.16), (.545, -.215)])
    radio(T(.90, 0, -.06, ry=-.4)); station.fan(T(-1.16, 0, -.12, ry=.55))
    return lamp


# ---------------------------------------------------------------- light
COLD, WARM = [], []
TEAL, AMBER = (.36, .72, .92), (1, .56, .2)


def hall_world(a, b):
    """The hall itself is the world of this set: it lights it a little and it is what the brass reflects."""
    w = bpy.data.worlds.get('w') or bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']
    f = f'{kit.CACHE}/terminal-hall.npz'
    if not os.path.exists(f): bg.inputs[0].default_value = (*TEAL, 1); bg.inputs[1].default_value = .02; return
    d = np.load(f); p = d['storm'] * a + d['lamps'] * b; h, n = p.shape[:2]
    im = bpy.data.images.get('hall') or bpy.data.images.new('hall', n, h, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709'; q = np.ones((h, n, 4), np.float32); q[..., :3] = p[::-1]; im.pixels.foreach_set(q.ravel()); im.pack() if not im.packed_file else None; im.update()
    t = nt.nodes.get('hall') or nt.nodes.new('ShaderNodeTexEnvironment'); t.name = 'hall'; t.image = im; nt.links.new(t.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1


def lights(lamp):
    COLD.append(light('SPOT', (-1.9, 2.5, -2.5), 520, TEAL, .09, (0, .2, 0), spot_size=1.1, spot_blend=.6)); COLD.append(light('AREA', (.9, 2.4, -1.9), 34, TEAL, .1, (0, .2, 0), shape='RECTANGLE', size=1.6, size_y=1.2)); COLD.append(light('AREA', (-2.6, 1.3, 1.6), 9, (.4, .66, .9), .1, (0, .2, 0), shape='RECTANGLE', size=1.4, size_y=1.6))
    p, to = lamp; WARM.append(light('SPOT', p, 58, (1, .6, .27), .017, to, spot_size=2.5, spot_blend=.55)); WARM.append(light('POINT', p, 1.1, (1, .6, .27), .02))
    WARM.append(light('AREA', (-2.2, 1.5, 1.9), 26, (1, .6, .3), .1, (0, .25, 0), shape='RECTANGLE', size=1.2, size_y=1.4)); WARM.append(light('AREA', (2.4, 1.7, -1.4), 16, (1, .55, .24), .1, (0, .2, 0), shape='RECTANGLE', size=.6, size_y=.9))


GLOW = []


def state(which):
    a, b = which in ('storm', 'all'), which in ('lamps', 'all')
    for o in COLD: o.hide_render = not a
    for o in WARM: o.hide_render = not b
    for o in GLOW: o.hide_render = not b
    hall_world(1. if a else 0, 1. if b else 0)
    emit('lamp', (1, .62, .3), 26 if b else 0); emit('screen', (1, 1, 1), 1.25 if b else 0); emit('led', (.15, 1, .35), 5 if b else 0); emit('amber', (1, .5, .08), 4 if b else 0)


CR = Vector((0, .27, 0))
VIEWS = {  # position, target, vertical fov, frame centre
    'front': ((-.32, .47, 1.55), (0, .245, .05), 28, (.62, .5)), 'near': ((-.10, .39, .88), (0, .32, .05), 28, (.62, .5)), 'back': ((-.75, .62, -1.35), (0, .24, 0), 30, (.55, .5)), 'side': ((-1.5, .5, .35), (0, .24, 0), 28, (.55, .5)), 'right': ((1.05, .52, 1.1), (.08, .22, .08), 28, (.5, .5)),
    'keys': ((.28, .34, .82), (-.02, .04, .3), 30, (.5, .5)), 'left': ((-.95, .42, .95), (-.3, .1, .1), 28, (.5, .5)), 'still': ((-.42, .44, 1.62), (0, .235, .05), 27, (.67, .5)), 'tall': ((-.34, .5, 1.95), (0, .20, .08), 40, (.5, .36)), 'chin': ((.05, .25, .52), (.06, .2, .1), 30, (.5, .5)), 'rear': ((.35, .5, -1.0), (0, .22, -.2), 30, (.5, .5)),
}


def weighted():
    """Flat faces stay flat next to their rounded edges."""
    for (g, mat), o in kit.OBJ.items():
        if mat == 'top': next(n for n in o.active_material.node_tree.nodes if n.type == 'NORMAL_MAP').inputs['Strength'].default_value = .3
        if g != 'light' and mat not in ('sheet', 'flag', 'banner', 'paper'): w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60


def screen_image():
    f = f'{kit.CACHE}/terminal-screen.png'
    if os.path.exists(f): kit.SCREEN_IMAGE = f


def build():
    kit.reset(); screen_image(); surface(); computer(T()); lamp = props(); kit.assemble(); weighted(); lights(lamp)
    s = Vector(NODES['screen']); GLOW.append(light('AREA', tuple(s + Vector((0, 0, .03))), .55, (.62, .74, 1), .1, tuple(s + Vector((0, -.02, 1))), shape='RECTANGLE', size=.3, size_y=.22)); GLOW[0].visible_camera = False


def hall(w, spp):
    """What surrounds the desk, rendered from the desk in all directions and thrown out of focus."""
    kit.reset(); station.shell(); station.ruins(); station.centre(); NODES['terminal'] = [-1.13, 1.45, -3.2]; station.clutter(); kit.assemble(); station.lights(); sc = kit.cycles(spp)
    cam = bpy.data.cameras.new('p'); o = bpy.data.objects.new('p', cam); bpy.context.collection.objects.link(o); sc.camera = o; cam.type = 'PANO'; cam.panorama_type = 'EQUIRECTANGULAR'; o.location = V(-1.0, 2.55, -2.9); o.rotation_euler = (PI / 2, 0, -PI / 2)
    sc.render.resolution_x, sc.render.resolution_y = w, w // 2; sc.view_settings.view_transform = 'Raw' if False else 'Standard'; sc.render.image_settings.file_format = 'OPEN_EXR'; out = {}
    for st in kit.STATES:
        station.state(st); f = f'{kit.CACHE}/terminal-hall-{st}.exr'; sc.render.filepath = f; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; a = np.empty(w * (w // 2) * 4, np.float32); im.pixels.foreach_get(a); out[st] = a.reshape(w // 2, w, 4)[::-1, :, :3].copy()
    np.savez_compressed(f'{kit.CACHE}/terminal-hall-sharp.npz', **out); blur()


HALL = (3072, .36)  # width of the web picture, and how much of the sphere it keeps (centred on the horizon)


def blur(deg=1.05, down=9):
    """Round aperture, in linear light: the wall lamps open into discs. The horizon goes `down` degrees, so that the statue shows behind the monitor."""
    from PIL import Image
    d = np.load(f'{kit.CACHE}/terminal-hall-sharp.npz'); out, top = {}, {}
    for st in d.files:
        a = np.minimum(d[st].astype(np.float32), 30); w = HALL[0]; h = w // 2
        a = np.stack([np.asarray(Image.fromarray(a[..., c]).resize((w, h), Image.BILINEAR)) for c in range(3)], -1).astype(np.float64); r = deg / 360 * w; yy, xx = np.mgrid[0:h, 0:w]; yy = np.minimum(yy, h - yy); xx = np.minimum(xx, w - xx); q = np.hypot(xx, yy); k = np.clip(r + .5 - q, 0, 1) * (.75 + .5 * (q / r) ** 4); k /= k.sum(); F = np.fft.rfft2(k)
        b = np.stack([np.fft.irfft2(np.fft.rfft2(a[..., c]) * F, a.shape[:2]) for c in range(3)], -1); b = np.maximum(b, 0); n = round(down / 180 * h); b = np.concatenate([np.repeat(b[:1], n, 0), b[:-n]])
        out[st] = np.stack([np.asarray(Image.fromarray(b[..., c].astype(np.float32)).resize((w // 2, h // 2), Image.BOX)) for c in range(3)], -1); top[st] = float(np.percentile(b, 99.93)); c0 = round(h * (.5 - HALL[1] / 2))
        Image.fromarray((np.sqrt(np.clip(b[c0:h - c0] / top[st], 0, 1)) * 255 + .5).astype('uint8')).save(f'{kit.OUT}/terminal-hall-{st}.webp', quality=78, method=6)
    np.savez_compressed(f'{kit.CACHE}/terminal-hall.npz', **out); print('hall', top)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'pack': kit.pack('terminal', clean=True)
    elif a[0] == 'tex': textures()
    elif a[0] == 'hall': hall(int(a[1]), int(a[2]))
    elif a[0] == 'blur': blur(float(a[1]))
    elif a[0] == 'desk':
        screen_image(); station.crt = lambda m: computer(m) or NODES.__setitem__('terminal', list(m @ Vector((0, .355, .17)))); station.build(); weighted(); station.state('all')
        kit.photo(a[1], int(a[2]), int(a[3]), int(a[4]), station.VIEWS['desk'])
    else:
        build()
        if a[0] == 'photo': state(a[5] if len(a) > 5 else 'all'); kit.photo(a[1], int(a[2]), int(a[3]), int(a[4]), VIEWS[a[6] if len(a) > 6 else 'front'])
        else: kit.bake('terminal', state, int(a[1]), int(a[2]), clamp=1.5)
