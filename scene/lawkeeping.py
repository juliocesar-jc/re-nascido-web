"""What is left of the last stand in the hall: doors boarded up from inside, the reception hatch with its steel shutter forced
half open, police trestles with barrier tape, cones, a riot shield and what was dropped on the floor.

  python lawkeeping.py tex      paints textures/lawdeco-* and public/scene/lawdeco-*: one atlas for everything that is printed or worn here

Pieces take a matrix (kit.T), stand on y 0 and face +z. place() puts them in the hall.
"""
import math
import random
import sys

import kit
from kit import PARTS, Matrix, T, Vector, box, lathe, np, part, quad, tube

import station

PI, DECO, WOOD = math.pi, 'lawdeco', 'mahogany'

# ---------------------------------------------------------------- the atlas: x, y, w, h in pixels of a 1024 drawing, from the top left
RECT = {
    'slats': (0, 0, 1024, 270), 'hood': (0, 272, 1024, 80), **{f'plank{i}': (0, 356 + 52 * i, 512, 50) for i in range(6)},
    'board0': (516, 356, 508, 76), 'board1': (516, 434, 508, 76), 'bar': (516, 512, 508, 50), 'tape': (516, 566, 508, 50), 'plain': (516, 618, 508, 50),
    'shield': (0, 672, 200, 352), **{f'drawer{i}': (204, 672 + 88 * i, 150, 88) for i in range(4)}, 'bag': (358, 672, 216, 216), 'sign': (358, 892, 216, 132),
    'cone': (578, 672, 446, 110), 'cabinet': (578, 786, 108, 238), 'steel': (690, 786, 108, 238), 'amber': (802, 786, 108, 238), 'keypad': (914, 786, 110, 150), 'lens': (914, 940, 50, 50), 'radio': (968, 940, 56, 84),
}


def at(name, u, v):
    """u, v from 0 to 1 inside a rectangle of the atlas, v up -> texture coordinates. Half a pixel stays out at each side."""
    x, y, w, h = RECT[name]; return (x + .5 + min(1, max(0, u)) * (w - 1)) / 1024, 1 - (y + .5 + (1 - min(1, max(0, v))) * (h - 1)) / 1024


