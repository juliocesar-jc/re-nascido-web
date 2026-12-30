"""Shared tools of the 3D sets: mesh builder, materials, lights, stills, light bake and packing.

Every set is modelled in code. Coordinates are the ones of the website (three.js): x right, y up, the camera
looks along -z, in metres. `V()` turns them into Blender's.

Groups of a part decide how it is lit in the browser:
  shell       large flat surfaces, light in an atlas (one texture per state)
  obj         everything else, light in the vertices
  obj@name    same, but a separate piece that the site can move. Its pivot goes in NODES[name]
  light       emissive, no baked light
"""
import gzip
import json
import math
import os
import random
import struct

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TEX, CACHE, OUT = f'{HERE}/textures', f'{HERE}/cache', f'{HERE}/../public/scene'
os.makedirs(CACHE, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
THREADS = int(os.environ.get('CORES', '8'))
STATES = ('storm', 'lamps')
R = random.Random(7)


def V(x, y, z):
    return Vector((x, -z, y))


# ------------------------------------------------------------------------------------ mesh builder
class Part:
    """Faces of one material inside one group."""

    def __init__(self):
        self.v, self.f, self.uv = [], [], {}

    def add(self, verts, faces, m=None, uv=None):
        """uv: one (u, v) in metres per vertex. Without it the surface gets a box projection."""
        o = len(self.v)
        self.v += [tuple(m @ Vector(p)) if m else tuple(p) for p in verts]
        self.f += [[i + o for i in f] for f in faces]
        if uv:
            self.uv.update({o + i: t for i, t in enumerate(uv)})


PARTS, NODES = {}, {}


def part(group, mat):
    return PARTS.setdefault((group, mat), Part())


def T(x=0, y=0, z=0, ry=0, rx=0, rz=0, s=1):
    return (Matrix.Translation((x, y, z)) @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')
            @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Scale(s, 4))


def outward(v, f):
    """Closed solids must face outwards: the site culls back faces and the bake lights one side only."""
    c = sum((Vector(p) for p in v), Vector()) / len(v)
    P = [Vector(p) - c for p in v]
    vol = sum(P[q[0]].dot(P[q[i]].cross(P[q[i + 1]])) for q in f for i in range(1, len(q) - 1))
    return f if vol >= 0 else [tuple(reversed(q)) for q in f]


def quad(g, mat, a, b, c, d, nu=1, nv=1, m=None, uv=None, to=None):
    """Bilinear patch, counter-clockwise from the visible side, or turned towards the point `to`. Subdivide it when the light lives in the vertices."""
    A, B, C, D = map(Vector, (a, b, c, d))
    if to is not None and (B - A).cross(D - A).dot(Vector(to) - (A + B + C + D) / 4) < 0: A, B, C, D = B, A, D, C
    v, t = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            s, r = i / nu, j / nv
            v.append(tuple(A.lerp(B, s).lerp(D.lerp(C, s), r)))
            if uv: t.append((uv[0] * s, uv[1] * r))
    f = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    part(g, mat).add(v, f, m, t or None)


def box(g, mat, x0, x1, y0, y1, z0, z1, m=None, b=0.0):
    """Box, with every edge chamfered by b."""
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    b = min(b, (x1 - x0) * .24, (y1 - y0) * .3, (z1 - z0) * .24)
    if b <= 0:
        v = [(x, y, z) for y in (y0, y1) for x, z in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]
        f = [(0, 1, 2, 3), (7, 6, 5, 4), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)]
        return part(g, mat).add(v, outward(v, f), m)
    ring = lambda i, y: [(x0 + i + b, y, z0 + i), (x1 - i - b, y, z0 + i), (x1 - i, y, z0 + i + b), (x1 - i, y, z1 - i - b),
                         (x1 - i - b, y, z1 - i), (x0 + i + b, y, z1 - i), (x0 + i, y, z1 - i - b), (x0 + i, y, z0 + i + b)]
    rows = [ring(b, y0), ring(0, y0 + b), ring(0, y1 - b), ring(b, y1)]
    v = [p for r in rows for p in r]
    f = [tuple(range(8)), tuple(range(31, 23, -1))]
    for k in range(3):
        f += [(k * 8 + (i + 1) % 8, k * 8 + i, k * 8 + 8 + i, k * 8 + 8 + (i + 1) % 8) for i in range(8)]
    part(g, mat).add(v, outward(v, f), m)


def prism(g, mat, poly, a, b, axis='z', m=None):
    """Extrude a convex 2D outline between a and b along an axis."""
    to = {'z': lambda p, t: (p[0], p[1], t), 'x': lambda p, t: (t, p[1], p[0]), 'y': lambda p, t: (p[0], t, p[1])}[axis]
    n = len(poly)
    v = [to(p, a) for p in poly] + [to(p, b) for p in poly]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    part(g, mat).add(v, outward(v, f), m)


