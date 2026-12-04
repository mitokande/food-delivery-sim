"""Ferdi's toy diner - the people (Blender 5.3, headless, fully procedural).

    blender -b --factory-startup -P tools/blender/people.py -- [--out assets/models/people.glb] [--nodraco]
            [--report stats.json] [--rays 160]

Builds the people of the "toy diner" look of Ferdi's (idle4.html?look=toy, design/ferdis-toy-look.md): soft vinyl-toy
figures (a large rounded head with sculpted hair, a friendly face, a bean of a body, mitten hands, short sturdy legs)
as a kit of PARTS the game puts together per person (js/idle4/people.js): heads with their hair, bodies, sleeves, legs,
hats, glasses and facial hair, and the things people wear or hold. Exports ONE Draco GLB with a rig and its clips.

Conventions (the runtime depends on them; the contract is the design doc's "People" section):
  * metres at the game's scale; glTF +Y up, the figure faces +Z.  In Blender (Z up) front is -Y; export_yup swaps.
    The geometry is written here in glTF axes (G(): x, y up, z front) and turned into Blender's on the way in.
  * one top-level node per part, named as the part, no transform; one mesh, material `toy`; no contact card (the game
    puts a round toyBlob() under every person).  Every part is modelled in the rig's rest pose (arms straight out to
    the sides, as the clips expect), round the figure's origin on the floor between the feet.
  * COLOR_0 is RGBA: rgb the part's default colour (linear), a the baked occlusion (1 open .. 0.35), baked with the
    figure standing in its idle pose (arms down), so the arms shade the body's sides and the head the shoulders.
  * TEXCOORD_0: u = (material id + 0.5) / 16 as in every kit of the look, v = 0.5.
    TEXCOORD_1: u = (colour slot + 0.5) / 16, v = (bone + 0.5) / 16 (glTF's v).  The slot says which of the person's
    colours a face takes (SLOTS; 0 keeps the baked colour: eyes, mouth, soles, buttons); the bone is the one joint
    the vertex follows (BONES; rigid toy parts: a weight of 1, nothing stretches).
  * the node `rig`: the skeleton as plain nodes (root, leg-left, leg-right, torso, arm-left, arm-right, head; the bone
    names and hierarchy of Kenney's mini characters, CC0), rest rotations identity, joints at this figure's places;
    its extras: `palette` (the people's colours and the locked palette, sRGB hex), `slots`, `bones`, `hold` (where a
    carried thing sits in the `holding-both` pose), `seat` (how far the hips sit above the seat in `sit`), `hat_hair`
    (the hair style a head takes under a hat: HAT_HAIR).
  * animations: the clips the game plays (idle, walk, sit, drive, holding-both, interact-right, attack-melee-right),
    taken from Kenney's mini characters (assets/models/chars/character-male-a.glb, CC0) with their timing, translations
    in metres, adjusted to this figure: the arms hang closer to the body (DROOP), hold a tray in front with both hands
    (HOLD), the legs sit straight out and the hips rest on the seat (SIT).
"""
import bpy, bmesh, math, os, sys, json, struct
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from props import hx, s2l, read_glb, write_glb  # noqa: E402
from diner import PAL, kit_material, AO_MIN  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
OUT = os.path.abspath(_arg('--out', os.path.join(ROOT, 'assets', 'models', 'people.glb')))
DRACO = '--nodraco' not in argv
REPORT = _arg('--report')
NRAYS = int(_arg('--rays', '160'))
KENNEY = os.path.join(ROOT, 'assets', 'models', 'chars', 'character-male-a.glb')

V = Vector
PI = math.pi
ID_CLAY, ID_GLOSS, ID_CHROME, ID_CLOTH = 0, 1, 5, 9

# ----------------------------------------------------------------------------------------------
# the people's palette: skin and hair tones and a few clothing colours the locked palette lacks (design doc, People)
# ----------------------------------------------------------------------------------------------
PPL = {
    'skin_1': '#f8dac2', 'skin_2': '#efbf98', 'skin_3': '#d79f70', 'skin_4': '#a9704a', 'skin_5': '#6f4932',
    'blush_1': '#f2a7a0', 'blush_2': '#ec9a86', 'blush_3': '#d9826a', 'blush_4': '#a85c48', 'blush_5': '#7c4536',
    'hair_ink': '#332e37', 'hair_brown': '#5b3b29', 'hair_chestnut': '#8c522f', 'hair_ginger': '#cf6b34',
    'hair_blond': '#e6bd6c', 'hair_grey': '#bcb6b0',
    'denim': '#5677a6', 'navy': '#3e4b6f', 'plum': '#8b68a8', 'sky': '#8dbad9', 'tangerine': '#ea8a3d', 'rose': '#e696a5',
}
COLS = {**PAL, **PPL}

def lin(name):
    if name not in COLS:
        raise ValueError(f'colour {name!r} is not in the palette')
    return tuple(s2l(c) for c in hx(COLS[name]))

# colour slots (TEXCOORD_1.u) and their default colours; the runtime gives each person their own
SLOTS = ['fixed', 'skin', 'hair', 'top', 'top2', 'bottom', 'shoes', 'accent', 'hat', 'hat2', 'blush']
SLOT = {s: i for i, s in enumerate(SLOTS)}
DEFAULT = dict(skin='skin_2', hair='hair_brown', top='mint', top2='milk', bottom='denim', shoes='ink', accent='cherry',
               hat='milk', hat2='cherry', blush='blush_2')
MID = dict(skin=ID_CLAY, hair=ID_CLAY, top=ID_CLOTH, top2=ID_CLOTH, bottom=ID_CLOTH, shoes=ID_GLOSS, accent=ID_CLOTH,
           hat=ID_CLOTH, hat2=ID_CLOTH, blush=ID_CLAY)

# ----------------------------------------------------------------------------------------------
# the rig: Kenney's bone names and hierarchy, this figure's joints (glTF axes, metres, relative to the parent)
# ----------------------------------------------------------------------------------------------
BONES = ['root', 'leg-left', 'leg-right', 'torso', 'arm-left', 'arm-right', 'head']
BONE = {b: i for i, b in enumerate(BONES)}
PARENT = {'root': None, 'leg-left': 'root', 'leg-right': 'root', 'torso': 'root', 'arm-left': 'torso',
          'arm-right': 'torso', 'head': 'torso'}
HIP, SHOULDER, NECK = 0.33, 0.555, 0.60     # joint heights: the hips (legs 0.33 m: Kenney's walk then covers 1.5 m/s,
LEG_X, ARM_X = 0.095, 0.185                 # the guests' pace), the shoulders, the neck (the head's bottom)
JOINT = {'root': (0, 0, 0), 'leg-left': (LEG_X, HIP, 0), 'leg-right': (-LEG_X, HIP, 0), 'torso': (0, HIP, 0),
         'arm-left': (ARM_X, SHOULDER - HIP, 0), 'arm-right': (-ARM_X, SHOULDER - HIP, 0), 'head': (0, NECK - HIP, 0)}

def joint_abs(b):
    p = V((0, 0, 0))
    while b:
        p += V(JOINT[b])
        b = PARENT[b]
    return p

# the clips' adjustments (see the docstring)
DROOP = math.radians(22)    # the hanging arms 22 degrees closer to the body than Kenney's 45-degree hang
HOLD_OUT, HOLD_DOWN = math.radians(12), math.radians(16)   # holding-both: arms forward, a little out and down
DRIVE_OUT, DRIVE_DOWN = math.radians(28), math.radians(22)  # drive: hands on the handlebars
SIT_LEGS = math.radians(85)  # sit, drive: legs straight out (Kenney's 75 dipped them into the seat's front)
SIT_DROP = 0.29              # ... and the hips this much lower: the seat (0.27) under the bottom with the game's SIT.y

def G(p):
    """glTF axes -> Blender's (export_yup turns them back)."""
    return V((p[0], -p[2], p[1]))

# everything on the head (the head, its hair, hats, glasses, what hangs under the chin) is modelled at the sizes below
# and then grown about the neck by HEAD_GROW: the heads are what the camera sees of people from above, and at this
# size they read on a phone and bring the figure to today's height (1.34 m)
HEAD_GROW = (1.08, 1.05, 1.05)

def head_xf(p):
    p = V(p)
    return V((p.x * HEAD_GROW[0], NECK + (p.y - NECK) * HEAD_GROW[1], p.z * HEAD_GROW[2]))

def sp(x, e):
    return math.copysign(abs(x) ** e, x)

def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

# ----------------------------------------------------------------------------------------------
# geometry in glTF axes: (verts [V], faces [[i, ...]]) lists
# ----------------------------------------------------------------------------------------------
def rings_mesh(rings, apex0=None, apex1=None, closed=True):
    """quads between consecutive rings (equal lengths), fans to apex0 (before the first ring) and apex1 (after the
    last). Winding is fixed afterwards (orient)."""
    vs, fs = [], []
    idx = []
    for r in rings:
        idx.append(list(range(len(vs), len(vs) + len(r))))
        vs += [V(p) for p in r]
    m = len(rings[0])
    for a, b in zip(idx[:-1], idx[1:]):
        for k in range(m if closed else m - 1):
            k1 = (k + 1) % m
            fs.append([a[k], a[k1], b[k1], b[k]])
    if apex0 is not None:
        c = len(vs)
        vs.append(V(apex0))
        for k in range(m if closed else m - 1):
            fs.append([idx[0][(k + 1) % m], idx[0][k], c])
    if apex1 is not None:
        c = len(vs)
        vs.append(V(apex1))
        for k in range(m if closed else m - 1):
            fs.append([idx[-1][k], idx[-1][(k + 1) % m], c])
    return vs, fs

def fnormal(vs, f):
    n = V((0, 0, 0))
    for i in range(len(f)):
        a, b = vs[f[i]], vs[f[(i + 1) % len(f)]]
        n += a.cross(b)
    return n