def tex():
    from PIL import Image, ImageDraw, ImageFont
    import paint
    from paint import rgb, smooth
    n = 2048; K = n // 1024; c = paint.Canvas(n); level = lambda a: np.clip((a - a.mean()) / a.std() * .2 + .5, 0, 1)
    big, mid, fine = level(c.fbm(7, 1, 6)), level(c.fbm(30, 2, 5)), level(c.fbm(130, 3, 4))
    C, Ro, H = np.zeros((n, n, 3)) + .2, np.zeros((n, n)) + .7, np.zeros((n, n)) + .5

    def area(name):
        x, y, w, h = RECT[name]; yy, xx = (np.mgrid[0:h * K, 0:w * K] + .5) / K; return np.s_[y * K:(y + h) * K, x * K:(x + w) * K], xx, yy, w, h

    def near(name, mw, mh):
        """The three noises at the scale of a surface of mw x mh metres (400 pixels a metre), for the rectangles that do not have its proportions."""
        x, y, w, h = RECT[name]; g = np.ix_((y * K + np.arange(h * K) * mh * 400 / h).astype(int) % n, (x * K + np.arange(w * K) * mw * 400 / w).astype(int) % n); return big[g], mid[g], fine[g]

    def mix(a, b, t): t = np.asarray(t)[..., None]; return a * (1 - t) + b * t

    def streaks(w, h, fx, fy, seed, octaves=4):
        """Noise with its own scale along each side, for wood grain, drips and brushed metal."""
        g = [np.random.default_rng(seed + k).random((int(fy * 2 ** k) + 2, int(fx * 2 ** k) + 2)).astype('f4') for k in range(octaves)]
        return level(sum(np.asarray(Image.fromarray(q).resize((w * K, h * K), Image.BICUBIC)) * .5 ** k for k, q in enumerate(g)))

    def ink(name, draw):
        """Mask of a drawing made with PIL, in the pixels of the rectangle."""
        _, _, w, h = RECT[name]; S = 3 * K; im = Image.new('L', (w * S, h * S)); draw(ImageDraw.Draw(im), S); return np.clip(np.asarray(im.resize((w * K, h * K), Image.LANCZOS)) / 255., 0, 1)

    def words(d, S, s, size, x, y, fill=255, weight=800):
        f = ImageFont.truetype(f'{kit.HERE}/fonts/SairaSemiCondensed.ttf', int(size * S))
        try: f.set_variation_by_axes([weight])
        except OSError: pass
        d.text((x * S, y * S), s, fill, f, 'mm')

    def border(xx, yy, w, h): return np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy))

    def worn(s, col, e, chip=.5, rust=.5, bare='#8E9494', rough=.5, under=('#2E1A10', '#6A3B1E'), rim='#8A5A3C', noise=None):
        """Old paint: grime, then chips that show what is under it (rust, with spots of bare metal). e = distance to the nearest edge, in pixels."""
        a, b, f = noise or (big[s], mid[s], fine[s]); q = .55 * b + .3 * f + .15 * a + .17 * np.exp(-e / 5); t = .8 - .17 * chip
        halo, chips = smooth(t - .07, t, q), smooth(t, t + .02, q)
        p = col * (.88 + .24 * f[..., None]); p = p * (1 - .42 * smooth(.42, .85, a)[..., None]) * (1 - .25 * np.exp(-e / 3)[..., None])
        p = mix(p, p * rgb(rim), halo * .8); p = mix(p, mix(rgb(under[0]), rgb(under[1]), smooth(.25, .75, f)), chips); p = mix(p, rgb(bare) * (.5 + .5 * f[..., None]), smooth(t + .03, t + .05, q) * smooth(.5 + .3 * rust, .56 + .3 * rust, .5 * f + .5 * np.roll(b, 37, 1)))
        C[s], Ro[s], H[s] = p, rough + .25 * smooth(.45, .8, a) + .25 * chips, .6 - .3 * chips + .02 * f

    def scratch(name, lines, width, seed):
        """Long marks: a bright core and a dark lip."""
        r = random.Random(seed)
        def go(w):
            def draw(d, S):
                for x0, y0, x1, y1 in lines:
                    p = [(x0 + (x1 - x0) * k / 9 + r.uniform(-.7, .7), y0 + (y1 - y0) * k / 9 + r.uniform(-.5, .5)) for k in range(10)]
                    for k in range(9): d.line([p[k][0] * S, p[k][1] * S, p[k + 1][0] * S, p[k + 1][1] * S], fill=255, width=max(1, int(w * S * math.sin(PI * (k + 1.2) / 11.4))))
            return ink(name, draw)
        s = area(name)[0]; lip, core = go(width * 2.1), go(width)
        C[s] = mix(C[s] * (1 - .55 * lip[..., None]), rgb('#A3A8A6') * (.7 + .5 * fine[s][..., None]), core * .9); H[s] = H[s] - .35 * lip + .1 * core; Ro[s] = Ro[s] * (1 - .4 * core)

    def shots(name, spots):
        s, xx, yy, w, h = area(name)
        for x, y, q in spots:
            d = np.hypot(xx - x, yy - y) / q; d = d * (1 + .25 * (fine[s] - .5))
            C[s] = mix(C[s], rgb('#9BA09D'), smooth(2.3, 1.6, d) * .85); C[s] = mix(C[s], rgb('#050505'), smooth(1.15, .9, d)); H[s] = H[s] - .5 * smooth(2.4, .8, d); Ro[s] = Ro[s] + .2 * smooth(1.2, .9, d)

    # ---- the shutter: nine slats of old police blue, rust in the joints, numbers, claw marks
    s, xx, yy, w, h = area('slats'); t = yy / h * 9 % 1; worn(s, rgb('#5B7078'), np.minimum(t, 1 - t) * 30 * 1.6, .62, .35)
    drip = streaks(w, h, 260, 2, 40); low = np.exp(-(1 - t) / .16); joint = smooth(0, .1, t) * smooth(1, .9, t)
    num = ink('slats', lambda d, S: words(d, S, '07', 190, 826, 132)); C[s] = mix(C[s], rgb('#B9BDB2') * (.8 + .3 * fine[s][..., None]), num * smooth(.66, .5, .6 * mid[s] + .4 * fine[s]) * .8)
    C[s] = mix(C[s], rgb('#4A2C1A'), smooth(.5, .95, drip * .75 + .4 * low + .25 * (big[s] - .5)) * .6); C[s] *= (.5 + .5 * joint)[..., None] * (.86 + .24 * np.sin(PI * np.clip(t * 1.1, 0, 1)))[..., None]
    H[s] = H[s] * .5 + .25 * joint; Ro[s] = Ro[s] + .1 * low
    scratch('slats', [(210 + i * 17, 96 + i * 6, 300 + i * 15, 236 + i * 3) for i in range(4)] + [(560 + i * 14, 150 + i * 5, 508 + i * 15, 262) for i in range(3)], 3.2, 1)
    scratch('slats', [(random.Random(i).uniform(0, 1000), random.Random(i + 50).uniform(0, 260), random.Random(i).uniform(0, 1000) + 40, random.Random(i + 50).uniform(0, 260) + 9) for i in range(34)], .7, 2); shots('slats', [(402, 118, 4), (436, 168, 4), (466, 92, 3.6), (690, 206, 4)])

    s, xx, yy, w, h = area('hood'); worn(s, rgb('#53676F'), np.min([np.abs(yy - q) for q in (8, 25, 52, 70)], 0) * 2, .55, .4, noise=near('hood', 2.74, .55))
    C[s] = mix(C[s], rgb('#4A2C1A'), smooth(.62, 1, streaks(w, h, 200, 2, 60)) * .45); scratch('hood', [(320, 34, 420, 52), (330, 40, 436, 60), (700, 30, 760, 34)], 1.6, 6)

    # ---- raw planks: rings that bend around the knots, nails that bleed rust, pale broken ends
    tones = (('#A98F6B', '#7F6648'), ('#8F8068', '#64574A'), ('#827A6C', '#59524A'), ('#B09B78', '#8A7152'), ('#7B6148', '#523B27'), ('#9A9284', '#6D655A'))
    for i, (a, b) in enumerate(tones):
        s, xx, yy, w, h = area(f'plank{i}'); r = random.Random(i + 4); v = yy / h; bend, knots = v + .16 * (streaks(w, h, 2.4, 1, 70 + i, 2) - .5) + .03 * (streaks(w, h, 40, 3, 80 + i) - .5), 0
        for _ in range((1, 2, 1, 2, 0, 1)[i]):
            kx, ky, kr = r.uniform(70, w - 70), r.uniform(.15, .85), r.uniform(.55, 1); d = np.hypot((xx - kx) / 34, (v - ky) / .3); bend = bend + (v - ky) * .9 * np.exp(-d * d); knots = np.maximum(knots, smooth(.34, .16, np.hypot((xx - kx) / 24, (v - ky) / .46) / kr + .12 * (fine[s] - .5)))
        ring = .5 + .5 * np.sin(bend * 2 * PI * r.uniform(7, 11)); fib = streaks(w, h, 14, 90, 90 + i, 3)
        p = mix(rgb(a), rgb(b), np.clip(.34 * ring ** 3 + .75 * (fib - .25), 0, 1)); p = mix(p, rgb('#3A2818') * (.7 + .6 * ring[..., None]), knots * .8)
        crack = smooth(.86, .97, streaks(w, h, 5, 34, 120 + i, 2)); damp = smooth(.42, .9, .5 * streaks(w, h, 3, 2, 160 + i, 5) + .3 * big[s] + .2 * fib)
        p = mix(p, rgb('#77746B') * (.72 + .5 * fib[..., None]), smooth(.3, .8, streaks(w, h, 4, 5, 140 + i, 4)) * .55); p = p * (1 - .6 * crack[..., None]) * (1 - .6 * damp[..., None]) * (.86 + .28 * fine[s][..., None])  # sun and rain on old boards
        if i in (1, 5):  # boards of an old door: paint that flakes along the grain
            coat = smooth(.46, .52, .42 * mid[s] + .3 * fib + .35 * streaks(w, h, 9, 12, 180 + i, 3) + (.03 if i == 5 else -.1)); p = mix(p, rgb('#A9ABA0' if i == 5 else '#4F6A66') * (.78 + .3 * fine[s][..., None]) * (1 - .35 * damp[..., None]), coat * .92); fib = fib * (1 - .6 * coat)
        end = np.minimum(xx, w - xx); p = mix(p, rgb(a) * 1.18, smooth(9, 2, end + 6 * (fib - .5)) * .7); e = np.minimum(yy, h - yy); p = p * (1 - .4 * np.exp(-e / 2.2))[..., None]
        for nx in (22, w - 22):
            for ny in (.27, .73): d = np.hypot((xx - nx) / 2.2, (yy - ny * h)); p = mix(p, rgb('#3B1C0D'), smooth(9, 1, d + 3 * (fine[s] - .5)) * .75)
        C[s], Ro[s], H[s] = p, .78 + .12 * fib, .5 + .07 * (fib - .5) - .2 * crack - .03 * ring - .2 * np.exp(-e / 1.5)

    # ---- trestle boards, hazard bar and tapes
    def stripes(name, a, b, pitch, wide=.5, keep=None):
        s, xx, yy, w, h = area(name); q = ((xx + yy) / pitch) % 1; m = smooth(0, 1.3 / pitch, q) * smooth(wide + 1.3 / pitch, wide, q)
        return s, mix(rgb(a), rgb(b), m if keep is None else m * keep(xx))
    for i, name in enumerate(('board0', 'board1')):
        s, xx, yy, w, h = area(name); _, p = stripes(name, '#D0CEC2', '#1D4A8C', 74, .5, None if i else lambda x: np.abs(x - 254) > 150)
        if not i: p = mix(p, rgb('#1D4A8C'), ink(name, lambda d, S: words(d, S, 'RE:NASCIDO', 54, 254, 37)))
        else: p = mix(p, rgb('#D0CEC2'), ink(name, lambda d, S: d.rectangle((212 * S, 12 * S, 296 * S, 64 * S), 255))); p = mix(p, rgb('#1B2A3C'), ink(name, lambda d, S: words(d, S, '13', 50, 254, 37)))
        worn(s, p, border(xx, yy, w, h), .62, 1, rough=.46, under=('#4A3522', '#8A6A45'), rim='#9A8468'); C[s] = mix(C[s], C[s] * rgb('#7C6A50'), smooth(.4, .95, big[s] * .6 + .5 * yy / h) * .8); scratch(name, [(60 + 90 * k, 8 + 9 * k, 100 + 92 * k, 30 + 7 * k) for k in range(5)], .9, 20 + i)
    s, xx, yy, w, h = area('bar'); _, p = stripes('bar', '#D79A1E', '#17181A', 60); worn(s, p, border(xx, yy, w, h), .8, .4); scratch('bar', [(30 + 61 * k, 10 + (k * 17) % 22, 74 + 60 * k, 16 + (k * 13) % 26) for k in range(8)], 1.1, 9)
    for name in ('tape', 'plain'):
        s, xx, yy, w, h = area(name); _, p = stripes(name, '#E0A722', '#141414', 40, .5, (lambda x: np.abs(x - 254) > 168) if name == 'tape' else None)
        if name == 'tape': p = mix(p, rgb('#141414'), ink(name, lambda d, S: (words(d, S, 'RE:NASCIDO', 38, 254, 24), d.line((90 * S, 24 * S, 112 * S, 24 * S), 0))))
        crease = streaks(w, h, 70, 1, 150 + len(name), 3); C[s] = p * (.68 + .5 * crease)[..., None] * (1 - .4 * smooth(.45, .9, mid[s])[..., None]); Ro[s] = .34 + .2 * mid[s]; H[s] = crease

    # ---- riot shield
    s, xx, yy, w, h = area('shield'); worn(s, rgb('#3B434B'), border(xx, yy, w, h), .3, 1, rough=.42, under=('#15181A', '#2A2E30'), rim='#8A8A8A')
    band = smooth(206, 208, yy) * smooth(262, 260, yy); p = mix(rgb('#DAD9CF'), rgb('#1C2126'), ink('shield', lambda d, S: words(d, S, 'RE:NASCIDO', 31, 100, 234))); keep = smooth(.68, .6, .5 * mid[s] + .5 * fine[s]); C[s] = mix(C[s], p * (.7 + .3 * big[s][..., None]), band * keep); C[s] = mix(C[s], rgb('#1D4A8C') * .8, (smooth(200, 201, yy) * smooth(206, 205, yy) + smooth(262, 263, yy) * smooth(268, 267, yy)) * keep)
    pane = smooth(22, 24, xx) * smooth(178, 176, xx) * smooth(48, 50, yy) * smooth(112, 110, yy); C[s] = mix(C[s], mix(rgb('#20302F'), rgb('#4C625C'), smooth(110, 50, yy + .25 * xx)), pane); Ro[s] = Ro[s] * (1 - pane) + .12 * pane; star = random.Random(8)
    def crack(d, S):  # what a bullet did to the pane: spokes that wander, and rings of splinters between them
        P = lambda a, k: ((132 + k * math.cos(a)) * S, (78 + k * math.sin(a)) * S); spokes = [(a + star.uniform(-.14, .14), star.uniform(13, 46)) for a in np.linspace(0, 5.8, 13)]
        for a, L in spokes: q = [P(a + star.uniform(-.09, .09), L * k / 5) for k in range(6)]; d.line(q, 255, S // 2 + 1); d.line(q[:3], 255, S)
        for k in (4.5, 9, 15):
            for (a, L), (b, M) in zip(spokes, spokes[1:] + [(spokes[0][0] + 2 * PI, spokes[0][1])]):
                if min(L, M) > k and star.random() < .75: d.line((P(a, k * star.uniform(.9, 1.1)), P(b, k * star.uniform(.9, 1.1))), 255, S // 2 + 1)
    web = ink('shield', crack); shine = smooth(.1, 0, np.abs((xx * .9 + yy) / 90 % 1 - .3)) * .3 + smooth(.03, 0, np.abs((xx * .9 + yy) / 90 % 1 - .55)) * .2; C[s] = mix(C[s], rgb('#7E9790'), pane * shine); C[s] = mix(C[s], rgb('#B9C6C2'), pane * np.maximum(web * .85, smooth(4.5, 1.5, np.hypot(xx - 132, yy - 78)) * .9)); C[s] *= (1 - .5 * pane * smooth(.5, .9, mid[s]))[..., None]
    scratch('shield', [(30 + i * 13, 150 + i * 5, 88 + i * 12, 200 + i * 3) for i in range(4)] + [(120, 290, 180, 332), (20, 300, 60, 292), (90, 14, 150, 30)], 1.8, 12); shots('shield', [(60, 296, 3.4), (142, 178, 3.4), (104, 318, 3.2)])

    # ---- filing cabinet: four drawers with their cards
    for i in range(4):
        s, xx, yy, w, h = area(f'drawer{i}'); worn(s, rgb('#7C8276'), border(xx, yy, w, h), .55, .6); m = ink(f'drawer{i}', lambda d, S: d.rectangle((50 * S, 14 * S, 100 * S, 36 * S), 255)); C[s] = mix(C[s], rgb('#B9B29A') * (.8 + .3 * mid[s][..., None]), m)
        C[s] = mix(C[s], rgb('#26241F'), ink(f'drawer{i}', lambda d, S: (words(d, S, f'{i + 3}{i * 7 % 10}', 17, 75, 24)))); C[s] = mix(C[s], rgb('#4A2C1A'), smooth(.6, 1, streaks(w, h, 40, 2, 170 + i)) * .5); Ro[s] = Ro[s] + .3 * m

    # ---- sandbag, cone, keypad, plates
    s, xx, yy, w, h = area('bag'); a, b, f = near('bag', .56, .8); end = np.minimum(xx, w - xx); weave = np.sin(xx * PI / 2) * np.sin(yy * PI / 2); pucker = streaks(w, h, 3, 24, 240, 3) - .5
    p = mix(rgb('#6A5C42'), rgb('#A39270'), np.clip(.55 * b + .35 * f + .1 * weave + .5 * pucker * np.exp(-end / 34), 0, 1)); p = mix(p, rgb('#2B2A25'), ink('bag', lambda d, S: words(d, S, '13', 74, 108, 122)) * smooth(.66, .5, .6 * b + .4 * f) * .8)
    p = p * (1 - .55 * smooth(.45, .9, a)[..., None]) * (1 - .45 * smooth(70, 100, np.abs(yy - 108)))[..., None]  # it lay on a wet floor
    seam = ink('bag', lambda d, S: [d.line((x * S, y * S, (x + 4) * S, (y + 5) * S), 255, S) for x in (7, 204) for y in range(3, 212, 8)]); C[s] = mix(p, rgb('#B9AE8C'), seam * .8); Ro[s] = .95; H[s] = .5 + .02 * weave + .1 * (b - .5) + .5 * pucker * np.exp(-end / 30) + .08 * seam
    s, xx, yy, w, h = area('cone'); a, b, f = near('cone', .88, .71); v = 1 - yy / h; bands = smooth(.33, .335, v) * smooth(.52, .515, v) + smooth(.63, .635, v) * smooth(.76, .755, v); p = mix(rgb('#CE4F1B') * (.82 + .3 * f[..., None]), rgb('#CFCFC6') * (.78 + .25 * b[..., None]), bands)
    rub = streaks(w, h, 5, 26, 230, 3); dirt = np.clip(smooth(.4, .9, a * .5 + b * .3 + .55 * np.exp(-v / .14)) + .75 * smooth(.62, .72, .6 * b + .4 * f) + .8 * smooth(.74, .9, rub), 0, 1); C[s] = mix(p, rgb('#2A2420'), dirt * .7); Ro[s] = .45 + .35 * dirt; H[s] = .5 + .05 * f + .06 * bands
    s, xx, yy, w, h = area('keypad'); worn(s, rgb('#8D9392'), border(xx, yy, w, h), .4, .4)
    def pad(d, S):
        for k in range(12): x, y = 25 + k % 3 * 30, 46 + k // 3 * 25; d.rounded_rectangle(((x - 11) * S, (y - 9) * S, (x + 11) * S, (y + 9) * S), 3 * S, 255)
    keys = ink('keypad', pad); C[s] = mix(C[s], rgb('#191B1C') * (1 + .5 * fine[s][..., None]), keys); H[s] = H[s] * .6 + .4 * keys; signs = ink('keypad', lambda d, S: [words(d, S, '123456789<0>'[k], 17, 25 + k % 3 * 30, 46 + k // 3 * 25 - .5) for k in range(12)]); C[s] = mix(C[s], rgb('#C4C6BC'), signs * smooth(.8, .6, mid[s]))
    C[s] = mix(C[s], rgb('#0C0D0D'), ink('keypad', lambda d, S: d.rounded_rectangle((14 * S, 9 * S, 64 * S, 27 * S), 3 * S, 255))); led = np.hypot(xx - 85, yy - 18); C[s] = mix(C[s], rgb('#5A0D08'), smooth(10, 8, led)); C[s] = mix(C[s], rgb('#FF4A2A'), smooth(7, 2, led))
    s, xx, yy, w, h = area('sign'); p = np.zeros((h * K, w * K, 3)) + rgb('#C6C4B6'); red, black = rgb('#9E1C18'), rgb('#16181A')
    ring = np.hypot(xx - 62, yy - 66); p = mix(p, black, ink('sign', lambda d, S: (d.rounded_rectangle((44 * S, 60 * S, 80 * S, 98 * S), 9 * S, 255), [d.rounded_rectangle((x * S, y * S, (x + 7) * S, 80 * S), int(3.4 * S), 255) for x, y in ((44, 42), (53, 34), (62, 32), (71, 38))], d.line((82 * S, 88 * S, 92 * S, 64 * S), 255, 8 * S))))
    p = mix(p, red, np.clip(smooth(43, 44.5, ring) * smooth(55, 53.5, ring) + smooth(6, 4.5, np.abs((xx - 62) - (yy - 66)) / 1.41) * smooth(47, 45, ring), 0, 1)); p = mix(p, black, ink('sign', lambda d, S: words(d, S, '02', 78, 166, 62))); p = mix(p, red, smooth(120, 121, yy)); worn(s, p, border(xx, yy, w, h), .5, .8, rough=.3)
    s, xx, yy, w, h = area('lens'); d = np.hypot(xx - 25, yy - 25) / 25; ring = .5 + .5 * np.cos(d * 9 * PI); cells = .5 + .5 * np.sin(xx * 1.5) * np.sin(yy * 1.5) * smooth(.7, .6, d)  # moulded amber: rings around a field of little prisms
    p = mix(rgb('#6E3505'), rgb('#EFA028'), np.clip(.5 * ring + .35 * cells + .3 * (1 - d), 0, 1)); C[s] = mix(p, rgb('#241A10'), np.clip(smooth(.45, .85, .5 * mid[s] + .5 * fine[s]) + smooth(.86, 1, d), 0, 1) * .6); Ro[s] = .22 + .4 * smooth(.5, .8, mid[s]); H[s] = .4 * ring + .25 * cells
    s, xx, yy, w, h = area('cabinet'); worn(s, rgb('#7C8276'), border(xx, yy, w, h), .5, .6)
    s, xx, yy, w, h = area('amber'); worn(s, rgb('#C98A1C'), border(xx, yy, w, h), .75, .5)
    s, xx, yy, w, h = area('steel'); brush = streaks(w, h, 40, 5, 200); worn(s, rgb('#82898A') * (.75 + .4 * brush[..., None]), border(xx, yy, w, h), .5, .7, rough=.42); C[s] = mix(C[s], rgb('#4A2C1A'), smooth(.7, 1, streaks(w, h, 26, 2, 210)) * .5)
    s, xx, yy, w, h = area('radio'); worn(s, rgb('#1A1C1E'), border(xx, yy, w, h) * 3, .1, 1, under=('#3A3E40', '#6A6E6E'), rim='#8A8A8A'); C[s] = mix(C[s], rgb('#050505'), ((yy > 40) & (yy < 74) & (yy % 5 < 2.2) & (xx > 9) & (xx < 47)) * 1.); C[s] = mix(C[s], rgb('#47524A'), ((yy > 9) & (yy < 24) & (xx > 9) & (xx < 36)) * 1.); C[s] = mix(C[s], rgb('#B4631C'), smooth(4, 3, np.hypot(xx - 44, yy - 16)))
    paint.save(DECO, C, Ro, H, 3, 1024, 88)


def prism(g, mat, poly, a, b, axis='z', m=None):
    """kit.prism, with its two ends turned the way of its sides: an end that looks inwards is a hole in the browser."""
    kit.prism(g, mat, poly, a, b, axis, m); f = part(g, mat).f; k = len(f) - len(poly) - 2; edges = lambda q: set(zip(q, q[1:] + q[:1]))
    if edges(f[k]) & edges(f[k + 2]): f[k:k + 2] = [q[::-1] for q in f[k:k + 2]]


# ---------------------------------------------------------------- builders that carry the atlas
def skin(name, make, m=None, whole=False, seed=0):
    """Dress the solid that make(group, material) builds: every face is projected along its own axis onto the rectangle `name`.
    whole: the face that looks at +z shows the entire rectangle. Otherwise it is a swatch, .9 m along its height, and the long side of the solid follows it."""
    make('-', name); p = PARTS.pop(('-', name)); P = np.array(p.v); lo, d = P.min(0), np.maximum(np.ptp(P, 0), 1e-6); r = random.Random(seed + len(P)); long = int(np.argmax(d)); v, f, uv = [], [], []
    for q in p.f:
        nn = sum((Vector(P[q[k]]).cross(Vector(P[q[(k + 1) % len(q)]])) for k in range(len(q))), Vector()); ax = max(range(3), key=lambda i: abs(nn[i])); i, j = ((2, 1), (0, 2), (0, 1))[ax]; t = (P[q] - lo) / d
        if whole: st = [(a[0] if ax else .015 + .03 * a[2], a[1] if ax != 1 else .97 - .04 * a[2]) for a in t]
        else:
            if i == long: i, j = j, i
            k = 1 / max(1, d[j] / .9, d[i] / .4); du, dv = d[i] / .4 * k, d[j] / .9 * k; ou, ov = r.random() * (1 - du), r.random() * (1 - dv); st = [(ou + a[i] * du, ov + a[j] * dv) for a in t]
        f.append(tuple(range(len(v), len(v) + len(q)))); v += [tuple(P[k]) for k in q]; uv += [at(name, *s) for s in st]
    part('obj', DECO).add(v, f, m, uv)


def surface(name, rows, st, m=None, solid=True):
    """Skin over rows of points. st(j, i) gives the place in the rectangle. solid: turn it outwards, otherwise it faces the way the rows go (x, then up, looks at +z)."""
    n = len(rows[0]); v = [p for q in rows for p in q]; f = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n - 1)]
    part('obj', DECO).add(v, kit.outward(v, f) if solid else f, m, [at(name, *st(j, i)) for j in range(len(rows)) for i in range(n)])


def along(a, b, up=(0, 1, 0)):
    """Matrix whose z runs from a to b, with y as near to `up` as it can be."""
    A, B = Vector(a), Vector(b); z = (B - A).normalized(); x = Vector(up).cross(z).normalized(); y = z.cross(x); return Matrix.Translation(A) @ Matrix((x, y, z)).transposed().to_4x4(), (B - A).length


def angle_iron(name, a, b, up, m, s=.04, t=.005):
    q, L = along(a, b, up); skin(name, lambda g, c: prism(g, c, [(0, 0), (s, 0), (s, t), (t, t), (t, s), (0, s)], 0, L), m @ q, seed=int(L * 1000))


def bolt(m, r=.009, h=.006, mat='steel', n=6):
    """Hexagonal head, out along z."""
    v = [(q * math.cos(a), q * math.sin(a), z) for q, z in ((r, 0), (r * .85, h)) for a in np.linspace(0, 2 * PI, n + 1)[:-1]]; part('obj', mat).add(v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))], m)