def lathe(g, mat, prof, segs, m=None, cap=True, a0=0, a1=2 * math.pi, keep=False):
    """Turn a profile [(radius, y)] around y. With a0, a1 it is an open sector. keep: leave the faces as the profile gives them."""
    full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    n = segs if full else segs + 1
    v, f, uv, L = [], [], [], 0
    for k, (r, y) in enumerate(prof):
        if k: L += math.hypot(r - prof[k - 1][0], y - prof[k - 1][1])
        for i in range(n):
            a = a0 + (a1 - a0) * i / segs
            v.append((r * math.sin(a), y, r * math.cos(a)))
    for k in range(len(prof) - 1):
        for i in range(segs):
            j = (i + 1) % n
            f.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    if cap and full:
        f += [tuple(range(n - 1, -1, -1)), tuple(range(len(v) - n, len(v)))]
    part(g, mat).add(v, f if keep else outward(v, f), m)


def tube(g, mat, path, r, segs=8, m=None, taper=None):
    v, f = [], []
    P = [Vector(p) for p in path]
    up = None
    for k, p in enumerate(P):
        d = (P[min(k + 1, len(P) - 1)] - P[max(k - 1, 0)]).normalized()
        if up is None: up = Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0))
        a = d.cross(up).normalized(); up = a.cross(d).normalized()
        q = r if taper is None else r + (taper - r) * k / (len(P) - 1)
        v += [tuple(p + (a * math.cos(2 * math.pi * i / segs) + up * math.sin(2 * math.pi * i / segs)) * q) for i in range(segs)]
    for k in range(len(P) - 1):
        for i in range(segs):
            j = (i + 1) % segs
            f.append((k * segs + i, k * segs + j, (k + 1) * segs + j, (k + 1) * segs + i))
    f += [tuple(range(segs - 1, -1, -1)), tuple(range(len(v) - segs, len(v)))]
    part(g, mat).add(v, outward(v, f), m)


def moulding(g, mat, line, prof, m=None, closed=False):
    """Sweep a profile [(out, up)] along a floor-plan line [(x, z)]. Out is to the left of its direction."""
    v, f, n = [], [], len(prof)
    N = len(line)
    for i, p in enumerate(line):
        ds = []
        if i or closed: q = line[i - 1]; ds.append((p[0] - q[0], p[1] - q[1]))
        if i < N - 1 or closed: q = line[(i + 1) % N]; ds.append((q[0] - p[0], q[1] - p[1]))
        ns = [Vector((d[1], -d[0])).normalized() for d in ds]
        nn = ns[0] if len(ns) == 1 else (ns[0] + ns[1]) / max(.2, 1 + ns[0].dot(ns[1]))
        v += [(p[0] + nn.x * o, y, p[1] + nn.y * o) for o, y in prof]
    for i in range(N if closed else N - 1):
        j = (i + 1) % N
        L = math.hypot(line[j][0] - line[i][0], line[j][1] - line[i][1])
        f += [(i * n + k, i * n + k + 1, j * n + k + 1, j * n + k) for k in range(n - 1)]
    part(g, mat).add(v, outward(v, f), m)


def cornice(y, h, out):
    """Classic crown profile for `moulding`, from the wall outwards."""
    return [(0, y), (out * .18, y), (out * .2, y + h * .16), (out * .36, y + h * .2), (out * .4, y + h * .36), (out * .55, y + h * .5),
            (out * .82, y + h * .62), (out * .84, y + h * .72), (out, y + h * .76), (out, y + h * .94), (out * .94, y + h), (0, y + h)]


def text(g, mat, s, size, depth, m, font='SairaSemiCondensed', bevel=0.0):
    """Solid lettering with one of the site's own fonts, centred, facing +z."""
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.extrude = depth / 2; cu.bevel_depth = bevel
    cu.align_x, cu.align_y, cu.resolution_u = 'CENTER', 'CENTER', 3
    ttf = f'{HERE}/fonts/{font}.ttf'
    if os.path.exists(ttf): cu.font = bpy.data.fonts.load(ttf, check_existing=True)
    o = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    part(g, mat).add([(p.co.x, p.co.y, p.co.z) for p in me.vertices], [tuple(p.vertices) for p in me.polygons], m)
    bpy.data.meshes.remove(me)


