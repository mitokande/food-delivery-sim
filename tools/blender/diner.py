"""Ferdi's toy diner - the dining-hall furniture kit (Blender 5.3, headless, fully procedural).

    blender -b --factory-startup -P tools/blender/diner.py -- [--out assets/models/diner.glb]
            [--only table_round,chair_diner_1] [--blend /tmp/diner.blend] [--nodraco] [--report stats.json]

Builds the furniture of the "toy diner" look of Ferdi's (idle4.html?look=toy, design/ferdis-toy-look.md): the round
table, the four comfort tiers of chairs, the table setting, two potted plants, a pendant lamp, three pictures and
the waiters' station, as soft vinyl-toy shapes in the locked palette, and exports ONE Draco GLB.
Shares the geometry helpers of tools/blender/props.py (imported, not copied).

Conventions (the runtime depends on them; the contract is the design doc's "Kit models" section):
  * metres at the game's scale; glTF +Y up, front +Z.  In Blender (Z up) front is -Y; export_yup does the swap.
  * one top-level node per model, named exactly as the model, no transform, no children.  Origin on the floor at
    the footprint centre; exceptions: `pendant_lamp` hangs from its origin (the ceiling point) down,
    `picture_*` have it at the back centre (on the wall, the picture stands out along +Z), `table_setting` stands
    on a table top (origin = the top's centre).
  * one mesh per model with two primitives: material `toy` (the model) and `toy_shadow` (its contact-shadow card:
    flat at y = 0.012, COLOR_0 = (1, 1, 1, strength), strength 0 at the rim and at most 0.5 under the model).
    The wall pictures and the lamp have no card.
  * COLOR_0 is RGBA: rgb = the palette colour, flat per face (authored as sRGB hex, stored linear via a
    FLOAT_COLOR corner layer); a = baked ambient occlusion, 1 open .. 0.35 deepest.  Occlusion never darkens rgb.
  * material id per face in TEXCOORD_0: u = (id + 0.5) / 16, v = 0.5; faces with different ids never share
    vertices.  0 clay, 1 gloss (vinyl, enamel, glaze, laminate), 2 glass, 3 lamp glass, 5 chrome, 7 foliage,
    9 cloth, 10 emissive.
  * smooth shading: every edge is rounded in the geometry, and each part's normals are the area-weighted mean of
    its faces' normals, so flat faces stay flat while the rounds carry the soft shading (no hard edges, few
    triangles).
  * node extras: runtime anchors in glTF axes (seat_top, top, bulb, ...) -> three.js userData.
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from props import hx, s2l, xf, mv, rotz, rotx, roty, lathe, tube, read_glb, write_glb, gl, band_of  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
OUT = os.path.abspath(_arg('--out', os.path.join(ROOT, 'assets', 'models', 'diner.glb')))
ONLY = [s for s in (_arg('--only', '') or '').split(',') if s]
BLEND = _arg('--blend')
DRACO = '--nodraco' not in argv
REPORT = _arg('--report')

V = Vector
PI = math.pi
ID_CLAY, ID_GLOSS, ID_GLASS, ID_LAMP, ID_CHROME, ID_FOLIAGE, ID_CLOTH, ID_EMISSIVE = 0, 1, 2, 3, 5, 7, 9, 10
AO_MIN = 0.35        # the deepest occlusion written to the colour alpha
CARD_Z = 0.012       # height of the contact-shadow cards above their surface
CARD_MAX = 0.5       # the darkest a card gets (alpha)

# the locked palette (design doc, rule 1): three values per colour, two neutrals, two small accents
PAL = {
    'cherry_lt': '#e0524a', 'cherry': '#c8312f', 'cherry_dk': '#8f1f24',
    'cream_lt': '#fbf3e2', 'cream': '#f3e6cf', 'cream_dk': '#d9c6a5',
    'mint_lt': '#8fd3c3', 'mint': '#5fb7a6', 'mint_dk': '#3d8a7c',
    'wood_lt': '#d18a52', 'wood': '#b5693a', 'wood_dk': '#7d4526',
    'chrome_lt': '#e3e8ee', 'chrome': '#b9c0c8', 'chrome_dk': '#7c8490',
    'ink_lt': '#4a4856', 'ink': '#2b2a33',
    'milk': '#fbf6ea', 'stone': '#a39c94',
    'mustard': '#f0b93a', 'leaf': '#5d9f4a',
}

def lin3(name):
    """palette name -> linear rgb (refuses anything outside the palette)."""
    if name not in PAL:
        raise ValueError(f'colour {name!r} is not in the palette')
    return tuple(s2l(c) for c in hx(PAL[name]))

# ----------------------------------------------------------------------------------------------
# geometry primitives (each returns a fresh bmesh; callers hand it to Model.add)
# ----------------------------------------------------------------------------------------------
def rr_outline(hw, hd, rc, k=3):
    """closed rounded rectangle in XY (half sizes hw, hd), counter-clockwise from the front right:
    [(point, outward normal)].  rc = one corner radius or four (+x-y, +x+y, -x+y, -x-y)."""
    rcs = list(rc) if hasattr(rc, '__len__') else [rc] * 4
    out = []
    for ((sx, sy), a0), r in zip((((1, -1), -PI / 2), ((1, 1), 0.0), ((-1, 1), PI / 2), ((-1, -1), PI)), rcs):
        r = max(1e-3, min(r, hw, hd))
        c = V((sx * (hw - r), sy * (hd - r), 0))
        for j in range(k + 1):
            a = a0 + PI / 2 * j / k
            n = V((math.cos(a), math.sin(a), 0))
            p = c + n * r
            if out and (out[-1][0] - p).length < 1e-6:
                continue
            out.append((p, n))
    if (out[0][0] - out[-1][0]).length < 1e-6:
        out.pop()
    return out

def rr_lathe(outline, prof, apex0=None, apex1=None, cap0=True, cap1=True):
    """sweep a closed outline [(p, n)] through a profile [(off, z[, s]), ...]: ring = p * s + n * off at height z
    (off > 0 grows the outline, s < 1 shrinks it towards the centre).  Like props.lathe, the profile runs bottom to
    top along the outer surface (faces point outwards).  apex0/apex1: close a cap with a fan to a centre vertex at
    that height (a soft dome) instead of a flat n-gon.  Faces carry 'band' = profile segment (caps -1 / -2)."""
    bm = bmesh.new()
    bl = bm.faces.layers.int.new('band')
    rings = []
    for e in prof:
        off, z = e[0], e[1]
        s = e[2] if len(e) > 2 else 1.0
        rings.append([bm.verts.new(V((p.x * s + n.x * off, p.y * s + n.y * off, z))) for p, n in outline])
    m = len(outline)
    for bi, (r0, r1) in enumerate(zip(rings[:-1], rings[1:])):
        for k in range(m):
            k1 = (k + 1) % m
            f = bm.faces.new((r0[k], r0[k1], r1[k1], r1[k]))
            f[bl] = bi
    if apex0 is not None:
        c = bm.verts.new(V((0, 0, apex0)))
        for k in range(m):
            bm.faces.new((rings[0][(k + 1) % m], rings[0][k], c))[bl] = -1
    elif cap0:
        bm.faces.new(list(reversed(rings[0])))[bl] = -1
    if apex1 is not None:
        c = bm.verts.new(V((0, 0, apex1)))
        for k in range(m):
            bm.faces.new((rings[-1][k], rings[-1][(k + 1) % m], c))[bl] = -2
    elif cap1:
        bm.faces.new(rings[-1])[bl] = -2
    return bm

def pillow(h, re, z0=0.0, n=3, dome=0.0, ds=0.62):
    """profile (for rr_lathe) of a soft slab h thick whose edge is rounded with radius re: bottom ring, a quarter
    round out, the straight side, a quarter round in; with dome > 0 a plateau: an inner ring (the outline shrunk
    to ds) raised by dome and closed flat, which shades smoothly where a fan to an apex would streak.
    Returns (prof, None)."""
    pts = []
    for j in range(n + 1):
        a = -PI / 2 + PI / 2 * j / n
        pts.append((-re + re * math.cos(a), z0 + re + re * math.sin(a)))
    for j in range(n + 1):
        a = PI / 2 * j / n
        p = (-re + re * math.cos(a), z0 + h - re + re * math.sin(a))
        if abs(p[1] - pts[-1][1]) > 1e-6 or abs(p[0] - pts[-1][0]) > 1e-6:
            pts.append(p)
    if dome > 0:
        pts.append((-re * ds, z0 + h + dome, ds))
    return pts, None

def soft_box(c, hw, hd, h, re, rc=None, k=3, n=2, dome=0.0, z0=0.0, M=None):
    """a rounded box: rounded-rectangle outline (corner radius rc), every edge rounded with re."""
    rc = re + 0.01 if rc is None else rc
    prof, ap = pillow(h, re, z0, n, dome)
    bm = rr_lathe(rr_outline(hw, hd, rc, k), prof, apex1=ap)
    if M is not None:
        xf(bm, M)
    return mv(bm, c)

def standing(bm, c, tilt=0.0, yaw=0.0):
    """a slab built flat (outline in XY, thickness along +Z) stood up: outline Y -> up, thickness -> front (-Y);
    tilt leans its top back (+Y), yaw turns it about Z."""
    xf(bm, rotx(PI / 2))
    if tilt:
        xf(bm, rotx(-tilt))
    if yaw:
        xf(bm, rotz(yaw))
    return mv(bm, c)

def fillet(pts, r, n=3):
    """round the corners of a polyline (quadratic arcs of radius ~r)."""
    pts = [V(p) for p in pts]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        d0, d1 = b - a, c - b
        rr = min(r, d0.length * 0.45, d1.length * 0.45)
        p0, p2 = b - d0.normalized() * rr, b + d1.normalized() * rr
        for j in range(n + 1):
            t = j / n
            out.append(p0 * (1 - t) ** 2 + b * (2 * t * (1 - t)) + p2 * t * t)
    out.append(pts[-1])
    return out

def ring_tube(pts, r, segs=4, nrm=(0, 0, 1), phase=PI / 4):
    """closed tube (piping) along a closed loop lying in the plane with normal nrm."""
    pts = [V(p) for p in pts]
    m = len(pts)
    N = V(nrm).normalized()
    bm = bmesh.new()
    rings = []
    for i in range(m):
        t = (pts[(i + 1) % m] - pts[i - 1]).normalized()
        b = t.cross(N).normalized()
        nn = b.cross(t).normalized()
        rings.append([bm.verts.new(pts[i] + r * (nn * math.cos(phase + 2 * PI * k / segs) + b * math.sin(phase + 2 * PI * k / segs)))
                      for k in range(segs)])
    for i in range(m):
        r0, r1 = rings[i], rings[(i + 1) % m]
        for k in range(segs):
            k1 = (k + 1) % segs
            bm.faces.new((r0[k], r0[k1], r1[k1], r1[k]))
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    f = bm.faces[0]
    if f.normal.dot(f.calc_center_median() - (pts[0] + pts[1]) / 2) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return bm

def rod(pts, r, segs=6, ends=0.02, cap0=True, cap1=True, tip=0.0, ends0=None):
    """tube along a polyline, with an extra ring `ends` in from the far end (and `ends0` in from the first; room for
    the occlusion gradient where it meets other parts).  tip: round the first end (a foot) by narrowing its first
    ring."""
    pts = [V(p) for p in pts]
    P = [pts[0]]
    e0 = (0.0 if tip else ends) if ends0 is None else ends0
    for i in range(1, len(pts)):
        a, b = pts[i - 1], pts[i]
        L = (b - a).length
        if i == 1 and e0 and L > 3 * e0:
            P.append(a + (b - a) * (e0 / L))
        if i == len(pts) - 1 and ends and L > 3 * ends:
            P.append(b - (b - a) * (ends / L))
        P.append(b)
    radii = [r] * len(P)
    if tip:
        P.insert(1, P[0] + (P[1] - P[0]).normalized() * tip)
        radii = [r * 0.72] + [r] * (len(P) - 1)
    return tube(P, radii, segs, cap0=cap0, cap1=cap1, phase=PI / segs)

def blob(c, r, sub=2, s=(1, 1, 1), lump=0.0, seed=0):
    """soft (optionally lumpy) ellipsoid from an icosphere."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    off = V((seed * 1.73, seed * 3.11, seed * 0.71))
    c = V(c)
    for v in bm.verts:
        d = v.co.normalized()
        k = 1.0 + lump * noise.noise(d * 1.7 + off)
        v.co = c + V((d.x * s[0], d.y * s[1], d.z * s[2])) * r * k
    return bm