def nail(m, x, y, z, r=.0105):
    part('obj', 'steel').add([(x + r * math.cos(a), y + r * math.sin(a), z + .001) for a in np.linspace(0, 2 * PI, 6)[:-1]] + [(x, y, z + .005)], [(i, (i + 1) % 5, 5) for i in range(5)], m)


def plank(m, L, w, t, name, seed=0, jag=(.03, .03), split=0.0, bow=0.0, back=False, cuts=1):
    """Board along x, centred, from z 0 to z t: chamfered edges, ends broken in splinters of different length, and a crack that opens the right end.
    cuts = sections in the middle: the shadows of what lies over the board need them."""
    r = random.Random(seed); b = min(.006, t * .3); e = min(max(.14, max(jag) + .05), L * .45); c = 3
    ys = [-w / 2, -w / 2 + b, -w * r.uniform(.2, .34), w * r.uniform(-.1, .08)]; ys += ys[-1:] * bool(split) + [w * r.uniform(.18, .34), w / 2 - b, w / 2]; n = len(ys)
    cut = [[jag[s] * r.random() ** 1.4 for _ in range(n)] for s in (0, 1)]
    for k in cut: k[0], k[-1] = k[1] + .006, k[-2] + .006
    N = cuts + 4; U = lambda x: (x + L / 2) / e * .1 if x < -L / 2 + e else 1 - (L / 2 - x) / e * .1 if x > L / 2 - e else .1 + .8 * (x + L / 2 - e) / (L - 2 * e)
    v, uv = [], []
    for z in (0, 1):
        for j, y in enumerate(ys):
            for k, x in enumerate([-L / 2 + cut[0][j]] + [-L / 2 + e + (L - 2 * e) * i / (cuts + 1) for i in range(cuts + 2)] + [L / 2 - cut[1][j]]):
                gap = split * (.3 if k == N - 2 else k == N - 1) * (.5 if j > c else -.5); v.append((x, y + gap + bow * (1 - (2 * x / L) ** 2), 0 if not z else t - b * (j in (0, n - 1)))); uv.append(at(name, U(x), (y + w / 2) / w))
    if back: v += v[:n * N]; uv += [at(name, U(-x), (y + w / 2) / w) for x, y, _ in v[:n * N]]
    I = lambda z, j, k: (z * n + j) * N + k; f = []
    for k in range(N - 1):
        for j in range(n - 1):
            if split and j == c:
                if k > N - 4: f += [(I(1, j, k), I(1, j, k + 1), I(0, j, k + 1), I(0, j, k)), (I(0, j + 1, k), I(0, j + 1, k + 1), I(1, j + 1, k + 1), I(1, j + 1, k))]
                continue
            f.append((I(1, j, k), I(1, j, k + 1), I(1, j + 1, k + 1), I(1, j + 1, k)))
            if back: f.append((I(2, j + 1, k), I(2, j + 1, k + 1), I(2, j, k + 1), I(2, j, k)))
        f += [(I(0, 0, k), I(0, 0, k + 1), I(1, 0, k + 1), I(1, 0, k)), (I(1, n - 1, k), I(1, n - 1, k + 1), I(0, n - 1, k + 1), I(0, n - 1, k))]
    for j in range(n - 1):
        if not (split and j == c): f += [(I(0, j, 0), I(1, j, 0), I(1, j + 1, 0), I(0, j + 1, 0)), (I(0, j + 1, N - 1), I(1, j + 1, N - 1), I(1, j, N - 1), I(0, j, N - 1))]
    part('obj', DECO).add(v, f, m, uv)