def rock(g, mat, r, m, seed, flat=.7):
    """Broken piece of masonry: a box cut by random planes."""
    rr = random.Random(seed)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2)
    for p in bm.verts: p.co = Vector((p.co.x * r * rr.uniform(.6, 1), p.co.y * r * flat * rr.uniform(.6, 1), p.co.z * r * rr.uniform(.6, 1)))
    for _ in range(5):
        n = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))).normalized()
        e = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=n * r * rr.uniform(.5, .8), plane_no=n, clear_outer=True)
        ed = [x for x in e['geom_cut'] if isinstance(x, bmesh.types.BMEdge)]
        if ed: bmesh.ops.edgeloop_fill(bm, edges=ed)
    bm.verts.index_update()
    v = [tuple(p.co) for p in bm.verts]
    if len(v) > 3: part(g, mat).add(v, outward(v, [tuple(x.index for x in f.verts) for f in bm.faces]), m)
    bm.free()


def rubble(g, mat, x, y, z, rx, rz, h, n, seed, big=.42):
    """Pile of masonry, higher in the middle."""
    rr = random.Random(seed)
    for i in range(n):
        a, d = rr.uniform(0, 2 * math.pi), rr.random() ** .7
        px, pz, py = math.cos(a) * d * rx, math.sin(a) * d * rz, h * (1 - d) ** 1.3 * rr.uniform(.4, 1)
        s = big * rr.uniform(.18, 1) * (1.15 - d * .7)
        rock(g, mat, s, T(x + px, y + py + s * .2, z + pz, rr.uniform(0, 6), rr.uniform(-.6, .6), rr.uniform(-.6, .6)), seed * 1000 + i)


def cable(g, mat, a, b, sag, r=.018, n=14):
    A, B = Vector(a), Vector(b)
    tube(g, mat, [tuple(A.lerp(B, i / n) - Vector((0, sag * 4 * (i / n) * (1 - i / n), 0))) for i in range(n + 1)], r, 5)


def cloth(g, mat, w, h, m, seed, nu=22, nv=30, fold=.09, torn=0.0):
    """Hanging fabric from its top edge (y 0) down, with folds that open towards the bottom. Two sided."""
    rr = random.Random(seed); ph = [rr.uniform(0, 6) for _ in range(4)]
    v, uv = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            s, t = i / nu, j / nv
            z = fold * (.35 + .65 * t) * (math.sin(s * 9 + ph[0] + t * .8) + .5 * math.sin(s * 17 + ph[1]))
            x = (s - .5) * w * (1 - .1 * t) + .04 * math.sin(t * 5 + ph[2])
            low = torn * max(0, math.sin(s * 11 + ph[3]) * .6 + math.sin(s * 29) * .4) * t
            v.append((x, -t * h * (1 - low), z)); uv.append((s, 1 - t))
    f = [(j * (nu + 1) + i, (j + 1) * (nu + 1) + i, (j + 1) * (nu + 1) + i + 1, j * (nu + 1) + i + 1) for j in range(nv) for i in range(nu)]
    n = len(v)
    part(g, mat).add(v + v, f + [tuple(x + n for x in reversed(q)) for q in f], m, uv + uv)