def orient(vs, fs, out):
    """turn every face so its normal points along out(centre) (a point -> an outward direction)."""
    res = []
    for f in fs:
        c = sum((vs[i] for i in f), V((0, 0, 0))) / len(f)
        res.append(f if fnormal(vs, f).dot(out(c)) >= 0 else list(reversed(f)))
    return res

def from_centre(c):
    c = V(c)
    return lambda p: p - c

def from_axis(a, d):
    """outward from the line through a along d."""
    a, d = V(a), V(d).normalized()
    return lambda p: (p - a) - d * (p - a).dot(d)

def squircle(hw, hd, n, cols, lon0=90.0, y=0.0, cx=0.0, cz=0.0):
    """a ring of `cols` points round a superellipse (exponent n) in a horizontal plane, from lon0 (degrees, 90 is the
    front +z, 0 the figure's left +x) the way of decreasing lon."""
    out = []
    for k in range(cols):
        a = math.radians(lon0 - 360.0 * k / cols)
        out.append(V((cx + hw * sp(math.cos(a), 2 / n), y, cz + hd * sp(math.sin(a), 2 / n))))
    return out

def lathe_y(prof, cols, n=2.0, apex0=None, apex1=None, lon0=90.0, cz=0.0, cx=0.0):
    """a body of horizontal superellipse rings: prof [(y, hw, hd[, dz])] bottom to top."""
    rings = [squircle(e[1], e[2], n, cols, lon0, e[0], cx, cz + (e[3] if len(e) > 3 else 0.0)) for e in prof]
    vs, fs = rings_mesh(rings, apex0, apex1)
    return vs, orient(vs, fs, from_axis((cx, 0, cz), (0, 1, 0)))

def tube_along(p0, d, prof, segs, up=(0, 1, 0), apex0=None, apex1=None, phase=0.0):
    """a tube along direction d from p0: prof [(s, r[, r2])] (s along d; r2 a second radius across `up`)."""
    d = V(d).normalized()
    u = V(up)
    u = (u - d * u.dot(d)).normalized()
    w = d.cross(u)
    rings = []
    for e in prof:
        s, r = e[0], e[1]
        r2 = e[2] if len(e) > 2 else r
        c = V(p0) + d * s
        rings.append([c + u * (r * math.cos(phase + 2 * PI * k / segs)) + w * (r2 * math.sin(phase + 2 * PI * k / segs))
                      for k in range(segs)])
    a0 = None if apex0 is None else V(p0) + d * apex0
    a1 = None if apex1 is None else V(p0) + d * apex1
    vs, fs = rings_mesh(rings, a0, a1)
    return vs, orient(vs, fs, from_axis(p0, d))

def ellipsoid(c, r, cols=8, rows=4, axes=None):
    """a low ellipsoid: `rows` latitude bands, poles on the first axis' ... the second (up) axis by default."""
    c = V(c)
    ax = axes or (V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)))
    rings = []
    for i in range(1, rows):
        lat = -PI / 2 + PI * i / rows
        rings.append([c + ax[0] * (r[0] * math.cos(lat) * math.cos(2 * PI * k / cols)) + ax[1] * (r[1] * math.sin(lat))
                      + ax[2] * (r[2] * math.cos(lat) * math.sin(2 * PI * k / cols)) for k in range(cols)])
    vs, fs = rings_mesh(rings, c - ax[1] * r[1], c + ax[1] * r[1])
    return vs, orient(vs, fs, from_centre(c))

def slab(top, thick):
    """a convex outline (a ring of points) made a slab `thick` deep under it: a brim, a peak, a visor."""
    bot = [q + V((0, -thick, 0)) for q in top]
    vs = list(top) + bot
    n = len(top)
    fs = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(range(n)), [n + i for i in reversed(range(n))]]
    c = sum(vs, V((0, 0, 0))) / len(vs)
    return vs, orient(vs, fs, from_centre(c))

def mirror_x(mesh):
    vs, fs = mesh
    return [V((-p.x, p.y, p.z)) for p in vs], [list(reversed(f)) for f in fs]

def moved(mesh, d):
    vs, fs = mesh
    return [p + V(d) for p in vs], fs

# ----------------------------------------------------------------------------------------------
# the head: a soft superellipsoid with the hair sculpted on (a ledge at the hairline), the face on it
# ----------------------------------------------------------------------------------------------
HC = V((0.0, 0.94, 0.012))
HA, HB, HZ, HN, HM, HTAPER = 0.315, 0.34, 0.285, 2.8, 2.4, 0.05   # half sizes, plan / vertical roundness, cheeks
LONS = [90, 71, 52, 33, 14, -8, -35, -62, -90, -118, -145, -172, 166, 147, 128, 109]  # columns (denser at the face,
# mirror-symmetric: lon <-> 180 - lon)

def head_pt(lon, lat, t=0.0):
    """a point of the head's surface grown by t (degrees; lon 90 the front, lat 90 the top)."""
    a, b = math.radians(lon), math.radians(lat)
    cl, sl = sp(math.cos(b), 2 / HM), sp(math.sin(b), 2 / HM)
    k = 1.0 - HTAPER * sl
    return V((HC.x + (HA + t) * k * cl * sp(math.cos(a), 2 / HN), HC.y + (HB + t) * sl,
              HC.z + (HZ + t) * k * cl * sp(math.sin(a), 2 / HN)))

def lat_of(y, t=0.0):
    s = max(-1.0, min(1.0, (y - HC.y) / (HB + t)))
    return math.degrees(math.asin(sp(s, HM / 2)))

def left_lon(lon):
    """the left-half longitude (-90..90) of a mirror-symmetric style."""
    lon = (lon + 180.0) % 360.0 - 180.0
    if lon > 90:
        return 180.0 - lon
    if lon < -90:
        return -180.0 - lon
    return lon

def curve(cps, sym=True):
    """a smooth function of the longitude through control points [(lon, value)] (on the left half if sym)."""
    cps = sorted(cps)
    def f(lon):
        x = left_lon(lon) if sym else (lon + 180.0) % 360.0 - 180.0
        if x <= cps[0][0]:
            return cps[0][1]
        if x >= cps[-1][0]:
            return cps[-1][1]
        for (x0, y0), (x1, y1) in zip(cps[:-1], cps[1:]):
            if x0 <= x <= x1:
                u = (x - x0) / (x1 - x0) if x1 > x0 else 0.0
                return y0 + (y1 - y0) * (0.5 - 0.5 * math.cos(PI * u))
        return cps[-1][1]
    return f

# hair styles: lo/hi the hairline heights round the head (lon -> y; hi: a band with skin above, a bald top);
# t the hair's thickness at the hairline and at the crown; lump: curls; flare: grows towards the hair's lower edge;
# ears: whether they show
STYLES = {
    'bald':  dict(),
    'crop':  dict(lo=curve([(-90, 0.78), (0, 1.0), (60, 1.11), (90, 1.13)]), t=(0.016, 0.022), ears=True),
    'short': dict(lo=curve([(-90, 0.75), (-30, 0.86), (0, 0.98), (50, 1.08), (90, 1.10)]), t=(0.03, 0.045), ears=True),
    'side':  dict(lo=curve([(-90, 0.75), (-30, 0.86), (0, 0.97), (40, 1.03), (90, 1.07), (130, 1.12), (180, 0.97),
                            (-150, 0.86), (-180, 0.97)], sym=False), t=(0.034, 0.055), ears=True, quiff=True),
    'slick': dict(lo=curve([(-90, 0.76), (-30, 0.86), (0, 0.99), (50, 1.11), (90, 1.14)]), t=(0.022, 0.032), ears=True,
                  gloss=True),
    'bob':   dict(lo=curve([(-90, 0.70), (0, 0.71), (35, 0.76), (55, 1.0), (70, 1.05), (90, 1.06)]), t=(0.04, 0.045),
                  flare=0.035, ears=False),
    'curly': dict(lo=curve([(-90, 0.76), (0, 0.86), (50, 1.05), (90, 1.08)]), t=(0.06, 0.08), lump=0.022, ears=False),
    'wavy':  dict(lo=curve([(-90, 0.66), (0, 0.70), (35, 0.76), (55, 0.99), (75, 1.08), (90, 1.07)]), t=(0.055, 0.06),
                  flare=0.05, lump=0.012, ears=False),
    'back':  dict(lo=curve([(-90, 0.80), (-30, 0.88), (0, 0.97), (50, 1.10), (90, 1.13)]), t=(0.024, 0.036), ears=True),
    'horseshoe': dict(lo=curve([(-90, 0.78), (0, 0.86), (40, 0.95), (60, 1.0)]),
                      hi=curve([(-90, 1.02), (0, 0.98), (40, 0.97), (60, 1.0)]), t=(0.03, 0.03), ears=True),
}
# the hair a hat goes over: what a style becomes under any hat (a bun, two buns or a braid would poke through the
# crown, curls and a quiff the sides), and under a particular one (a helmet covers the back of the head: a ponytail)
HAT_HAIR = {'*': {'bun': 'back', 'buns': 'back', 'braid': 'back', 'curly': 'short', 'wavy': 'long', 'side': 'short'},
            'helmet': {'pony': 'back'}}
def under_hat(head, hat):
    return HAT_HAIR.get(hat, {}).get(head) or HAT_HAIR['*'].get(head) or head
# what a head carries besides its hair (by head part name)
HEADS = {
    'bald': ('bald', []), 'crop': ('crop', []), 'short': ('short', []), 'side': ('side', []), 'slick': ('slick', []),
    'bob': ('bob', []), 'curly': ('curly', []), 'wavy': ('wavy', ['long']), 'horseshoe': ('horseshoe', []), 'back': ('back', []),
    'long': ('bob', ['long']), 'bun': ('back', ['bun']), 'pony': ('back', ['pony']), 'buns': ('back', ['buns']),
    'braid': ('back', ['braid']),
}