def settle(build, m):
    """Build a piece that fell over, and let it down until it touches the floor."""
    n = {k: len(p.v) for k, p in PARTS.items()}; build(m); new = [(p, n.get(k, 0)) for k, p in PARTS.items()]; low = min(q[1] for p, a in new for q in p.v[a:])
    for p, a in new: p.v[a:] = [(x, y - low, z) for x, y, z in p.v[a:]]


# ---------------------------------------------------------------- doors closed with what was at hand
def cabinet(m, pulled=2):
    """Four-drawer filing cabinet, one drawer torn half out."""
    skin('cabinet', lambda g, c: box(g, c, -.23, .23, 0, 1.32, -.31, .31, None, .008), m)
    for i in range(4):
        q = m @ T(0, .035 + .317 * (3 - i), .31) @ (T(.01, .004, .2, ry=.05, rx=.05) if i == pulled else T())
        skin(f'drawer{i}', lambda g, c: box(g, c, -.214, .214, 0, .3, 0, .02, None, .006), q, True)
        for s in (-1, 1): box('obj', 'steel', s * .062, s * .05, .105, .125, .018, .046, q)
        box('obj', 'steel', -.066, .066, .1, .13, .042, .052, q, .003)
        if i != pulled: continue
        for s in (-1, 1): skin('cabinet', lambda g, c: box(g, c, s * .2, s * .206, .02, .24, -.42, 0), q)
        skin('cabinet', lambda g, c: box(g, c, -.2, .2, .012, .02, -.42, 0), q)
        for k in range(5): box('obj', ('folder', 'paper', 'folder', 'white', 'folder')[k], -.18, .18, .03, .25 + .02 * (k % 3), -.05 - k * .06, -.044 - k * .06, q @ T(rx=.12 * (k % 2)))