# ------------------------------------------------------------------------------------ materials
#   name: (texture, metres per repeat, flat colour, roughness, metal) or 'emit'. A texture with metres 0 uses the mesh's own UV (0..1)
MATS = {
    'tile': ('tile', 1.6, None, None, 0), 'marble': ('marble', 2.4, None, None, 0), 'stone': ('stone', 2.4, None, None, 0), 'pale': ('pale', 2.8, None, None, 0),
    'plaster': ('plaster', 3.0, None, None, 0), 'mahogany': ('mahogany', 1.4, None, None, 0), 'oak': ('oak', 1.2, None, None, 0), 'dado': ('dado', 1.2, None, None, 0),
    'concrete': ('concrete', 2.0, None, None, 0), 'sheet': ('sheet', 3.7, None, None, 0), 'bluepaint': ('bluepaint', 1.6, None, None, 0), 'asphalt': ('asphalt', 3.0, None, None, 0),
    'crest': ('crest', 0, None, None, 0), 'flag': ('flag', 0, None, None, 0), 'banner': ('banner', 0, None, None, 0),
    'brass': (None, 1, (.45, .29, .11), .34, 1), 'bronze': (None, 1, (.24, .13, .065), .42, 1), 'iron': (None, 1, (.03, .031, .033), .5, .5), 'steel': (None, 1, (.32, .33, .34), .38, .8),
    'rust': (None, 1, (.11, .055, .03), .85, .2), 'paper': (None, 1, (.46, .43, .36), .9, 0), 'folder': (None, 1, (.11, .062, .03), .85, 0), 'cardboard': (None, 1, (.16, .11, .065), .9, 0),
    'divider': (None, 1, (.3, .31, .29), .95, 0), 'green': (None, 1, (.035, .1, .06), .4, 0), 'leather': (None, 1, (.045, .022, .014), .5, 0), 'black': (None, 1, (.012, .012, .013), .45, 0),
    'leaf': (None, 1, (.03, .075, .028), .6, 0), 'beige': (None, 1, (.34, .31, .24), .55, 0), 'white': (None, 1, (.5, .5, .48), .6, 0), 'navy': (None, 1, (.012, .03, .085), .55, 0),
    'red': (None, 1, (.25, .012, .012), .45, 0), 'gold': (None, 1, (.6, .4, .13), .3, 1),
    'yellow': (None, 1, (.42, .24, .02), .5, 0), 'chrome': (None, 1, (.5, .51, .52), .16, 1), 'paint': (None, 1, (.23, .25, .24), .5, .1), 'rope': (None, 1, (.24, .17, .09), .9, 0), 'soot': (None, 1, (.012, .011, .01), .95, 0),
    # painted by the pieces themselves (paint.save), with their own UV from 0 to 1
    **{n: (n, 0, None, None, m) for n, m in (('medallion', .85), ('plaque', .85), ('savedeco', 0), ('lawdeco', 0), ('halldeco', 0), ('helideco', .2), ('goddess', 0))},
    'lamp': 'emit', 'glass': 'emit', 'screen': 'emit', 'lampshade': 'emit', 'sky': 'emit', 'sign': 'emit', 'fog': 'emit',
}
SMOOTH = {'sheet', 'brass', 'bronze', 'gold', 'steel', 'lamp', 'lampshade', 'green', 'leaf', 'flag', 'banner', 'divider', 'beige', 'leather'}
OBJ, SCREEN_IMAGE = {}, f'{OUT}/screen.webp'