def head_mesh(style):
    """the head of a hair style: rows of the superellipsoid laid along its hairline(s), the hair grown out above it
    (a ledge at the hairline), the poles closed by fans. -> [(verts, faces, slot per face)]"""
    S = STYLES[style]
    cols = len(LONS)
    rows, slots = [], []       # rows: list of rings [(lon, lat, t)]; slots[i]: the slot of the band above row i
    lo, hi = S.get('lo'), S.get('hi')
    tl, tc = S.get('t', (0, 0))
    def hair_t(lon, u):
        t = tl + (tc - tl) * smooth01(u)
        if S.get('flare'):
            side = 1.0 - abs(math.sin(math.radians(lon)))  # (more at the sides and the back's corners than the fringe)
            t += S['flare'] * (1.0 - smooth01(u * 1.6)) * (0.35 + 0.65 * max(side, 0.0 if math.sin(math.radians(lon)) > 0 else 0.6))
        if S.get('quiff'):
            t += 0.03 * max(0.0, math.sin(math.radians(lon))) ** 4 * math.sin(PI * min(1.0, u * 1.3))
        return t
    if lo is None:
        for lat in (-62, -34, -6, 22, 46, 68):
            rows.append([(lon, lat, 0.0) for lon in LONS])
            slots.append('skin')
    else:
        # the skin up to the hairline (the band above its last row is the ledge, the hair's)
        L1 = [lat_of(lo(lon)) for lon in LONS]
        for u in (0.3, 0.58, 0.82, 1.0):
            rows.append([(lon, -90 + (l1 + 90) * u, 0.0) for lon, l1 in zip(LONS, L1)])
        slots += ['skin', 'skin', 'skin', 'hair']
        if hi is None:      # the hair to the crown
            for u in (0.0, 0.3, 0.55, 0.78):
                rows.append([(lon, l1 + (90 - l1) * u, hair_t(lon, u)) for lon, l1 in zip(LONS, L1)])
                slots.append('hair')
        else:               # a band of hair (thinning to nothing where it narrows), a ledge down to the skin, a bald top
            L2 = [lat_of(hi(lon)) for lon in LONS]
            for u in (0.0, 0.5, 1.0):
                rows.append([(lon, l1 + (l2 - l1) * u, tl * min(1.0, max(0.0, (l2 - l1) / 6.0)))
                             for lon, l1, l2 in zip(LONS, L1, L2)])
                slots.append('hair')
            rows.append([(lon, l2, 0.0) for lon, l2 in zip(LONS, L2)])
            slots.append('skin')
            for u in (0.33, 0.66):
                rows.append([(lon, l2 + (90 - l2) * u, 0.0) for lon, l2 in zip(LONS, L2)])
                slots.append('skin')
    top_t = hair_t(0, 1.0) if (lo is not None and hi is None) else 0.0
    rings = []
    for r, row in enumerate(rows):
        ring = []
        for j, (lon, lat, t) in enumerate(row):
            if S.get('lump') and t > 0:
                t += S['lump'] * (1 if (j + r) % 2 else -0.6)
            ring.append(head_pt(lon, lat, t))
        rings.append(ring)
    vs, fs = rings_mesh(rings, head_pt(0, -90), head_pt(0, 90, top_t + (S.get('lump') or 0) * 0.5))
    fs = orient(vs, fs, from_centre(HC))
    # face slots: bands in order, then the two fans (bottom skin, top: the last band's)
    fsl = []
    for b in range(len(rings) - 1):
        fsl += [slots[b]] * cols
    fsl += ['skin'] * cols + [slots[-1] if lo is None or hi is not None else 'hair'] * cols
    return vs, fs, fsl

# the face, on the skin's surface (projected onto the head mesh)
EYE_Y, EYE_X, EYE_R = 0.895, 0.118, (0.037, 0.048)
NOSE_Y, MOUTH_Y, BLUSH = 0.838, 0.792, (0.192, 0.832, 0.047, 0.028)

class Surface:
    """a mesh to lay things on: ray-cast from far out towards an inner point."""
    def __init__(self, vs, fs, inner):
        self.tree = BVHTree.FromPolygons([tuple(p) for p in vs], fs, epsilon=0.0)
        self.inner = V(inner)
    def at(self, p, inner=None):
        c = V(inner) if inner is not None else self.inner
        d = (V(p) - c)
        d.normalize()
        hit = self.tree.ray_cast(c + d * 2.0, -d, 4.0)
        if hit[0] is None:
            return V(p), d
        n = hit[1]
        return hit[0], n if n.dot(d) > 0 else -n

def front_pt(x, y):
    return V((x, y, HC.z + 0.4))

def decal(surf, c, rx, ry, segs=8, lift=0.003, dome=0.008, inner=None):
    """a flat oval on the surface (an eye, a cheek), domed in its middle."""
    p0, n = surf.at(c, inner)
    up = V((0, 1, 0))
    u = up.cross(n).normalized()   # (to the figure's left on a front face... the side doesn't matter)
    v = n.cross(u).normalized()
    ring = []
    for k in range(segs):
        a = 2 * PI * k / segs
        q, nq = surf.at(p0 + u * (rx * math.cos(a)) + v * (ry * math.sin(a)) + n * 0.05, inner)
        ring.append(q + nq * lift)
    apex = p0 + n * (lift + dome)
    vs = ring + [apex]
    fs = [[k, (k + 1) % segs, segs] for k in range(segs)]
    return vs, orient(vs, fs, lambda p: n)

def strip_on(surf, pts, w, lift=0.004, inner=None, bulge=0.002, level=False):
    """a ribbon along a polyline on the surface (a smile, a strap, a tie); level: each point laid on from the inner
    point's axis at its own height (down a front), else from the inner point (over a shoulder)."""
    at = (lambda p: (inner[0], p[1], inner[2])) if level else (lambda p: inner)
    vs = []
    for i, p in enumerate(pts):
        q, n = surf.at(p, at(p))
        a = pts[max(0, i - 1)]
        b = pts[min(len(pts) - 1, i + 1)]
        t = (V(b) - V(a)).normalized()
        s = n.cross(t).normalized()
        vs += [q + n * lift + s * (w / 2), q + n * (lift + bulge) , q + n * lift - s * (w / 2)]
    fs = []
    for i in range(len(pts) - 1):
        a, b = 3 * i, 3 * (i + 1)
        fs += [[a, b, b + 1, a + 1], [a + 1, b + 1, b + 2, a + 2]]
    nrm = [surf.at(p, at(p))[1] for p in pts]
    out = lambda p: min(zip(pts, nrm), key=lambda e: (V(e[0]) - p).length)[1]
    return vs, orient(vs, fs, out)

def head_part(name):
    """a head: the sculpted hair style, the face, the ears (where the hair leaves them), the hair's extras."""
    style, extras = HEADS[name]
    S = STYLES[style]
    p = Part('head_' + name)
    vs, fs, fsl = head_mesh(style)
    gloss = S.get('gloss')
    p.add(vs, fs, 'head', paint=lambda i, c, n: (fsl[i], None, ID_GLOSS if gloss and fsl[i] == 'hair' else None))
    surf = Surface(*head_mesh('bald')[:2], HC)
    for sx in (-1, 1):
        p.add(*decal(surf, front_pt(sx * EYE_X, EYE_Y), *EYE_R, segs=8, lift=0.003, dome=0.01), 'head',
              col='ink', mid=ID_GLOSS)
        p.add(*decal(surf, front_pt(sx * BLUSH[0], BLUSH[1]), BLUSH[2], BLUSH[3], segs=6, lift=0.0025, dome=0.002),
              'head', slot='blush')
    p.add(*decal(surf, front_pt(0, NOSE_Y), 0.03, 0.024, segs=6, lift=0.0, dome=0.03), 'head', slot='skin')
    smile = [front_pt(x, MOUTH_Y + 0.016 * (x / 0.045) ** 2) for x in (-0.045, -0.027, -0.009, 0.009, 0.027, 0.045)]
    p.add(*strip_on(surf, smile, 0.017, lift=0.003, bulge=0.001), 'head', col='wood_dk', mid=ID_GLOSS)
    if S.get('ears', True):
        for sx in (-1, 1):
            q, n = surf.at(V((sx * 0.6, 0.875, -0.005)))
            ax = (n, V((0, 1, 0)), n.cross(V((0, 1, 0))).normalized())
            p.add(*ellipsoid(q + n * 0.004, (0.044, 0.056, 0.028), cols=6, rows=3, axes=(ax[2], ax[1], ax[0])), 'head',
                  slot='skin')
    hs = Surface(vs, fs, HC)
    for e in extras:
        if e == 'bun':
            p.add(*ellipsoid((0, 1.25, -0.13), (0.11, 0.1, 0.105), cols=8, rows=4), 'head', slot='hair')
        elif e == 'buns':
            for sx in (-1, 1):
                p.add(*ellipsoid((sx * 0.235, 1.17, -0.03), (0.085, 0.09, 0.085), cols=8, rows=4), 'head', slot='hair')
        elif e == 'pony':
            q, n = hs.at(V((0, 1.07, -0.6)))
            p.add(*tube_along(q - n * 0.03, V((0, -0.75, -0.45)), [(0.0, 0.08), (0.1, 0.092), (0.2, 0.078), (0.27, 0.05)],
                              7, up=(0, 0, 1), apex1=0.31), 'head', slot='hair')
            p.add(*ellipsoid(q + n * 0.012, (0.05, 0.04, 0.035), cols=6, rows=3), 'head', slot='accent')  # (the tie)
        elif e == 'braid':
            q, n = hs.at(V((-0.45, 0.92, -0.45)))
            prev = q - n * 0.01
            for k, (d, r) in enumerate(((V((-0.02, -0.13, 0.06)), 0.06), (V((0.0, -0.12, 0.05)), 0.055),
                                         (V((0.01, -0.11, 0.04)), 0.045))):
                c = prev + d
                p.add(*ellipsoid(c, (r, r * 1.2, r), cols=6, rows=3), 'head', slot='hair')
                prev = c
            p.add(*ellipsoid(prev + V((0, -0.06, 0)), (0.03, 0.03, 0.03), cols=6, rows=3), 'head', slot='accent')
        elif e == 'long':
            # the hair falling down the back to the shoulder blades: a soft slab behind the neck
            pf = [(0.40, 0.17, 0.06), (0.45, 0.24, 0.085), (0.62, 0.27, 0.095), (0.80, 0.27, 0.095), (0.95, 0.22, 0.08)]
            vs2, fs2 = lathe_y(pf, 10, n=3.0, cz=-0.215, apex0=(0, 0.385, -0.215), apex1=(0, 0.99, -0.215))
            p.add(vs2, fs2, 'head', slot='hair')
    return p