def bedframe(m, w=1.36, h=1.62):
    """Steel bed frame set on its end and bent by what pushed from the other side. Its foot is on y 0."""
    def at_(x, y): return (x + .04 * math.sin(y * 2.4), y, .11 * math.exp(-((x - .2) / .4) ** 2 - ((y - 1) / .42) ** 2) - .03 * math.sin(x * 3))
    def bar(a, b, r, n=6, segs=5, mat='beige'): tube('obj', mat, [at_(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)], r, segs, m)
    x = w / 2
    for a, b in (((-x, 0), (-x, h)), ((x, 0), (x, h)), ((-x, .06), (x, .06)), ((-x, h), (x, h))): bar(a, b, .019, 7, 6)
    for i in range(7): bar((-x + w * (i + 1) / 8, .06), (-x + w * (i + 1) / 8, h), .006, 5, 4, 'iron')
    for y in (.38, .7, 1.02, 1.34): bar((-x, y), (x, y), .006, 6, 4, 'iron')


def barricade(m, w=1.7, h=2.45, seed=1, behind=True, cuts=7):
    """Planks nailed across a doorway (the frame of station.door, whose face is at z .19). behind: a cabinet and a bed frame hold the opening from the other side."""
    r = random.Random(seed); t, z0, s = .026, .192, 1 if seed % 2 else -1; edge = w / 2 + .11
    def nailed(q, L, wd):
        for e in (-1, 1):
            for k in (-.25, .25): nail(q, e * (L / 2 - r.uniform(.06, .1)), wd * (k + r.uniform(-.06, .06)), t)
    rows = ((.13, 2.24, .17, .012, 1), (.385, 2.3, .19, .03, 2), (.575, 2.1, .14, -.02, 5), (.72, 2.26, .2, .025, 0), (.888, 2.16, .15, -.03, 4))
    for i, (y, L, wd, tilt, k) in enumerate(rows):
        q = m @ T(r.uniform(-.03, .03), y * h, z0, rz=s * tilt); plank(q, L, wd, t, f'plank{k}', seed * 10 + i, (.05, .05), .03 * (i in (1, 3)), r.uniform(-.008, .008), cuts=cuts); nailed(q, L, wd)
    for e, L in ((-1, .98), (1, .62)):  # the one that was broken from the other side
        q = m @ T(e * edge * 1.03, .255 * h, z0, rz=e * .1, ry=-e * .16) @ T(-e * L / 2 + e * .1); plank(q, L, .16, t, 'plank5', seed * 10 + 8 + e, (.03, .2) if e < 0 else (.2, .03))
        for d in (-.04, .04): nail(q, e * (L / 2 - .09), d, t)
    for i, (y, L, wd, tilt, k, z) in enumerate(((.5, 2.72, .16, .74, 3, 1), (.62, 2.5, .13, -.5, 4, 2))):
        q = m @ T(0, y * h, z0 + t * z + .001, rz=s * tilt); plank(q, L, wd, t, f'plank{k}', seed * 10 + 20 + i, (.06, .06), .024 * i, cuts=cuts); nailed(q, L, wd)
    L = 1.5; q = m @ T(-s * edge, .865 * h, z0 + t * 3 + .002, rz=-1.22 if s > 0 else -1.92) @ T(L / 2 - .09); plank(q, L, .12, t, 'plank1', seed + 40, (.02, .13), .02); nail(q, -L / 2 + .09, 0, t)  # held by one nail
    plank(m @ T(.12 * s, .002, .78, ry=.42 * s, rx=-PI / 2), 1.7, .15, t, 'plank3', seed + 41, (.03, .12), .03)
    for i, (x, L, k) in enumerate(((1.36, 2.05, 1), (1.52, 1.74, 0))): plank(m @ T(s * x, L / 2 - .015, .27 + .03 * i, rx=-.13, rz=PI / 2 + .04 - .07 * i), L, .15 + .03 * i, t, f'plank{k}', seed + 50 + i, (.0, .06), .02 * i)  # and two that nobody had time to use
    for i in range(7): L = r.uniform(.07, .2); part('obj', DECO).add([(-L, 0, 0), (0, 0, .012), (L, .004, 0), (0, 0, -.01), (.1 * L, .014, 0)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], m @ T(r.uniform(-1, 1), .001, r.uniform(.4, 1.1), r.uniform(0, 6)), [at('plank0', *p) for p in ((.0, .5), (.1, .3), (0, .5), (.1, .7), (.03, .5))])
    if behind:
        cabinet(m @ T(.68, .235, -.36, rz=PI / 2)); bedframe(m @ T(.02, .48, .02, rx=.05, rz=-.035))
        box('obj', WOOD, -.45, -.02, .47, .5, -.5, -.1, m @ T(rz=.03)); tube('obj', 'iron', [(.45, .47, -.3), (.62, 1.2, -.42), (.7, 1.9, -.5)], .02, 5, m)


