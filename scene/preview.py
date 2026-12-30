"""Studio for one piece at a time: the piece alone on the tiles of the hall, with the moon behind and a warm lamp in front.

  python preview.py <out name> <module.function> [distance=3] [height=1.2] [aim=0.6] [spp=32] [views=front,left,back,close]
The function gets a matrix (kit.T) and builds the piece with its feet at y 0, facing +z.   ->   cache/<out name>.png, one sheet with the views
"""
import importlib
import math
import sys

import kit

VIEWS = {'front': (0, 1, 1), 'left': (-52, 1, 1), 'right': (52, 1, 1), 'back': (180, 1, 1), 'side': (90, 1, 1), 'close': (-24, .5, .8), 'low': (28, 1, .3), 'high': (-30, 1, 2.2)}

if __name__ == '__main__':
    out, target = sys.argv[1:3]; o = dict(a.split('=') for a in sys.argv[3:]); mod, fn = target.rsplit('.', 1)
    D, H, Y, spp, views = float(o.get('distance', 3)), float(o.get('height', 1.2)), float(o.get('aim', .6)), int(o.get('spp', 32)), o.get('views', 'front,left,back,close').split(',')
    kit.reset(); getattr(importlib.import_module(mod), fn)(kit.T())
    kit.quad('shell', 'tile', (-6, 0, 6), (6, 0, 6), (6, 0, -6), (-6, 0, -6), 8, 8)
    kit.assemble(); print('faces of the piece', sum(len(q) - 2 for (g, m), p in kit.PARTS.items() if m != 'tile' for q in p.f), flush=True)
    kit.light('AREA', (-D * .9, H + D * .9, -D * .8), 60 * D * D, (.36, .72, .92), .1, (0, Y, 0), shape='RECTANGLE', size=D * .6, size_y=D * .6)
    kit.light('AREA', (D * .9, H + D * .5, D * .9), 26 * D * D, (1, .72, .42), .1, (0, Y, 0), shape='RECTANGLE', size=D * .4, size_y=D * .4)
    kit.light('AREA', (-D, H, D), 7 * D * D, (.7, .8, .9), .1, (0, Y, 0), shape='RECTANGLE', size=D, size_y=D)
    kit.emit('lamp', (1, .58, .24), 11); kit.world((.36, .72, .92), .05)
    from PIL import Image
    W, h, S = 640, 480, []
    for k, name in enumerate(views):
        a, d, up = VIEWS[name]; a = math.radians(a); p = (math.sin(a) * D * d, H * up, math.cos(a) * D * d)
        kit.photo(f'{out}-{k}', W, h, spp, (p, (0, Y, 0), 38, (.5, .5))); S.append(Image.open(f'{kit.CACHE}/{out}-{k}.png').convert('RGB'))
    n = 2 if len(S) > 1 else 1; sheet = Image.new('RGB', (W * n, h * ((len(S) + 1) // n if n > 1 else 1)))
    for k, im in enumerate(S): sheet.paste(im, ((k % n) * W, (k // n) * h))
    sheet.save(f'{kit.CACHE}/{out}.png'); print('sheet', f'{kit.CACHE}/{out}.png')