# ----------------------------------------------------------------------------------------------
# the body: a bean of a torso, sleeves and mitten hands, legs and shoes
# ----------------------------------------------------------------------------------------------
TORSO = [(0.262, 0.15, 0.11), (0.30, 0.186, 0.135), (0.365, 0.19, 0.14), (0.45, 0.182, 0.14, 0.004),
         (0.53, 0.17, 0.135, 0.006), (0.59, 0.145, 0.115), (0.628, 0.09, 0.075)]
TCOLS, TN = 12, 2.6
WAIST = 0.365

def torso_lons(c):
    return math.degrees(math.atan2(c.z, c.x))

def torso_mesh(prof=TORSO):
    return lathe_y(prof, TCOLS, n=TN, apex0=(0, 0.245, 0), apex1=(0, 0.645, 0))

def torso_surface():
    vs, fs = torso_mesh()
    return Surface(vs, fs, (0, 0.45, 0))

def front_v(c, depth=0.53, width=26.0, low=WAIST):
    """inside the V of an open jacket or a waistcoat (the shirt's)."""
    lon = torso_lons(c)
    if c.y < low or abs(lon - 90) > width + 18:
        return False
    k = (c.y - low) / (depth - low)
    return abs(lon - 90) < width * min(1.0, 0.25 + k)

def torso_part(name):
    p = Part('torso_' + name)
    vs, fs = torso_mesh()
    ts = torso_surface()
    def paint(i, c, n):
        lon = torso_lons(c)
        front = abs(lon - 90) < 40
        if name == 'jacket':        # open jacket over a shirt, its hem a little low
            if c.y < 0.30:
                return 'bottom'
            return 'top2' if front_v(c, depth=0.6, width=24) else 'top'
        if name == 'vest':          # a waistcoat over a shirt
            if c.y < WAIST:
                return 'bottom'
            return 'top2' if front_v(c, depth=0.6, width=20) else 'top'
        if name == 'coat':          # a closed uniform jacket, the hem low
            return 'bottom' if c.y < 0.30 else 'top'
        if name in ('dress', 'chef'):
            return 'top'
        if name == 'overalls':      # dungarees: the bib up the front, the tee above
            if c.y < WAIST:
                return 'bottom'
            return 'bottom' if front and abs(lon - 90) < 30 and c.y < 0.53 else 'top'
        if name == 'stripes':
            if c.y < WAIST:
                return 'bottom'
            return 'top2' if int((c.y - WAIST) / 0.04) % 2 else 'top'
        if name == 'hoodie':
            if c.y < WAIST:
                return 'bottom'
            return 'top2' if front and abs(lon - 90) < 30 and c.y < 0.45 else 'top'
        return 'bottom' if c.y < WAIST else 'top'
    if name == 'stripes':
        prof = list(TORSO)
        for y in (0.405, 0.485):
            k = max(i for i, e in enumerate(prof) if e[0] < y)
            a, b = prof[k], prof[k + 1]
            u = (y - a[0]) / (b[0] - a[0])
            prof.insert(k + 1, (y, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u))
        vs, fs = torso_mesh(prof)
    p.add(vs, fs, 'torso', paint=lambda i, c, n: paint(i, c, n))
    if name in ('dress', 'skirt'):
        # a flared skirt from the waist (the dress's colour, or the bottom's)
        sk = 'top' if name == 'dress' else 'bottom'
        pf = [(0.41, 0.178, 0.133), (0.33, 0.203, 0.158), (0.215, 0.245, 0.195)]
        r = [squircle(e[1], e[2], TN, TCOLS, 90, e[0]) for e in pf]
        r.append(squircle(0.228, 0.178, TN, TCOLS, 90, 0.222))
        vs2, fs2 = rings_mesh(r)
        nb = len(fs2) - TCOLS
        fs2 = orient(vs2, fs2[:nb], from_axis((0, 0, 0), (0, 1, 0))) + \
            orient(vs2, fs2[nb:], lambda q: V((0, -1, 0)))
        p.add(vs2, fs2, 'torso', slot=sk)
    if name == 'overalls':
        # the straps over the shoulders and their buttons
        for sx in (-1, 1):
            pts = [V((sx * 0.1, 0.515, 0.3)), V((sx * 0.105, 0.57, 0.3)), V((sx * 0.11, 0.62, 0.0)),
                   V((sx * 0.1, 0.57, -0.3)), V((sx * 0.09, 0.47, -0.3))]
            p.add(*strip_on(ts, pts, 0.042, lift=0.005, inner=(0, 0.5, 0)), 'torso', slot='accent')
            p.add(*decal(ts, V((sx * 0.1, 0.515, 0.3)), 0.016, 0.016, segs=6, lift=0.008, dome=0.006, inner=(0, 0.5, 0)),
                  'torso', col='mustard', mid=ID_GLOSS)
    if name == 'chef':
        for sx in (-1, 1):
            for y in (0.42, 0.50):
                p.add(*decal(ts, V((sx * 0.07, y, 0.3)), 0.014, 0.014, segs=6, lift=0.004, dome=0.006, inner=(0, y, 0)),
                      'torso', slot='accent')
    if name == 'hoodie':
        p.add(*ellipsoid((0, 0.57, -0.135), (0.13, 0.07, 0.06), cols=8, rows=3), 'torso', slot='top')
    if name == 'coat':
        p.add(*decal(ts, V((0.085, 0.50, 0.3)), 0.03, 0.035, segs=6, lift=0.004, dome=0.008, inner=(0, 0.5, 0)), 'torso',
              col='mustard', mid=ID_GLOSS)
        for y in (0.33, 0.41, 0.49):
            p.add(*decal(ts, V((0, y, 0.3)), 0.013, 0.013, segs=6, lift=0.004, dome=0.006, inner=(0, y, 0)), 'torso',
                  col='mustard', mid=ID_GLOSS)
    return p

# sleeves and mittens, made for the left arm (along +x from the shoulder joint) and mirrored
HAND = (0.236, (0.072, 0.078, 0.064))   # (the mitten's centre along the arm; its half sizes across, along, front)

def arm_left(kind):
    out = []   # [(mesh, slot)]
    J = joint_abs('arm-left')
    if kind == 'short':
        out.append((tube_along(J, (1, 0, 0), [(-0.02, 0.064), (0.03, 0.07), (0.09, 0.073)], 7, apex0=-0.075), 'top'))
        out.append((tube_along(J, (1, 0, 0), [(0.09, 0.073), (0.09, 0.056), (0.18, 0.054)], 7), 'skin'))
    else:
        out.append((tube_along(J, (1, 0, 0), [(-0.02, 0.064), (0.06, 0.068), (0.172, 0.063)], 7, apex0=-0.075), 'top'))
    hand = ellipsoid(J + V((HAND[0], 0, 0.004)), HAND[1], cols=7, rows=4, axes=(V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))))
    out.append((hand, 'skin'))
    return out

def arms_part(kind):
    """arms_short (short sleeves), arms_long (the top's sleeves), arms_shirt (a shirt's sleeves under a waistcoat:
    the second top colour)."""
    p = Part('arms_' + kind)
    for side, bone in ((1, 'arm-left'), (-1, 'arm-right')):
        for mesh, slot in arm_left('short' if kind == 'short' else 'long'):
            if kind == 'shirt' and slot == 'top':
                slot = 'top2'
            p.add(*(mesh if side > 0 else mirror_x(mesh)), bone, slot=slot)
    return p

# legs and shoes, made for the left leg and mirrored
def leg_left(kind):
    out = []
    J = joint_abs('leg-left')
    down = (0, -1, 0)
    if kind == 'long':
        out.append((tube_along(J, down, [(0.0, 0.077), (0.12, 0.077), (0.25, 0.072)], 7, apex0=-0.07, apex1=0.255), 'bottom'))
    elif kind == 'shorts':
        out.append((tube_along(J, down, [(0.0, 0.079), (0.1, 0.083), (0.1, 0.061), (0.25, 0.057)], 7, apex0=-0.07,
                               apex1=0.255), None))
    else:   # bare (under a dress or a skirt)
        out.append((tube_along(J, down, [(0.0, 0.066), (0.12, 0.063), (0.25, 0.057)], 7, apex0=-0.07, apex1=0.255), 'skin'))
    # the shoe: a rounded clog, the toe lower than the heel, a sole band
    cz, hw, hl = 0.03, 0.072, 0.112
    def ring(y0, s, slope=0.0):
        r = squircle(hw * s, hl * s, 2.3, 8, 90, 0.0, LEG_X, cz)
        return [V((q.x, y0 + slope * (cz - q.z), q.z)) for q in r]
    rr = [ring(0.0, 0.93), ring(0.02, 1.0), ring(0.062, 1.0, 0.12), ring(0.098, 0.72, 0.18)]
    vs, fs = rings_mesh(rr, V((LEG_X, 0.0, cz)), V((LEG_X, 0.125, cz - 0.01)))
    fs = orient(vs, fs, from_centre((LEG_X, 0.05, cz)))
    out.append(((vs, fs), 'shoe'))
    return out

