"""Ferdi's toy look - the interface's general icons, modelled here and rendered in the toy look (Blender 5.3 headless,
EEVEE): the sun and the moon, the chef's hat, cash, the coin, gems, the trophy, the star, the calendars, mail, the
settings gear, the gift, the quest clipboard, the lock, the hammer, the stopwatch, the thumbs, the cloche, the city map,
the up arrow and the five mood faces.

    blender -b --factory-startup -P tools/blender/toyui_icons.py -- --raw DIR [--only sun,coin] [--samples 32] [--noao]
    python3 tools/toyui/pics.py --raw DIR --group icons

The first writes DIR/<name>.png (a 512 px RGBA render on a transparent film) and DIR/<name>.json ({"kind": "icon",
"replaces": [the pictures it stands in for under ?look=toy], "what": ...}) for each icon (27 of them, about 4 minutes on
20 cores); the second crops, outlines and shrinks them to assets/toyui/icons/<name>.webp (192 px) and writes
assets/toyui/icons.json.

Everything is our own: modelled from primitives here (with the helpers of tools/blender/icons.py: lathe, rounded boxes,
extruded outlines, tubes) and lit, framed and coloured by tools/blender/toyui_look.py (the icon camera, the toy rig,
the locked palette and the people's, one material). The chef's hat is the people kit's own toque (people.glb
`hat_toque`), recoloured as the owner wears it, drawn up and crowned with puffs. The look (design/ferdis-toy-look.md,
"The five rules"): chunky soft vinyl toys, every edge rounded (bevels 6-10 % of the object), nothing thin, bold
silhouettes that read at 28-40 px; matte clay by default, gloss on enamel, vinyl and glaze, chrome on metal, glass on
gems.

How a picture is made: each piece is modelled with a palette material (`TL.mat(colour, surface)`); before the render
every piece is turned into a kit model (`bake()`): the palette colour into COLOR_0, the occlusion baked from the whole
icon into its alpha (the kits' recipe: cosine rays, near hits count more), the surface id into uv.x, and the kits' own
material (`TL.kit_mat()`): so the creases (a ribbon on a box, a face's eyes, a star on a coin) go soft lilac as they
do in the game. Flat things (the coin, the star, the faces, the gear) stand up turned a little left of the camera and
tilted up past it (FACE_AZ, FACE_EL): their right and lower rims show, and their faces take the key light. No
randomness: the same script gives the same pixels.
"""
import bpy, bmesh, math, os, sys, json, time
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
V = Vector

_ARGV = sys.argv
argv = _ARGV[_ARGV.index('--') + 1:] if '--' in _ARGV else []

def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

RAW = os.path.abspath(_arg('--raw', os.path.join('/tmp', 'toyui-icons')))
ONLY = [s for s in (_arg('--only', '') or '').split(',') if s]
SAMPLES = int(_arg('--samples', '0')) or None
AO_ON = '--noao' not in argv
os.makedirs(RAW, exist_ok=True)

# icons.py and people.py read sys.argv when imported (icons.py makes its --raw folder): hand them ours
sys.argv = [_ARGV[0], '--', '--raw', RAW]
import toyui_look as TL   # noqa: E402
import icons as IC        # noqa: E402
import people as PP       # noqa: E402
sys.argv = _ARGV

CLAY, GLOSS, GLASS, CHROME = TL.CLAY, TL.GLOSS, TL.GLASS, TL.CHROME

def M(name, surf=CLAY):
    return TL.mat(name, surf)

# ---------------------------------------------------------------------------------------------- the icons
REG = {}

def icon(name, replaces, what):
    def deco(fn):
        REG[name] = dict(fn=fn, replaces=replaces, what=what)
        return fn
    return deco