def plate(c, w, h, n=(0, -1, 0), z=0.0, rc=None, k=3, bump=0.004):
    """a flat rounded shape on a picture (decal-like, gently domed so it catches the light)."""
    rc = min(w, h) * 0.25 if rc is None else rc
    bm = rr_lathe(rr_outline(w / 2, h / 2, rc, k), [(0.0, 0.0), (-min(w, h) * 0.12, bump * 0.7)], apex1=bump,
                  cap0=False)
    return standing(bm, c)

# ----------------------------------------------------------------------------------------------
# occlusion: ray-cast per vertex (and from the floor up for the contact-shadow cards)
# ----------------------------------------------------------------------------------------------
def _cos_dirs(n):
    """cosine-weighted directions over the +Z hemisphere (Fibonacci spiral, deterministic)."""
    out = []
    ga = PI * (3 - math.sqrt(5))
    for i in range(n):
        u = (i + 0.5) / n
        r, z = math.sqrt(u), math.sqrt(1.0 - u)
        out.append(V((r * math.cos(ga * i), r * math.sin(ga * i), z)))
    return out
RAYS = _cos_dirs(160)

def _occluder(bm, plane):
    """BVH of the model plus the surface it stands on (floor/table: z = 0 up; wall: y = 0 facing -Y; ceiling:
    z = 0 down)."""
    bm.verts.index_update()
    vs = [v.co.copy() for v in bm.verts]
    ps = [[v.index for v in f.verts] for f in bm.faces]
    S = 5.0
    if plane in ('floor', 'table', 'ceiling'):
        i = len(vs)
        vs += [V((-S, -S, 0)), V((S, -S, 0)), V((S, S, 0)), V((-S, S, 0))]
        ps.append([i, i + 1, i + 2, i + 3])
    elif plane == 'wall':
        i = len(vs)
        vs += [V((-S, 0, -S)), V((S, 0, -S)), V((S, 0, S)), V((-S, 0, S))]
        ps.append([i, i + 1, i + 2, i + 3])
    return BVHTree.FromPolygons(vs, ps, epsilon=0.0)