def legs_part(kind):
    p = Part('legs_' + kind)
    for side, bone in ((1, 'leg-left'), (-1, 'leg-right')):
        for mesh, slot in leg_left(kind):
            m = mesh if side > 0 else mirror_x(mesh)
            if slot == 'shoe':
                p.add(*m, bone, paint=lambda i, c, n: ('fixed', 'ink_lt', ID_GLOSS) if c.y < 0.019 else 'shoes')
            elif slot is None:   # shorts: the hem's ledge and above are the shorts
                J = joint_abs(bone)
                p.add(*m, bone, paint=lambda i, c, n, J=J: 'bottom' if c.y > J.y - 0.1 - 0.002 or abs(n.y) > 0.5 else 'skin')
            else:
                p.add(*m, bone, slot=slot)
    return p

# ----------------------------------------------------------------------------------------------
# hats, glasses, facial hair, things worn and held
# ----------------------------------------------------------------------------------------------
# (hats have ten sides to the heads' sixteen: their flat faces dip about 1.5 cm inside the round between their corners, so
# they sit 6 to 10 cm out from the skin, 2 cm or more over the thickest hair they are worn over)
def env_ring(y, t, cols=10, lon0=90.0):
    """a ring round the head (with its hair, t out) at height y."""
    lat = lat_of(y, t)
    return [head_pt(lon0 - 360.0 * k / cols, lat, t) for k in range(cols)]

def dome_over(edge_y, t, rows=(0.0, 0.35, 0.65, 0.85), cols=10, top_t=None, lon0=90.0):
    """a cap of the head's envelope (grown by t) above a hairline edge_y(lon) -> rings, apex."""
    rings = []
    for u in rows:
        ring = []
        for k in range(cols):
            lon = lon0 - 360.0 * k / cols
            l0 = lat_of(edge_y(lon), t)
            tt = t if top_t is None else t + (top_t - t) * u
            ring.append(head_pt(lon, l0 + (90 - l0) * u, tt))
        rings.append(ring)
    return rings, head_pt(0, 90, t if top_t is None else top_t)

def hat_part(name):
    p = Part('hat_' + name)
    if name in ('cap', 'cap_back'):
        edge = curve([(-90, 1.02), (0, 1.05), (90, 1.10)])
        rings, apex = dome_over(edge, 0.068, rows=(0.0, 0.3, 0.6, 0.85))
        inner = [head_pt(90 - 36.0 * k, lat_of(edge(90 - 36.0 * k), 0.05) + 1.5, 0.045) for k in range(10)]
        vs, fs = rings_mesh([inner] + rings, None, apex)
        fs = orient(vs, fs, from_centre(HC))
        p.add(vs, fs, 'head', slot='hat')
        # the brim: a soft half-round slab out of the front, tipped down a little
        f0 = head_pt(90, lat_of(1.10, 0.068), 0.068)
        top = []
        for k in range(9):
            a = math.radians(-90 + 180 * k / 8)
            x, z = 0.24 * math.sin(a), 0.14 * math.cos(a) ** 0.8
            top.append(V((x, f0.y + 0.004 - z * 0.22, f0.z - 0.06 + z)))   # (short: the eyes show under it)
        if name == 'cap_back':   # (worn backwards: the cap sits as it does, its brim turned round to the lower edge behind)
            top = [V((-q.x, q.y - 0.07, 2 * HC.z - q.z)) for q in top]
        p.add(*slab(top, 0.03), 'head', slot='hat2')
    elif name == 'peaked':
        # a peaked uniform cap: a band, a wide flat crown, a dark peak, a badge
        band0 = env_ring(1.08, 0.063)
        band1 = [q + V((0, 0.1, 0)) for q in env_ring(1.08, 0.068)]
        cx = [V((q.x * 1.22, 1.31, (q.z - HC.z) * 1.22 + HC.z - 0.02)) for q in band1]
        cy = [V((q.x * 0.9, 1.355, (q.z - HC.z) * 0.9 + HC.z - 0.02)) for q in band1]
        vs, fs = rings_mesh([band0, band1, cx, cy], None, V((0, 1.365, HC.z - 0.02)))   # (over the tallest hair)
        nb = len(band0)
        fs = orient(vs, fs, from_centre((0, 1.15, HC.z)))
        p.add(vs, fs, 'head', paint=lambda i, c, n: 'hat2' if i < nb else 'hat')
        f0 = band0[0]
        top = []
        for k in range(7):
            a = math.radians(-80 + 160 * k / 6)
            z = 0.09 * math.cos(a)
            top.append(V((0.2 * math.sin(a), f0.y + 0.008 - 0.25 * z, f0.z - 0.03 + z)))   # (short: the eyes show under it)
        p.add(*slab(top, 0.016), 'head', col='ink', mid=ID_GLOSS)
        surf = Surface(*rings_mesh([band0, band1], None, None), (0, 1.13, HC.z))
        p.add(*decal(surf, V((0, 1.135, 0.6)), 0.035, 0.035, segs=6, lift=0.003, dome=0.01, inner=(0, 1.135, 0)), 'head',
              col='mustard', mid=ID_GLOSS)
    elif name == 'toque':
        # the chef's hat: a band round the head, the puff over it
        base = env_ring(1.13, 0.058)
        band = [V((q.x, 1.25, q.z)) for q in base]
        sq = lambda s, y: [V((HC.x + (q.x - HC.x) * s, y, HC.z + (q.z - HC.z) * s)) for q in band]
        rr = [base, band, sq(1.05, 1.25), sq(1.14, 1.32), sq(1.1, 1.43), sq(0.75, 1.5)]
        vs, fs = rings_mesh(rr, None, V((0, 1.52, HC.z)))
        nb = len(base)
        fs = orient(vs, fs, from_centre((0, 1.3, HC.z)))
        p.add(vs, fs, 'head', paint=lambda i, c, n: 'hat2' if i < nb else 'hat')
    elif name == 'hard':
        edge = curve([(-90, 1.05), (0, 1.06), (90, 1.09)])
        rings, apex = dome_over(edge, 0.09, rows=(0.0, 0.3, 0.6, 0.85), top_t=0.1)
        out = []
        for k, q in enumerate(rings[0]):
            lon = 90 - 36.0 * k
            d = V((q.x - HC.x, 0, q.z - HC.z)).normalized()
            out.append(q + d * (0.05 + 0.025 * max(0.0, math.sin(math.radians(lon))) ** 2) + V((0, -0.01, 0)))
        under = [q + V((0, -0.02, 0)) for q in out]
        inner = [HC + V(((q.x - HC.x) * 0.95, q.y - HC.y - 0.02, (q.z - HC.z) * 0.95)) for q in rings[0]]
        vs, fs = rings_mesh([inner, under, out] + rings, None, apex)
        fs = orient(vs, fs, from_centre((0, 1.05, HC.z)))
        p.add(vs, fs, 'head', slot='hat', mid=ID_GLOSS)
    elif name == 'helmet':
        edge = curve([(-90, 0.86), (0, 0.95), (55, 1.0), (90, 1.05)])
        rings, apex = dome_over(edge, 0.098, rows=(0.0, 0.25, 0.5, 0.72, 0.9), top_t=0.1)
        inner = [head_pt(90 - 36.0 * k, lat_of(edge(90 - 36.0 * k), 0.07) + 2, 0.06) for k in range(10)]
        vs, fs = rings_mesh([inner] + rings, None, apex)
        fs = orient(vs, fs, from_centre(HC))
        p.add(vs, fs, 'head', slot='hat', mid=ID_GLOSS)
        f0 = rings[0][0]
        top = []
        for k in range(7):
            a = math.radians(-70 + 140 * k / 6)
            z = 0.05 * math.cos(a)
            top.append(V((0.17 * math.sin(a), f0.y + 0.012 - 0.25 * z, f0.z - 0.025 + z)))
        p.add(*slab(top, 0.018), 'head', slot='hat2', mid=ID_GLOSS)
    elif name == 'bowler':
        edge = curve([(-90, 1.12), (0, 1.13), (90, 1.15)])
        rings, apex = dome_over(edge, 0.075, rows=(0.0, 0.15, 0.5, 0.8), top_t=0.095)
        out = []
        for q in rings[0]:
            d = V((q.x - HC.x, 0, q.z - HC.z)).normalized()
            out.append(q + d * 0.06 + V((0, -0.005, 0)))
        under = [q + V((0, -0.022, 0)) for q in out]
        inner = [HC + V(((q.x - HC.x) * 0.96, q.y - HC.y - 0.02, (q.z - HC.z) * 0.96)) for q in rings[0]]
        vs, fs = rings_mesh([inner, under, out] + rings, None, apex)
        nb = 3 * 10
        fs = orient(vs, fs, from_centre((0, 1.12, HC.z)))
        p.add(vs, fs, 'head', paint=lambda i, c, n: 'hat2' if nb <= i < nb + 10 else 'hat')
    return p

