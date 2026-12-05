"""Ferdi's toy look - the portraits' faces (Blender 5.3; imported by toyui_faces.py).

The people kit gives every figure one face (two dot eyes, a little smile, blush): enough at the scene's 30 to 70 pixels
a metre, too little for a portrait, where a character has to be recognised. A portrait takes that face off its head copy
(the kit's eyes and smile, slot `fixed`, and its blush) and lays one of its own on: a few chunky pieces in the toy
language, each a raised sticker following the head's (subdivided) surface, so they catch the light as the head does:
  eyes      glossy ink ovals with a white glint; lids in the skin's colour (half shut, sleepy, angry or sad by the slant of
            their edge), or shut and happy (an arc), or one winking
  brows     a tapered band per eye in the hair's colour, darker for grey and blond hair: arched, raised, one raised,
            angry (inner ends down), worried (inner ends up), flat; thick or thin
  mouth     a closed smile, a smirk, a frown, a flat line, a small "o", or open (a grin with its top teeth, a laugh with
            teeth and a tongue, a clenched grimace of teeth); lipstick colours a mouth cherry
  moustache a chunky ridge in the hair's colour, its style its owner's: twirl, handlebar, pencil, walrus (the kit's
            moustache part is left off: these replace it; the kit's beard stays)
  extras    the blush, freckles, lashes, earrings (gold hoops), a beauty spot, a sticking plaster, Pip's bubble gum,
            Rita's pencil, Mrs. Okafor's head wrap; the kit's glasses in red frames, the kit's sunglasses pushed up
Each character's FACE (in toyui_faces.py) is taken from today's painted portrait of the same person (assets/ui4/faces):
the same expression and marks, so a player who knows today's face knows the toy one. Nothing here touches people.glb.
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import toyui_look as TL

V = Vector
# where the kit's face sits on a head grown by people.py's HEAD_GROW (Blender axes: x across, -y the front, z up)
# (a portrait's face is larger than the kit's: the features read at 32 px; the kit's nose stays where it is)
EYE_X, EYE_Z = 0.15, 0.93
BROW_Z = 1.035
NOSE_Z = 0.850
STACHE_Z = 0.822
MOUTH_Z = 0.785
BLUSH_X, BLUSH_Z = 0.225, 0.842
# brows darker than the hair, so they read on the skin and under a fringe
BROW_COL = {'hair_grey': 'stone', 'hair_blond': 'wood', 'hair_ginger': 'wood_dk', 'hair_chestnut': 'hair_brown',
            'hair_brown': 'hair_ink', 'hair_ink': 'ink'}


class Face:
    """the face being laid on one head: the surface to project onto (the head, a beard), the look's colours"""
    def __init__(self, surfaces, c):
        dg = bpy.context.evaluated_depsgraph_get()
        self.trees = [BVHTree.FromObject(o, dg) for o in surfaces]
        self.c = c
        self.made = []

    def at(self, x, z):
        """the surface point and its outward normal in front of (x, z)"""
        best = None
        for t in self.trees:
            hit = t.ray_cast(V((x, -3.0, z)), V((0, 1, 0)), 6.0)
            if hit[0] is not None and (best is None or hit[0].y < best[0].y):
                best = hit
        if best is None:
            return V((x, -0.33, z)), V((0, -1, 0))
        n = best[1] if best[1].y < 0 else -best[1]
        return best[0], n

    def obj(self, name, bm, col, surf=TL.GLOSS):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        for p in me.polygons:
            p.use_smooth = True
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(TL.mat(col, surf))
        self.made.append(o)
        return o

    # ------------------------------------------------ the two shapes everything is made of
    def blob(self, name, poly, col, lift=0.004, thick=0.006, dome=0.003, surf=TL.GLOSS):
        """a raised plate on the surface over a convex outline (x, z), domed in its middle"""
        bm = bmesh.new()
        cx, cz = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
        base, top = [], []
        for x, z in poly:
            p, n = self.at(x, z)
            base.append(bm.verts.new(p + n * lift))
            top.append(bm.verts.new(p + n * (lift + thick)))
        pc, nc = self.at(cx, cz)
        apex = bm.verts.new(pc + nc * (lift + thick + dome))
        k = len(poly)
        for i in range(k):
            j = (i + 1) % k
            bm.faces.new((top[i], top[j], apex))
            bm.faces.new((base[i], base[j], top[j], top[i]))
        bm.faces.new(base[::-1])
        return self.obj(name, bm, col, surf)

    def band(self, name, pts, widths, col, lift=0.004, thick=0.006, bulge=0.003, surf=TL.GLOSS):
        """a raised, rounded ribbon along a line of points (x, z) on the surface, its width at each point"""
        bm = bmesh.new()
        rows = []
        for i, (x, z) in enumerate(pts):
            a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            tx, tz = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(tx, tz) or 1.0
            nx, nz = -tz / ln, tx / ln
            w = widths[i] / 2
            row = []
            for s, up in ((1, 0.0), (0, bulge), (-1, 0.0)):
                p, n = self.at(x + nx * w * s, z + nz * w * s)
                row.append((bm.verts.new(p + n * lift), bm.verts.new(p + n * (lift + thick + up))))
            rows.append(row)
        for i in range(len(rows) - 1):
            r0, r1 = rows[i], rows[i + 1]
            for s in range(2):
                bm.faces.new((r0[s][1], r1[s][1], r1[s + 1][1], r0[s + 1][1]))      # the top, in two halves
            bm.faces.new((r0[0][0], r1[0][0], r1[0][1], r0[0][1]))                  # the sides
            bm.faces.new((r0[2][1], r1[2][1], r1[2][0], r0[2][0]))
            bm.faces.new((r0[0][0], r0[2][0], r1[2][0], r1[0][0]))                  # the bottom
        for r in (rows[0], rows[-1]):                                                # the ends
            bm.faces.new((r[0][0], r[0][1], r[1][1], r[2][1], r[2][0]))
        return self.obj(name, bm, col, surf)