def occlusion(tree, o, n, dist):
    """share of the cosine-weighted hemisphere around n blocked within dist (near hits count more)."""
    q = n.to_track_quat('Z', 'Y').to_matrix()
    o = o + n * 0.0015
    occ = 0.0
    for d in RAYS:
        hit = tree.ray_cast(o, q @ d, dist)
        if hit[0] is not None:
            occ += 1.0 - hit[3] / dist
    return occ / len(RAYS)

def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)

# ----------------------------------------------------------------------------------------------
# model accumulator
# ----------------------------------------------------------------------------------------------
class Model:
    """mount: 'floor' | 'table' | 'wall' | 'ceiling' (the surface it stands or hangs on: an occluder for the
    baked occlusion, and the floor/table models get a contact-shadow card on it)."""
    def __init__(self, name, mount='floor', card=True):
        self.name = name
        self.mount = mount
        self.card = card and mount in ('floor', 'table')
        self.bm = bmesh.new()
        self.cl = self.bm.loops.layers.float_color.new('Col')
        self.il = self.bm.faces.layers.int.new('mid')
        self.nl = self.bm.verts.layers.float_vector.new('cn')
        self.extras = {}
        self.ao = dict(dist=0.42, gain=2.6, gamma=0.8, smooth=1)
        self.shadow = dict(margin=0.2, spokes=10, dist=1.0, gain=1.6, gamma=0.8, near=0.09, contact=1.6)
        self.centre = mount == 'floor'
        self.stats = {}

    def add(self, src, col, mid=ID_CLAY, fcol=None, crease=75.0):
        """merge src (consumed).  col: palette name; fcol(face, src) -> palette name, or (name, id), per face.
        Normals: edges of src sharper than `crease` degrees are split, then each vertex gets the area-weighted mean
        of its faces' normals (rounds stay round, flat faces stay flat)."""
        src.normal_update()
        if crease is not None:
            lim = math.radians(crease)
            sharp = [e for e in src.edges if len(e.link_faces) == 2 and
                     e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0) > lim]
            if sharp:
                bmesh.ops.split_edges(src, edges=sharp)
                src.normal_update()
        vm = {}
        for v in src.verts:
            n = V()
            for f in v.link_faces:
                n += f.normal * f.calc_area()
            nv = self.bm.verts.new(v.co.copy())
            nv[self.nl] = n.normalized() if n.length > 1e-12 else v.normal.copy()
            vm[v] = nv
        for f in src.faces:
            try:
                nf = self.bm.faces.new([vm[v] for v in f.verts])
            except ValueError:
                continue
            nf.smooth = True
            c = fcol(f, src) if fcol else col
            c, fid = c if isinstance(c, tuple) else (c, mid)
            nf[self.il] = fid
            c = lin3(c)
            for l in nf.loops:
                l[self.cl] = (c[0], c[1], c[2], 1.0)
        src.free()
        return self

    def tris(self):
        return sum(len(f.verts) - 2 for f in self.bm.faces)

    def finish(self, col):
        bm = self.bm
        bm.normal_update()
        # faces lying face-down on the floor or the table are never seen
        if self.mount in ('floor', 'table'):
            for v in bm.verts:       # (the slanted feet of tubes dip a few millimetres: stand them on the floor)
                if -0.02 < v.co.z < 0.0:
                    v.co.z = 0.0
            bm.normal_update()
            ground = [f for f in bm.faces if f.normal.z < -0.99 and all(abs(v.co.z) < 0.003 for v in f.verts)]
            if ground:
                bmesh.ops.delete(bm, geom=ground, context='FACES_ONLY')
            for v in [v for v in bm.verts if not v.link_faces]:
                bm.verts.remove(v)
        # origin at the footprint centre: the middle of what touches the floor (feet, foot plate, pot base), so a
        # chair's back can overhang behind it and its seat stays over the origin
        if self.centre:
            foot = [v.co for v in bm.verts if v.co.z < 0.01] or [v.co for v in bm.verts]
            xs = [c.x for c in foot]
            ys = [c.y for c in foot]
            d = V(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 0))
            for v in bm.verts:
                v.co -= d
            self.stats['shift'] = [round(d.x, 4), round(-d.y, 4)]
        # faces with different material ids never share vertices
        il = self.il
        seams = [e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0][il] != e.link_faces[1][il]]
        if seams:
            bmesh.ops.split_edges(bm, edges=seams)
        bm.verts.index_update()
        bm.faces.index_update()
        tree = _occluder(bm, self.mount)
        self.bake_ao(tree)
        lo = V((min(v.co.x for v in bm.verts), min(v.co.y for v in bm.verts), min(v.co.z for v in bm.verts)))
        hi = V((max(v.co.x for v in bm.verts), max(v.co.y for v in bm.verts), max(v.co.z for v in bm.verts)))
        self.stats['tris'] = self.tris()
        self.stats['lo'], self.stats['hi'] = lo, hi
        if 'back_top' in self.extras:
            self.extras['back_top'] = round(hi.z, 3)
        self.stats['card_tris'] = 0
        if self.card:
            self.stats['card_tris'] = self.contact_card(_occluder(bm, None), lo, hi)
        uvl = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            u = (f[il] + 0.5) / 16.0
            for l in f.loops:
                l[uvl].uv = (u, 0.5)
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        if 'mid' in me.attributes:
            me.attributes.remove(me.attributes['mid'])
        cn = me.attributes['cn']
        vn = [tuple(d.vector) for d in cn.data]
        me.normals_split_custom_set([vn[l.vertex_index] for l in me.loops])
        me.attributes.remove(me.attributes['cn'])
        ca = me.color_attributes['Col']
        me.color_attributes.active_color = ca
        me.color_attributes.render_color_index = me.color_attributes.find('Col')
        me.materials.append(kit_material('toy'))
        me.materials.append(kit_material('toy_shadow'))
        ob = bpy.data.objects.new(self.name, me)
        for k, v in self.extras.items():
            ob[k] = v
        col.objects.link(ob)
        return ob

    def bake_ao(self, tree):
        """occlusion per vertex -> colour alpha, then a light smoothing over each part's welded surface."""
        bm, nl, cl = self.bm, self.nl, self.cl
        p = self.ao
        key = lambda v: (round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5),
                         round(v[nl][0], 3), round(v[nl][1], 3), round(v[nl][2], 3))
        groups = {}
        for v in bm.verts:
            groups.setdefault(key(v), []).append(v)
        val = {}
        for k, vs in groups.items():
            v = vs[0]
            occ = occlusion(tree, v.co, V(v[nl]), p['dist'])
            val[k] = 1.0 - (1.0 - AO_MIN) * min(1.0, p['gain'] * occ) ** p['gamma']
        nbr = {k: set() for k in groups}
        for e in bm.edges:
            a, b = key(e.verts[0]), key(e.verts[1])
            if a != b:
                nbr[a].add(b)
                nbr[b].add(a)
        for _ in range(p['smooth']):
            val = {k: (0.6 * a + 0.4 * sum(val[j] for j in nbr[k]) / len(nbr[k])) if nbr[k] else a
                   for k, a in val.items()}
        for k, vs in groups.items():
            a = max(AO_MIN, min(1.0, val[k]))
            for v in vs:
                for l in v.link_loops:
                    c = l[cl]
                    l[cl] = (c[0], c[1], c[2], a)
        alphas = list(val.values())
        self.stats['ao'] = [round(max(AO_MIN, min(alphas)), 3), round(min(1.0, max(alphas)), 3)]

    def contact_card(self, tree, lo, hi):
        """the contact-shadow card on the mount surface: a fan of `spokes` spokes round the middle of the model seen
        from above, with three rings: just outside where the model touches down (sharp there), the edge of its body
        seen from above (the soft shade under a table top or a seat), and the rim a margin further out.  A few dozen
        triangles: the runtime eases the strength out (toy.js toyShadow), so the shade between the rings stays soft.
        A point's strength = how much of its sky the model hides (rays cast upwards: a long reach for the soft shade
        under the model, a short one that darkens right at the contacts), faded to 0 at the rim."""
        p = self.shadow
        mg, N = p['margin'], p.get('spokes', 10)
        body = [v.co.xy.copy() for v in self.bm.verts]
        c = V(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2))
        feet = [q for _, members in self.contacts() for q in members] or body
        sup = lambda pts, d: max((q - c).dot(d) for q in pts)
        rings = []
        for k in range(N):
            a = 2 * PI * (k + 0.5) / N
            d = V((math.cos(a), math.sin(a)))
            r1 = max(0.02, sup(feet, d) + 0.02)
            r2 = max(r1 + 0.04, sup(body, d) + 0.01)
            rings.append([(c + d * r1, 1.0), (c + d * r2, 1.0), (c + d * (r2 + mg), 0.0)])
        def strength(q, fade):
            o = V((q.x, q.y, 0.002))
            occ = near = 0.0
            for d in RAYS:
                hit = tree.ray_cast(o, d, p['dist'])
                if hit[0] is not None:
                    occ += 1.0 - hit[3] / p['dist']
                    if hit[3] < p['near']:
                        near += 1.0 - hit[3] / p['near']
            occ, near = occ / len(RAYS), near / len(RAYS)
            s = CARD_MAX * min(1.0, p['gain'] * occ + p['contact'] * near) ** p['gamma'] * fade
            return s if s > 0.003 else 0.0
        bm = self.bm
        def vert(q, s):
            v = bm.verts.new(V((q.x, q.y, CARD_Z)))
            v[self.nl] = V((0, 0, 1))
            return (v, s)
        mid = vert(c, strength(c, 1.0))
        R = [[vert(q, strength(q, f)) for q, f in ring] for ring in rings]
        n = 0
        def tri(*vs):
            nonlocal n
            if max(s for _, s in vs) <= 0.0:
                return
            f = bm.faces.new([v for v, _ in vs])
            f.material_index = 1
            f.smooth = True
            f[self.il] = ID_CLAY
            for l, (_, s) in zip(f.loops, vs):
                l[self.cl] = (1.0, 1.0, 1.0, s)
            n += 1
        for k in range(N):
            a, b = R[k], R[(k + 1) % N]
            tri(mid, a[0], b[0])
            for j in range(2):
                tri(a[j], a[j + 1], b[j + 1])
                tri(a[j], b[j + 1], b[j])
        self.stats['card_max'] = round(max([mid[1]] + [s for ring in R for _, s in ring]), 3)
        return n

    def contacts(self):
        """where the model touches its surface: per connected part, its vertices on the surface -> (centre, points)."""
        bm = self.bm
        seen, out = set(), []
        for v0 in bm.verts:
            if v0 in seen or v0.co.z > 0.004:
                continue
            part, stack = [], [v0]
            seen.add(v0)
            while stack:
                v = stack.pop()
                part.append(v)
                for e in v.link_edges:
                    w = e.other_vert(v)
                    if w not in seen:
                        seen.add(w)
                        stack.append(w)
            low = [v.co.xy.copy() for v in part if v.co.z < 0.004]
            if low:
                out.append((sum(low, V((0, 0))) / len(low), low))
        return out