def face_part(name):
    p = Part('face_' + name)
    surf = Surface(*head_mesh('bald')[:2], HC)
    if name in ('glasses', 'sunglasses', 'monocle'):
        sides = (1,) if name == 'monocle' else (-1, 1)
        for sx in sides:
            p0, n = surf.at(front_pt(sx * EYE_X, EYE_Y))
            c = p0 + n * 0.018
            u, v = V((1, 0, 0)), V((0, 1, 0))
            r0, r1 = (0.062, 0.062) if name != 'sunglasses' else (0.07, 0.058)
            if name == 'sunglasses':
                ring = [c + u * (r0 * math.cos(2 * PI * k / 8)) + v * (r1 * math.sin(2 * PI * k / 8)) for k in range(8)]
                vs = ring + [c + n * 0.004]
                fs = orient(vs, [[k, (k + 1) % 8, 8] for k in range(8)], lambda q: n)
                p.add(vs, fs, 'head', col='ink', mid=ID_GLOSS)
            else:
                ro = [c + u * (r0 * math.cos(2 * PI * k / 8)) + v * (r1 * math.sin(2 * PI * k / 8)) for k in range(8)]
                ri = [c + u * ((r0 - 0.021) * math.cos(2 * PI * k / 8)) + v * ((r1 - 0.021) * math.sin(2 * PI * k / 8))
                      for k in range(8)]
                vs = ro + ri
                fs = orient(vs, [[k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k] for k in range(8)], lambda q: n)
                p.add(vs, fs, 'head', col='mustard' if name == 'monocle' else 'ink_lt', mid=ID_GLOSS)
        if name != 'monocle':
            a, n = surf.at(front_pt(0, EYE_Y + 0.01))
            b = a + n * 0.02
            vs = [b + V((-0.06, 0.008, 0)), b + V((0.06, 0.008, 0)), b + V((0.06, -0.008, 0)), b + V((-0.06, -0.008, 0))]
            p.add(vs, orient(vs, [[0, 1, 2, 3]], lambda q: n), 'head', col='ink' if name == 'sunglasses' else 'ink_lt',
                  mid=ID_GLOSS)
    elif name == 'moustache':
        for sx in (-1, 1):
            p.add(*decal(surf, front_pt(sx * 0.042, 0.812), 0.05, 0.022, segs=6, lift=0.004, dome=0.016), 'head',
                  slot='hair')
    elif name == 'beard':
        rings = []
        lons = [150, 130, 110, 90, 70, 50, 30]
        for lat, t in ((-8, 0.0), (-8, 0.03), (-30, 0.04), (-52, 0.035), (-70, 0.02)):
            row = []
            for lon in lons:
                l = lat if lat > -10 and abs(lon - 90) > 35 else (-24 if lat > -10 else lat)
                row.append(head_pt(lon, l, t))
            rings.append(row)
        vs, fs = rings_mesh(rings, closed=False)
        fs = orient(vs, fs, from_centre(HC + V((0, 0.05, 0))))
        p.add(vs, fs, 'head', slot='hair')
    return p