def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; spec = MATS[name]
    if spec == 'emit':
        b.inputs['Base Color'].default_value = (.02, .02, .02, 1)
        if name == 'screen' and os.path.exists(SCREEN_IMAGE):
            uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
            im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(SCREEN_IMAGE)
            nt.links.new(uv.outputs[0], im.inputs[0]); nt.links.new(im.outputs[0], b.inputs['Emission Color'])
        return m
    tex, size, col, rough, metal = spec
    b.inputs['Metallic'].default_value = metal
    if not tex:
        b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
        # nothing in the set is new: a little uneven polish on every plain surface
        no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 9; no.inputs['Detail'].default_value = 6
        co = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(co.outputs['Position'], no.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough * .75; mr.inputs['To Max'].default_value = min(1, rough * 1.35)
        nt.links.new(no.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
        return m
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / size if size else 1,) * 3
    nt.links.new(uv.outputs[0], mp.inputs[0])
    def img(kind, data):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{TEX}/{tex}-{kind}.png')
        if data: n.image.colorspace_settings.name = 'Non-Color'
        nt.links.new(mp.outputs[0], n.inputs[0]); return n
    # large stains, so that no wall looks tiled
    geo = nt.nodes.new('ShaderNodeNewGeometry'); no = nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .35; no.inputs['Detail'].default_value = 8
    nt.links.new(geo.outputs['Position'], no.inputs['Vector'])
    rp = nt.nodes.new('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position = .3; rp.color_ramp.elements[0].color = (.42, .4, .37, 1); rp.color_ramp.elements[1].position = .62
    nt.links.new(no.outputs[0], rp.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
    nt.links.new(img('color', False).outputs[0], mx.inputs[6]); nt.links.new(rp.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    nt.links.new(img('rough', True).outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; nm.inputs['Strength'].default_value = .8
    nt.links.new(img('normal', True).outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    PARTS.clear(); NODES.clear(); OBJ.clear()


def assemble():
    """Turn the collected parts into objects."""
    for (g, mat), p in PARTS.items():
        me = bpy.data.meshes.new(f'{g}-{mat}')
        me.from_pydata([V(*q) for q in np.array(p.v, dtype=np.float32)], [], p.f)
        uv = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                x, y, z = me.vertices[vi].co
                uv.data[li].uv = p.uv[vi] if vi in p.uv else (x, y) if ax == 2 else (y, z) if ax == 0 else (x, z)
        if g.startswith('obj') and mat not in ('sheet', 'flag', 'banner', 'brass', 'bronze', 'gold'):  # light lives in the vertices: long faces need some in the middle
            bm = bmesh.new(); bm.from_mesh(me)
            for lim in (2, 1, .52):
                e = [x for x in bm.edges if x.calc_length() > lim]
                if e: bmesh.ops.subdivide_edges(bm, edges=e, cuts=1, use_grid_fill=True)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
            bm.to_mesh(me); bm.free()
        me.validate()
        o = bpy.data.objects.new(f'{g}-{mat}', me); bpy.context.collection.objects.link(o)
        me.materials.append(bpy.data.materials.get(mat) or material(mat))
        if mat == 'sheet':
            o.modifiers.new('s', 'SMOOTH').iterations = 4; o.modifiers.new('d', 'DECIMATE').ratio = .42
        if mat in SMOOTH or g.startswith('obj'):
            me.shade_smooth()
            if mat not in ('sheet', 'bronze'):
                bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_auto_smooth(angle=.62); o.select_set(False)
        OBJ[(g, mat)] = o
        if mat in ('glass', 'fog', 'sky'): o.visible_shadow = o.visible_diffuse = False  # the moon must come through
        if mat == 'lamp': o.visible_shadow = False
    print('tris', sum(len(q) - 2 for p in PARTS.values() for q in p.f), flush=True)


# ------------------------------------------------------------------------------------ light and camera
def light(kind, loc, energy, color, soft=.1, to=None, **kw):
    d = bpy.data.lights.new('l', kind); d.energy, d.color = energy, color
    if kind == 'SUN': d.angle = soft
    elif kind != 'AREA': d.shadow_soft_size = soft
    for k, v in kw.items(): setattr(d, k, v)
    o = bpy.data.objects.new('l', d); o.location = V(*loc)
    if to is not None: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (V(*to) - V(*loc)).to_track_quat('-Z', 'Y')
    bpy.context.collection.objects.link(o)
    return o


def emit(name, color, strength):
    if name not in bpy.data.materials: return
    b = bpy.data.materials[name].node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = strength


def world(color, strength):
    w = bpy.data.worlds.get('w') or bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*color, 1); w.node_tree.nodes['Background'].inputs[1].default_value = strength


def cycles(spp):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles
    c.device, c.samples, c.use_denoising, c.max_bounces, c.diffuse_bounces = 'CPU', spp, True, 8, 5
    c.sample_clamp_indirect = 6; c.caustics_reflective = c.caustics_refractive = False
    sc.render.threads_mode, sc.render.threads = 'FIXED', THREADS
    return sc


BOTH_SIDES = {'paper', 'divider', 'sheet', 'flag', 'banner', 'leaf'}  # same list as TWO_SIDED in src/scene/stage.ts


def as_in_browser():
    """The browser does not draw the back of a face. Neither do the pictures: a face that looks the wrong way is a hole here too."""
    for m in bpy.data.materials:
        if m.name in BOTH_SIDES or MATS.get(m.name) == 'emit' or not m.node_tree or 'cull' in m.node_tree.nodes: continue
        nt = m.node_tree; b = nt.nodes['Principled BSDF']; o = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        g, t, x = nt.nodes.new('ShaderNodeNewGeometry'), nt.nodes.new('ShaderNodeBsdfTransparent'), nt.nodes.new('ShaderNodeMixShader'); x.name = 'cull'
        nt.links.new(g.outputs['Backfacing'], x.inputs[0]); nt.links.new(b.outputs[0], x.inputs[1]); nt.links.new(t.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs['Surface'])


def photo(name, w, h, spp, view):
    """view = position, target, vertical fov, frame centre (where the target sits, in fractions of the frame)."""
    sc = cycles(spp); as_in_browser()
    pos, to, fov, (cx, cy) = view
    cam = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', cam); bpy.context.collection.objects.link(o); sc.camera = o
    o.location = V(*pos); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (V(*to) - V(*pos)).to_track_quat('-Z', 'Y')
    cam.sensor_fit = 'VERTICAL'; cam.angle = math.radians(fov)
    cam.shift_x = -(cx - .5) * w / h; cam.shift_y = cy - .5
    if os.environ.get('DOF'):  # aperture for close stills: DOF=<f number>
        cam.dof.use_dof = True; cam.dof.aperture_fstop = float(os.environ['DOF']); cam.dof.focus_distance = (V(*to) - V(*pos)).length
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXPO', '0'))
    sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = f'{CACHE}/{name}.png'
    bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------------------------ bake
def join(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
        o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def dump(o, extra):
    """Triangles of one object, split by material. extra(loop indices) gives more per-corner columns."""
    me = o.data; me.calc_loop_triangles()
    tl = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', tl)
    tm = np.empty(len(me.loop_triangles), int); me.loop_triangles.foreach_get('material_index', tm)
    lv = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    no = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', no); no = no.reshape(-1, 3)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers['UVMap'].uv.foreach_get('vector', uv); uv = uv.reshape(-1, 2)
    out = {}
    for i, slot in enumerate(o.material_slots):
        l = tl[np.repeat(tm == i, 3)]
        if not len(l): continue
        p, n = co[lv[l]], no[l]
        out[slot.material.name] = np.concatenate([p[:, [0]], p[:, [2]], -p[:, [1]], n[:, [0]], n[:, [2]], -n[:, [1]], uv[l], extra(l)], 1)
    return out


def bake(name, set_state, size, spp, clamp=6):
    """Light of every state, for a set that is already assembled and lit -> cache/<name>-*.np?"""
    sc = cycles(spp); sc.cycles.use_denoising = False; sc.cycles.sample_clamp_indirect = clamp
    groups = {}
    for (g, _), o in OBJ.items(): groups.setdefault(g, []).append(o)
    lit = {g: join(o) for g, o in groups.items() if g != 'light'}
    for m in bpy.data.materials:  # plain diffuse surfaces: relief and metal are added by the site
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = 0
        for n in m.node_tree.nodes:
            if n.type == 'NORMAL_MAP': n.inputs['Strength'].default_value = 0
    shell, img = lit.get('shell'), None
    if shell:
        uv = shell.data.uv_layers.new(name='Light'); shell.data.uv_layers.active = uv
        bpy.ops.object.select_all(action='DESELECT'); shell.select_set(True); bpy.context.view_layer.objects.active = shell
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0, area_weight=0, correct_aspect=False, scale_to_bounds=False)
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(rotate=True, margin_method='ADD', margin=1.6 / size, shape_method='AABB')
        bpy.ops.object.mode_set(mode='OBJECT')
        img = bpy.data.images.new('light', size, size, float_buffer=True)
        for sl in shell.material_slots:
            nt = sl.material.node_tree; n = nt.nodes.new('ShaderNodeTexImage'); n.image = img; nt.nodes.active = n
            for x in nt.nodes: x.select = x == n
    bk = sc.render.bake; bk.use_pass_direct = bk.use_pass_indirect = True; bk.use_pass_color = False
    cols = {g: {} for g in lit}
    for st in STATES:
        set_state(st)
        for g, o in lit.items():
            bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
            if g == 'shell':
                bpy.ops.object.bake(type='DIFFUSE', target='IMAGE_TEXTURES', margin=8, margin_type='EXTEND')
                px = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(px)
                np.save(f'{CACHE}/{name}-{st}.npy', px.reshape(size, size, 4)[::-1, :, :3].astype(np.float16))
                continue
            at = o.data.color_attributes.new(st, 'FLOAT_COLOR', 'CORNER'); o.data.color_attributes.active_color = at
            bpy.ops.object.bake(type='DIFFUSE', target='VERTEX_COLORS')
            c = np.empty(len(o.data.loops) * 4, np.float32); o.data.color_attributes[st].data.foreach_get('color', c)
            cols[g][st] = c.reshape(-1, 4)[:, :3]
        print('baked', st, flush=True)
    data = {}
    for g, o in lit.items():
        if g == 'shell':
            lm = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers['Light'].uv.foreach_get('vector', lm); lm = lm.reshape(-1, 2)
            data |= {f'shell-{k}': v for k, v in dump(o, lambda l: lm[l]).items()}
        else:
            c = cols[g]; data |= {f'{g}-{k}': v for k, v in dump(o, lambda l: np.concatenate([c[s][l] for s in STATES], 1)).items()}
    for (g, m), o in OBJ.items():
        if g == 'light': data |= {f'light-{k}': v for k, v in dump(o, lambda l: np.zeros((len(l), 0), np.float32)).items()}
    np.savez_compressed(f'{CACHE}/{name}-meshes.npz', **data)
    json.dump(NODES, open(f'{CACHE}/{name}-nodes.json', 'w'))


def spread(pos, col, times):
    """Average the light of neighbouring vertices: dense folds look jagged without it."""
    _, pid = np.unique(pos, axis=0, return_inverse=True); pid = pid.ravel(); t = pid.reshape(-1, 3); k = pid.max() + 1
    cnt = np.bincount(pid, minlength=k)[:, None]
    c = np.stack([np.bincount(pid, col[:, i], k) for i in range(col.shape[1])], 1) / cnt
    for _ in range(times):
        s, w = np.zeros_like(c), np.zeros((k, 1))
        for u, v in ((0, 1), (1, 2), (2, 0)):
            for x, y in ((u, v), (v, u)): np.add.at(s, t[:, x], c[t[:, y]]); np.add.at(w, t[:, x], 1)
        c = c * .4 + s / np.maximum(w, 1) * .6
    return c[pid]


def quiet(a):
    """Takes the grain of the path tracer out of a light map and keeps the edges of the shadows: median, then bilateral."""
    a = np.sqrt(np.maximum(a, 0)); h = a.shape[0]
    def windows(x, r):
        p = np.pad(x, ((r, r), (r, r), (0, 0)), 'edge'); n = 2 * r + 1
        return np.stack([p[j:j + x.shape[0], i:i + x.shape[1]] for j in range(n) for i in range(n)])
    def chunks(x, r, f):
        out = []
        for y in range(0, h, 128):
            lo, hi = max(0, y - r), min(h, y + 128 + r); out.append(f(windows(x[lo:hi], r))[y - lo:y - lo + min(128, h - y)])
        return np.concatenate(out)
    a = chunks(a, 1, lambda w: np.median(w, 0)); a = chunks(a, 1, lambda w: np.median(w, 0))
    def bilateral(w, r):
        c = w[len(w) // 2]; d = ((w - c) ** 2).sum(-1, keepdims=True); s = .12 * c.mean(-1, keepdims=True) + .012
        g = np.array([math.exp(-(i * i + j * j) / (r * r)) for j in range(-r, r + 1) for i in range(-r, r + 1)], np.float32)[:, None, None, None]
        k = g * np.exp(-d / (2 * s * s)); return (w * k).sum(0) / k.sum(0)
    for _ in range(2): a = chunks(a, 3, lambda w: bilateral(w, 3))
    return a * a


def tuck(a, gap=.005):
    """A sheet with a lining is two skins a few millimetres apart, and the smoothing may push the inner one through the outer one. Puts it back.
    a: corners of the triangles as `dump` writes them. The inner skins are the pieces that got almost no light."""
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, inv = np.unique(np.round(a[:, :3] * 2e4).astype(np.int64), axis=0, return_inverse=True); inv = inv.ravel(); t = inv.reshape(-1, 3); n = inv.max() + 1
    piece = connected_components(coo_matrix((np.ones(len(t) * 2), (t[:, :2].T.ravel(), t[:, 1:].T.ravel())), shape=(n, n)), directed=False)[1][inv]
    lit = np.bincount(piece, a[:, 8:].mean(1)) / np.bincount(piece); inner = lit[piece] < .25 * lit.max()
    tri = a[~inner][:, :3].reshape(-1, 3, 3); face = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); face /= np.linalg.norm(face, axis=1, keepdims=True) + 1e-12
    w = np.array([(1, 0, 0), (0, 1, 0), (0, 0, 1), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (1 / 3, 1 / 3, 1 / 3), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6)])
    tree = cKDTree(np.einsum('kj,tjx->tkx', w, tri).reshape(-1, 3)); a = a.copy()
    for _ in range(3):
        p = a[inner][:, :3]; d, i = tree.query(p); i //= len(w); m = face[i]; s = ((p - tri[i][:, 0]) * m).sum(1)
        facing = (a[inner][:, 3:6] * m).sum(1) < -.1; push = np.where(facing & (d < .06) & (s > -gap), -gap - s, 0)[:, None] * m
        k = inv[inner]; cnt = np.maximum(np.bincount(k, minlength=n), 1)[:, None]; a[np.flatnonzero(inner), :3] += (np.stack([np.bincount(k, push[:, x], n) for x in range(3)], 1) / cnt)[k]
    # what still stands in front of the cloth, in tight folds, goes away: nobody could see that bit from inside
    q = a[:, :3].reshape(-1, 3, 3).mean(1); d, i = tree.query(q); i //= len(w); m = face[i]; s = ((q - tri[i][:, 0]) * m).sum(1); mine = a[:, 3:6].reshape(-1, 3, 3).mean(1)
    drop = inner.reshape(-1, 3)[:, 0] & (d < .06) & (s > -.002) & (np.abs((mine * m).sum(1)) > .3)
    print('tuck', int(inner.sum() // 3), 'inner triangles,', int(drop.sum()), 'removed'); return a[~np.repeat(drop, 3)]


def pack(name, clean=False):
    """public/scene/<name>.bin.gz: a JSON header and quantised arrays, plus one light map per state."""
    from PIL import Image
    d = np.load(f'{CACHE}/{name}-meshes.npz')
    nodes = json.load(open(f'{CACHE}/{name}-nodes.json'))
    allp = np.concatenate([d[n][:, :3] for n in d.files]); LO, HI = allp.min(0) - .01, allp.max(0) + .01
    top = {}
    for st in STATES:
        f = f'{CACHE}/{name}-{st}.npy'
        vals = [d[n][:, 8 + 3 * STATES.index(st):11 + 3 * STATES.index(st)].ravel() for n in d.files if n.startswith('obj')]
        a = np.nan_to_num(np.maximum(np.load(f).astype(np.float32), 0)) if os.path.exists(f) else None
        top[st] = float(max(np.percentile(a, 99.85) if a is not None else 0, np.percentile(np.concatenate(vals), 99.5) if vals else 0, 1e-3))
        if a is None: continue
        if clean: a = quiet(a)
        im = Image.fromarray((np.sqrt(np.clip(a / top[st], 0, 1)) * 255 + .5).astype('uint8'))
        im.save(f'{OUT}/{name}-{st}.webp', quality=90, method=6)
    head, blob = [], b''
    def put(a):
        nonlocal blob
        blob += b'\0' * (-len(blob) % 4); o = len(blob); blob += a.tobytes(); return [o, a.size]
    tris = 0
    for key in d.files:
        a = d[key]; g, mat = key.rsplit('-', 1)
        if clean and mat == 'sheet': a = tuck(a)
        if clean and mat in ('divider', 'flag', 'banner'): a = a.copy(); a[:, :3] += a[:, 3:6] * .0015   # the two faces of a cloth, apart by the thickness of the cloth
        lo, hi = a[:, :3].min(0) - 1e-4, a[:, :3].max(0) + 1e-4  # each part has its own box: a small relief must not share steps with the skyline
        q = np.round((a[:, :3] - lo) / (hi - lo) * 65535).clip(0, 65535).astype(np.uint16)
        n = np.round(a[:, 3:6] * 127).astype(np.int8)
        uv, ex = a[:, 6:8].astype(np.float32), a[:, 8:]
        if g.startswith('obj'):
            if mat in ('sheet', 'flag', 'banner'): ex = spread(q.astype(np.int32), ex, 1 if mat == 'sheet' else 7)   # the folds of the sheet live in its light
            else:  # corners that share a point and a normal share the light: less noise, fewer vertices
                if clean and len(q) > 2000: ex = spread(np.concatenate([q.astype(np.int32), n // 24], 1), ex, 2)
                _, inv = np.unique(np.concatenate([q.astype(np.int32), n // 24], 1), axis=0, return_inverse=True); inv = inv.ravel()
                cnt = np.bincount(inv)[:, None]
                ex = np.stack([np.bincount(inv, ex[:, i]) for i in range(6)], 1)[inv] / cnt[inv]
            ex = np.concatenate([np.round(np.sqrt(np.clip(ex[:, i:i + 3] / top[s], 0, 1)) * 255) for i, s in ((0, 'storm'), (3, 'lamps'))], 1).astype(np.uint8)
        if g == 'shell': ex = np.round(np.clip(ex, 0, 1) * 65535).astype(np.uint16)
        own = MATS[mat] != 'emit' and MATS[mat][0] and not MATS[mat][1]
        scale = 16000 if own or mat == 'screen' else 256  # own UV goes from 0 to 1, the others are metres
        uvq = np.round(uv * scale).clip(-32767, 32767).astype(np.int16)
        k = np.concatenate([q.astype(np.int32), n, uvq, ex.astype(np.int32)], 1)
        _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
        order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); first = first[order]; idx = rank[inv.ravel()]
        pad = lambda x: np.concatenate([x, np.zeros((len(x), 1), x.dtype)], 1)
        e = {'g': g.split('@')[0], 'm': mat, 'n': len(first), 'p': put(pad(q[first])), 'nr': put(pad(n[first])), 'uv': put(uvq[first]), 'us': scale,
             'i': put(idx.astype(np.uint16 if len(first) < 65536 else np.uint32)), 'i32': len(first) >= 65536, 'lo': [round(float(x), 5) for x in lo], 'hi': [round(float(x), 5) for x in hi]}
        if '@' in g: e['node'] = g.split('@')[1]
        if g == 'shell': e['uv1'] = put(ex[first])
        if g.startswith('obj'): e['l'] = [put(pad(ex[first][:, :3])), put(pad(ex[first][:, 3:]))]
        head.append(e); tris += len(idx) // 3
    h = json.dumps({'lo': LO.tolist(), 'hi': HI.tolist(), 'top': top, 'nodes': nodes, 'parts': head}, separators=(',', ':')).encode(); h += b' ' * (-len(h) % 4)
    raw = struct.pack('<I', len(h)) + h + blob
    open(f'{OUT}/{name}.bin.gz', 'wb').write(gzip.compress(raw, 9))
    print(name, 'tris', tris, 'kB', os.path.getsize(f'{OUT}/{name}.bin.gz') // 1024, 'top', top)