_MATS = {}
def kit_material(name):
    """`toy`: colour from the vertex colours; `toy_shadow`: the cards (alpha = strength).  The runtime swaps both
    for toyKit() / toyShadow() (js/idle4/toy.js) by name."""
    if name in _MATS:
        return _MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.8
    a = nt.nodes.new('ShaderNodeVertexColor')
    a.layer_name = 'Col'
    nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    if name == 'toy_shadow':
        nt.links.new(a.outputs['Alpha'], b.inputs['Alpha'])
    _MATS[name] = m
    return m

# ----------------------------------------------------------------------------------------------
# the table
# ----------------------------------------------------------------------------------------------
TABLE_TOP = 0.55     # scene facts: the table top's height (sim: H.table) ...
TABLE_R = 0.46       # ... and 0.92 m across

def build_table_round():
    m = Model('table_round')
    # top: profile under the top, out, up its chrome edge band, in across the milk laminate top
    top = [(0.09, 0.478), (0.42, 0.478), (0.452, 0.488), (TABLE_R, 0.506), (0.453, 0.526), (0.432, 0.543),
           (0.405, TABLE_TOP), (0.0, TABLE_TOP)]
    m.add(lathe(top, 28, cap0=False, cap1=False), None,  # (28 sides: 24 showed facets up close)
          fcol=lambda f, src: ('milk', ID_GLOSS) if band_of(f, src) >= 4 else ('chrome', ID_CHROME))
    # pedestal: a flared domed foot, a stout column, a collar under the top
    ped = [(0.272, 0.0), (0.274, 0.016), (0.252, 0.042), (0.175, 0.066), (0.085, 0.086), (0.056, 0.112),
           (0.05, 0.135), (0.05, 0.4), (0.07, 0.432), (0.118, 0.455), (0.125, 0.482)]
    m.add(lathe(ped, 16, cap0=True, cap1=False), 'chrome', ID_CHROME)
    m.extras = dict(top=TABLE_TOP, radius=TABLE_R, setting=[0.0, TABLE_TOP, 0.0])
    m.ao.update(dist=0.55)
    m.shadow.update(gain=2.2, gamma=0.75)
    return m

# ----------------------------------------------------------------------------------------------
# the chairs: one family, four comfort tiers (sim: the dining hall's "comfort" upgrade)
#   1 plain: a thin matte mint seat and a low back rail on a chrome tube frame
#   2 padded: a glossy mint vinyl cushion in a chrome-banded tray, a padded round-topped back banded in chrome
#   3 tufted: thicker, a cream shell holding three mint channel rolls (two-tone: the cream back reads from behind
#     too, where the camera sees the far chair of every table), stouter chrome
#   4 plush: a plump cherry cushion and a wrap-around back in velvet, cream piping, short thick legs
# Blender axes: the sitter faces -Y (glTF +Z); the back is at +Y.
# ----------------------------------------------------------------------------------------------
SEAT_TOP = 0.27      # scene facts: the seat's top (sim: H.seat)
TILT = math.radians(9)

def back_y(z, y0, z0):
    """y of a line through (y0, z0) leaning back by TILT."""
    return y0 + (z - z0) * math.tan(TILT)