# ------------------------------------------------ curves and outlines (x, z)
def arc(x0, z0, x1, z1, sag, n=9):
    """from (x0, z0) to (x1, z1) bowed by sag at the middle (up when positive)"""
    out = []
    for i in range(n):
        t = i / (n - 1)
        out.append((x0 + (x1 - x0) * t, z0 + (z1 - z0) * t + sag * 4 * t * (1 - t)))
    return out

def taper(n, mid, end):
    return [end + (mid - end) * math.sin(math.pi * i / (n - 1)) for i in range(n)]

def ellipse(cx, cz, rx, rz, n=20, rot=0.0):
    c, s = math.cos(rot), math.sin(rot)
    return [(cx + rx * math.cos(2 * math.pi * i / n) * c - rz * math.sin(2 * math.pi * i / n) * s,
             cz + rx * math.cos(2 * math.pi * i / n) * s + rz * math.sin(2 * math.pi * i / n) * c) for i in range(n)]

def above(poly, cut):
    """the part of a convex outline above the line z = cut(x) (points below are moved up onto it)"""
    return [(x, max(z, cut(x))) for x, z in poly]


# ------------------------------------------------ the features
EYE_RX, EYE_RZ = 0.055, 0.075

def eyes(F, kind, skin):
    """open | wide | half | sleepy | angry | sad | happy | wink (the figure's right eye, screen left, winks)"""
    for sx in (-1, 1):
        cx, cz = sx * EYE_X, EYE_Z
        k = kind
        if kind == 'wink':
            k = 'happy' if sx < 0 else 'open'
        if k == 'happy':
            F.band(f'eye{sx}', arc(cx - 0.058, cz - 0.016, cx + 0.058, cz - 0.016, 0.045), taper(9, 0.03, 0.016), 'ink', thick=0.008)
            continue
        rx, rz = (EYE_RX * 1.12, EYE_RZ * 1.12) if k == 'wide' else (EYE_RX, EYE_RZ)
        F.blob(f'eye{sx}', ellipse(cx, cz, rx, rz), 'ink', thick=0.006, dome=0.006)
        F.blob(f'glint{sx}', ellipse(cx - rx * 0.32, cz + rz * 0.36, rx * 0.34, rx * 0.36, 10), 'milk', lift=0.013, thick=0.004, dome=0.002)
        inner = -sx           # (towards the nose)
        lid = {'half': (0.15, 0.0), 'sleepy': (-0.1, 0.0), 'angry': (0.25, 0.55), 'sad': (0.25, -0.5)}.get(k)
        if lid:
            h, slope = lid
            cut = lambda x, cx=cx, h=h, slope=slope, inner=inner: cz + h * EYE_RZ - slope * (x - cx) * inner
            F.blob(f'lid{sx}', above(ellipse(cx, cz, rx * 1.18, rz * 1.18, 24), cut), skin, lift=0.017, thick=0.005, dome=0.004, surf=TL.CLAY)