def acc_part(name):
    p = Part('acc_' + name)
    ts = torso_surface()
    if name == 'bowtie':     # under the chin, on the head (the head hides the neck from above)
        c = V((0, 0.618, 0.205))
        for sx in (-1, 1):
            vs = [c + V((sx * 0.012, 0.012, 0.005)), c + V((sx * 0.085, 0.035, 0)), c + V((sx * 0.085, -0.035, 0)),
                  c + V((sx * 0.012, -0.012, 0.005)), c + V((sx * 0.05, 0, 0.022))]
            fs = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]]
            p.add(vs, orient(vs, fs, lambda q: V((0, 0, 1))), 'head', slot='accent')
        p.add(*ellipsoid(c + V((0, 0, 0.012)), (0.022, 0.02, 0.016), cols=6, rows=3), 'head', slot='accent')
    elif name == 'scarf':    # the chef's neckerchief knot
        c = V((0, 0.612, 0.2))
        p.add(*ellipsoid(c, (0.05, 0.035, 0.03), cols=6, rows=3), 'head', slot='accent')
        for sx in (-1, 1):
            vs = [c + V((sx * 0.01, 0.0, 0.0)), c + V((sx * 0.06, -0.075, 0.005)), c + V((sx * 0.025, -0.09, 0.015)),
                  c + V((sx * 0.025, -0.02, 0.03))]
            p.add(vs, orient(vs, [[0, 1, 2, 3]], lambda q: V((0, 0, 1))), 'head', slot='accent')
    elif name == 'tie':
        pts = [V((0, y, 0.3)) for y in (0.57, 0.52, 0.46, 0.41, 0.385)]
        vs, fs = strip_on(ts, pts, 0.055, lift=0.006, inner=(0, 0.47, 0), bulge=0.004, level=True)
        # (narrow at the knot, wide at the tip)
        for i in range(len(pts)):
            k = 0.55 + 0.45 * i / (len(pts) - 1)
            m = vs[3 * i + 1]
            for j in (0, 2):
                vs[3 * i + j] = m + (vs[3 * i + j] - m) * k
        p.add(vs, fs, 'torso', slot='accent')
    elif name == 'apron':    # a waiter's half apron round the front
        pf = []
        for y, s in ((0.38, 1.0), (0.29, 1.07), (0.2, 1.14)):
            pf.append([V((q.x, y, q.z)) for q in squircle(0.192 * s, 0.145 * s, TN, 16, 90, y)])
        ring = lambda r: [r[k] for k in (14, 15, 0, 1, 2)]   # (the front five points, from the right to the left)
        outer = [ring(r) for r in pf]
        inner = [[q + (V((0, q.y, 0)) - V((q.x, q.y, q.z))).normalized() * 0.014 for q in r] for r in outer]
        vs, fs = [], []
        def grid(rows, flip):
            o = len(vs)
            for r in rows:
                vs.extend(r)
            n = len(rows[0])
            for i in range(len(rows) - 1):
                for k in range(n - 1):
                    a, b = o + i * n + k, o + (i + 1) * n + k
                    fs.append([a, a + 1, b + 1, b] if not flip else [a, b, b + 1, a + 1])
        grid(outer, False)
        grid([outer[-1], inner[-1]], False)
        vs2, fs2 = vs, orient(vs, fs, from_axis((0, 0, 0), (0, 1, 0)))
        p.add(vs2, fs2, 'torso', slot='top2')   # (the waiter's: in the shirt's colour)
    elif name == 'satchel':  # the courier's bag on a strap across the chest
        for z in (0.3, -0.3):
            pts = [V((0.12, 0.6, z * 0.3)), V((0.1, 0.55, z)), V((0.0, 0.47, z)), V((-0.1, 0.39, z)), V((-0.16, 0.33, z))]
            p.add(*strip_on(ts, pts, 0.04, lift=0.006, inner=(0, 0.46, 0)), 'torso', slot='accent')
        bag = lathe_y([(0.22, 0.045, 0.1), (0.25, 0.06, 0.12), (0.34, 0.06, 0.12), (0.36, 0.045, 0.1)], 8, n=2.6,
                      cx=-0.235, cz=0.01, apex0=(-0.235, 0.21, 0.01), apex1=(-0.235, 0.365, 0.01))
        p.add(*bag, 'torso', slot='accent')
    elif name == 'clipboard':  # in the left hand, the paper facing front
        J = joint_abs('arm-left')
        c = J + V((HAND[0] + 0.11, 0.0, 0.07))
        def slab(c, hx_, hy, hz):
            vs = [c + V((sx * hx_, sy * hy, sz * hz)) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
            fs = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
            return vs, orient(vs, fs, from_centre(c))
        p.add(*slab(c, 0.13, 0.095, 0.012), 'arm-left', col='wood', mid=ID_CLAY)
        p.add(*slab(c + V((0.012, 0, 0.012)), 0.105, 0.078, 0.003), 'arm-left', col='milk', mid=ID_CLAY)
        p.add(*slab(c + V((-0.1, 0, 0.016)), 0.025, 0.04, 0.008), 'arm-left', col='chrome', mid=ID_CHROME)
    elif name == 'hammer':     # in the right fist, pointing forward
        J = joint_abs('arm-right')
        h = J + V((-HAND[0], 0.0, 0.0))
        p.add(*tube_along(h + V((0, 0, -0.05)), (0, 0, 1), [(0, 0.02), (0.27, 0.02)], 6, apex0=-0.01, apex1=0.28), 'arm-right',
              col='wood', mid=ID_CLAY)
        p.add(*tube_along(h + V((0, -0.06, 0.24)), (0, 1, 0), [(0, 0.035), (0.13, 0.035)], 6, up=(0, 0, 1), apex0=-0.005,
                          apex1=0.135), 'arm-right', col='chrome', mid=ID_CHROME)
    elif name == 'headset':
        for sx in (-1, 1):
            q = V((sx * 0.335, 0.885, -0.005))
            p.add(*tube_along(q, (sx, 0, 0), [(0.0, 0.055), (0.035, 0.05)], 7, apex0=-0.01, apex1=0.045), 'head',
                  col='ink', mid=ID_GLOSS)
        a = V((0.35, 0.86, 0.03))
        p.add(*tube_along(a, (-0.18, -0.06, 0.25), [(0, 0.012), (0.27, 0.012)], 5), 'head', col='ink', mid=ID_GLOSS)
        p.add(*ellipsoid(a + V((-0.18, -0.06, 0.25)).normalized() * 0.28, (0.022, 0.022, 0.022), cols=6, rows=3), 'head',
              col='ink', mid=ID_GLOSS)
    return p

# ----------------------------------------------------------------------------------------------
# the part accumulator: geometry in glTF axes in, a Blender object with the vertex data out
# ----------------------------------------------------------------------------------------------
class Part:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.cl = self.bm.loops.layers.float_color.new('Col')
        self.il = self.bm.faces.layers.int.new('mid')
        self.sl = self.bm.faces.layers.int.new('slot')
        self.bl = self.bm.faces.layers.int.new('bone')
        self.nl = self.bm.verts.layers.float_vector.new('cn')
        self.stats = {}

    def add(self, verts, faces, bone, slot='fixed', col=None, mid=None, paint=None, crease=70.0):
        """add a primitive (glTF axes): every face follows `bone`; its colour slot, default colour and material id
        from slot/col/mid, or per face from paint(i, centre, normal) -> slot | (slot, col, mid).  Normals: the
        area-weighted mean of the faces round a vertex, split at edges sharper than `crease` degrees."""
        src = bmesh.new()
        if bone == 'head':
            verts = [head_xf(p) for p in verts]
        vm = [src.verts.new(G(p)) for p in verts]
        fi = src.faces.layers.int.new('i')
        for i, f in enumerate(faces):
            try:
                nf = src.faces.new([vm[k] for k in f])
                nf[fi] = i
            except ValueError:
                continue
        src.normal_update()
        if crease is not None:
            lim = math.radians(crease)
            sharp = [e for e in src.edges if len(e.link_faces) == 2 and
                     e.link_faces[0].normal.angle(e.link_faces[1].normal, 0.0) > lim]
            if sharp:
                bmesh.ops.split_edges(src, edges=sharp)
                src.normal_update()
        bm = self.bm
        nv = {}
        for v in src.verts:
            n = V()
            for f in v.link_faces:
                n += f.normal * f.calc_area()
            w = bm.verts.new(v.co.copy())
            w[self.nl] = n.normalized() if n.length > 1e-12 else v.normal.copy()
            nv[v] = w
        for f in src.faces:
            if f.calc_area() < 1e-10:
                continue
            try:
                g = bm.faces.new([nv[v] for v in f.verts])
            except ValueError:
                continue
            g.smooth = True
            s, c, m = slot, col, mid
            if paint:
                cg = f.calc_center_median()
                r = paint(f[fi], V((cg.x, cg.z, -cg.y)), V((f.normal.x, f.normal.z, -f.normal.y)))
                if isinstance(r, tuple):
                    s, c2, m2 = r
                    c = c2 if c2 is not None else c
                    m = m2 if m2 is not None else m
                else:
                    s = r
            if s != 'fixed' and c is None:
                c = DEFAULT[s]
            if m is None:
                m = MID.get(s, ID_CLAY)
            g[self.sl] = SLOT[s]
            g[self.il] = m
            g[self.bl] = BONE[bone]
            rgb = lin(c)
            for l in g.loops:
                l[self.cl] = (rgb[0], rgb[1], rgb[2], 1.0)
        src.free()
        return self

    def tris(self):
        return sum(len(f.verts) - 2 for f in self.bm.faces)

    def posed(self):
        """(verts, polys) in the idle pose, Blender axes: the occluders for the occlusion bake."""
        bm = self.bm
        bm.verts.index_update()
        vb = {}
        for f in bm.faces:
            for v in f.verts:
                vb[v.index] = f[self.bl]
        vs = [tuple(POSE[vb.get(v.index, 0)] @ v.co) for v in bm.verts]
        ps = [[v.index for v in f.verts] for f in bm.faces]
        return vs, ps

    def finish(self, col, occluders):
        bm = self.bm
        il, sl, bl = self.il, self.sl, self.bl
        # faces of different ids, slots or bones never share vertices
        seams = [e for e in bm.edges if len(e.link_faces) == 2 and
                 (e.link_faces[0][il], e.link_faces[0][sl], e.link_faces[0][bl]) !=
                 (e.link_faces[1][il], e.link_faces[1][sl], e.link_faces[1][bl])]
        if seams:
            bmesh.ops.split_edges(bm, edges=seams)
        bm.verts.index_update()
        bm.faces.index_update()
        self.bake_ao(occluders)
        lo = V((min(v.co.x for v in bm.verts), min(v.co.y for v in bm.verts), min(v.co.z for v in bm.verts)))
        hi = V((max(v.co.x for v in bm.verts), max(v.co.y for v in bm.verts), max(v.co.z for v in bm.verts)))
        self.stats.update(tris=self.tris(), lo=[round(lo.x, 3), round(lo.z, 3), round(-hi.y, 3)],
                          hi=[round(hi.x, 3), round(hi.z, 3), round(-lo.y, 3)])
        uv0 = bm.loops.layers.uv.new('UVMap')
        uv1 = bm.loops.layers.uv.new('UVSlot')
        for f in bm.faces:
            u0 = (f[il] + 0.5) / 16.0
            u1 = ((f[sl] + 0.5) / 16.0, 1.0 - (f[bl] + 0.5) / 16.0)   # (glTF's v = 1 - Blender's)
            for l in f.loops:
                l[uv0].uv = (u0, 0.5)
                l[uv1].uv = u1
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for a in ('mid', 'slot', 'bone'):
            if a in me.attributes:
                me.attributes.remove(me.attributes[a])
        cn = me.attributes['cn']
        vn = [tuple(d.vector) for d in cn.data]
        me.normals_split_custom_set([vn[l.vertex_index] for l in me.loops])
        me.attributes.remove(me.attributes['cn'])
        ca = me.color_attributes['Col']
        me.color_attributes.active_color = ca
        me.color_attributes.render_color_index = me.color_attributes.find('Col')
        me.uv_layers.active = me.uv_layers['UVMap']
        me.materials.append(kit_material('toy'))
        ob = bpy.data.objects.new(self.name, me)
        col.objects.link(ob)
        return ob

    def bake_ao(self, occluders):
        """occlusion per vertex in the idle pose (rays from the posed vertex against the base figure and the part
        itself and the floor), lightly smoothed over each welded surface -> the colour's alpha."""
        bm, nl, cl = self.bm, self.nl, self.cl
        vs, ps = self.posed()
        ov, op = [], []
        for a, b in occluders + [(vs, ps)]:
            o = len(ov)
            ov += a
            op += [[i + o for i in f] for f in b]
        S = 3.0
        o = len(ov)
        ov += [(-S, -S, 0.0), (S, -S, 0.0), (S, S, 0.0), (-S, S, 0.0)]
        op.append([o, o + 1, o + 2, o + 3])
        tree = BVHTree.FromPolygons(ov, op, epsilon=0.0)
        vb = {}
        for f in bm.faces:
            for v in f.verts:
                vb[v] = f[self.bl]
        key = lambda v: (round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5),
                         round(v[nl][0], 3), round(v[nl][1], 3), round(v[nl][2], 3))
        groups = {}
        for v in bm.verts:
            groups.setdefault(key(v), []).append(v)
        val = {}
        dist, gain, gamma = 0.22, 2.4, 0.85
        for k, vv in groups.items():
            v = vv[0]
            M = POSE[vb.get(v, 0)]
            p = M @ v.co
            n = (M.to_3x3() @ V(v[nl])).normalized()
            q = n.to_track_quat('Z', 'Y').to_matrix()
            org = p + n * 0.002
            occ = 0.0
            for d in RAYS:
                hit = tree.ray_cast(org, q @ d, dist)
                if hit[0] is not None:
                    occ += 1.0 - hit[3] / dist
            occ /= len(RAYS)
            val[k] = 1.0 - (1.0 - AO_MIN) * min(1.0, gain * occ) ** gamma
        nbr = {k: set() for k in groups}
        for e in bm.edges:
            a, b = key(e.verts[0]), key(e.verts[1])
            if a != b:
                nbr[a].add(b)
                nbr[b].add(a)
        val = {k: (0.6 * a + 0.4 * sum(val[j] for j in nbr[k]) / len(nbr[k])) if nbr[k] else a for k, a in val.items()}
        for k, vv in groups.items():
            a = max(AO_MIN, min(1.0, val[k]))
            for v in vv:
                for l in v.link_loops:
                    c = l[cl]
                    l[cl] = (c[0], c[1], c[2], a)
        al = list(val.values())
        self.stats['ao'] = [round(max(AO_MIN, min(al)), 3), round(min(1.0, max(al)), 3)]

def _cos_dirs(n):
    out = []
    ga = PI * (3 - math.sqrt(5))
    for i in range(n):
        u = (i + 0.5) / n
        r, z = math.sqrt(u), math.sqrt(1.0 - u)
        out.append(V((r * math.cos(ga * i), r * math.sin(ga * i), z)))
    return out
RAYS = _cos_dirs(NRAYS)

# the idle pose the occlusion is baked in (Blender axes): the arms hanging as `idle` hangs them at its first frame
def _pose():
    C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_4x4()   # glTF -> Blender axes
    out = {}
    for b in BONES:
        R = Matrix.Identity(4)
        if b in ('arm-left', 'arm-right'):
            s = 1 if b == 'arm-left' else -1
            R = Matrix.Rotation(-s * (PI / 4 + DROOP), 4, 'Z')   # (about the figure's front axis, in glTF axes)
        J = joint_abs(b)
        M = Matrix.Translation(J) @ R @ Matrix.Translation(-J)
        out[BONE[b]] = C @ M @ C.inverted()
    return out
POSE = _pose()

# ----------------------------------------------------------------------------------------------
# the parts the game puts people together from
# ----------------------------------------------------------------------------------------------
PARTS = (['head_' + h for h in HEADS] +
         ['torso_' + t for t in ('tee', 'jacket', 'vest', 'coat', 'dress', 'skirt', 'overalls', 'stripes', 'hoodie', 'chef')] +
         ['arms_short', 'arms_long', 'arms_shirt', 'legs_long', 'legs_shorts', 'legs_bare'] +
         ['hat_' + h for h in ('cap', 'cap_back', 'peaked', 'toque', 'hard', 'helmet', 'bowler')] +
         ['face_' + f for f in ('glasses', 'sunglasses', 'monocle', 'moustache', 'beard')] +
         ['acc_' + a for a in ('bowtie', 'scarf', 'tie', 'apron', 'satchel', 'clipboard', 'hammer', 'headset')])

def make(name):
    kind, rest = name.split('_', 1)
    if kind == 'head':
        return head_part(rest)
    if kind == 'torso':
        return torso_part(rest)
    if kind == 'arms':
        return arms_part(rest)
    if kind == 'legs':
        return legs_part(rest)
    if kind == 'hat':
        return hat_part(rest)
    if kind == 'face':
        return face_part(rest)
    return acc_part(rest)