def visible():
    return [o for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE', 'FONT') and not o.hide_render]

# ---------------------------------------------------------------------------------------------- shapes
def mesh_obj(name, verts, faces, material, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    if material:
        me.materials.append(material)
    if smooth:
        me.shade_smooth()
    return IC.link(bpy.data.objects.new(name, me))


def rings_faces(nrings, n, apex0, apex1):
    """faces of `nrings` closed rings of n points, and fans to two optional apex vertices stored after them."""
    faces = []
    for k in range(nrings - 1):
        a, b = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            faces.append((a + i, a + j, b + j, b + i))
    base = nrings * n
    if apex0:
        faces += [(base, (i + 1) % n, i) for i in range(n)]
        base += 1
    if apex1:
        last = (nrings - 1) * n
        faces += [(last + i, last + (i + 1) % n, base) for i in range(n)]
    return faces


def pillow(name, poly, hf, hb, material, m=2.4, steps=12, centre=(0.0, 0.0), z0=0.0):
    """a soft pillow of a 2D outline (in the XY plane, facing +z): each outline point is pulled towards `centre` along a
    superellipse (exponent m: 2 round, higher flatter with a tighter rim), hf high in front, hb behind; the rim is fully
    round. The outline must be star-shaped from `centre` (a star, a disc, a rounded box, a triangle)."""
    c = V((centre[0], centre[1], 0))
    P = [V((x, y, 0)) for x, y in poly]
    n = len(P)
    verts, rings = [], 0
    def ring(k, side, h):
        phi = math.pi / 2 * k / (steps + 1)
        s, z = math.cos(phi) ** (2 / m), h * math.sin(phi) ** (2 / m)
        return [V((c.x + (p.x - c.x) * s, c.y + (p.y - c.y) * s, z0 + side * z)) for p in P]
    for k in range(steps, 0, -1):          # the back, from its middle out
        verts += ring(k, -1, hb)
        rings += 1
    verts += [V((p.x, p.y, z0)) for p in P]  # the rim
    rings += 1
    for k in range(1, steps + 1):          # the front, from the rim in
        verts += ring(k, 1, hf)
        rings += 1
    verts += [V((c.x, c.y, z0 - hb)), V((c.x, c.y, z0 + hf))]
    return mesh_obj(name, verts, rings_faces(rings, n, True, True), material)


def dome_z(x, y, R, hf, m):
    """the front of a pillowed disc (radius R, height hf, exponent m) at (x, y), and its normal."""
    r = math.hypot(x, y)
    s = min(r / R, 0.999)
    z = hf * (1 - s ** m) ** (1 / m)
    dzdr = -hf / R * s ** (m - 1) * (1 - s ** m) ** (1 / m - 1)
    nx, ny = (-dzdr * x / r, -dzdr * y / r) if r > 1e-6 else (0.0, 0.0)
    return z, V((nx, ny, 1.0)).normalized()


def disc_pillow(name, R, hf, hb, material, m=2.6, segs=72, steps=14):
    return pillow(name, IC.circle_poly(R, segs), hf, hb, material, m=m, steps=steps)


def ellipsoid(name, centre, radii, material, normal=None, segs=40, rings=20):
    o = IC.sphere(name, 1.0, material, segs=segs, rings=rings)
    o.location = centre
    o.scale = radii
    if normal is not None:
        o.rotation_mode = 'QUATERNION'
        o.rotation_quaternion = V((0, 0, 1)).rotation_difference(V(normal))
    return o


def blob(name, centre, radii, material, e1=0.7, e2=0.7, segs=48, rings=24):
    """a superellipsoid: e 1 an egg, lower a softly squared slab (the mitten's fist)."""
    sp = lambda c, e: math.copysign(abs(c) ** e, c)
    verts = []
    for j in range(1, rings):
        v = -math.pi / 2 + math.pi * j / rings
        for i in range(segs):
            u = -math.pi + 2 * math.pi * i / segs
            verts.append(V((radii[0] * sp(math.cos(v), e1) * sp(math.cos(u), e2),
                            radii[1] * sp(math.cos(v), e1) * sp(math.sin(u), e2),
                            radii[2] * sp(math.sin(v), e1))) + V(centre))
    verts += [V(centre) - V((0, 0, radii[2])), V(centre) + V((0, 0, radii[2]))]
    return mesh_obj(name, verts, rings_faces(rings - 1, segs, True, True), material)


def torus(name, R, r, material, segs=64, rsegs=24):
    """a ring round +z."""
    verts = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        for j in range(rsegs):
            b = 2 * math.pi * j / rsegs
            rr = R + r * math.cos(b)
            verts.append(V((rr * math.cos(a), rr * math.sin(a), r * math.sin(b))))
    faces = []
    for i in range(segs):
        for j in range(rsegs):
            i2, j2 = (i + 1) % segs, (j + 1) % rsegs
            faces.append((i * rsegs + j, i2 * rsegs + j, i2 * rsegs + j2, i * rsegs + j2))
    return mesh_obj(name, verts, faces, material)


def capsule(name, p0, p1, r, material, segs=40, r1=None):
    """a rounded rod from p0 to p1 (radius r, r1 at p1's end)."""
    p0, p1 = V(p0), V(p1)
    r1 = r if r1 is None else r1
    L = (p1 - p0).length
    prof = [(0.0, -r)]
    for k in range(1, 9):
        a = -math.pi / 2 + math.pi / 2 * k / 8
        prof.append((r * math.cos(a), r * math.sin(a)))
    for k in range(0, 9):
        a = math.pi / 2 * k / 8
        prof.append((r1 * math.cos(a), L + r1 * math.sin(a)))
    prof[-1] = (0.0, L + r1)
    o = IC.lathe(name, prof, material, segs=segs, sharp=0)
    o.location = p0
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = V((0, 0, 1)).rotation_difference(p1 - p0)
    return o


def tube(name, pts, r, material):
    t = IC.tube(name, pts, r, material)
    t.data.bevel_resolution = 8
    return t


def stroke_on(name, pts, r, material, surf=None, lift=0.0):
    """a raised rounded stroke (a smile, a brow, a tick) along 2D points on a surface z = surf(x, y)[0]."""
    P = []
    for x, y in pts:
        z = surf(x, y)[0] if surf else 0.0
        P.append((x, y, z + lift))
    out = [tube(name, P, r, material)]
    for k, p in enumerate((P[0], P[-1])):
        out.append(ellipsoid(f'{name}-end{k}', p, (r, r, r), material, segs=24, rings=12))
    return out


def arc_pts(cx, cy, w, sag, n=14):
    """points of a gentle arc w wide centred on (cx, cy); sag > 0 bends its middle down (a smile)."""
    return [(cx + w * (k / n - 0.5), cy - sag * (1 - (2 * k / n - 1) ** 2)) for k in range(n + 1)]


def smooth_path(pts, n=6):
    """a Catmull-Rom curve through 3D points (n points per span), for tubes that bend smoothly."""
    P = [V(p) for p in pts]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return [tuple(p) for p in out]


# how a flat thing stands: its face turned a little left of the camera (so its right rim shows) and tilted up past it
# (so its lower rim shows). Faces that look straight at the camera get half the key light and mirror the lilac
# horizon; faces tilted up 40 degrees or more take the key and mirror the cream sky (toyui_look's rig and world).
FACE_AZ, FACE_EL = 14.0, 42.0

def cam_axes():
    """the icon camera's right and up vectors (toyui_look.camera's construction)."""
    k = TL.KINDS['icon']
    az, el = math.radians(k['az']), math.radians(k['el'])
    view = V((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    q = (-view).to_track_quat('-Z', 'Y')
    return q @ V((1, 0, 0)), q @ V((0, 1, 0))


def stand(objs, az=FACE_AZ, el=FACE_EL, loc=(0, 0, 0)):
    """stand up a flat thing modelled facing +z: its face looks az degrees round from the front, el up, and is rolled
    about its own face so that its horizontal stays level on the screen (a mouth, an arrow's shaft)."""
    right, up = cam_axes()
    base = Matrix.Rotation(math.radians(az), 3, 'Z') @ Matrix.Rotation(math.radians(90 - el), 3, 'X')
    roll = 0.0
    for _ in range(6):
        x = base @ Matrix.Rotation(roll, 3, 'Z') @ V((1, 0, 0))
        roll -= math.atan2(x.dot(up), x.dot(right))
    g = IC.group(objs, loc=loc)
    g.matrix_world = Matrix.Translation(V(loc)) @ (base @ Matrix.Rotation(roll, 3, 'Z')).to_4x4()
    return g


def to_mesh(o):
    """a curve (or any object) as a plain mesh object in its place."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    n = IC.link(bpy.data.objects.new(o.name + '-m', me))
    n['from_curve'] = o.type in ('CURVE', 'FONT')
    n.matrix_world = o.matrix_world.copy()
    bpy.data.objects.remove(o, do_unlink=True)
    return n


def two_tone(o, front, side, thresh=0.6):
    """faces looking along local +z take `front`, the rest `side` (a mesh object)."""
    me = o.data
    me.materials.clear()
    me.materials.append(front)
    me.materials.append(side)
    for p in me.polygons:
        p.material_index = 0 if p.normal.z > thresh else 1
    return o


def corner_radius(poly, r):
    """the smallest radius fillet_poly really gives the convex corners of a polygon (it clamps at short edges)."""
    out = r
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    for i in range(n):
        p0, p1, p2 = V(poly[i - 1]), V(poly[i]), V(poly[(i + 1) % n])
        d1, d2 = p0 - p1, p2 - p1
        if (d2.x * d1.y - d2.y * d1.x) * area < 0:   # (a concave corner: the bevel's inward offset only widens it)
            continue
        ang = math.acos(max(-1.0, min(1.0, d1.normalized().dot(d2.normalized()))))
        t = min(r / math.tan(ang / 2), d1.length * 0.48, d2.length * 0.48)
        out = min(out, t * math.tan(ang / 2))
    return out


def slab2d(name, poly, depth, bevel, material, fillet, **kw):
    """an extruded outline with rounded edges (icons.py shape2d); every convex corner's fillet must stay larger than
    the bevel, or the bevel's inward offset pinches it into a dimple."""
    rr = corner_radius(poly, fillet)
    assert rr > bevel, (name, rr, bevel)
    return IC.shape2d(name, poly, depth, bevel, material, fillet=fillet, **kw)


def star_shape(R, r, fillet, n=5):
    return IC.fillet_poly(IC.star_poly(R, r, n=n), fillet, n=10)


def face_feats(prefix, surf, eyes=(0.15, 0.06, 0.055, 0.075), blush=None):
    """the people's face on a dome: two glossy ink oval eyes, optional blush cheeks (x, y, rx, ry, colour)."""
    out = []
    ex, ey, rx, ry = eyes
    for sx in (-1, 1):
        z, nrm = surf(sx * ex, ey)
        out.append(ellipsoid(f'{prefix}-eye{sx}', V((sx * ex, ey, z)) - nrm * 0.006, (rx, ry, 0.036),
                             M('ink', GLOSS), normal=nrm))
    if blush:
        bx, by, brx, bry, col = blush
        for sx in (-1, 1):
            z, nrm = surf(sx * bx, by)
            out.append(ellipsoid(f'{prefix}-blush{sx}', V((sx * bx, by, z)) - nrm * 0.006, (brx, bry, 0.012),
                                 M(col), normal=nrm, segs=32, rings=12))
    return out

# ---------------------------------------------------------------------------------------------- the occlusion bake
AO = dict(rays=64, dist=0.2, gain=2.4, gamma=0.85, low=0.35, edge=0.06,
          tint=float(_arg('--aotint', '0.6')))   # (how much of the occlusion's lilac shows: on gold and green the full
                                                 #  lilac goes muddy; kit_mat's own `ao`)
RAYS = PP._cos_dirs(AO['rays'])

def pal_of(mat):
    """(palette name, surface id) of a TL.mat material ('toyui_<name>_<surf>')."""
    base, surf = mat.name[len('toyui_'):].rsplit('_', 1)
    return base, int(surf)


def bake(objs):
    """every modelled piece -> a kit model in world space: COLOR_0 = the palette colour (linear) and the occlusion baked
    from the whole icon (people.py's recipe), uv.x = the surface id, the kits' material. Pieces already on the kit
    material (people kit parts) keep their own."""
    dg = bpy.context.evaluated_depsgraph_get()
    work = []
    for o in objs:
        if any(s.material and s.material.name.startswith('toyui_kit') for s in o.material_slots):
            continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        bm = bmesh.new()
        bm.from_mesh(me)
        # long edges split, so the occlusion has vertices to land on (flat faces stay flat); not a curve's: its bevel
        # is fine already and its flat caps are fans of slivers that splitting only spoils
        for _ in range(0 if o.type in ('CURVE', 'FONT') or o.get('from_curve') else 5):
            long = [e for e in bm.edges if e.calc_length() > AO['edge']]
            if not long:
                break
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
        bm.normal_update()
        bm.to_mesh(me)
        bm.free()
        work.append((o, me))
    verts, polys = [], []
    done = {w[0].name for w in work}
    for o in visible():
        if o.name in done:
            continue
        m = bpy.data.meshes.new_from_object(o.evaluated_get(dg))   # (kit parts occlude too)
        m.transform(o.matrix_world)
        b = len(verts)
        verts += [v.co.copy() for v in m.vertices]
        polys += [[i + b for i in p.vertices] for p in m.polygons]
        bpy.data.meshes.remove(m)
    for _, me in work:
        b = len(verts)
        verts += [v.co.copy() for v in me.vertices]
        polys += [[i + b for i in p.vertices] for p in me.polygons]
    tree = BVHTree.FromPolygons(verts, polys, epsilon=0.0)
    dist = AO['dist']
    out = []
    for o, me in work:
        nv = len(me.vertices)
        occ = np.zeros(nv)
        for v in me.vertices:
            n = v.normal
            q = n.to_track_quat('Z', 'Y').to_matrix()
            org = v.co + n * 0.002
            s = 0.0
            for d in RAYS:
                hit = tree.ray_cast(org, q @ d, dist)
                if hit[0] is not None and hit[3] > 0.003:   # (grazing hits on its own surface do not count)
                    s += 1.0 - hit[3] / dist
            occ[v.index] = s / len(RAYS)
        a = 1.0 - (1.0 - AO['low']) * np.minimum(1.0, AO['gain'] * occ) ** AO['gamma']
        if o.get('no_ao'):
            a[:] = 1.0
        # a light smoothing over each surface's neighbours
        e = np.zeros(len(me.edges) * 2, dtype=np.int64)
        me.edges.foreach_get('vertices', e)
        e = e.reshape(-1, 2)
        acc, cnt = np.zeros(nv), np.zeros(nv)
        np.add.at(acc, e[:, 0], a[e[:, 1]]); np.add.at(acc, e[:, 1], a[e[:, 0]])
        np.add.at(cnt, e[:, 0], 1); np.add.at(cnt, e[:, 1], 1)
        a = np.where(cnt > 0, 0.6 * a + 0.4 * acc / np.maximum(cnt, 1), a)
        a = np.clip(a, AO['low'], 1.0)
        info = [pal_of(m) for m in me.materials]
        nl = len(me.loops)
        lv = np.zeros(nl, dtype=np.int64)
        me.loops.foreach_get('vertex_index', lv)
        lm = np.zeros(nl, dtype=np.int64)
        for p in me.polygons:
            lm[p.loop_start:p.loop_start + p.loop_total] = p.material_index
        rgb = np.array([TL.lin(c)[:3] for c, _ in info])
        surf = np.array([s for _, s in info], dtype=np.float64)
        col = np.concatenate([rgb[lm], a[lv][:, None]], 1).astype(np.float32)
        ca = me.color_attributes.new('Color', 'FLOAT_COLOR', 'CORNER')
        ca.data.foreach_set('color', col.ravel())
        while me.uv_layers:   # (curves bring a UV map of their own: the surface id must be the only one)
            me.uv_layers.remove(me.uv_layers[0])
        uv = me.uv_layers.new(name='UVMap')
        uvs = np.stack([(surf[lm] + 0.5) / 16.0, np.full(nl, 0.5)], 1).astype(np.float32)
        uv.data.foreach_set('uv', uvs.ravel())
        me.materials.clear()
        me.materials.append(TL.kit_mat(AO['tint']))
        for p in me.polygons:
            p.material_index = 0
        n = IC.link(bpy.data.objects.new(o.name, me))
        o.hide_render = True
        out.append(n)
    return out

# ---------------------------------------------------------------------------------------------- 1 the sun
def taper(y0, a, y1, b, n=12):
    """the outline round two circles on the y axis (radius a at y0, b at y1; a > b): a tapered ray, round at both
    ends, counter-clockwise."""
    ny = (a - b) / (y1 - y0)
    al = math.atan2(ny, math.sqrt(1 - ny * ny))
    tip = [(b * math.cos(t), y1 + b * math.sin(t)) for t in
           (al + (math.pi - 2 * al) * i / n for i in range(n + 1))]
    base = [(a * math.cos(t), y0 + a * math.sin(t)) for t in
            (math.pi - al + (math.pi + 2 * al) * i / n for i in range(n + 1))]
    return tip + base


@icon('sun', ['assets/ui4/sun.webp'], 'a warm gold sun with eight long rounded rays and a happy face')
def _():
    R, hf, m = 0.45, 0.2, 2.3
    body = disc_pillow('sun', R, hf, 0.08, M('ui_gold_lt', GLOSS), m=m)
    surf = lambda x, y: dome_z(x, y, R, hf, m)
    parts = [body]
    # plump tapered rays with round tips, wide where they leave the body and out to ~0.72 (a sun's silhouette, not a
    # cog's: the deep V between two rays is what reads)
    for k in range(8):
        a = math.radians(90 + 45 * k)
        ca, sa = math.cos(a - math.pi / 2), math.sin(a - math.pi / 2)
        poly = [(x * ca - y * sa, x * sa + y * ca) for x, y in taper(0.36, 0.2, 0.66, 0.065)]
        parts.append(pillow(f'ray{k}', poly, 0.1, 0.07, M('ui_gold', GLOSS), m=2.0, steps=14,
                            centre=(0.54 * math.cos(a), 0.54 * math.sin(a)), z0=-0.02))
    parts += face_feats('sun', surf, eyes=(0.145, 0.075, 0.056, 0.075), blush=(0.28, -0.04, 0.075, 0.048, 'blush_2'))
    parts += grin('sun', surf, 0.16, -0.065, 0.097)
    stand(parts)

# ---------------------------------------------------------------------------------------------- 2 the moon
@icon('moon', ['assets/icons/ui-moon.webp', 'assets/icons/ui-moon.png'],
      'a chunky pale-gold crescent moon, asleep, with a little twinkling star')
def _():
    D = 0.3
    moon = IC.shape2d('moon', IC.crescent_poly(Rc=0.33, wmax=0.42, wmin=0.2, a0=62, a1=298), D, 0.09,
                      M('ui_gold_lt', GLOSS), front=False)   # (its tips are round, 0.1 in radius: more than the bevel)
    zf = D / 2
    flat = lambda x, y: (zf, V((0, 0, 1)))
    parts = [moon]
    for k, cx in enumerate((-0.43, -0.26)):
        parts += stroke_on(f'eye{k}', arc_pts(cx, 0.07, 0.1, 0.035, n=10), 0.022, M('ink', GLOSS), flat, lift=0.006)
    parts += stroke_on('mouth', arc_pts(-0.345, -0.08, 0.08, 0.025, n=10), 0.02, M('ink', GLOSS), flat, lift=0.006)
    for k, cx in enumerate((-0.47, -0.22)):
        parts.append(ellipsoid(f'blush{k}', (cx, -0.03, zf), (0.05, 0.032, 0.014), M('blush_2'), segs=32, rings=12))
    star = pillow('star', star_shape(0.17, 0.05, 0.02, n=4), 0.05, 0.05, M('milk', TL.GLOW), m=2.2)   # (a twinkle)
    star.location = (0.26, 0.06, 0.02)
    parts.append(star)
    stand(parts)

# ---------------------------------------------------------------------------------------------- 3 the chef's hat
def kit_part(kit, name, colours, levels=2):
    """a copy of a people kit part, its colour slots painted (people.py SLOTS from uv_layers[1].u), smooth and
    subdivided."""
    src = kit[name]
    o = src.copy()
    o.data = src.data.copy()
    bpy.context.scene.collection.objects.link(o)
    o.hide_render = False
    me = o.data
    uv1 = me.uv_layers[1].data
    col = me.color_attributes[0]
    corner = col.domain == 'CORNER'
    for poly in me.polygons:
        for li in poly.loop_indices:
            slot = PP.SLOTS[int(uv1[li].uv[0] * 16)]
            if slot != 'fixed' and slot in colours:
                rgb = TL.lin(colours[slot])
                k = li if corner else me.loops[li].vertex_index
                a = col.data[k].color[3]
                col.data[k].color = (rgb[0], rgb[1], rgb[2], a)
    for pl in me.polygons:
        pl.use_smooth = True
    sub = o.modifiers.new('sub', 'SUBSURF')
    sub.levels = sub.render_levels = levels
    return o


def cam_flat():
    """the camera's right and away directions laid flat on the ground."""
    right, _up = cam_axes()
    right = V((right.x, right.y, 0)).normalized()
    return right, V((-right.y, right.x, 0))


@icon('chef', ['assets/ui4/chef.webp'], "the owner's toque with the cherry band (the people kit's hat_toque), crowned "
      "with puffs")
def _():
    kit = TL.import_glb(TL.kit_path('people'))
    hat = kit_part(kit, 'hat_toque', dict(hat='milk', hat2='cherry'))
    # the toque as worn is squat (a band and a low puff on a big head seen from above): alone it reads as a cushion.
    # Drawn up 1.3x and crowned with puffs of the same milk cloth, it has the chef's hat's bumpy top.
    me = hat.data
    zs = [v.co.z for v in me.vertices]
    z0, z1 = min(zs), max(zs)
    for v in me.vertices:
        v.co.z = z0 + (v.co.z - z0) * 1.3
    ztop = z0 + (z1 - z0) * 1.3
    cx = sum(v.co.x for v in me.vertices) / len(me.vertices)
    cy = sum(v.co.y for v in me.vertices) / len(me.vertices)
    R = max(math.hypot(v.co.x - cx, v.co.y - cy) for v in me.vertices)
    right, back = cam_flat()
    c = V((cx, cy, ztop))
    cloth = M('milk', TL.CLOTH)
    parts = [hat]
    puffs = ((-0.52, 0.25, -0.2, 0.42), (0.52, 0.25, -0.2, 0.42), (0.0, 0.4, -0.1, 0.46),       # (across the camera,
             (-0.5, -0.12, -0.24, 0.42), (0.0, -0.1, -0.12, 0.48), (0.5, -0.12, -0.24, 0.42))    #  back; up; radius)
    for k, (dx, dy, dz, r) in enumerate(puffs):
        parts.append(ellipsoid(f'puff{k}', c + right * dx * R + back * dy * R + V((0, 0, dz * R)),
                               (r * R, r * R, r * R * 0.9), cloth))
    return parts

# ---------------------------------------------------------------------------------------------- 4 cash
@icon('cash', ['assets/ui4/cash.webp'], 'a chunky stack of green banknotes with a gold band and a stamp')
def _():
    parts = []
    T, W, D = 0.1, 1.2, 0.64
    notes = [(0.035, 0.025, -5, 'ui_green'), (-0.025, -0.02, 4, 'ui_green_lt'), (0.02, 0.012, -3, 'ui_green'),
             (-0.012, -0.01, 2, 'ui_green_lt'), (0.0, 0.0, 0, 'ui_green_lt')]
    for i, (dx, dy, rz, c) in enumerate(notes):
        parts.append(IC.rbox(f'note{i}', (W, D, T), 0.04, M(c, GLOSS), segs=6, loc=(dx, dy, T / 2 + i * T * 1.02),
                             rot=(0, 0, rz)))
    top = len(notes) * T * 1.02
    # the top note's printing as raised enamel: a frame inset from its edge and a round stamp
    fo = IC.fillet_poly([(-W / 2 + 0.07, -D / 2 + 0.07), (W / 2 - 0.07, -D / 2 + 0.07), (W / 2 - 0.07, D / 2 - 0.07),
                         (-W / 2 + 0.07, D / 2 - 0.07)], 0.05, n=6)
    fi = IC.fillet_poly([(-W / 2 + 0.13, -D / 2 + 0.13), (W / 2 - 0.13, -D / 2 + 0.13), (W / 2 - 0.13, D / 2 - 0.13),
                         (-W / 2 + 0.13, D / 2 - 0.13)], 0.03, n=6)
    parts.append(IC.shape2d('frame', [fo, fi[::-1]], 0.05, 0.012, M('ui_green', GLOSS), front=False,
                            loc=(0, 0, top - 0.008)))
    st = disc_pillow('stamp', 0.14, 0.05, 0.01, M('ui_green_dk', GLOSS), m=2.4)
    st.location = (-0.24, 0, top - 0.005)
    parts.append(st)
    parts.append(IC.rbox('band', (0.24, D + 0.07, top + 0.07), 0.05, M('ui_gold', GLOSS), segs=6,
                         loc=(0.26, 0, top / 2)))
    IC.group(parts, rot=(22, 0, 18))

# ---------------------------------------------------------------------------------------------- 5 the coin
@icon('coin', ['assets/ui4/coin.webp'], 'a thick gold coin: a light rim, a deep amber field and a big light star '
      'raised high on it')
def _():
    T, Rf = 0.14, 0.06   # the rim's half thickness, the field's (sunk 0.08 inside the rim)
    prof = ([(0.37, -T)] + IC.arc(0.43, -T + 0.07, 0.07, -90, 0, 8) + IC.arc(0.43, T - 0.07, 0.07, 0, 90, 8) +
            IC.arc(0.37, T - 0.04, 0.04, 90, 180, 6) + [(0.33, 0.0)] + IC.arc(0.37, -T + 0.04, 0.04, 180, 270, 6))
    rim = IC.lathe('rim', prof, M('ui_gold_lt', GLOSS), segs=72, sharp=0)
    # the field deep (ui_gold_dk): the light star stands out of it at 28 px, the way the painted coin's does
    face = IC.disc('face', 0.38, 2 * Rf, 0.02, M('ui_gold_dk', GLOSS), segs=72, z0=-Rf)
    star = pillow('star', star_shape(0.27, 0.135, 0.04), 0.12, 0.02, M('ui_gold_lt', GLOSS), m=3.0, z0=Rf - 0.005)
    stand([rim, face, star], -6, 40)

# ---------------------------------------------------------------------------------------------- 6 gems
def gem(name, material, scale=1.0, n=8, pav=0.42):
    """a cut gem, a chunky brilliant: a table, a crown of triangular facets (table, star ring, girdle: each ring turned
    half a facet from the next), a girdle band, a pavilion of triangular facets down to a small culet `pav` below. The
    facets are flat and crisp (each catches the light its own way: the sparkle); no baked occlusion on them, it would
    smear the facets into each other."""
    s = scale
    bm = bmesh.new()
    def ring(r, z, half):
        off = math.pi / n if half else 0.0
        return [bm.verts.new((r * s * math.cos(2 * math.pi * i / n + off), r * s * math.sin(2 * math.pi * i / n + off),
                              z * s)) for i in range(n)]
    def strip(A, B):    # A's points at whole facets, B's half a facet on
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((A[i], A[j], B[i]))
            bm.faces.new((B[i], A[j], B[j]))
    T, Sr, G1, G0 = ring(0.27, 0.27, False), ring(0.43, 0.17, True), ring(0.5, 0.08, False), ring(0.5, 0.01, False)
    P, C = ring(0.25, -0.24 * pav / 0.42, True), ring(0.06, -pav, False)
    bm.faces.new(T)
    strip(T, Sr)
    strip(G1, Sr)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((G1[i], G1[j], G0[j], G0[i]))
    strip(G0, P)
    strip(C, P)
    bm.faces.new(C[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = False
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(material)
    o = IC.link(bpy.data.objects.new(name, me))
    o['no_ao'] = True
    return o


def facet_tones(o, cols):
    """paint a gem's flat facets in three tones by how they face the key light (the icon rig's key, from the screen's
    upper left): the facets turned to it light, the side ones the gem's colour, those turned away deep. A painted
    gem's facets read at 26 px because of exactly this; left to the glass's reflections they blur into one violet."""
    r, u = cam_axes()
    b = r.cross(u)
    key = (r * -0.62 + u * 0.62 + b * 0.48).normalized()
    me = o.data
    me.materials.clear()
    for c in cols:
        me.materials.append(M(c, GLOSS))
    R = o.matrix_world.to_3x3()
    top = (R @ V((0, 0, 1))).normalized()
    for p in me.polygons:
        n = (R @ p.normal).normalized()
        d = n.dot(key)
        if n.dot(top) > 0.98:     # (the table: the brightest face)
            p.material_index = 0
        else:
            p.material_index = 0 if d > 0.5 else 1 if d > 0.05 else 2


def gem_at(o, loc, back=0.0, spin=0.0):
    """stand a gem at loc, spun about its axis, its top tipped away from the camera by `back` degrees (about the
    camera's right axis)"""
    r, _u = cam_axes()
    o.matrix_world = (Matrix.Translation(V(loc)) @ Matrix.Rotation(math.radians(-back), 4, r) @
                      Matrix.Rotation(math.radians(spin), 4, 'Z'))
    return o


@icon('gems', ['assets/ui4/gems.webp'], 'one big brilliant-cut violet gem nearly side on (a thin table, a wide crown, '
      'a deep pointed pavilion: the classic diamond), its facets in three tones, a white sparkle')
def _():
    # One stone, nearly side on (its top tipped back so the 24-degree camera sees it from about 8 degrees above): the
    # table a thin band on top, the crown a wide trapezoid, the pavilion a deep V (deeper than a real brilliant's: an
    # icon's diamond), a facet's edge to the camera. One compact shield of a silhouette that reads as "gem" at 26 px
    # on the cream plate, on the mustard and mint buttons and greyed on a disabled one; a cluster (the first passes)
    # read as a bow or an X there, and small stones at its foot as feet. The facets painted in three tones by the key
    # (facet_tones: the crown's lit facets near white, the pavilion's far side deep), the sparkle on its shoulder.
    right, back = cam_flat()
    at = lambda dx, dy, z: tuple(right * dx + back * dy + V((0, 0, z)))
    big = gem_at(gem('big', M('ui_gem', GLOSS), 1.0, pav=0.6), at(0.0, 0.0, 0.6), back=16, spin=22.5 + 30)
    facet_tones(big, ['ui_gem_lt', 'ui_gem', 'ui_gem_dk'])
    sp = pillow('sparkle', star_shape(0.2, 0.05, 0.02, n=4), 0.04, 0.04, M('milk', TL.GLOW), m=2.2)
    stand([sp], loc=at(-0.3, -0.12, 0.98))

# ---------------------------------------------------------------------------------------------- 7 the trophy
@icon('trophy', ['assets/ui4/trophy.webp'], 'a gold cup with two chunky handles and a star on a two-step wood base')
def _():
    g = M('ui_gold', GLOSS)        # (the rich gold for the cup, the light one for the star and the plate)
    wd = M('wood_dk', GLOSS)
    parts = [IC.rbox('step1', (0.84, 0.62, 0.18), 0.06, wd, segs=6, loc=(0, 0, 0.09)),
             IC.rbox('step2', (0.6, 0.46, 0.16), 0.055, wd, segs=6, loc=(0, 0, 0.25)),
             IC.rbox('plate', (0.44, 0.07, 0.1), 0.028, M('ui_gold_lt', GLOSS), segs=4, loc=(0, -0.31, 0.09))]
    prof = [(0.0, 0.33)] + IC.arc(0.19, 0.365, 0.035, -90, 90, 8) + [(0.12, 0.41), (0.085, 0.45), (0.08, 0.49),
            (0.13, 0.52), (0.08, 0.555), (0.085, 0.6)]
    # the bowl: out from the stem, up to a thick rolled lip, the inside down to a shallow bottom
    outer = [(0.2, 0.62), (0.32, 0.67), (0.41, 0.77), (0.455, 0.92), (0.47, 1.07), (0.472, 1.16)]
    bowl = outer + IC.arc(0.432, 1.19, 0.045, -40, 180, 8)[1:] + [(0.38, 1.15), (0.31, 1.09), (0.0, 1.04)]
    parts.append(IC.lathe('cup', prof + bowl, g, segs=72, sharp=0))
    for s in (1, -1):
        # chunky ear handles: a fat tube round a wide loop, from under the lip down into the bowl
        pts = smooth_path([(s * x, 0, z) for x, z in ((0.39, 1.09), (0.58, 1.13), (0.72, 1.04), (0.75, 0.9),
                                                      (0.68, 0.75), (0.51, 0.67), (0.29, 0.67))], 6)
        parts.append(tube(f'handle{s}', pts, 0.088, g))
    # a big light star on a flat deeper star (its painted rim), both wrapped onto the bowl: it reads at 28 px
    def r_at(z):
        z = min(max(z, outer[0][1]), outer[-1][1])
        for (r0, z0), (r1, z1) in zip(outer, outer[1:]):
            if z <= z1:
                return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    mw = Matrix.Translation(V((0, 0, 0.9))) @ Matrix.Rotation(math.radians(90 - 16), 4, 'X')
    for nm, R, mat, hf, m, lift in (('starbed', 0.31, 'ui_gold_dk', 0.035, 4.0, 0.0),
                                    ('star', 0.265, 'ui_gold_lt', 0.12, 2.6, 0.03)):
        st = pillow(nm, star_shape(R, R / 2, 0.032 * R / 0.2), hf, 0.08, M(mat, GLOSS), m=m)
        inv = mw.inverted()
        for v in st.data.vertices:
            w0 = mw @ V((v.co.x, v.co.y, 0.0))
            ys = -math.sqrt(max(r_at(w0.z) ** 2 - w0.x ** 2, 0.0))
            w = mw @ v.co
            w.y += ys + 0.012 - lift - w0.y
            v.co = inv @ w
        st.matrix_world = mw
        parts.append(st)
    IC.group(parts, rot=(-14, 0, 24))    # (its top leaning away: the bowl's front, the star, face the camera)

# ---------------------------------------------------------------------------------------------- 8 the star
@icon('star', ['assets/ui4/star.webp'], 'a pillowy rounded five-point gold star')
def _():
    # (the light gold: ui_gold alone reads orange, bronze, once it is shaded)
    s = pillow('star', star_shape(0.52, 0.27, 0.07), 0.21, 0.1, M('ui_gold_lt', GLOSS), m=2.1, steps=16)
    stand([s])

# ---------------------------------------------------------------------------------------------- 9, 10 the calendars
def calendar_pad():
    W, H, D = 0.92, 0.84, 0.22
    parts = [IC.rbox('pad', (W, D, H), 0.07, M('cream_lt'), segs=6, loc=(0, 0, H / 2))]
    parts.append(IC.rbox('binding', (W + 0.06, D + 0.08, 0.22), 0.08, M('cherry', GLOSS), segs=6, loc=(0, 0, H + 0.04)))
    for s in (-1, 1):
        r = torus(f'ring{s}', 0.1, 0.05, M('chrome', CHROME), segs=48, rsegs=20)
        r.location = (s * 0.27, 0, H + 0.16)
        r.rotation_euler = (0, math.radians(90), 0)
        parts.append(r)
    return parts, W, H, D


@icon('calendar', ['assets/ui4/calendar.webp'],
      'a cream desk calendar pad with a cherry binding, chrome rings and a gold star')
def _():
    parts, W, H, D = calendar_pad()
    st = pillow('star', star_shape(0.27, 0.135, 0.035), 0.1, 0.02, M('ui_gold', GLOSS), m=2.6)
    st.location = (0, -D / 2, H * 0.44)
    st.rotation_euler = (math.radians(90), 0, 0)
    parts.append(st)
    IC.group(parts, rot=(-30, 0, 22))


@icon('daily', ['assets/ui4/daily.webp'], 'the daily-gift calendar: a page of mint squares and a gold bow on top')
def _():
    parts, W, H, D = calendar_pad()
    q = 0.16
    for r in range(2):
        for c in range(3):
            parts.append(IC.rbox(f'sq{r}{c}', (q, 0.08, q), 0.04, M('mint', GLOSS), segs=4,
                                 loc=((c - 1) * (q + 0.06), -D / 2 - 0.01, H * 0.56 - r * (q + 0.06))))
    parts += bow('bow', M('ui_gold', GLOSS), (0, -0.1, H + 0.14), 1.25)
    IC.group(parts, rot=(-30, 0, 22))

# ---------------------------------------------------------------------------------------------- 11 mail
@icon('mail', ['assets/ui4/mail.webp'], 'a pillowy milk envelope, its cream flap raised, with a cherry wax seal')
def _():
    W, H = 1.12, 0.74
    rect = IC.fillet_poly([(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)], 0.1, n=8)
    body = pillow('envelope', rect, 0.08, 0.05, M('milk', GLOSS), m=3.6, steps=14)
    flap = IC.fillet_poly([(-W / 2 + 0.07, H / 2 - 0.07), (W / 2 - 0.07, H / 2 - 0.07), (0.0, -0.08)], 0.05, n=8)
    fl = IC.shape2d('flap', flap, 0.12, 0.035, M('cream', GLOSS), front=False, loc=(0, 0, 0.085))   # (0.065 proud)
    wax = [((0.15 + 0.015 * math.cos(9 * a)) * math.cos(a), (0.15 + 0.015 * math.cos(9 * a)) * math.sin(a))
           for a in (2 * math.pi * k / 90 for k in range(90))]
    seal = pillow('seal', wax, 0.08, 0.01, M('cherry', GLOSS), m=2.4, z0=0.13)
    seal.location = (0, -0.07, 0)
    ring = torus('seal-ring', 0.08, 0.02, M('cherry', GLOSS), segs=48, rsegs=12)
    ring.location = (0, -0.07, 0.2)
    stand([body, fl, seal, ring])

# ---------------------------------------------------------------------------------------------- 12 the gear
@icon('gear', [], 'the settings gear: chrome, eight rounded teeth, a mint hub')
def _():
    pts = []
    n = 8
    for k in range(n):
        a0 = 2 * math.pi * k / n
        for (da, r) in ((-0.5, 0.39), (-0.31, 0.39), (-0.2, 0.53), (0.2, 0.53), (0.31, 0.39)):
            a = a0 + da * 2 * math.pi / n
            pts.append((r * math.cos(a), r * math.sin(a)))
    pts = IC.fillet_poly(pts, 0.075, n=8)
    g = IC.shape2d('gear', [pts, IC.circle_poly(0.17, 48)], 0.26, 0.065, M('chrome', CHROME), front=False)
    hub = disc_pillow('hub', 0.21, 0.2, 0.05, M('mint', GLOSS), m=2.4)
    stand([g, hub])

# ---------------------------------------------------------------------------------------------- 13 the gift
def bow(name, material, at, scale=1.0):
    """a chunky ribbon bow: two loops, a knot, two short tails."""
    s = scale
    out = []
    for sx in (-1, 1):
        loop = [(0.17 * math.cos(math.radians(a)), 0, 0.1 * math.sin(math.radians(a))) for a in range(0, 361, 15)]
        t = tube(f'{name}-loop{sx}', loop, 0.06, material)
        t.scale = (s, s, s)
        t.rotation_euler = (0, math.radians(-sx * 28), math.radians(sx * 10))
        t.location = V(at) + V((sx * 0.16 * s, 0, 0.07 * s))
        out.append(t)
        out.append(capsule(f'{name}-tail{sx}', V(at) + V((sx * 0.03, -0.04, 0.0)) * s,
                           V(at) + V((sx * 0.17, -0.1, -0.14)) * s, 0.05 * s, material))
    out.append(ellipsoid(f'{name}-knot', V(at) + V((0, -0.01, 0.04 * s)), (0.09 * s, 0.08 * s, 0.085 * s), material))
    return out


@icon('gift', ['assets/ui4/gift.webp'], 'a cherry gift box with a gold ribbon both ways and a big gold bow')
def _():
    S, Hb = 0.8, 0.54
    box = M('cherry', GLOSS)
    rib = M('ui_gold', GLOSS)
    parts = [IC.rbox('box', (S, S, Hb), 0.06, box, segs=6, loc=(0, 0, Hb / 2)),
             IC.rbox('lid', (S + 0.1, S + 0.1, 0.2), 0.07, box, segs=6, loc=(0, 0, Hb + 0.04)),
             IC.rbox('rib-a', (0.2, S + 0.05, Hb - 0.02), 0.035, rib, segs=4, loc=(0, 0, Hb / 2 - 0.01)),
             IC.rbox('rib-b', (S + 0.05, 0.2, Hb - 0.02), 0.035, rib, segs=4, loc=(0, 0, Hb / 2 - 0.01)),
             IC.rbox('rib-c', (0.21, S + 0.15, 0.22), 0.04, rib, segs=4, loc=(0, 0, Hb + 0.04)),
             IC.rbox('rib-d', (S + 0.15, 0.21, 0.22), 0.04, rib, segs=4, loc=(0, 0, Hb + 0.04))]
    parts += bow('bow', rib, (0, 0, Hb + 0.16), 1.3)
    IC.group(parts, rot=(-6, 0, 8))

# ---------------------------------------------------------------------------------------------- 14 the quest clipboard
@icon('quest', ['assets/ui4/quest.webp'], 'a chunky clipboard: wood board, chrome clip, milk paper with a green tick')
def _():
    W, H, T = 0.84, 1.06, 0.1
    ch = M('chrome', CHROME)
    parts = [IC.rbox('board', (W, H, T), 0.045, M('wood', GLOSS), segs=6),
             IC.rbox('paper', (W - 0.16, H - 0.26, 0.04), 0.02, M('milk'), segs=4, loc=(0, -0.06, T / 2)),
             IC.rbox('clip', (0.46, 0.18, 0.14), 0.06, ch, segs=6, loc=(0, H / 2 - 0.07, T / 2 + 0.04))]
    ring = torus('clip-ring', 0.08, 0.035, ch, segs=40, rsegs=16)
    ring.location = (0, H / 2 + 0.06, T / 2 + 0.02)
    ring.rotation_euler = (math.radians(90), 0, 0)
    parts.append(ring)
    tick = IC.stroke([(-0.21, -0.03), (-0.06, -0.19), (0.23, 0.15)], 0.16)
    parts.append(slab2d('tick', tick, 0.14, 0.045, M('ui_green', GLOSS), 0.06, front=False,
                        loc=(0, -0.06, T / 2 + 0.07)))
    stand(parts, FACE_AZ, 36)

# ---------------------------------------------------------------------------------------------- 15 the lock
@icon('lock', ['assets/ui4/lock.webp'], 'a padlock: chunky chrome shackle, mustard body, ink keyhole')
def _():
    sh = [(-0.22, 0, 0.45)] + [(0.22 * math.cos(math.radians(a)), 0, 0.72 + 0.22 * math.sin(math.radians(a)))
                                for a in range(180, -1, -10)] + [(0.22, 0, 0.45)]
    parts = [tube('shackle', sh, 0.09, M('chrome', CHROME)),
             IC.rbox('body', (0.8, 0.38, 0.64), 0.12, M('mustard', GLOSS), segs=8, loc=(0, 0, 0.32)),
             IC.shape2d('keyhole-c', IC.circle_poly(0.1, 32, cy=0.06), 0.06, 0.015, M('ink', GLOSS),
                        loc=(0, -0.195, 0.3)),
             slab2d('keyhole-s', [(-0.045, 0.03), (0.045, 0.03), (0.07, -0.18), (-0.07, -0.18)], 0.06, 0.015,
                    M('ink', GLOSS), 0.025, loc=(0, -0.195, 0.3))]
    IC.group(parts, rot=(-14, 0, 20))

# ---------------------------------------------------------------------------------------------- 16 the hammer
@icon('hammer', ['assets/ui4/hammer.webp'], "the builder's chunky hammer: wood handle, cherry grip, chrome head")
def _():
    ch = M('chrome', CHROME)
    parts = [capsule('handle', (0, 0, -0.38), (0, 0, 0.36), 0.11, M('wood', GLOSS)),
             capsule('grip', (0, 0, -0.46), (0, 0, -0.12), 0.135, M('cherry', GLOSS))]
    # the head: a block with a round striking face to the right and a stubby claw curling down to the left
    tip = [(-0.47 + 0.085 * math.cos(math.radians(a)), 0.37 + 0.085 * math.sin(math.radians(a)))
           for a in range(150, 331, 30)]
    head = [(-0.14, 0.3), (0.2, 0.3), (0.2, 0.64), (-0.14, 0.64), (-0.3, 0.61), (-0.43, 0.53)] + tip + \
           [(-0.33, 0.41), (-0.14, 0.46)]
    parts.append(slab2d('head', head, 0.28, 0.07, ch, 0.095))
    face = IC.disc('face', 0.19, 0.18, 0.06, ch, segs=56)
    face.location = (0.16, 0, 0.47)
    face.rotation_euler = (0, math.radians(90), 0)
    parts.append(face)
    IC.group(parts, rot=(-10, 32, 28))

# ---------------------------------------------------------------------------------------------- 17 the stopwatch
@icon('stopwatch', ['assets/ui4/stopwatch.webp'],
      'a stopwatch: cherry case, cream face, ink ticks and hand, chrome button')
def _():
    ch = M('chrome', CHROME)
    ink = M('ink', GLOSS)
    case = disc_pillow('case', 0.48, 0.13, 0.1, M('cherry', GLOSS), m=2.6)
    R, hf, m = 0.37, 0.16, 3.0
    face = disc_pillow('face', R, hf, 0.0, M('cream_lt', GLOSS), m=m)
    surf = lambda x, y: dome_z(x, y, R, hf, m)
    parts = [case, face]
    for k in range(12):
        a = math.radians(90 - 30 * k)
        big = k % 3 == 0
        r0, r1 = (0.21, 0.29) if big else (0.26, 0.29)
        parts += stroke_on(f'tick{k}', [(r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a), r1 * math.sin(a))],
                           0.033 if big else 0.024, ink, surf, lift=0.006)
    parts += stroke_on('hand', [(0.0, 0.0), (0.12, 0.17)], 0.038, M('cherry', GLOSS), surf, lift=0.012)
    parts.append(ellipsoid('hub', (0, 0, hf + 0.01), (0.065, 0.065, 0.04), ink))
    parts.append(capsule('stem', (0, 0.44, 0), (0, 0.56, 0), 0.065, ch))
    parts.append(IC.rbox('button', (0.28, 0.12, 0.17), 0.055, ch, segs=6, loc=(0, 0.6, 0)))
    parts.append(capsule('side', (0.33, 0.33, 0), (0.42, 0.42, 0), 0.055, ch))
    stand(parts)

# ---------------------------------------------------------------------------------------------- 18, 19 the thumbs
def mitten_hand(glove, sleeve, cuff):
    """the people's mitten (a soft slab of a hand) as a fist with its thumb up, out of a sleeve with a cuff, to the
    left; modelled facing the front (-y), the thumb up (+z). For the thumbs it is a glossy vinyl glove: green for yes,
    cherry for no."""
    g = M(glove, GLOSS)
    parts = [blob('fist', (0.08, 0.0, -0.02), (0.31, 0.25, 0.27), g, e1=0.62, e2=0.7),
             blob('fingers', (0.15, -0.1, -0.08), (0.25, 0.17, 0.2), g, e1=0.75, e2=0.75),   # the curled fold
             capsule('thumb', (-0.07, -0.01, 0.1), (-0.04, -0.01, 0.42), 0.12, g, r1=0.105),
             capsule('wrist', (-0.1, 0, -0.04), (-0.36, 0, -0.05), 0.17, g)]
    prof = [(0.0, -0.08)] + IC.arc(0.17, -0.03, 0.05, -90, 0, 6) + IC.arc(0.17, 0.05, 0.05, 0, 90, 6) + [(0.0, 0.1)]
    cf = IC.lathe('cuff', prof, M(cuff, GLOSS), segs=56, sharp=0)
    cf.location = (-0.38, 0, -0.05)
    cf.rotation_euler = (0, math.radians(-90), 0)
    sl = IC.lathe('sleeve', [(0.0, 0.0), (0.19, 0.0), (0.2, 0.16)] + IC.arc(0.15, 0.17, 0.05, 0, 90, 5) +
                  [(0.0, 0.22)], M(sleeve, GLOSS), segs=56, sharp=0)
    sl.location = (-0.47, 0, -0.05)
    sl.rotation_euler = (0, math.radians(-90), 0)
    return parts + [cf, sl]


@icon('thumbup', ['assets/ui4/thumbup.webp'], 'a green vinyl mitten giving a thumbs up, out of a green sleeve '
      'with a cream cuff')
def _():
    IC.group(mitten_hand('ui_green', 'ui_green_dk', 'cream_lt'), rot=(-8, 0, 24))


@icon('thumbdown', ['assets/ui4/thumbdown.webp'], 'a cherry vinyl mitten giving a thumbs down, out of a cherry '
      'sleeve with a cream cuff')
def _():
    IC.group(mitten_hand('cherry', 'cherry_dk', 'cream_lt'), rot=(-8, 180, 24))

# ---------------------------------------------------------------------------------------------- 20 the cloche
@icon('cloche', ['assets/ui4/cloche.webp'], 'a chrome dome with a round knob on a milk plate')
def _():
    ch = M('chrome', CHROME)
    plate = [(0.0, 0.0), (0.3, 0.0), (0.42, 0.04), (0.6, 0.06)] + IC.arc(0.62, 0.1, 0.045, -60, 150, 8)[1:] + \
            [(0.5, 0.1), (0.38, 0.08), (0.0, 0.08)]
    IC.lathe('plate', plate, M('milk', GLOSS), segs=72, sharp=0)
    dome = [(0.49 * math.cos(math.radians(a)), 0.1 + 0.52 * math.sin(math.radians(a)) ** 0.9) for a in range(0, 91, 5)]
    IC.lathe('dome', [(0.47, 0.08)] + dome, ch, segs=72, sharp=0)
    r = torus('lip', 0.48, 0.05, ch)
    r.location = (0, 0, 0.12)
    IC.lathe('neck', [(0.0, 0.58), (0.065, 0.58), (0.055, 0.68), (0.0, 0.68)], ch, segs=40, sharp=0)
    ellipsoid('knob', (0, 0, 0.75), (0.11, 0.11, 0.095), ch)

# ---------------------------------------------------------------------------------------------- 21 the city map
@icon('map', ['assets/ui4/map.webp'],
      'the city: a round toy diorama tile with a tiny diner, a tree and a cherry map pin')
def _():
    IC.lathe('base', IC.disc_prof(0.64, 0.14, 0.05, n=6), M('cream'), segs=72, sharp=0)
    r = torus('rim', 0.6, 0.07, M('leaf', GLOSS), segs=72, rsegs=20)
    r.location = (0, 0, 0.14)
    IC.rbox('path', (0.18, 0.36, 0.03), 0.015, M('stone'), segs=3, loc=(-0.06, -0.4, 0.14))
    # the diner
    W, D, H = 0.54, 0.36, 0.3
    x0, y0, z0 = -0.08, 0.04, 0.14
    IC.rbox('walls', (W, D, H), 0.045, M('cream_lt'), segs=5, loc=(x0, y0, z0 + H / 2))
    IC.rbox('roof', (W + 0.08, D + 0.08, 0.08), 0.035, M('cherry', GLOSS), segs=5, loc=(x0, y0, z0 + H + 0.03))
    IC.rbox('door', (0.11, 0.03, 0.16), 0.02, M('mint', GLOSS), segs=3, loc=(x0, y0 - D / 2 - 0.005, z0 + 0.08))
    n = 5
    for k in range(n):
        x = x0 - W / 2 + 0.02 + (W - 0.04) * (k + 0.5) / n
        IC.rbox(f'awn{k}', ((W - 0.04) / n + 0.003, 0.15, 0.04), 0.014,
                M('cherry' if k % 2 == 0 else 'cream_lt', GLOSS), segs=3,
                loc=(x, y0 - D / 2 - 0.065, z0 + H - 0.07), rot=(28, 0, 0))
    # the tree
    capsule('trunk', (0.38, 0.14, 0.12), (0.38, 0.14, 0.32), 0.045, M('wood'))
    ellipsoid('crown', (0.38, 0.14, 0.44), (0.16, 0.16, 0.16), M('leaf'))
    # the pin, over the diner
    Rr, cz = 0.15, 0.32
    phi = math.degrees(math.acos(Rr / cz))
    prof = [(0.0, 0.0), (0.02, 0.01)] + IC.arc(0.0, cz, Rr, -90 + phi, 90, 20)
    prof[-1] = (0.0, cz + Rr)
    pin = IC.lathe('pin', prof, M('cherry', GLOSS), segs=56, sharp=0)
    pin.location = (x0, y0, z0 + H + 0.1)
    ellipsoid('pin-dot', (x0, y0 - Rr * 0.82, z0 + H + 0.1 + cz + 0.02), (0.065, 0.04, 0.065), M('milk', GLOSS))

# ---------------------------------------------------------------------------------------------- 22 the up arrow
@icon('up', ['assets/ui4/up.webp'], 'a chunky rounded green upgrade arrow pointing up, its thickness darker')
def _():
    poly = [(-0.17, -0.5), (0.17, -0.5), (0.17, 0.06), (0.43, 0.06), (0.0, 0.52), (-0.43, 0.06), (-0.17, 0.06)]
    a = to_mesh(slab2d('arrow', poly, 0.3, 0.048, M('ui_green', GLOSS), 0.11, front=False))
    a.data.shade_smooth()
    two_tone(a, M('ui_green', GLOSS), M('ui_green_dk', GLOSS), 0.5)
    stand([a], FACE_AZ, 30)

# ---------------------------------------------------------------------------------------------- 23-27 the mood faces
MOODS = {    # a scale by colour alone: red, orange, yellow, light green, green
    'm0': ('cherry', 'angry'), 'm1': ('tangerine', 'sad'), 'm2': ('ui_gold_lt', 'flat'),
    'm3': ('ui_green_lt', 'smiling'), 'm4': ('ui_green', 'grinning'),
}

def grin(prefix, surf, w, y, h):
    """a big open grin on a dome: a D of glossy ink (w half wide, its flat top at y, h deep) with a tongue."""
    d = [(w, y)] + [(w * math.cos(math.radians(a)), y - h * math.sin(math.radians(a))) for a in range(10, 171, 10)] + \
        [(-w, y)]
    z, _n = surf(0, y - h * 0.4)
    return [pillow(f'{prefix}-mouth', IC.fillet_poly(d, 0.04 * w / 0.2, n=6), 0.034, 0.03, M('ink', GLOSS), m=2.4,
                   centre=(0, y - h * 0.4), z0=z - 0.01),
            ellipsoid(f'{prefix}-tongue', (0, y - h * 0.68, z + 0.016), (w * 0.48, h * 0.27, 0.02),
                      M('cherry_lt', GLOSS))]


def mood_face(name):
    col, mood = MOODS[name]
    R, hf, m = 0.5, 0.17, 2.6
    disc = disc_pillow('disc', R, hf, 0.08, M(col, GLOSS), m=m)
    surf = lambda x, y: dome_z(x, y, R, hf, m)
    ink = M('ink', GLOSS)
    parts = [disc]
    blush = None if mood == 'angry' else (0.3, -0.06, 0.075, 0.045, 'blush_2')
    parts += face_feats(name, surf, eyes=(0.155, 0.06, 0.065, 0.085), blush=blush)
    w = 0.042
    if mood == 'angry':
        for sx in (-1, 1):
            parts += stroke_on(f'brow{sx}', [(sx * 0.29, 0.25), (sx * 0.08, 0.17)], w, ink, surf, lift=0.008)
        parts += stroke_on('mouth', arc_pts(0, -0.2, 0.25, -0.08), w, ink, surf, lift=0.008)
    elif mood == 'sad':
        for sx in (-1, 1):
            parts += stroke_on(f'brow{sx}', [(sx * 0.28, 0.19), (sx * 0.09, 0.26)], w, ink, surf, lift=0.008)
        parts += stroke_on('mouth', arc_pts(0, -0.2, 0.21, -0.055), w, ink, surf, lift=0.008)
    elif mood == 'flat':
        parts += stroke_on('mouth', [(-0.13, -0.17), (0.13, -0.17)], w, ink, surf, lift=0.008)
    elif mood == 'smiling':
        parts += stroke_on('mouth', arc_pts(0, -0.13, 0.27, 0.085), w, ink, surf, lift=0.008)
    else:
        parts += grin(name, surf, 0.2, -0.07, 0.2)
    stand(parts)

for _mn in MOODS:
    icon(_mn, [f'assets/ui4/mood/{_mn}.webp'],
         f'mood face {_mn[1]} of 0-4: a {MOODS[_mn][0]} glossy enamel disc, {MOODS[_mn][1]}')(
        lambda n=_mn: mood_face(n))

# ---------------------------------------------------------------------------------------------- main
def main():
    names = [n for n in REG if not ONLY or n in ONLY]
    t0 = time.time()
    for name in names:
        t = time.time()
        r = REG[name]
        TL.reset(SAMPLES)
        objs = r['fn']() or visible()
        bpy.context.view_layer.update()
        if AO_ON:
            objs = bake(objs) + [o for o in objs if not o.hide_render]
            objs = [o for o in objs if not o.hide_render]
        ta = time.time() - t
        cam = TL.camera('icon')
        TL.frame(cam, objs, margin=0.9, res=(512, 512))
        TL.render(os.path.join(RAW, name + '.png'))
        with open(os.path.join(RAW, name + '.json'), 'w') as fh:
            json.dump({'kind': 'icon', 'replaces': r['replaces'], 'what': r['what']}, fh)
        print(f'[toyui_icons] {name}: {time.time() - t:.1f}s (model + bake {ta:.1f}s)', flush=True)
    print(f'[toyui_icons] {len(names)} icons in {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    main()