def brows(F, kind, col, thick=False):
    """arch | raised | one | angry | worried | flat (one: the figure's left brow, screen right, raised)"""
    w = 0.046 if thick else 0.034
    for sx in (-1, 1):
        xi, xo = sx * 0.07, sx * 0.235
        zi = zo = BROW_Z
        sag = 0.018
        if kind == 'raised' or (kind == 'one' and sx > 0):
            zi += 0.028; zo += 0.028; sag = 0.03
        elif kind == 'angry':
            zi -= 0.042; zo += 0.016; sag = 0.004
        elif kind == 'worried':
            zi += 0.03; zo -= 0.016; sag = 0.004
        elif kind == 'flat':
            sag = 0.0
        F.band(f'brow{sx}', arc(xi, zi, xo, zo, sag), taper(9, w, w * 0.55), col, lift=0.006, thick=0.008, surf=TL.CLAY)

def mouth(F, kind, lipstick=False):
    """smile | smirk | frown | flat | o | grin | laugh | grimace"""
    line = 'cherry' if lipstick else 'wood_dk'
    z = MOUTH_Z
    if kind == 'smile':
        F.band('mouth', arc(-0.085, z + 0.018, 0.085, z + 0.018, -0.042), taper(9, 0.032 if lipstick else 0.026, 0.014), line)
    elif kind == 'smirk':
        F.band('mouth', arc(-0.075, z + 0.0, 0.08, z + 0.042, -0.02), taper(9, 0.028 if lipstick else 0.024, 0.013), line)
    elif kind == 'frown':
        F.band('mouth', arc(-0.07, z - 0.018, 0.07, z - 0.018, 0.032), taper(9, 0.028 if lipstick else 0.024, 0.013), line)
    elif kind == 'flat':
        F.band('mouth', arc(-0.055, z, 0.055, z - 0.006, 0.0), taper(9, 0.024, 0.016), line)
    elif kind == 'o':
        F.blob('mouth', ellipse(0.0, z - 0.006, 0.03, 0.036), 'cherry_dk', dome=0.0)
    elif kind in ('grin', 'laugh'):
        wd, dp = (0.095, 0.075) if kind == 'grin' else (0.085, 0.11)
        top = arc(-wd, z + 0.012, wd, z + 0.012, -0.008, 7)
        bottom = [(wd * math.cos(a), z + 0.008 - dp * math.sin(a)) for a in [math.pi * i / 10 for i in range(1, 10)]]
        F.blob('mouth', top + bottom, 'cherry_dk', thick=0.005, dome=0.0)
        F.band('teeth', arc(-wd * 0.78, z + 0.0, wd * 0.78, z + 0.0, -0.008, 7), taper(7, 0.028, 0.018), 'milk', lift=0.009, thick=0.004)
        if kind == 'laugh':
            F.blob('tongue', ellipse(0.0, z + 0.008 - dp * 0.7, wd * 0.5, dp * 0.22, 14), 'cherry_lt', lift=0.009, thick=0.003, dome=0.002)
        if lipstick:
            F.band('lips', [(x, zz + 0.004) for x, zz in top] , [0.012] * len(top), 'cherry', lift=0.01, thick=0.004)
    elif kind == 'grimace':
        F.blob('mouth', [(-0.09, z + 0.016), (0.09, z + 0.016), (0.096, z - 0.004), (0.09, z - 0.03), (-0.09, z - 0.03), (-0.096, z - 0.004)], 'milk', thick=0.005, dome=0.0)
        F.band('gap', arc(-0.086, z - 0.007, 0.086, z - 0.007, 0.0, 5), [0.009] * 5, 'ink', lift=0.009, thick=0.003)
        for x in (-0.032, 0.032):
            F.band(f'tooth{x}', [(x, z + 0.013), (x, z - 0.027)], [0.008, 0.008], 'ink', lift=0.009, thick=0.003)