# ---------------------------------------------------------------- the reception hatch and its shutter
def shutter(m, w=2.5, h=1.55, open=.5, seed=3):
    """Hatch in the wall (z 0 is the face of the wall, y 0 the counter): wooden frame, counter, a dark office behind, and a rolling shutter that was forced.
    The curtain is a real corrugated section: it leaves its right guide, bends where it was pulled, and its hazard bar hangs crooked."""
    x0, zc = w / 2, .098; D, W = 1.5, x0 + .7
    for a, b, c, d, mat, n in (((-W, -1, -D), (W, -1, -D), (W, h + .3, -D), (-W, h + .3, -D), 'plaster', 9), ((-W, h + .3, -D), (W, h + .3, -D), (W, h + .3, 0), (-W, h + .3, 0), 'plaster', 4), ((-W, -1, 0), (W, -1, 0), (W, -1, -D), (-W, -1, -D), 'tile', 4), ((-W, -1, 0), (-W, -1, -D), (-W, h + .3, -D), (-W, h + .3, 0), 'plaster', 4), ((W, -1, -D), (W, -1, 0), (W, h + .3, 0), (W, h + .3, -D), 'plaster', 4)): quad('obj', mat, a, b, c, d, n, 5, m)
    r = random.Random(seed)
    for y in (-.22, .16, .54):  # shelves with files, seen against the back wall
        box('obj', WOOD, -1.3, .75, y - .03, y, -D, -D + .3, m); x = -1.25
        while x < .7:
            k, t = r.uniform(.04, .09), r.uniform(.22, .3)
            if r.random() < .8:
                q = m @ T(x, y, -D + .02 + r.uniform(0, .03), rz=-.12 * (r.random() < .12)); box('obj', r.choice(('folder', 'leather', 'cardboard', 'beige', 'navy', 'black')), 0, k * .94, 0, t, 0, .22, q)
                if k > .055: quad('obj', 'paper', (k * .2, t * .5, .222), (k * .74, t * .5, .222), (k * .74, t * .78, .222), (k * .2, t * .78, .222), m=q)
            x += k
    # frame and counter
    for s in (-1, 1): box('obj', WOOD, s * x0, s * (x0 + .16), -.02, h + .17, -.3, .055, m, .012); box('obj', WOOD, s * (x0 + .15), s * (x0 + .2), -.02, h + .2, -.01, .03, m, .01)
    box('obj', WOOD, -x0 - .2, x0 + .2, h, h + .17, -.3, .054, m, .012)
    box('obj', WOOD, -x0 - .3, x0 + .3, -.07, 0, -.42, .36, m, .02); box('obj', WOOD, -x0 - .24, x0 + .24, -.15, -.07, -.01, .2, m, .014); box('obj', 'brass', -x0 - .28, x0 + .28, -.048, -.026, .355, .366, m, .004)
    scroll = [(0, 0), (.27, 0), (.275, -.05), (.24, -.075), (.19, -.085), (.15, -.12), (.13, -.18), (.12, -.25), (.085, -.31), (.04, -.33), (0, -.34)]
    for x in (-x0 - .02, 0, x0 + .02): prism('obj', WOOD, scroll, x - .045, x + .045, 'x', m @ T(0, -.15)); box('obj', WOOD, x - .06, x + .06, -.185, -.145, 0, .29, m, .008)
    # guides: steel channels, open towards the curtain
    for s in (-1, 1):
        q = m @ T(s * (x0 + .03), 0, .055); c = [(0, 0), (.075, 0), (.075, .08), (0, .08), (0, .072), (.066, .072), (.066, .009), (0, .009)]
        skin('steel', lambda g, k: prism(g, k, [(s * a, b) for a, b in c], 0, h + .06, 'y'), q, seed=s)
        for i in range(5): bolt(q @ T(s * .034, .1 + i * .34, .08))
    # housing: folded sheet, dented, on two end plates
    sec = [(0, -.03), (.215, -.03), (.225, -.02), (.3, .06), (.305, .075), (.305, .24), (.3, .255), (.225, .325), (.21, .33), (0, .33)]; X = np.linspace(-x0 - .12, x0 + .12, 19); L = (0, .12, .14, .34, .37, .67, .7, .89, .91, 1)  # the front gets most of the drawing
    dent = lambda x, y: .05 * math.exp(-((x - .42) / .22) ** 2 - ((y - .13) / .12) ** 2) + .016 * math.exp(-((x + .7) / .2) ** 2)
    surface('hood', [[(x, h + y, .02 + z - (dent(x, y) if z > .2 else 0)) for z, y in sec] for x in X], lambda j, i: (j / 18, L[i]), m)
    for s in (-1, 1):
        q = m @ T(s * (x0 + .12), h, .02); skin('steel', lambda g, k: prism(g, k, [(z * 1.045 if z else z, y * 1.05 - .004) for z, y in sec[1:9:1] + [(0, .33), (0, -.03)]], 0, s * .014, 'x'), q)
        for z, y in ((.05, .03), (.05, .27), (.25, .08), (.25, .23)): bolt(q @ T(s * .014, y, z, ry=s * PI / 2))
    # curtain
    N, C = 9, 24; drop = h * (1 - open); prof = [(0, 0), (.13, .015), (.5, .023), (.87, .015)]
    def bent(x, q):
        """How far a point of the curtain moved: q runs from 0 at the housing to 1 at the bar."""
        k = 1 - (2 * x / w) ** 6 if abs(x) < x0 else 0; out = max(0, x - .55) / (x0 - .55)
        dy = -.13 * q * q * max(0, (x + x0) / w) ** 1.5 + .075 * q ** 3 * math.exp(-((x + .52) / .34) ** 2)
        dz = k * (.055 * q ** 2 * math.exp(-((x + .52) / .32) ** 2) - .04 * math.exp(-((x - .35) / .24) ** 2 - ((q - .55) / .24) ** 2) - .028 * math.exp(-((x + .95) / .14) ** 2 - ((q - .4) / .16) ** 2)) + .085 * out ** 1.5 * q ** 3 + .006 * math.sin(x * 7 + q * 5) * k * q
        return dy, dz
    rows, V = [], []
    for i in range(N):
        for a, z in prof + ([(1, 0)] if i == N - 1 else []):
            q = (i + a) / N; rows.append([(x, h - drop * q + bent(x, q)[0], zc + z + bent(x, q)[1]) for x in np.linspace(-x0 - .055, x0 + .055, C + 1)]); V.append(1 - q)
    rows, V = rows[::-1], V[::-1]; surface('slats', rows, lambda j, i: (i / C, V[j]), m, False)
    # the bar at the bottom: hazard stripes, two handles (one hangs), hasp and the open padlock
    bar = [(-.022, .012), (.024, .012), (.03, .004), (.03, -.058), (.044, -.066), (.044, -.086), (-.022, -.086), (-.022, .012)]; Y = h - drop
    surface('bar', [[(x, Y + bent(x, 1)[0] + b, zc + bent(x, 1)[1] + a) for a, b in bar] for x in np.linspace(-x0 - .045, x0 + .045, C + 1)], lambda j, i: (j / C, [.9, .97, .9, .25, .12, .02, .02, .5][i]), m)
    for s in (-1, 1): x = s * (x0 + .045); dy, dz = bent(x, 1); part('obj', 'black').add([(x, Y + dy + b, zc + dz + a) for a, b in bar[:-1]], [tuple(range(7)) if s > 0 else tuple(range(6, -1, -1))], m)
    on = lambda x, y=0: m @ T(x, Y + bent(x, 1)[0] + y, zc + .03 + bent(x, 1)[1])
    for x, a in ((-.5, 0), (.52, -1.15)):
        q = on(x, -.028) @ T(-.075 if a else 0, 0, 0, rz=a) @ T(.075 if a else 0); tube('obj', 'steel', [(-.075, 0, 0), (-.075, 0, .03), (-.06, 0, .044), (.06, 0, .044), (.075, 0, .03), (.075, 0, 0)], .0075, 6, q)
        for s in (-1, 1): bolt(on(x + s * .075, -.028), .015, .004, 'steel', 8)
    q = on(.02, -.03); skin('steel', lambda g, k: box(g, k, -.03, .03, -.028, .028, 0, .004), q); skin('steel', lambda g, k: box(g, k, -.018, .018, -.1, .01, .004, .008), q @ T(0, 0, .002, rx=-.35)); tube('obj', 'steel', [(-.012, -.05, .012), (-.012, -.05, .036), (.012, -.05, .036), (.012, -.05, .012)], .0035, 5, q)
    q = q @ T(.0, -.052, .038, rz=.12); tube('obj', 'chrome', [(.02, -.045, 0)] + [(.02 * math.cos(a), .004 + .02 * math.sin(a), 0) for a in np.linspace(0, PI, 6)] + [(-.02, -.018, 0)], .0042, 6, q); box('obj', 'brass', -.029, .029, -.088, -.036, -.011, .011, q, .005); box('obj', 'black', -.003, .003, -.074, -.06, .008, .0116, q)
    # what works it: a hand chain, a pipe, and the keypad that still has power
    lathe('obj', 'steel', [(.014, 0), (.014, .034), (.036, .036), (.036, .042), (.026, .048), (.036, .054), (.036, .06), (.0005, .062)], 12, m @ T(-x0 - .13, h + .15, .16, rz=PI / 2), False)  # chain wheel, on the end plate
    for s in (-1, 1): tube('obj', 'steel', [(-x0 - .178, h + .15, .16 + s * .027), (-x0 - .18, h * .55, .175 + s * .03), (-x0 - .18, h * .1, .18 + s * .016), (-x0 - .18, h * .06, .18)], .0055, 4, m)
    q = m @ T(x0 + .36, .62, 0); skin('steel', lambda g, k: box(g, k, -.068, .068, -.09, .09, 0, .05, None, .008), q); skin('keypad', lambda g, k: box(g, k, -.058, .058, -.079, .079, .046, .054, None, .003), q, True); lathe('light', 'lamp', [(.0095, 0), (.0085, .006), (.0005, .01)], 8, q @ T(.0315, .06, .054) @ T(rx=PI / 2), False)
    tube('obj', 'steel', [(0, .08, .022), (0, h - .6, .022), (-.02, h - .5, .022), (-.07, h - .46, .022), (-.25, h - .45, .022)], .011, 6, q)
    for y in (.24, .7): box('obj', 'steel', -.024, .024, y - .009, y + .009, 0, .036, q, .003)
    skin('sign', lambda g, k: box(g, k, -.18, .18, -.11, .11, 0, .006, None, .002), m @ T(-x0 - .46, .92, .004, rz=-.09), True)
    # the counter as it was left: service bell, a folder, sheets that slid down
    q = m @ T(-.62, 0, .2); lathe('obj', 'black', [(.048, 0), (.048, .008), (.04, .012)], 14, q); lathe('obj', 'brass', [(.043, .014), (.041, .024), (.03, .036), (.012, .042), (.005, .043), (.005, .052), (.0005, .053)], 16, q, False)
    box('obj', 'folder', -.12, .12, 0, .007, -.16, .16, m @ T(.25, 0, .16, ry=.4)); box('obj', 'paper', -.105, .105, .007, .009, -.148, .148, m @ T(.26, 0, .165, ry=.52)); box('obj', 'paper', -.105, .105, 0, .002, -.148, .148, m @ T(.72, 0, .2, ry=-.35))


