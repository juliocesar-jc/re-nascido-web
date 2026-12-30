"""Painted maps for the sets: noise, and one call that writes the colour, normal and roughness files for Blender and for the site."""
import numpy as np
from PIL import Image

import kit


class Canvas:
    """N x N working area. Every noise repeats at the edges, so tiled textures have no seam."""

    def __init__(self, n=1024):
        self.n = n; self.yy, self.xx = np.mgrid[0:n, 0:n] / n

    def value(self, f, seed):
        g = np.random.default_rng(seed).random((f, f)); u, v = self.xx * f, self.yy * f; i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); i1, j1 = (i + 1) % f, (j + 1) % f
        return (g[j, i] * (1 - a) + g[j, i1] * a) * (1 - b) + (g[j1, i] * (1 - a) + g[j1, i1] * a) * b

    def fbm(self, f, seed, octaves=5):
        ks = [k for k in range(octaves) if f * 2 ** k <= self.n // 2]
        return sum(self.value(f * 2 ** k, seed + k * 13) * .5 ** k for k in ks) / sum(.5 ** k for k in ks)


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def save(name, color, rough, height, depth, web=512, quality=84):
    """color (n, n, 3) in sRGB 0..1, rough and height (n, n) in 0..1. depth = strength of the relief (1 to 12). web = pixels of the file of the site.
    Blender: textures/<name>-{color,normal,rough}.png    Site: public/scene/<name>-{color,nr}.webp (relief in red and green, roughness in blue)"""
    u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype('uint8'); S = height.shape[0] / 1024
    gx, gy = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * depth * S * 4, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * depth * S * 4
    l = np.sqrt(gx * gx + gy * gy + 1); n = np.stack([-gx / l, gy / l, 1 / l], -1) * .5 + .5
    Image.fromarray(u8(color)).save(f'{kit.TEX}/{name}-color.png'); Image.fromarray(u8(n)).save(f'{kit.TEX}/{name}-normal.png'); Image.fromarray(u8(rough)).save(f'{kit.TEX}/{name}-rough.png')
    q = lambda a, w: Image.fromarray(a).resize((web, web), Image.LANCZOS).save(f'{kit.OUT}/{name}-{w}.webp', quality=quality, method=6)
    q(u8(color), 'color'); q(np.stack([u8(n[..., 0]), u8(n[..., 1]), u8(rough)], -1), 'nr')