def moustache(F, style, col):
    """twirl | handlebar | pencil | walrus: one ridge from tip to tip"""
    z = STACHE_Z
    if style == 'pencil':
        half = [(0.0, z - 0.004), (0.04, z - 0.002), (0.08, z + 0.004), (0.1, z + 0.012)]
        wid = [0.016, 0.015, 0.012, 0.008]
    elif style == 'twirl':
        half = [(0.0, z - 0.004), (0.045, z - 0.01), (0.09, z - 0.008), (0.122, z + 0.006), (0.132, z + 0.026), (0.12, z + 0.04)]
        wid = [0.04, 0.038, 0.03, 0.018, 0.012, 0.009]
    elif style == 'handlebar':
        half = [(0.0, z - 0.006), (0.06, z - 0.014), (0.12, z - 0.008), (0.17, z + 0.016), (0.19, z + 0.05), (0.17, z + 0.075), (0.145, z + 0.07)]
        wid = [0.05, 0.048, 0.04, 0.028, 0.02, 0.015, 0.012]
    else:   # walrus
        half = [(0.0, z + 0.004), (0.045, z - 0.004), (0.085, z - 0.022), (0.11, z - 0.046)]
        wid = [0.05, 0.054, 0.046, 0.03]
    pts = [(-x, zz) for x, zz in reversed(half[1:])] + half
    ws = list(reversed(wid[1:])) + wid
    F.band('moustache', [(x * 1.25, z + (zz - z) * 1.25) for x, zz in pts], [w * 1.3 for w in ws], col, lift=0.008, thick=0.016, bulge=0.011, surf=TL.CLAY)

def blush(F, col, strong=False):
    for sx in (-1, 1):
        F.blob(f'blush{sx}', ellipse(sx * BLUSH_X, BLUSH_Z, 0.062 if strong else 0.052, 0.032), col, lift=0.002, thick=0.002, dome=0.001, surf=TL.CLAY)

def freckles(F):
    for sx in (-1, 1):
        for dx, dz in ((0.0, 0.012), (0.03, 0.0), (0.012, -0.018), (0.045, 0.02)):
            F.blob(f'freckle{sx}{dx}', ellipse(sx * (0.19 + dx), 0.87 + dz, 0.01, 0.01, 8), 'wood', lift=0.004, thick=0.002, dome=0.001, surf=TL.CLAY)

def lashes(F):
    for sx in (-1, 1):
        cx = sx * EYE_X
        for i, (dx, dz) in enumerate(((0.042, 0.052), (0.058, 0.032))):
            F.band(f'lash{sx}{i}', [(cx + sx * dx, EYE_Z + dz), (cx + sx * (dx + 0.024), EYE_Z + dz + 0.018)], [0.012, 0.008], 'ink', lift=0.008, thick=0.004)

def earrings(F):
    for sx in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.032, minor_radius=0.009, major_segments=24, minor_segments=8,
                                         location=(sx * 0.352, -0.04, 0.775), rotation=(math.pi / 2, 0, math.radians(90 - sx * 20)))
        h = bpy.context.active_object
        h.data.materials.append(TL.mat('ui_gold', TL.GLOSS))
        for p in h.data.polygons:
            p.use_smooth = True
        F.made.append(h)

def spot(F, x, z):
    F.blob('spot', ellipse(x, z, 0.009, 0.009, 8), 'ink', lift=0.004, thick=0.002)