def chair_frame(m, r, xs, yl, yb, zs, z_top, yb_top, splay=0.014):
    """chrome frame: two straight front legs up into the seat; two rear tubes from feet as far back as the front
    ones (so the feet centre on the seat) slanting back to run up behind the seat (yb) and on behind the back."""
    for sx in (-1, 1):
        x = sx * xs
        m.add(rod([(x + sx * splay, -yl - splay, 0.0), (x, -yl, zs + 0.03)], r, 6, ends=0.03, tip=0.012),
              'chrome', ID_CHROME)
        pts = fillet([(x + sx * splay, yl + splay, 0.0), (x, yb, zs + 0.02), (x, yb, zs + 0.075),
                      (x, yb_top, z_top)], 0.06, 1)
        m.add(rod(pts, r, 6, ends=0.03, tip=0.012), 'chrome', ID_CHROME)

def chair_tray(m, hw, hd, rc, z, k=2):
    """chrome-banded tray under a cushion (the classic ribbed seat edge)."""
    prof = [(-0.04, z), (-0.008, z + 0.006), (0.004, z + 0.024), (-0.002, z + 0.04)]
    m.add(rr_lathe(rr_outline(hw, hd, rc, k), prof, cap0=True, cap1=False), 'chrome', ID_CHROME)

def cushion(m, hw, hd, rc, z0, h, re, col, mid, k=3, n=2, dome=0.0, cap0=True, wrap=0.0, M=None, c=(0, 0, 0)):
    prof, ap = pillow(h, re, z0, n, dome)
    bm = rr_lathe(rr_outline(hw, hd, rc, k), prof, apex1=ap, cap0=cap0)
    if wrap:   # bend the slab's sides forward (+Z before it is stood up) into a gentle tub
        for v in bm.verts:
            v.co.z += wrap * v.co.x * v.co.x
    if M is not None:
        xf(bm, M)
    m.add(mv(bm, c), col, mid)
    return prof

def build_chair(tier):
    m = Model(f'chair_diner_{tier}')
    S = SEAT_TOP
    # (a seated diner's torso hides 0.34-0.39 m behind the seat's centre and about 0.4 m across: every back is
    # wider than that, so its ends show beside the diner, and the higher tiers stand taller)
    if tier == 1:
        # a thin moulded seat and a wide, low back rail, matte (painted) mint, on a light chrome frame
        cushion(m, 0.212, 0.198, 0.07, S - 0.046, 0.046, 0.02, 'mint', ID_CLAY, k=2, n=1, dome=0.0)
        yb = 0.212
        zc, hd, th = 0.62, 0.07, 0.045
        yc = back_y(zc, yb - 0.016, 0.3) + 0.0
        bk = soft_box((0, 0, 0), 0.25, hd, th, 0.02, rc=0.045, k=2, n=1)
        m.add(standing(bk, (0, yc, zc), TILT), 'mint', ID_CLAY)
        chair_frame(m, 0.023, 0.155, 0.15, yb, S - 0.046, z_top=zc + hd - 0.03,
                    yb_top=back_y(zc + hd - 0.03, yb, 0.3))
        top = zc + hd
    elif tier == 2:
        chair_tray(m, 0.222, 0.205, 0.085, S - 0.082)
        cushion(m, 0.214, 0.198, 0.08, S - 0.073, 0.066, 0.028, 'mint', ID_GLOSS, k=2, n=1, dome=0.007)
        yb = 0.232
        zc, hd, th = 0.66, 0.17, 0.062
        yc = back_y(zc, yb - 0.018, 0.3)
        rc = (0.04, 0.17, 0.17, 0.04)
        bk = soft_box((0, 0, 0), 0.25, hd, th, 0.026, rc=rc, k=3, n=1, dome=0.006)
        m.add(standing(bk, (0, yc, zc), TILT), 'mint', ID_GLOSS)
        # a chrome band round the padded back, like the seat's (a round-topped mint pad: the tier's silhouette)
        band = rr_lathe(rr_outline(0.25, hd, rc, 3), [(-0.004, th * 0.2), (0.005, th * 0.34), (0.005, th * 0.62),
                                                     (-0.004, th * 0.78)], cap0=False, cap1=False)
        m.add(standing(band, (0, yc, zc), TILT), 'chrome', ID_CHROME)
        chair_frame(m, 0.025, 0.155, 0.15, yb, S - 0.082, z_top=zc + hd - 0.05,
                    yb_top=back_y(zc + hd - 0.05, yb, 0.3))
        top = zc + hd
    elif tier == 3:
        chair_tray(m, 0.232, 0.212, 0.09, S - 0.096)
        cushion(m, 0.224, 0.204, 0.085, S - 0.089, 0.08, 0.032, 'cream', ID_GLOSS, k=2, n=1, dome=0.009)
        yb = 0.24
        zc, hd, th = 0.7, 0.23, 0.05
        yc = back_y(zc, yb - 0.02, 0.3)
        # a tall cream shell with square shoulders (the tier's silhouette: cream, and the tallest back)
        shell = soft_box((0, 0, 0), 0.27, hd, th, 0.02, rc=(0.05, 0.12, 0.12, 0.05), k=3, n=1)
        m.add(standing(shell, (0, yc, zc), TILT), 'cream', ID_GLOSS)
        # three mint channel rolls on the shell's front (the middle one taller, following the top)
        for x, rh, dz in ((-0.17, 0.18, -0.012), (0.0, 0.2, 0.0), (0.17, 0.18, -0.012)):
            prof, _ = pillow(0.05, 0.024, 0.0, 1)
            roll = rr_lathe(rr_outline(0.07, rh, 0.07, 2), prof, apex1=0.058, cap0=False)
            mv(roll, (x, 0, -0.012))
            z = zc + dz
            m.add(standing(roll, (0, back_y(z, yc, zc) - th, z), TILT), 'mint', ID_GLOSS)
        chair_frame(m, 0.027, 0.16, 0.155, yb, S - 0.096, z_top=zc + hd - 0.06,
                    yb_top=back_y(zc + hd - 0.06, yb, 0.3))
        top = zc + hd
    else:
        # plush: velvet cherry, piped in cream; the back cushion sits on the seat, no uprights
        hw, hd, rc, h, re = 0.245, 0.222, 0.1, 0.112, 0.045
        z0 = S - h - 0.012
        prof = cushion(m, hw, hd, rc, z0, h, re, 'cherry', ID_CLOTH, k=3, n=2, dome=0.012)
        ol = rr_outline(hw, hd, rc, 3)
        pz, po = z0 + h - re * 0.42, -re * 0.12
        m.add(ring_tube([p + n * po + V((0, 0, pz)) for p, n in ol], 0.019, 4), 'cream_lt', ID_GLOSS)
        # back: a wrap-around cushion leaning back, its foot sunk into the seat
        bhw, bhd, bth = 0.28, 0.3, 0.095
        zc = z0 + 0.03 + bhd
        yc = 0.215 + bth * 0.5
        bm = rr_lathe(rr_outline(bhw, bhd, (0.07, 0.21, 0.21, 0.07), 3), pillow(bth, 0.04, 0.0, 2, dome=0.012)[0], cap0=True)
        for v in bm.verts:
            v.co.z -= 0.55 * v.co.x * v.co.x      # sides forward (towards the sitter) once stood up
        m.add(standing(bm, (0, yc + bth, zc), TILT), 'cherry', ID_CLOTH)
        # piping round the back's front face
        olb = rr_outline(bhw, bhd, (0.07, 0.21, 0.21, 0.07), 3)
        pipe = [V((p.x + n.x * (-0.006), p.y + n.y * (-0.006), bth - 0.014 - 0.55 * p.x * p.x)) for p, n in olb]
        rt = ring_tube(pipe, 0.018, 4, nrm=(0, 0, 1))
        m.add(standing(rt, (0, yc + bth, zc), TILT), 'cream_lt', ID_GLOSS)
        # short stout chrome legs
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * 0.17, sy * 0.15
                m.add(rod([(x + sx * 0.012, y + sy * 0.012, 0.0), (x, y, z0 + 0.03)], 0.03, 6, ends=0.03, tip=0.012),
                      'chrome', ID_CHROME)
        top = zc + bhd
    m.extras = dict(seat_top=S, seat=[0.0, S, 0.0], faces='+Z', back_top=round(top, 3), tier=tier)
    m.shadow.update(margin=0.16, dist=0.5, gain=2.0, gamma=0.8, contact=2.0)
    return m