# ---------------------------------------------------------------- the line that did not hold
def sandbag(m, L=.52, W=.3, H=.13, sag=.0, seed=1):
    """Filled sack along x, on y 0: flat below, full above, sewn flat at both ends with the corners sticking out. sag: how far its middle is lifted by what lies under it."""
    r = random.Random(seed); ph = [r.uniform(0, 6) for _ in range(3)]; N, U, rows = 14, (-1, -.93, -.85, -.7, -.45, -.15, .15, .45, .7, .85, .93, 1), []
    for u in U:
        e = abs(u); full = max(0, 1 - (e / .93) ** 5) ** .6; lift = sag * (1 + math.cos(min(1, e * 1.25) * PI)) / 2; row = []
        for i in range(N + 1):  # from the middle of the bottom, over the front, and back
            t = 2 * PI * (i % N) / N; s, c = math.sin(t), -math.cos(t); k = 1 + full * (.07 * math.sin(u * 4 + ph[0] + t) + .06 * math.sin(u * 6.5 + ph[1] - 2 * t)); side = math.copysign(abs(s) ** .75, s)
            y = H * (.38 - .38 * abs(c) ** .5 if c < 0 else .38 + .62 * c ** .85 * k); row.append((u * L / 2 * (1 - .07 * (1 - side * side) * (e > .9)), y * full + (.016 + .01 * math.sin(3 * s + ph[2]) + .005 * c * (e < 1)) * (1 - full) + lift, W / 2 * side * (.9 + .1 * full) * k))
        rows.append(row)
    surface('bag', rows, lambda j, i: ((U[j] + 1) / 2, i / N), m)


def smooth_(a, b, v):
    t = min(1, max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t)


def beacon(m):
    """Warning lamp of a trestle, dead: battery case, two amber lenses in rubber rings."""
    skin('amber', lambda g, c: box(g, c, -.055, .055, 0, .1, -.04, .04, None, .008), m); box('obj', 'black', -.03, .03, -.02, .004, -.03, .03, m)
    for s in (0, PI):
        q = m @ T(0, .168, 0, ry=s) @ T(rx=PI / 2); lathe('obj', 'black', [(.084, 0), (.086, .012), (.082, .024), (.074, .024)], 18, q, False)
        ring = [(.076, .02), (.066, .035), (.04, .044), (.0005, .048)]; surface('lens', [[(d * math.sin(a), y, d * math.cos(a)) for a in np.linspace(0, 2 * PI, 19)] for d, y in ring], lambda j, i: (.5 + 6.5 * ring[j][0] * math.sin(i * PI / 9), .5 + 6.5 * ring[j][0] * math.cos(i * PI / 9)), q)


def trestle(m, seed=1, boards=('board0', 'board1'), lamp=True, bag=True, broken=False):
    """Folding police barrier: two hinged pairs of angle-iron legs, three boards, a lamp on top and a sandbag on the foot."""
    r = random.Random(seed); a = math.atan2(.27, .98); leg = lambda y, s=1: s * (.015 + (.98 - y) * .27 / .98)
    for x in (-1, 1):
        for s in (-1, 1): angle_iron('steel', (x * .5, 1.0, s * .01), (x * .5, 0, s * .285), (-x * .2, 0, -s), m); box('obj', 'black', x * .5 - .028, x * .5 + .028, 0, .014, s * .285 - .03, s * .285 + .03, m)
        box('obj', 'steel', x * .52 - .003, x * .52 + .003, .03, .06, -.272, .272, m); tube('obj', 'steel', [(x * .5 - .035, .965, 0), (x * .5 + .035, .965, 0)], .011, 6, m)
    for y, wd, s, name in ((.86, .19, 1, boards[0]), (.5, .15, 1, boards[1]), (.86, .19, -1, boards[1])) + ((.44, .15, -1, boards[0]),) * broken:
        q = m @ T(0, y, leg(y, s) + s * .008, ry=0 if s > 0 else PI) @ T(rx=-a, rz=r.uniform(-.012, .012))
        if broken and s > 0 and y > .6:
            for e, L in ((-1, .72), (1, .42)): plank(q @ T(e * (.62 - L / 2), 0, 0, rz=-.05 * e if e < 0 else .2), L, wd, .022, name, seed + 7 * e, (.004, .12) if e < 0 else (.12, .004), back=True)
        else: plank(q, 1.24, wd, .022, name, seed + int(y * 10), (.004, .004), back=True)
        for x in (-.5, .5):
            for k in (-.3, .3): bolt(q @ T(x + .012, k * wd, .022), .011, .005)
    if lamp: beacon(m @ T(.36, .985, 0, ry=r.uniform(-.2, .2), rz=.05))
    if bag: sandbag(m @ T(-.5, .0, .02, ry=.1), .54, .33, .13, .04, seed)


def ribbon(path, seed=1, name='tape', w=.076, turn=lambda t: 0.0, ragged=(1, 1)):
    """Barrier tape along a path: printed on both sides (the back runs the other way, or it would read as in a mirror), every 1.2 m the drawing starts again. turn(t) = twist around the path."""
    P = [Vector(p) for p in path]; n = len(P); r = random.Random(seed); run, rows, up = 0, [], None
    for k, p in enumerate(P):
        d = (P[min(k + 1, n - 1)] - P[max(k - 1, 0)]).normalized(); up = (Vector((0, 1, 0)) if abs(d.y) < .93 else Vector((.3, 0, 1))) if up is None else up; up = (up - d * up.dot(d)).normalized(); q = Matrix.Rotation(turn(k / (n - 1)), 3, d) @ up
        if k: run += (p - P[k - 1]).length
        tear = d * w * r.uniform(-.7, .7) * (ragged[0] if k == 0 else ragged[1] if k == n - 1 else 0); rows.append((p - q * w / 2 - tear, p + q * w / 2 + tear, run))
    v, uv, f = [], [], []
    for (a, b, s0), (c, d, s1) in zip(rows, rows[1:]):
        o = s0 // 1.2 * 1.2; u0, u1 = (s0 - o) / 1.2, min(1, (s1 - o) / 1.2); k = len(v); v += [tuple(x) for x in (a, c, d, b)] * 2; uv += [at(name, u, s) for u, s in ((u0, 0), (u1, 0), (u1, 1), (u0, 1), (1 - u0, 0), (1 - u1, 0), (1 - u1, 1), (1 - u0, 1))]; f += [(k, k + 1, k + 2, k + 3), (k + 7, k + 6, k + 5, k + 4)]
    part('obj', DECO).add(v, f, None, uv)


def tape(a, b, sag=.16, turns=0, tails=(0, 0), seed=1, name='tape'):
    """A span between two points of the hall, with the ends that hang after the knot. turns = half turns of the twist."""
    r = random.Random(seed); A, B = Vector(a), Vector(b); d = (B - A).normalized(); n = max(8, round((B - A).length / .1)); t0, ph = r.uniform(.3, .7), r.uniform(0, 6)
    def tail(p, L, side): return [p + side * (.05 * math.sin(k * .8)) + Vector((.015 * math.sin(k * 1.9 + ph), -L * k / 7, .02 * math.sin(k * 1.3 + ph))) for k in range(1, 8)]
    span = [A.lerp(B, k / n) - Vector((0, sag * 4 * (k / n) * (1 - k / n), 0)) for k in range(n + 1)]
    ribbon(span, seed, name, turn=lambda t: .3 * math.sin(t * 7 + ph) * math.sin(PI * t) + PI * turns * smooth_(t0 - .16, t0 + .16, t), ragged=(0, 0))
    for p, L, side in ((A, tails[0], -d), (B, tails[1], d)):
        if L: ribbon([p] + tail(p, L, side), seed + 3, name, turn=lambda t: 1.5 * t * math.sin(ph) + .4, ragged=(0, 1))


def knot(c, hx, hz, seed=1):
    """Two turns of tape around a square post."""
    r = random.Random(seed); e = .006
    for k in range(2): lift = [r.uniform(-.03, .03) for _ in range(4)]; ribbon([(c[0] + x * (hx + e + k * .004), c[1] + k * .03 + lift[i % 4], c[2] + z * (hz + e + k * .004)) for i, (x, z) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1), (-1, 1)))], seed + k, 'plain', ragged=(0, 0))


def cone(m, crush=0.0):
    """Traffic cone: hollow rubber foot, soft body, two reflective sleeves. crush: a boot went in at the side of -x and -z, the one that is up when the cone lies on its +z side (where the drawing has its seam)."""
    N = 20; oct_ = lambda s, y, c: [(x * s, y, z * s) for x, z in ((1 - c, -1), (1, -1 + c), (1, 1 - c), (1 - c, 1), (-1 + c, 1), (-1, 1 - c), (-1, -1 + c), (-1 + c, -1))]
    v = oct_(.07, .19, .59) + oct_(.122, 0, .59) + oct_(.185, 0, .2) + oct_(.185, .022, .2) + oct_(.17, .034, .22) + oct_(.13, .036, .4); part('obj', 'black').add(v, [(k * 8 + 8 + i, k * 8 + 8 + (i + 1) % 8, k * 8 + (i + 1) % 8, k * 8 + i) for k in range(5) for i in range(8)] + [tuple(range(8)), tuple(range(47, 39, -1))], m)
    prof = [(.14, .034), (.134, .05), (.116, .16), (.1, .26), (.078, .39), (.062, .485), (.054, .53), (.032, .68), (.027, .695), (.02, .695), (.0005, .65)]
    def p(r_, y, i):
        a = 2 * PI * i / N; k = crush * math.exp(-((y - .36) / .12) ** 2) * max(0, math.cos(a + 2.36)) ** 2; return (r_ * math.sin(a) * (1 - k) + .07 * k, y, r_ * math.cos(a) * (1 - k) + .07 * k)
    surface('cone', [[p(r_, y, i) for i in range(N + 1)] for r_, y in prof], lambda j, i: (.5 + (i / N - .5) * prof[j][0] / .14, prof[j][1] / .71), m)