def plaster(F):
    F.blob('plaster', ellipse(-0.235, 0.86, 0.065, 0.026, 16, rot=0.5), 'cream_lt', lift=0.004, thick=0.006, dome=0.002, surf=TL.CLAY)
    for d in (-0.014, 0.014):
        F.blob(f'plaster_dot{d}', ellipse(-0.235 + d, 0.86 + d * 0.55, 0.005, 0.005, 6), 'cream_dk', lift=0.011, thick=0.002, surf=TL.CLAY)

def bubble(F):
    p, n = F.at(0.0, MOUTH_Z - 0.004)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.085, location=p + n * 0.075)
    b = bpy.context.active_object
    b.data.materials.append(TL.mat('rose', TL.GLOSS))
    for q in b.data.polygons:
        q.use_smooth = True
    F.made.append(b)

def pencil(F):
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.016, depth=0.2, location=(0.3, -0.02, 1.06), rotation=(0.25, math.radians(62), 0))
    pc = bpy.context.active_object
    pc.data.materials.append(TL.mat('ui_gold', TL.GLOSS))
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.016, depth=0.045, location=(0.21, -0.042, 1.012), rotation=(0.25, math.radians(-118), 0))
    tip = bpy.context.active_object
    tip.data.materials.append(TL.mat('wood_lt', TL.CLAY))
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.017, depth=0.03, location=(0.39, 0.0, 1.11), rotation=(0.25, math.radians(62), 0))
    er = bpy.context.active_object
    er.data.materials.append(TL.mat('rose', TL.CLAY))
    F.made += [pc, tip, er]

def wrap(F, col, band):
    """Mrs. Okafor's head wrap: a tall soft dome over the hair tipped back, a twisted band across it, a big bow of a
    knot on its top front (soft cloth: it must not read as a helmet)"""
    made = []
    def blob(loc, scale, rot, c):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0, location=loc, rotation=rot)
        o = bpy.context.active_object
        o.scale = scale
        o.data.materials.append(TL.mat(c, TL.CLOTH))
        made.append(o)
    blob((0, 0.05, 1.24), (0.43, 0.42, 0.4), (-0.35, 0, 0), col)                # the dome, tipped back
    blob((0, -0.02, 1.12), (0.42, 0.36, 0.085), (-0.18, 0, 0.0), band)         # a twisted band round the brow
    blob((-0.11, -0.26, 1.42), (0.13, 0.07, 0.085), (0.3, 0, 0.6), band)        # the bow's two lobes and its knot
    blob((0.11, -0.26, 1.42), (0.13, 0.07, 0.085), (0.3, 0, -0.6), band)
    blob((0.0, -0.29, 1.4), (0.06, 0.05, 0.06), (0, 0, 0), col)
    for o in made:
        for p in o.data.polygons:
            p.use_smooth = True
    F.made += made


def lay(F, spec, look_c):
    """lay a character's face (spec: toyui_faces.FACES[name]) on the head F projects onto"""
    skin, hair = look_c['skin'], look_c['hair']
    brow_col = spec.get('brow_col', BROW_COL.get(hair, hair))
    ex = spec.get('extras', ())
    blush(F, look_c['blush'], 'blush+' in ex)
    eyes(F, spec.get('eyes', 'open'), skin)
    brows(F, spec.get('brows', 'arch'), brow_col, 'thick' in ex)
    mouth(F, spec.get('mouth', 'smile'), 'lipstick' in ex)
    if spec.get('moustache'):
        style, col = (spec['moustache'] + ':').split(':')[:2]
        moustache(F, style, col or BROW_COL.get(hair, hair))
    if 'freckles' in ex:
        freckles(F)
    if 'lashes' in ex:
        lashes(F)
    if 'earrings' in ex:
        earrings(F)
    if 'spot' in ex:
        spot(F, 0.085, 0.77)
    if 'plaster' in ex:
        plaster(F)
    if 'bubble' in ex:
        bubble(F)
    if 'pencil' in ex:
        pencil(F)
    if 'wrap' in ex:
        wrap(F, 'tangerine', 'ui_gold')