def build_chair_diner_1():
    return build_chair(1)

def build_chair_diner_2():
    return build_chair(2)

def build_chair_diner_3():
    return build_chair(3)

def build_chair_diner_4():
    return build_chair(4)

# ----------------------------------------------------------------------------------------------
# the table setting (stands on a table top, between the two plates: plates sit 0.24 m either side of the centre
# along x, 0.34 m across, so everything stays within |x| < 0.06)
# ----------------------------------------------------------------------------------------------
def squeeze_bottle(m, c, body, tip_col):
    prof = [(0.036, 0.0), (0.043, 0.012), (0.044, 0.1), (0.036, 0.124), (0.024, 0.134), (0.022, 0.146),
            (0.012, 0.168), (0.0, 0.178)]
    m.add(mv(lathe(prof, 8, cap0=True, cap1=False), c), None,
          fcol=lambda f, src: (tip_col if band_of(f, src) >= 4 else body, ID_GLOSS))

def build_table_setting():
    m = Model('table_setting', mount='table')
    squeeze_bottle(m, (0.0, -0.115, 0.0), 'cherry', 'cherry_dk')     # ketchup in front (glTF +z)
    squeeze_bottle(m, (0.0, 0.115, 0.0), 'mustard', 'wood_lt')       # mustard behind
    # napkin holder: chrome foot and two rounded cheeks, a block of milk napkins standing in it
    side = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # outline xy -> world yz, thickness -> x
    for sx in (-1, 1):
        ch = soft_box((0, 0, 0), 0.06, 0.04, 0.012, 0.005, rc=(0.012, 0.028, 0.028, 0.012), k=1, n=1, M=side)
        m.add(mv(ch, (sx * 0.024 - 0.006, 0, 0.04)), 'chrome', ID_CHROME)
    m.add(soft_box((0, 0, 0), 0.018, 0.052, 0.092, 0.01, rc=0.014, k=1, n=1), 'milk', ID_CLAY)
    m.extras = dict(on='table_top')
    m.ao.update(dist=0.12)
    m.shadow.update(margin=0.06, dist=0.35, gain=1.7, gamma=0.8, near=0.04)
    m.centre = False
    return m

# ----------------------------------------------------------------------------------------------
# potted plants
# ----------------------------------------------------------------------------------------------
def pot(m, h, r, body, rim, segs=14):
    prof = [(r * 0.74, 0.0), (r * 0.8, 0.016), (r * 0.9, h * 0.5), (r * 0.97, h - 0.05), (r * 1.06, h - 0.038),
            (r * 1.1, h - 0.012), (r * 1.06, h + 0.004), (r * 0.96, h), (r * 0.92, h - 0.02), (0.0, h - 0.024)]
    def fc(f, src):
        b = band_of(f, src)
        if b >= 8 or b == -2:
            return 'wood_dk', ID_CLAY          # soil
        return (rim if b >= 3 else body), ID_GLOSS
    m.add(lathe(prof, segs, cap0=True, cap1=False), None, fcol=fc)

def bush(m, blobs, col, sub=2, lump=0.0, seed=1):
    """overlapping soft balls; faces buried inside another ball are dropped."""
    def inside(p, j):
        c, r, s = blobs[j]
        d = p - V(c)
        return (d.x / (r * s[0])) ** 2 + (d.y / (r * s[1])) ** 2 + (d.z / (r * s[2])) ** 2 < 0.9
    for i, (c, r, s) in enumerate(blobs):
        bm = blob(c, r, sub, s, lump, seed + i)
        others = [j for j in range(len(blobs)) if j != i]
        kill = [f for f in bm.faces if any(all(inside(v.co, j) for v in f.verts) for j in others)]
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES')
        m.add(bm, col, ID_FOLIAGE, crease=None)

def build_plant_pot():
    m = Model('plant_pot')
    pot(m, 0.4, 0.2, 'cream', 'cherry')
    bush(m, [((0.0, 0.0, 0.7), 0.27, (1, 1, 0.94)),
             ((0.15, -0.09, 0.5), 0.16, (1, 1, 1)), ((-0.16, -0.06, 0.51), 0.155, (1, 1, 1)),
             ((0.02, 0.16, 0.52), 0.16, (1, 1, 1))], 'leaf', seed=3)
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.16, gain=1.6)
    return m