def shield(m, w=.56, h=1.0):
    """Riot shield standing on its lower edge: curved shell with rolled border, viewport in a rubber frame, arm straps behind."""
    R = .62; NX, ys = 10, [0, .004, .016, .038, .07, .18, .29, .44, .6, .69, .78, .87, .93, .962, .984, .996, 1]
    def half(y): c = .07; d = max(0, c - min(y, 1 - y) * h); return w / 2 - c + math.sqrt(max(0, c * c - d * d))
    def p(x, y, z=0): return (x, y * h, R * math.cos(x / R) - R + z)
    grid = lambda z: [[p(half(y) * (2 * i / NX - 1), y, z) for i in range(NX + 1)] for y in ys]
    front = grid(.004); surface('shield', front, lambda j, i: ((front[j][i][0] / w + .5), ys[j]), m, False); part('obj', 'black').add([q for row in grid(-.003) for q in row], [(j * (NX + 1) + i + 1, j * (NX + 1) + i, (j + 1) * (NX + 1) + i, (j + 1) * (NX + 1) + i + 1) for j in range(len(ys) - 1) for i in range(NX)], m)
    rim = [p(half(y), y) for y in ys] + [p(half(1) * (1 - 2 * i / 6), 1) for i in range(1, 6)] + [p(-half(y), y) for y in ys[::-1]] + [p(-half(0) * (1 - 2 * i / 6), 0) for i in range(1, 7)]; tube('obj', 'black', rim, .008, 5, m)
    edge = [(-.225, .69), (.225, .69), (.225, .862), (-.225, .862), (-.225, .69)]; tube('obj', 'black', [p(a[0] + (b[0] - a[0]) * k / 4, a[1] + (b[1] - a[1]) * k / 4, .006) for a, b in zip(edge, edge[1:]) for k in range(4)] + [p(*edge[-1], .006)], .008, 5, m)
    for x, y in ((-.12, .56), (.12, .56), (-.12, .36), (.12, .36)): bolt(m @ T(*p(x, y, .004), ry=x / R), .013, .005, 'steel', 8)
    for x, d in ((-.12, .05), (.12, .085)): tube('obj', 'leather', [p(x, .56, -.004), p(x, .53, -d), p(x, .39, -d), p(x, .36, -.004)], .013, 5, m)


def handset(m):
    """Dropped two-way radio, lying on its back: y is out of its face."""
    q = m @ T(rx=-PI / 2); skin('radio', lambda g, c: box(g, c, -.031, .031, -.07, .07, 0, .036, None, .006), q, True); tube('obj', 'black', [(-.018, .068, .018), (-.018, .1, .018), (-.02, .23, .022)], .0065, 6, q, .004)
    lathe('obj', 'black', [(.009, 0), (.009, .014), (.0005, .015)], 8, q @ T(.014, .07, .018)); tube('obj', 'black', [(.031, .03, .018)] + [(.05 + .02 * math.sin(k * .9) + .012 * k, .03 - .016 * k, .006 + .003 * math.cos(k * 1.9)) for k in range(14)], .003, 4, q)


def shells(m, n, seed, spread=.5):
    """Spent shotgun shells."""
    r = random.Random(seed)
    for i in range(n):
        a, d = i * 2.4 + r.uniform(-.3, .3), spread * ((i + .3) / n) ** .5; q = m @ T(d * math.cos(a), .0115, d * math.sin(a), ry=r.uniform(0, 6.3)) @ T(rx=PI / 2)
        lathe('obj', 'brass', [(.0005, 0), (.0118, 0), (.0112, .018)], 7, q, False); lathe('obj', r.choice(('red', 'red', 'navy')), [(.0104, .018), (.0104, .062), (.006, .06), (.0005, .03)], 7, q, False)


# ---------------------------------------------------------------- in the hall
HATCH = (station.NAVE, 1.42, -4.75)        # middle of the counter of the reception hatch, on the right wall
HATCH_W, HATCH_H = 2.5, 1.55
SKIP_BOARDS = {(1, 3)}                     # (side, bay) of the notice board that the hatch replaces
plain_wall, plain_door, plain_ladder = station.side_wall, station.door, station.ladder


def side_wall(sx, x, z0, z1, y0, y1, mat, inward=True, holes=()):
    """The wall of station.py, with the opening of the hatch."""
    cut = [(HATCH[2], HATCH_W, HATCH[1], HATCH[1] + HATCH_H)] if sx > 0 and x == station.NAVE and y0 < HATCH[1] < y1 else []
    plain_wall(sx, x, z0, z1, y0, y1, mat, inward, [*holes, *cut])


def door(m, w, h, mat=WOOD, open_=0.0):
    """The doors that stood open into the hall now swing back into the dark room: the planks are in front of them."""
    plain_door(m, w, h, mat, -1.5 if open_ > 1 else open_)


def ladder(m):
    """The ladder of that bay went through what is now the counter: it leans on the side of the great pier instead."""
    plain_ladder(T(5.24, station.PLAT, -5.75, ry=PI / 2, rx=-.18) if (m @ Vector()).z < -5 else m)


REPLACES = {'side_wall': side_wall, 'door': door, 'ladder': ladder}


def place():
    hall = next(M for M in (sys.modules['__main__'], station) if hasattr(M, 'WARM_SPOTS')); q = T(*HATCH, ry=-PI / 2)
    hall.WARM_SPOTS.append((tuple(q @ Vector((-1.05, 1.62, -.62))), tuple(q @ Vector((.1, .1, -1.45))), 46))  # somebody left a lamp on in the office
    N = station.NAVE; barricade(T(N, 0, -.25, ry=-PI / 2), seed=1); barricade(T(-N, 0, 4.25, ry=PI / 2), seed=2, behind=False, cuts=3)
    shutter(q, HATCH_W, HATCH_H)
    tape((5.7, 1.74, -1.37), (5.7, 1.3, .9), .05, 1, (0, .5), 12)
    # the line across the foot of the left ramp
    trestle(T(-3.86, 0, -1.02, ry=.14), 1); trestle(T(-5.12, 0, -1.13, ry=-.2), 2, ('board1', 'board0'), lamp=False)
    tape((-4.54, .92, -1.0), (-4.45, .9, -.95), .02, seed=3, tails=(.25, 0)); tape((-3.26, .9, -1.1), (-3.29, .83, -1.33), .02, seed=4, tails=(.3, 0)); knot((-3.05, .8, -1.55), .23, .23, 5)
    tape((-3.29, .83, -1.78), (-3.56, 1.32, -4.99), .3, 2, (0, .55), 6); knot((-4.15, 1.3, -5.6), .6, .6, 7)
    ribbon([(-5.6, .97, -1.24), (-5.61, .99, -1.14), (-5.63, .93, -1.08), (-5.64, .75, -1.03), (-5.62, .5, -.97), (-5.6, .25, -.9), (-5.56, .07, -.8), (-5.48, .02, -.68), (-5.36, .03, -.6), (-5.26, .012, -.48), (-5.16, .03, -.42)], 8, turn=lambda t: .5 * math.sin(t * 9))  # torn off the wall
    # and what is left of the other side of it (the angles are the ones at which each piece lies on two points): a trestle on its face, its lamp, and the shield of the last one who held it
    settle(lambda m: trestle(m, 3, lamp=False, bag=False, broken=True), T(1.8, 0, -1.2, ry=-.3, rx=PI / 2 + math.atan2(.27, .98))); settle(beacon, T(.74, 0, -.36, ry=.5, rx=PI / 2 - .04)); sandbag(T(2.3, 0, -1.72, ry=.5), seed=4)
    ribbon([(1.2 - .11 * k, .012 + .03 * abs(math.sin(k * 1.3)), -.62 + .09 * math.sin(k * .9)) for k in range(16)], 9, turn=lambda t: 1.35 + .7 * math.sin(t * 13))
    shield(T(2.79, .008, -1.12, ry=-.14, rx=-.16)); cone(T(-3.4, 0, -.54, ry=.8 + PI)); settle(lambda m: cone(m, .8), T(.08, 0, -1.12, ry=1.3, rx=PI / 2 + .23))
    handset(T(2.62, 0, -.62, ry=.7)); shells(T(2.45, 0, -.62), 7, 5, .5); shells(T(-4.4, 0, -.5), 4, 6, .4)


if __name__ == '__main__' and sys.argv[1:] == ['tex']: tex()
