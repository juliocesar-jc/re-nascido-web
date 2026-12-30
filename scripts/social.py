"""Picture that shows up when somebody shares the site, one for each language -> public/social-<pt|en|es>.jpg
The words come from messages/, the picture from public/scene/still-hall.webp. Needs numpy and pillow."""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W, H = 1200, 630
im = Image.open(f'{R}/public/scene/still-hall.webp').convert('RGB'); k = W / im.width * 1.12; im = im.resize((round(im.width * k), round(im.height * k)), 1).crop((round(im.width * k) - W - 20, 20, round(im.width * k) - 20, 20 + H))
x, y = np.linspace(0, 1, W)[None, :, None], np.linspace(0, 1, H)[:, None, None]
dark = np.clip(.14 + 1.15 * np.clip((x - .16) / .42, 0, 1) ** 1.2, 0, 1) * (1 - .45 * np.clip((y - .7) / .3, 0, 1)); base = Image.fromarray((np.asarray(im) * dark).clip(0, 255).astype('uint8'))
logo = Image.open(f'{R}/public/logo.webp').convert('RGBA'); logo = logo.resize((560, round(logo.height * 560 / logo.width)), 1)
title, small = ImageFont.truetype(f'{R}/scene/fonts/Cutive-Regular.ttf', 34), ImageFont.truetype(f'{R}/scene/fonts/SairaSemiCondensed.ttf', 24)
FAN = {'pt-BR': 'Projeto de fã, gratuito e não oficial', 'en': 'Free, unofficial fan project', 'es': 'Proyecto de fans, gratuito y no oficial'}
for lang, fan in FAN.items():
    im = base.copy(); im.paste(logo, (56, 190), logo); d = ImageDraw.Draw(im); w = json.load(open(f'{R}/messages/{lang}/home.json', encoding='utf-8'))['title']['h1'].split()
    # two lines, as even as the words allow
    lines = min(((' '.join(w[:i]), ' '.join(w[i:])) for i in range(1, len(w))), key=lambda t: max(d.textlength(x, title) for x in t))
    for i, line in enumerate(lines): d.text((60, 372 + 42 * i), line, font=title, fill=(236, 238, 240))
    d.text((60, 560), fan, font=small, fill=(176, 180, 184)); f = f'{R}/public/social-{lang[:2]}.jpg'; im.save(f, quality=88); print(f, os.path.getsize(f) // 1024, 'kB')