# budgets (triangles) per part (a head with its hair's extras: a bun, a ponytail, a braid); a guest (head + torso + arms
# + legs) stays under 950, today's Kenney figure is 723 and a cook with today's hat about 1100
BUDGET = dict(head=460, torso=260, arms=220, legs=200, hat=160, face=60, acc=100)

# ----------------------------------------------------------------------------------------------
# the clips: Kenney's, adjusted to this figure, and the rig nodes, appended to the exported GLB
# ----------------------------------------------------------------------------------------------
CLIPS = ['idle', 'walk', 'sit', 'drive', 'holding-both', 'interact-right', 'attack-melee-right']

def _acc(j, b, off, i):
    a = j['accessors'][i]
    bv = j['bufferViews'][a['bufferView']]
    n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
    o = off + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    vals = struct.unpack_from('<%df' % (a['count'] * n), b, o)
    return [tuple(vals[k * n:(k + 1) * n]) for k in range(a['count'])]

def kenney_clips():
    d = open(KENNEY, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]
    j = json.loads(d[20:20 + n])
    off = 20 + n + 8
    names = [x.get('name') for x in j['nodes']]
    out = {}
    for an in j['animations']:
        if an['name'] not in CLIPS:
            continue
        tr = []
        for ch in an['channels']:
            s = an['samplers'][ch['sampler']]
            tr.append(dict(node=names[ch['target']['node']], path=ch['target']['path'], interp=s.get('interpolation', 'LINEAR'),
                           t=[x[0] for x in _acc(j, d, off, s['input'])], v=_acc(j, d, off, s['output'])))
        out[an['name']] = tr
    return out

def qmul(a, b):
    """quaternions as (x, y, z, w)."""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)

def qaxis(ax, ang):
    s = math.sin(ang / 2)
    return (ax[0] * s, ax[1] * s, ax[2] * s, math.cos(ang / 2))

def qrot(q, v):
    x, y, z, w = q
    u = V((x, y, z))
    v = V(v)
    return v + 2 * u.cross(u.cross(v) + w * v)

def qarc(a, b):
    """the shortest rotation taking direction a to b."""
    a, b = V(a).normalized(), V(b).normalized()
    c = a.cross(b)
    w = 1.0 + a.dot(b)
    q = (c.x, c.y, c.z, w)
    l = math.sqrt(sum(x * x for x in q))
    return tuple(x / l for x in q)

def adjust(clips):
    """this figure's clips from Kenney's: translations in metres (x2), the hanging arms drooped, the holding and the
    riding arms aimed, the sitting legs straight out and the hips on the seat."""
    out = {}
    for name, tracks in clips.items():
        res = []
        for tr in tracks:
            tr = dict(tr)
            node, path = tr['node'], tr['path']
            if path == 'translation':
                tr['v'] = [tuple(c * 2.0 for c in v) for v in tr['v']]
                if name in ('sit', 'drive') and node == 'root':
                    tr['v'] = [(v[0], -SIT_DROP, v[2]) for v in tr['v']]
            elif path == 'rotation' and node in ('arm-left', 'arm-right'):
                s = 1 if node == 'arm-left' else -1
                rest = V((s, 0, 0))
                if name == 'holding-both' or name == 'drive':
                    out_a, down = (HOLD_OUT, HOLD_DOWN) if name == 'holding-both' else (DRIVE_OUT, DRIVE_DOWN)
                    d = V((s * math.sin(out_a) * math.cos(down), -math.sin(down), math.cos(out_a) * math.cos(down)))
                    q = qarc(rest, d)
                    tr['v'] = [q for _ in tr['v']]
                else:
                    vs = []
                    for q in tr['v']:
                        d = qrot(q, rest)
                        w = 1.0 if name in ('idle', 'walk', 'sit') else max(0.0, min(1.0, -d.y / 0.7071))
                        vs.append(qmul(qaxis((0, 0, 1), -s * DROOP * w), q))
                    tr['v'] = vs
            elif path == 'rotation' and node in ('leg-left', 'leg-right') and name in ('sit', 'drive'):
                tr['v'] = [qaxis((1, 0, 0), -SIT_LEGS) for _ in tr['v']]
            res.append(tr)
        out[name] = res
    return out

def append_rig(path):
    """add the rig nodes and the clips to the exported GLB (its binary chunk grows; nothing else changes)."""
    j, rest = read_glb(path)
    blen, btype = struct.unpack('<II', rest[:8])
    assert btype == 0x004E4942
    data = bytearray(rest[8:8 + blen])
    def pad():
        while len(data) % 4:
            data.append(0)
    pad()
    nodes = j['nodes']
    base = len(nodes)
    idx = {b: base + 1 + i for i, b in enumerate(BONES)}
    hold_l = joint_abs('arm-left') + V((math.sin(HOLD_OUT) * math.cos(HOLD_DOWN), -math.sin(HOLD_DOWN),
                                         math.cos(HOLD_OUT) * math.cos(HOLD_DOWN))) * HAND[0]
    extras = dict(
        palette=COLS, slots=SLOTS, bones=BONES, default=DEFAULT, hat_hair=HAT_HAIR,
        hold=[0.0, round(hold_l.y + HAND[1][0] * 0.6, 3), round(hold_l.z + 0.01, 3)],
        hand=[round(hold_l.x, 3), round(hold_l.y, 3), round(hold_l.z, 3)],
        seat=round(HIP - SIT_DROP, 3),
        source='tools/blender/people.py; clips: Kenney mini characters (CC0), adjusted')
    nodes.append({'name': 'rig', 'children': [idx['root']], 'extras': extras})
    for b in BONES:
        nd = {'name': b}
        t = JOINT[b]
        if any(abs(c) > 0 for c in t):
            nd['translation'] = [round(c, 5) for c in t]
        kids = [idx[c] for c in BONES if PARENT[c] == b]
        if kids:
            nd['children'] = kids
        nodes.append(nd)
    j['scenes'][0]['nodes'].append(base)
    acc, bvs = j.setdefault('accessors', []), j.setdefault('bufferViews', [])
    def put(vals, typ):
        pad()
        flat = [c for v in vals for c in (v if isinstance(v, tuple) else (v,))]
        o = len(data)
        data.extend(struct.pack('<%df' % len(flat), *flat))
        bvs.append({'buffer': 0, 'byteOffset': o, 'byteLength': len(flat) * 4})
        a = {'bufferView': len(bvs) - 1, 'componentType': 5126, 'count': len(vals), 'type': typ}
        if typ == 'SCALAR':
            a['min'], a['max'] = [min(vals)], [max(vals)]
        acc.append(a)
        return len(acc) - 1
    clips = adjust(kenney_clips())
    anims = j.setdefault('animations', [])
    for name in CLIPS:
        samplers, channels = [], []
        for tr in clips[name]:
            v = [tuple(round(c, 6) for c in x) for x in tr['v']]
            samplers.append({'input': put([round(t, 6) for t in tr['t']], 'SCALAR'),
                             'output': put(v, 'VEC3' if tr['path'] != 'rotation' else 'VEC4'),
                             'interpolation': tr['interp']})
            channels.append({'sampler': len(samplers) - 1, 'target': {'node': idx[tr['node']], 'path': tr['path']}})
        anims.append({'name': name, 'samplers': samplers, 'channels': channels})
    pad()
    j['buffers'][0]['byteLength'] = len(data)
    write_glb(path, j, struct.pack('<II', len(data), 0x004E4942) + bytes(data))
    return extras

# ----------------------------------------------------------------------------------------------
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.context.scene.collection
    # the base figure (the occluders of every part's bake): a bald head, a tee, long sleeves, trousers
    base = [make(n) for n in ('head_bald', 'torso_tee', 'arms_long', 'legs_long')]
    occ = [b.posed() for b in base]
    stats = {}
    for name in PARTS:
        p = make(name)
        p.finish(col, occ)
        st = p.stats
        kind = name.split('_')[0]
        b = BUDGET[kind]
        stats[name] = st
        print(f'STAT {name:18s} tris={st["tris"]:4d}/{b:<4d} {"OVER" if st["tris"] > b else "ok  "} lo={st["lo"]} hi={st["hi"]} ao={st["ao"]}')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=False, export_apply=True,
                              export_extras=True, export_yup=True, export_texcoords=True, export_normals=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False,
                              export_animations=False, export_cameras=False, export_lights=False, export_skins=False,
                              export_draco_mesh_compression_enable=DRACO, export_draco_mesh_compression_level=10,
                              export_draco_position_quantization=14, export_draco_normal_quantization=10,
                              export_draco_texcoord_quantization=12, export_draco_color_quantization=10)
    j, rest = read_glb(OUT)
    j.setdefault('asset', {})['extras'] = {
        'source': 'tools/blender/people.py', 'units': 'metres', 'front': '+Z', 'contract': 'design/ferdis-toy-look.md',
        'color_0': 'RGBA: rgb the default colour (linear), a baked occlusion (1 open .. 0.35)',
        'material_id': 'TEXCOORD_0.u = (id + 0.5) / 16: 0 clay, 1 gloss, 5 chrome, 9 cloth',
        'slot_bone': 'TEXCOORD_1 = ((slot + 0.5) / 16, (bone + 0.5) / 16): the colour slot (rig extras slots) and the joint (rig extras bones)'}
    write_glb(OUT, j, rest)
    ex = append_rig(OUT)
    print('RIG', json.dumps({k: ex[k] for k in ('hold', 'hand', 'seat')}))
    print('WROTE', OUT, os.path.getsize(OUT))
    if REPORT:
        json.dump(stats, open(REPORT, 'w'), indent=1)

if __name__ == '__main__':
    main()