def build_plant_pot_flowers():
    m = Model('plant_pot_flowers')
    rnd = random.Random(7)
    pot(m, 0.32, 0.17, 'cherry', 'cream', 12)
    blobs = [((0.0, 0.0, 0.44), 0.19, (1.05, 1.05, 0.8)), ((0.12, 0.05, 0.4), 0.13, (1, 1, 0.9)),
             ((-0.1, 0.08, 0.41), 0.13, (1, 1, 0.9)), ((0.0, -0.12, 0.4), 0.12, (1, 1, 0.9))]
    bush(m, blobs, 'leaf', seed=11)
    cols = ['cherry_lt', 'mustard', 'cream_lt', 'cherry_lt', 'mustard', 'cream_lt', 'cherry_lt', 'mustard', 'cream_lt']
    for i in range(7):
        a = 2 * PI * i / 7 + rnd.uniform(-0.2, 0.2)
        e = rnd.uniform(0.25, 0.95) if i % 3 else 1.25
        d = V((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        p = V((0, 0, 0.42)) + V((d.x * 0.205, d.y * 0.205, d.z * 0.17))
        m.add(blob(p, 0.042, 1, (1, 1, 0.8), 0.0), cols[i], ID_CLAY, crease=None)
    m.ao.update(dist=0.25)
    m.shadow.update(margin=0.15, gain=1.6)
    return m

# ----------------------------------------------------------------------------------------------
# the pendant lamp: hangs from its origin (the ceiling point) down; a mustard glass dome (lamp glass: it glows at night,
# and from above the camera sees the dome, not the bulb under it), a glowing cream bulb.
# A shortish drop (at 0.9 m the shade sat on the table on screen and the rod read as a lollipop stick standing on it)
# ----------------------------------------------------------------------------------------------
LAMP_DROP = 0.72

def build_pendant_lamp():
    m = Model('pendant_lamp', mount='ceiling', card=False)
    m.add(lathe([(0.02, -0.06), (0.045, -0.048), (0.074, -0.022), (0.078, 0.0)], 8, cap0=False,
                cap1=True), 'chrome', ID_CHROME)
    zs = -LAMP_DROP + 0.2           # top of the shade
    m.add(rod([(0, 0, -0.04), (0, 0, zs - 0.02)], 0.02, 6, ends=0.02), 'chrome', ID_CHROME)
    zr = -LAMP_DROP + 0.05          # the shade's rim
    outer = [(0.19, zr - 0.004), (0.205, zr + 0.008), (0.192, zr + 0.05), (0.14, zr + 0.115), (0.07, zs - 0.005),
             (0.032, zs + 0.012), (0.022, zs + 0.04)]
    m.add(lathe(outer, 12, cap0=False, cap1=True), None,
          fcol=lambda f, src: ('chrome', ID_CHROME) if band_of(f, src) in (0, 5, -2) else ('mustard', ID_LAMP))
    inner = [(0.0, zs - 0.03), (0.09, zs - 0.045), (0.15, zr + 0.08), (0.18, zr + 0.025), (0.19, zr - 0.004)]
    m.add(lathe(inner, 12, cap0=False, cap1=False), 'cream_lt', ID_LAMP)
    m.add(lathe([(0.0, -LAMP_DROP), (0.04, -LAMP_DROP + 0.012), (0.058, -LAMP_DROP + 0.05), (0.04, zr + 0.06),
                 (0.0, zr + 0.08)], 8, cap0=False, cap1=False), 'cream_lt', ID_LAMP)
    m.extras = dict(hangs=True, bulb=[0.0, round(-LAMP_DROP + 0.05, 3), 0.0], drop=LAMP_DROP)
    m.ao.update(dist=0.2)
    m.centre = False
    return m

# ----------------------------------------------------------------------------------------------
# pictures: origin at the back centre (on the wall), the picture stands out along +Z (Blender -Y)
# ----------------------------------------------------------------------------------------------
def frame(m, w, h, mat):
    """a rounded wood frame w x h (outside) with a mat panel of colour `mat`; returns the mat's front (Blender y)."""
    ol = rr_outline(w / 2, h / 2, 0.035, 2)
    prof = [(-0.004, 0.0), (0.0, 0.01), (0.0, 0.03), (-0.012, 0.046), (-0.03, 0.05), (-0.048, 0.046),
            (-0.058, 0.034), (-0.06, 0.018)]
    bm = rr_lathe(ol, prof, cap0=False, cap1=False)
    m.add(standing(bm, (0, 0, 0)), 'wood', ID_CLAY)
    back = rr_lathe(rr_outline(w / 2 - 0.05, h / 2 - 0.05, 0.02, 2), [(0.0, 0.0), (0.0, 0.019)], cap0=False, cap1=True)
    m.add(standing(back, (0, 0, 0)), mat, ID_CLAY)
    return -0.019

def build_picture_large():
    m = Model('picture_large', mount='wall', card=False)
    w, h = 0.74, 0.52
    y = frame(m, w, h, 'cream_lt')
    zb = -h / 2 + 0.05             # the mat's bottom
    m.add(plate((0.14, y - 0.004, 0.06), 0.16, 0.16, rc=0.08, k=3), 'mustard', ID_CLAY)          # the sun
    m.add(standing(rr_lathe(rr_outline(0.2, 0.11, (0.01, 0.11, 0.11, 0.01), 3), [(0, 0), (-0.02, 0.004)], apex1=0.007,
                            cap0=False), (-0.1, y - 0.004, zb + 0.11)), 'mint', ID_CLAY)              # far hill
    m.add(standing(rr_lathe(rr_outline(0.22, 0.085, (0.01, 0.085, 0.085, 0.01), 3), [(0, 0), (-0.02, 0.004)], apex1=0.007,
                            cap0=False), (0.1, y - 0.011, zb + 0.085)), 'mint_dk', ID_CLAY)          # near hill
    m.add(plate((0.0, y - 0.016, zb + 0.022), w - 0.11, 0.044, rc=0.012, k=2), 'cherry', ID_CLAY)    # a road
    m.extras = dict(size=[w, h], on='wall')
    m.ao.update(dist=0.08)
    m.centre = False
    return m

def build_picture_medium():
    m = Model('picture_medium', mount='wall', card=False)
    w, h = 0.4, 0.5      # (the 1.5 m walls' cream band is 0.55 m high)
    y = frame(m, w, h, 'mint_lt')
    # a milkshake: a cream glass, whipped top, a cherry and a straw
    k = 0.86
    m.add(plate((0.0, y - 0.004, -0.06 * k), 0.16 * k, 0.24 * k, rc=(0.05, 0.015, 0.015, 0.05), k=2), 'cream_lt', ID_CLAY)
    m.add(plate((0.0, y - 0.008, 0.075 * k), 0.2 * k, 0.09 * k, rc=0.045 * k, k=3), 'cream', ID_CLAY)
    m.add(plate((0.055 * k, y - 0.012, 0.15 * k), 0.035, 0.17 * k, rc=0.017, k=2), 'cherry_lt', ID_CLAY)
    m.add(plate((-0.01 * k, y - 0.014, 0.14 * k), 0.075 * k, 0.075 * k, rc=0.037 * k, k=3), 'cherry', ID_CLAY)
    m.extras = dict(size=[w, h], on='wall')
    m.ao.update(dist=0.08)
    m.centre = False
    return m

def build_picture_small():
    m = Model('picture_small', mount='wall', card=False)
    w, h = 0.36, 0.36
    y = frame(m, w, h, 'ink')
    # a cup of coffee on a saucer, chalk-board style
    m.add(plate((0.0, y - 0.004, -0.075), 0.2, 0.035, rc=0.017, k=2), 'cream_dk', ID_CLAY)
    m.add(plate((-0.01, y - 0.008, -0.01), 0.13, 0.11, rc=(0.045, 0.012, 0.012, 0.045), k=2), 'cream_lt', ID_CLAY)
    m.add(plate((0.065, y - 0.006, 0.0), 0.06, 0.06, rc=0.03, k=2), 'cream_lt', ID_CLAY)
    m.add(plate((0.065, y - 0.009, 0.0), 0.026, 0.026, rc=0.013, k=2), 'ink', ID_CLAY)
    m.add(plate((-0.01, y - 0.006, 0.085), 0.03, 0.06, rc=0.015, k=2), 'mustard', ID_CLAY)
    m.extras = dict(size=[w, h], on='wall')
    m.ao.update(dist=0.08)
    m.centre = False
    return m

# ----------------------------------------------------------------------------------------------
# the waiters' station: a cream service cabinet with mint doors, a cherry counter top at counter height,
# a stack of plates and a coffee urn on it
# ----------------------------------------------------------------------------------------------
COUNTER = 0.7         # scene facts: counters at 0.7 m

def build_waiter_station():
    m = Model('waiter_station')
    hw, hd = 0.5, 0.24
    m.add(soft_box((0, 0.01, 0), hw - 0.04, hd - 0.04, 0.08, 0.025, rc=0.05, k=2, n=1), 'ink', ID_CLAY)   # kick plinth
    m.add(soft_box((0, 0, 0.06), hw - 0.01, hd, COUNTER - 0.13, 0.03, rc=0.06, k=3, n=2), 'cream', ID_GLOSS)  # body
    for sx in (-1, 1):
        door = soft_box((0, 0, 0), 0.205, 0.2, 0.022, 0.01, rc=0.05, k=2, n=1)
        m.add(standing(door, (sx * 0.235, -hd + 0.006, 0.345)), 'mint', ID_GLOSS)
        m.add(blob((sx * 0.07, -hd - 0.03, 0.47), 0.024, 1), 'chrome', ID_CHROME, crease=None)
    # counter top: chrome edge band, cherry laminate
    top = [(-0.04, COUNTER - 0.07), (0.0, COUNTER - 0.062), (0.018, COUNTER - 0.05), (0.022, COUNTER - 0.03),
           (0.016, COUNTER - 0.014), (0.004, COUNTER - 0.003), (-0.012, COUNTER)]
    m.add(rr_lathe(rr_outline(hw + 0.005, hd + 0.02, 0.07, 3), top, apex1=None, cap0=True, cap1=True), None,
          fcol=lambda f, src: ('cherry', ID_GLOSS) if band_of(f, src) in (4, 5, -2) else ('chrome', ID_CHROME))
    # a stack of milk plates
    prof = [(0.07, 0.0)]
    for i in range(3):
        z = 0.026 * i
        prof += [(0.122, z + 0.01), (0.11, z + 0.026)]
    prof += [(0.0, 0.026 * 3 - 0.003)]
    m.add(mv(lathe(prof, 12, cap0=True, cap1=False), (-0.24, 0.02, COUNTER)), 'milk', ID_GLOSS)
    # coffee urn: chrome body, ink handle and knob
    urn = [(0.07, 0.0), (0.082, 0.012), (0.085, 0.16), (0.07, 0.185), (0.06, 0.19), (0.062, 0.2), (0.04, 0.222),
           (0.0, 0.226)]
    m.add(mv(lathe(urn, 10, cap0=True, cap1=False), (0.2, 0.03, COUNTER)), 'chrome', ID_CHROME)
    m.add(blob((0.2, 0.03, COUNTER + 0.235), 0.022, 1), 'ink', ID_CLAY, crease=None)
    m.add(rod(fillet([(0.27, 0.03, COUNTER + 0.15), (0.32, 0.03, COUNTER + 0.15), (0.32, 0.03, COUNTER + 0.05),
                      (0.27, 0.03, COUNTER + 0.05)], 0.03, 2), 0.016, 5, ends=0.0), 'ink', ID_CLAY)
    m.add(rod([(0.13, 0.03, COUNTER + 0.07), (0.1, 0.03, COUNTER + 0.06)], 0.014, 5, ends=0.0), 'chrome', ID_CHROME)
    m.extras = dict(top=COUNTER, faces='+Z')
    m.shadow.update(margin=0.18, gain=1.5, spokes=12)
    return m

# ----------------------------------------------------------------------------------------------
# build + export
# ----------------------------------------------------------------------------------------------
BUILDERS = dict(
    table_round=build_table_round,
    chair_diner_1=build_chair_diner_1, chair_diner_2=build_chair_diner_2, chair_diner_3=build_chair_diner_3,
    chair_diner_4=build_chair_diner_4, table_setting=build_table_setting,
    plant_pot=build_plant_pot, plant_pot_flowers=build_plant_pot_flowers, pendant_lamp=build_pendant_lamp,
    picture_large=build_picture_large, picture_medium=build_picture_medium, picture_small=build_picture_small,
    waiter_station=build_waiter_station,
)
BUDGET = dict(table_round=700, chair_diner_1=900, chair_diner_2=900, chair_diner_3=900, chair_diner_4=900,
              table_setting=400, plant_pot=600, plant_pot_flowers=600, pendant_lamp=400, picture_large=400,
              picture_medium=400, picture_small=400, waiter_station=1200)

def export_kit(builders, budget, out, source, only=(), blend=None, report=None):
    """build the models (`only` a subset of `builders`, name -> fn() returning a Model), print their stats against
    `budget`, and export them as one Draco GLB with the kit contract in its asset extras (shared by the kits of the
    toy look: this file, tools/blender/kitchen.py)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.context.scene.collection
    names = list(only) or list(builders.keys())
    stats = {}
    for name in names:
        mdl = builders[name]()
        ob = mdl.finish(col)
        st = mdl.stats
        lo, hi = st['lo'], st['hi']
        size = [round(hi.x - lo.x, 3), round(hi.z - lo.z, 3), round(hi.y - lo.y, 3)]
        me = ob.data
        uv = me.uv_layers[0].data
        ids = sorted({int(uv[p.loop_start].uv[0] * 16) for p in me.polygons if p.material_index == 0})
        stats[name] = dict(tris=st['tris'], card_tris=st['card_tris'], size_gltf=size, min_gltf=gl(V((lo.x, hi.y, lo.z))),
                           max_gltf=gl(V((hi.x, lo.y, hi.z))), ids=ids, ao=st['ao'], card_max=st.get('card_max'),
                           shift=st.get('shift'), extras=mdl.extras)
        b = budget.get(name, 400)
        print(f'STAT {name:18s} tris={st["tris"]:5d}/{b:<5d} {"OVER" if st["tris"] > b else "ok  "} card={st["card_tris"]:4d} '
              f'size(x,y,z)={size} ids={ids} ao={st["ao"]} card_max={st.get("card_max")} shift={st.get("shift")}')
    if blend:
        bpy.ops.wm.save_as_mainfile(filepath=blend)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=False, export_apply=True,
                              export_extras=True, export_yup=True, export_texcoords=True, export_normals=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False,
                              export_animations=False, export_cameras=False, export_lights=False,
                              export_draco_mesh_compression_enable=DRACO, export_draco_mesh_compression_level=10,
                              export_draco_position_quantization=14, export_draco_normal_quantization=10,
                              export_draco_texcoord_quantization=12, export_draco_color_quantization=10)
    j, rest = read_glb(out)
    j.setdefault('asset', {})['extras'] = {
        'source': source, 'units': 'metres', 'front': '+Z', 'contract': 'design/ferdis-toy-look.md',
        'color_0': 'RGBA: rgb palette colour (linear), a baked occlusion (1 open .. 0.35)',
        'material_id': 'TEXCOORD_0.u = (id + 0.5) / 16: 0 clay, 1 gloss, 2 glass, 3 lamp glass, 5 chrome, 7 foliage, 9 cloth, 10 emissive',
        'toy_shadow': f'contact-shadow card at y = {CARD_Z}: COLOR_0 = (1, 1, 1, strength <= {CARD_MAX})'}
    write_glb(out, j, rest)
    print('WROTE', out, os.path.getsize(out))
    if report:
        def conv(o):
            if hasattr(o, 'to_list'):
                return o.to_list()
            return str(o)
        json.dump(stats, open(report, 'w'), indent=1, default=conv)

def main():
    export_kit(BUILDERS, BUDGET, OUT, 'tools/blender/diner.py', ONLY, BLEND, REPORT)

if __name__ == '__main__':
    main()
