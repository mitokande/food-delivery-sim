"""Ferdi's toy diner - the surroundings' kit: the neighbouring buildings, the street and the alley, and the junk of a
room in ruins (Blender 5.3, headless, fully procedural).

    blender -b --factory-startup -P tools/blender/outside.py -- [--out assets/models/outside.glb]
            [--only tree,block_3] [--blend /tmp/outside.blend] [--nodraco] [--report stats.json]

Builds what stands round the building in the "toy diner" look of Ferdi's (idle4.html?look=toy,
design/ferdis-toy-look.md) and exports ONE Draco GLB, at the places, footprints and heights of today's pieces
(world.js buildOutside, ruins), so nothing in the game moves.
Shares the modelling, occlusion, card and export code of tools/blender/diner.py and the small helpers of kitchen.py,
front.py and rooms.py (imported, not copied): the kit contract is the same (design doc, "Kit models"; COLOR_0 rgb
palette + a occlusion, the surface id in uv.x, a `toy_shadow` card as the second primitive, glTF front +Z).
Colours: the neighbours are a backdrop, quieter than the diner (cream and cream_dk fronts, one in stone, a cornice a step
darker than the wall, warm stone roofs, grey glass in cream frames, a few flower boxes; no cherry, which is the diner's,
and no shutters); the street is chrome, ink, leaf and wood; the junk is wood, cream_dk card and stone rubble.
The neighbours (`block_1` .. `block_7`, today's seven boxes in their order in world.js): origin on the ground at the
footprint's centre (today's box centre), front +Z (the street side, as the camera sees them), w x d as today, the body
to h and a parapet over it to h + 0.3 (today's roof slab).  Only what the camera can see is built: the front, the +x
side, the roof (the camera never turns: faces looking -x or -z are never seen), and windows only where nothing closer
hides them (the building's own back and left walls, a taller neighbour).  Window glass carries a night-light slot in
TEXCOORD_0.v ((k + 0.5) / 16: 0 never lit, 1 a shop window, always bright, 2 a shop's door, always dim, 3..15 a
window's slot, which the game deals out afresh each night as bright, dim, a television's or dark, from a small
emissive map: world.js).  A contact strip along the foot where the ground there is seen.
The street: `tree`, `tree_round`, `tree_slim` (three crowns of soft clumps on a sturdy trunk, in a grated pit),
`street_lamp` (extras `head`: the lamp glass's centre), `curb` (a 10 m module of the curb, origin at the asphalt's
level), `lane_dash`, `manhole`, `hydrant`, `bench_street`, `bin_street`, `bike_rack`, `deli_planter`.  The alley:
`low_wall` (a 2 m module of the low wall), `low_wall_end`, `dumpster`.  The edges of the picture: `garden_wall` (a 5 m
module of a low wall with a hedge on it: the far pavement's back, the car park's front), `car`, `car_2` (parked in the
car park beyond the alley), `parking_sign`.
The ruins (every room at level 0, world.js ruins): `junk_plank`, `junk_plank_2` (1 m long: the game stretches them to
today's 1.2 to 2.2 m), `junk_crate`, `junk_box`, `junk_box_open` (1 m: the game scales them by today's 0.45 to 0.8),
`junk_heap` (a heap of rubble), `junk_weeds` (the terrace's), `junk_tape` (the tape across a door, 1 m long, origin at
its middle).
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from props import lathe, mv, xf, rotx, rotz, roty, band_of, gl  # noqa: E402
from diner import (Model, soft_box, standing, rr_outline, rr_lathe, rod, blob, plate, fillet, smoothstep, AO_MIN,  # noqa: E402
                   export_kit, CARD_Z, ID_CLAY, ID_GLOSS, ID_GLASS, ID_LAMP, ID_CHROME, ID_FOLIAGE, ID_CLOTH)
from kitchen import panel, bar  # noqa: E402
from front import sweep  # noqa: E402
from rooms import box_faces, nub, stroke, LETTERS  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
OUT = os.path.abspath(_arg('--out', os.path.join(ROOT, 'assets', 'models', 'outside.glb')))
ONLY = [s for s in (_arg('--only', '') or '').split(',') if s]
BLEND = _arg('--blend')
REPORT = _arg('--report')

V = Vector
PI = math.pi
FLAT = 0.006         # flat pieces on the asphalt (a dash, a manhole cover): under the contact cards at 0.012

# ----------------------------------------------------------------------------------------------
# contact strips (Blender axes: front -Y, up +Z)
# ----------------------------------------------------------------------------------------------
STRIP_W = [0.0, 0.07, 0.18, 0.34, 0.55, 0.8]       # rows out from the foot (as the walls' floor strips, toywalls.js) ...
STRIP_A = [0.46, 0.4, 0.27, 0.13, 0.04, 0.0]       # ... and their strength

import diner as _dn  # noqa: E402

def _wide_occluder(bm, plane):
    """diner._occluder with a ground 60 m across (a building is wider than its 10 m)."""
    from mathutils.bvhtree import BVHTree
    bm.verts.index_update()
    vs = [v.co.copy() for v in bm.verts]
    ps = [[v.index for v in f.verts] for f in bm.faces]
    if plane == 'floor':
        i, S = len(vs), 30.0
        vs += [V((-S, -S, 0)), V((S, -S, 0)), V((S, S, 0)), V((-S, S, 0))]
        ps.append([i, i + 1, i + 2, i + 3])
    return BVHTree.FromPolygons(vs, ps, epsilon=0.0)

class Strip(Model):
    """a piece whose contact shadow is a strip along runs of its foot instead of the round card (a building's front,
    a wall, a curb).  `runs`: [(points [(x, y)], start, gain, fade0, fade1)]: a polyline in plan, the strip on its right
    (outside a body run round counter-clockwise), `start` the strip's first row out from the line (the foot's face),
    fade0 / fade1: taper the strip to nothing over the run's first / last 0.5 m (else it stays open there: the next
    module's strip carries on)."""
    def __init__(self, name, runs=(), mount='floor'):
        super().__init__(name, mount)
        self.runs = list(runs)
        self.centre = False

    def finish(self, col):
        old = _dn._occluder
        _dn._occluder = _wide_occluder
        try:
            return super().finish(col)
        finally:
            _dn._occluder = old

    def contact_card(self, tree, lo, hi):
        bm = self.bm
        n, best = 0, 0.0
        for pts, start, gain, f0, f1 in self.runs:
            pts = [V((x, y)) for x, y in pts]
            L = [0.0]
            for a, b in zip(pts[:-1], pts[1:]):
                L.append(L[-1] + (b - a).length)
            # (points 0.5 m in from a fading end, so the taper is short)
            if f0 and L[1] > 0.9:
                pts.insert(1, pts[0].lerp(pts[1], 0.5 / L[1]))
            if f1 and L[-1] - L[-2] > 0.9:
                pts.insert(-1, pts[-1].lerp(pts[-2], 0.5 / (L[-1] - L[-2])))
            L = [0.0]
            for a, b in zip(pts[:-1], pts[1:]):
                L.append(L[-1] + (b - a).length)
            rows = []
            for i, p in enumerate(pts):
                ds = []
                if i > 0:
                    ds.append((p - pts[i - 1]).normalized())
                if i < len(pts) - 1:
                    ds.append((pts[i + 1] - p).normalized())
                nn = [V((d.y, -d.x)) for d in ds]
                m_ = (nn[0] + nn[-1]).normalized()
                k = 1.0 / max(0.5, m_.dot(nn[0]))           # (mitred)
                fade = 1.0
                if f0:
                    fade = min(fade, min(1.0, L[i] / 0.5))
                if f1:
                    fade = min(fade, min(1.0, (L[-1] - L[i]) / 0.5))
                row = []
                for w, a in zip(STRIP_W, STRIP_A):
                    q = p + m_ * (start + w) * k
                    v = bm.verts.new(V((q.x, q.y, CARD_Z)))
                    v[self.nl] = V((0, 0, 1))
                    s = min(0.5, a * gain) * fade
                    best = max(best, s)
                    row.append((v, s))
                rows.append(row)
            for a, b in zip(rows[:-1], rows[1:]):
                for j in range(len(STRIP_W) - 1):
                    for tri in ((a[j], b[j], b[j + 1]), (a[j], b[j + 1], a[j + 1])):
                        if max(s for _, s in tri) <= 0.0:
                            continue
                        f = bm.faces.new([v for v, _ in tri])
                        f.material_index = 1
                        f.smooth = True
                        f[self.il] = ID_CLAY
                        for l, (_, s) in zip(f.loops, tri):
                            l[self.cl] = (1.0, 1.0, 1.0, s)
                        n += 1
        self.stats['card_max'] = round(best, 3)
        return n

SLOTS = 16           # the neighbours' night lights: uv.v = (k + 0.5) / SLOTS (see Block)

class Block(Strip):
    """a neighbouring building: its faces carry a night-light slot ('win', 0..15) that ends up in uv.v
    ((k + 0.5) / SLOTS): 0 never lit (walls, frames), 1 always bright (a shop window), 2 always dim (a shop's door),
    3..15 a window's slot: each night the game draws which slots are bright, dim, a television's or dark (world.js
    toyOutside), so a different set of windows is lit every night."""
    def __init__(self, name, runs=()):
        super().__init__(name, runs)
        self.wl = self.bm.faces.layers.int.new('win')

    def add(self, src, col, mid=ID_CLAY, fcol=None, crease=75.0, win=0):
        n0 = len(self.bm.faces)
        super().add(src, col, mid, fcol, crease)
        if win:
            self.bm.faces.ensure_lookup_table()
            for f in self.bm.faces[n0:]:
                f[self.wl] = win
        return self

    def finish(self, col):
        ob = super().finish(col)
        me = ob.data
        at = me.attributes.get('win')
        uvl = me.uv_layers[0].data
        lit = 0
        for p in me.polygons:
            w = at.data[p.index].value if at else 0
            lit += 1 if w else 0
            for li in p.loop_indices:
                uvl[li].uv = (uvl[li].uv[0], (w + 0.5) / SLOTS)
        if at:
            me.attributes.remove(at)
        self.stats['lit_faces'] = lit
        return ob

# ----------------------------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------------------------
def ledge(x0, x1, y0, y1, z0, z1, ch=0.02):
    """a small box of which the camera sees the top, the front (-y) and the ends, its front top edge chamfered (a
    window sill, a step, a slat; ch = 0: a plain edge)."""
    bm = bmesh.new()
    sec = [(y0, z0), (y0, z1 - ch), (y0 + ch, z1), (y1, z1), (y1, z0)] if ch > 0 else [(y0, z0), (y0, z1), (y1, z1), (y1, z0)]
    a = [bm.verts.new(V((x0, y, z))) for y, z in sec]
    b = [bm.verts.new(V((x1, y, z))) for y, z in sec]
    for i in range(len(sec) - 2):
        bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    return bm

def quad(hw, hh, z=0.0):
    """one flat face lying in xy at height z, facing +z (stood up with standing(): a pane, a blind)."""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(V((x, y, z))) for x, y in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))])
    return bm

def slab(hw, hd, t, rc=0.03, k=1, re=0.012):
    """a slab lying flat (outline in xy, t thick up +z), its top edge rounded, its underside open."""
    return rr_lathe(rr_outline(hw, hd, rc, k), [(0.0, 0.0), (0.0, t - re), (-re, t)], cap0=False)

def egg(c, r, h, segs=10, lump=0.0, seed=0, foot=0.35):
    """a soft egg (a tree's canopy, a shrub) standing on c: widest at `foot` of its height, rounded at both ends."""
    prof = []
    for j in range(8):
        t = j / 7
        z = h * t
        if t <= foot:
            s = math.sin(0.5 * PI * (0.25 + 0.75 * t / foot))
        else:
            s = math.cos(0.5 * PI * (t - foot) / (1 - foot)) ** 0.8
        prof.append((max(0.0, r * s), z))
    prof[-1] = (0.0, h)
    bm = lathe(prof, segs, cap0=True, cap1=False)
    rnd = random.Random(seed)
    if lump:
        for v in bm.verts:
            if 0.05 < v.co.z < h * 0.97:
                d = V((v.co.x, v.co.y, 0))
                if d.length > 1e-4:
                    v.co += d.normalized() * r * lump * (rnd.random() - 0.5)
    return mv(bm, c)

# ----------------------------------------------------------------------------------------------
# the neighbours
# ----------------------------------------------------------------------------------------------
# (game x, z, w, d, h: today's world.js nb() boxes, in its order), then the look: front colour, trim (cornice, string
# course), roof, frame colour; faces: the front (game +z) and the side (game +x): `hide` the height below which
# something nearer hides it [(from, to, height)] along the face (a face hidden whole: None), `shop` what its ground
# floor is where the camera sees it, `boxes` the share of its windows with a flower box; `roof` the things on the roof.
# A backdrop, quieter than the diner: cream, cream_dk and stone fronts with a cornice a step darker than the wall, warm
# stone roofs, grey glass in cream frames, a few flower boxes; no cherry (it is the diner's), no shutters
WALL_TOP = 2.85      # the building's back and left walls with their cap (toywalls.js): they hide what is behind
WIN_STEP = 3.0       # a window every 3 m along a face (its floors 2.6 to 2.8 m apart)
BLOCKS = {
    'block_1': dict(at=(-4.6, -5.0, 9.0, 10.0, 9.5), body='cream_dk', trim='stone', roof='stone', frame='cream_lt',
                    front=dict(hide=[(-9, 9, 7.3)]), side=None, roof_things=[('hut', -1.8, 1.5), ('vent', 2.4, -2.5)]),
    'block_2': dict(at=(5.0, -5.2, 10.0, 10.4, 8.0), body='cream', trim='cream_dk', roof='stone', frame='cream_lt',
                    front=dict(hide=[(-9, 9, WALL_TOP)], boxes=0.4), side=None,
                    roof_things=[('ac', -2.6, -1.2), ('skylight', 2.2, 1.0)]),
    'block_3': dict(at=(16.0, -5.0, 12.0, 10.0, 10.5), body='cream', trim='cream_dk', roof='stone', frame='cream_lt',
                    front=dict(hide=[(-9, 9, WALL_TOP)], boxes=0.2), side=dict(hide=[(-9, 9, 7.8)]),
                    roof_things=[('tank', 2.8, 1.6), ('vent', -3.6, -2.4), ('chimney', -4.2, 2.6)]),
    'block_4': dict(at=(27.5, -5.3, 11.0, 10.6, 7.5), body='cream_dk', trim='stone', roof='stone', frame='cream_lt',
                    front=dict(hide=[(-9, 0.5, WALL_TOP)], shop='backdoor'), side=None,
                    roof_things=[('ac', 1.5, -1.6), ('chimney', -3.5, 2.0)]),
    'block_5': dict(at=(38.0, -5.0, 10.0, 10.0, 9.0), body='stone', trim='cream_dk', roof='stone', frame='cream_lt',
                    front=dict(shop='garage'), side=dict(), roof_things=[('hut', 2.0, 1.8), ('ac', -2.0, -1.0)]),
    'block_6': dict(at=(-5.0, 5.0, 9.6, 10.0, 7.0), body='cream', trim='cream_dk', roof='stone', frame='cream_lt',
                    front=None, side=dict(hide=[(-9, 9, WALL_TOP)], boxes=0.3), roof_things=[('skylight', -1.5, 0.5), ('vent', 2.5, -2.5)]),
    'block_7': dict(at=(-5.0, 16.0, 9.6, 12.0, 8.5), body='cream_dk', trim='stone', roof='stone', frame='cream_lt',
                    front=dict(shop='deli'), side=dict(hide=[(-9, 9, WALL_TOP)]),
                    roof_things=[('ac', 1.0, 2.0), ('chimney', -3.0, -3.5)]),
}
CORNER = 0.35        # the rounding of a building's corners
PARA = 0.3           # the parapet over the body (today's roof slab: 0.3 m)
GROUND_FLOOR = 3.2   # a shop's floor

def floors(h, shop):
    """the floors' heights [(z0, z1)] of a body h tall (under the cornice), a taller ground floor under a shop."""
    top = h - 0.55
    if shop in ('deli', 'garage'):
        n = max(1, round((top - GROUND_FLOOR) / 2.75))
        F = (top - GROUND_FLOOR) / n
        return [(0.0, GROUND_FLOOR)] + [(GROUND_FLOOR + F * k, GROUND_FLOOR + F * (k + 1)) for k in range(n)]
    n = max(1, round(top / 2.75))
    F = top / n
    return [(F * k, F * (k + 1)) for k in range(n)]

def hidden(face, u, z):
    """is (u along the face, z) hidden by something nearer (the face's `hide` list)?"""
    for u0, u1, hh in face.get('hide', []):
        if u0 <= u <= u1 and z < hh:
            return True
    return False

def body_profile(h, trim, body, course):
    """the facade's cross-section [(out, z, colour of the band above)]: a plinth, the wall, a string course over the
    ground floor (`course`: its height), a bead and a cornice, up to the parapet's foot."""
    H = [(0.06, 0.0, 'stone'), (0.06, 0.38, 'stone'), (0.0, 0.46, body)]
    if course:
        H += [(0.0, course - 0.05, trim), (0.04, course - 0.01, trim), (0.0, course + 0.05, body)]
    H += [(0.0, h - 0.46, trim), (0.035, h - 0.42, trim), (0.0, h - 0.36, body),
          (0.0, h - 0.28, trim), (0.1, h - 0.18, trim), (0.15, h - 0.08, trim), (0.13, h - 0.01, trim), (0.06, h, None)]
    return H

def roof_thing(m, kind, x, y, z, rnd):
    """things on a roof: a stair hut, an air conditioner, a vent pipe, a skylight, a chimney, a water tank."""
    if kind == 'hut':
        m.add(soft_box((x, y, z), 1.1, 0.9, 1.9, 0.08, rc=0.14, k=1, n=1, dome=0.05), 'cream_dk', ID_CLAY)
        yd = panel(m, x + 0.3, y - 0.9, z + 0.95, 0.75, 1.75, 'mint_dk', ID_GLOSS, t=0.03, re=0.012, rc=0.05)
        m.add(nub((x + 0.55, yd - 0.01, z + 0.95), 0.035), 'chrome', ID_CHROME, crease=None)
    elif kind == 'ac':
        m.add(soft_box((x, y, z), 0.5, 0.42, 0.55, 0.05, rc=0.08, k=1, n=1), 'cream', ID_GLOSS)
        m.add(mv(lathe([(0.27, 0.0), (0.27, 0.025), (0.0, 0.01)], 8, cap0=False, cap1=False), (x, y, z + 0.55)), 'chrome_dk', ID_CHROME)
    elif kind == 'vent':
        m.add(rod([(x, y, z), (x, y, z + 0.55), (x + 0.12, y - 0.1, z + 0.72)], 0.08, 5, ends=0.0, cap0=False), 'chrome', ID_CHROME)
    elif kind == 'skylight':
        m.add(soft_box((x, y, z), 0.8, 0.6, 0.18, 0.04, rc=0.06, k=1, n=1), 'cream_lt', ID_CLAY)
        m.add(rr_lathe(rr_outline(0.68, 0.48, 0.04, 1), [(0.0, z + 0.18), (-0.25, z + 0.4, 0.55)], cap0=False), 'chrome_dk', ID_GLASS, win=3 + rnd.randrange(SLOTS - 3))
    elif kind == 'chimney':
        m.add(rr_lathe(rr_outline(0.42, 0.32, 0.06, 1), [(0.0, z), (0.0, z + 1.0), (0.07, z + 1.02), (0.07, z + 1.14), (0.0, z + 1.16),
                                                          (-0.1, z + 1.16), (-0.1, z + 1.0)], cap0=False), None,
              fcol=lambda f, src: ('wood_dk' if band_of(f, src) == 0 else 'ink' if band_of(f, src) == -2 else 'cream_dk', ID_CLAY))
    elif kind == 'tank':
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.add(rod([(x + sx * 0.5, y + sy * 0.5, z), (x + sx * 0.42, y + sy * 0.42, z + 0.8)], 0.06, 4, ends=0.0, cap0=False, cap1=False),
                      'wood_dk', ID_CLAY)
        prof = [(0.7, 0.0), (0.74, 0.06), (0.74, 0.5), (0.79, 0.54), (0.79, 0.6), (0.74, 0.64), (0.74, 1.1), (0.8, 1.16), (0.42, 1.44), (0.0, 1.52)]
        m.add(mv(lathe(prof, 10, cap0=True, cap1=False), (x, y, z + 0.78)), None,
              fcol=lambda f, src: ('ink_lt', ID_CLAY) if band_of(f, src) >= 7 or band_of(f, src) in (2, 3, 4) else ('wood', ID_CLAY))

def window(m, c, ww, wh, yaw, frame, win, rnd, box=False, glass='chrome_dk'):
    """a window on a facade: `c` its centre on the wall's face (Blender), `yaw` the face's outward turn (0: -y, the
    front; pi/2: +x, the side): a rounded frame standing out of the wall, grey glass (its night-light slot `win`),
    sometimes a blind drawn part of the way down, a sill; with `box` a flower box on the sill (within 0.15 m of the wall:
    the faces that back onto the building stay behind its walls' middle)."""
    place = lambda bm: standing(bm, c, yaw=yaw)
    fw = 0.09
    m.add(place(rr_lathe(rr_outline(ww / 2 + fw, wh / 2 + fw, 0.08, 1), [(0.0, 0.0), (-0.02, 0.055), (-fw, 0.03)], cap0=False,
                         cap1=False)), frame, ID_GLOSS)
    m.add(place(quad(ww / 2 + 0.01, wh / 2 + 0.01, 0.028)), glass, ID_GLASS, win=win)
    if rnd.random() < 0.3:          # a blind drawn part of the way down
        bh = wh * rnd.uniform(0.25, 0.5)
        m.add(place(mv(quad(ww / 2, bh / 2, 0.034), (0, wh / 2 - bh / 2, 0))), rnd.choice(['cream_lt', 'cream', 'cream_dk']), ID_CLOTH)
    # the sill (in the face's own frame: x along it, -y out)
    s = ledge(-ww / 2 - 0.14, ww / 2 + 0.14, -0.13, 0.0, -0.08, -0.02, 0.0)
    mv(s, (0, 0, -wh / 2 - fw + 0.03))
    xf(s, rotz(yaw))
    m.add(mv(s, c), frame, ID_GLOSS)
    if box:                         # a flower box on the sill: a wooden box, a cushion of leaves, a blossom
        z = -wh / 2 - fw + 0.03
        b = ledge(-ww / 2 + 0.02, ww / 2 - 0.02, -0.14, -0.01, z - 0.02, z + 0.13, 0.02)     # (within 0.15 m of the wall)
        xf(b, rotz(yaw))
        m.add(mv(b, c), 'wood', ID_CLAY)
        pill = rr_lathe(rr_outline(ww / 2 - 0.04, 0.08, 0.07, 1), [(0.0, 0.0), (-0.01, 0.07)], apex1=0.12, cap0=False)
        mv(pill, (0, -0.075, z + 0.12))
        xf(pill, rotz(yaw))
        m.add(mv(pill, c), 'leaf', ID_FOLIAGE, crease=None)
        p = rotz(yaw).to_3x3() @ V((rnd.uniform(-0.25, 0.25) * ww, -0.1, z + 0.23))
        m.add(nub(c + p, 0.05, (1, 1, 0.8)), rnd.choice(['cream_lt', 'mustard']), ID_CLAY, crease=None)

def face_frame(w, d, side):
    """a face's frame: (start point, along direction, outward normal, length) in Blender for the front (-y) or the
    side (+x) of a body w x d centred on the origin (the runs between the rounded corner and the other end)."""
    if side == 'front':
        return V((-w / 2, -d / 2, 0)), V((1, 0, 0)), V((0, -1, 0)), w - CORNER, 0.0
    return V((w / 2, -d / 2 + CORNER, 0)), V((0, 1, 0)), V((1, 0, 0)), d - CORNER, PI / 2

def shopfront(m, kind, w, d, h, spec, rnd):
    """the ground floor where the camera sees it: the deli (a shop window either side of the door, an awning, a sign),
    a workshop's roller door, an alley's back door with a lamp over it."""
    x0, y = -w / 2, -d / 2
    if kind == 'deli':
        L = w - CORNER
        # the shop's frame: a mint surround, the windows, the door in the middle
        xd = x0 + L * 0.5
        for (a, b) in ((x0 + 0.5, xd - 0.75), (xd + 0.75, x0 + L - 0.45)):
            cx, ww = (a + b) / 2, b - a
            m.add(standing(rr_lathe(rr_outline(ww / 2 + 0.12, 0.95 + 0.12, 0.08, 1),
                                    [(0.0, 0.0), (-0.015, 0.07), (-0.11, 0.07), (-0.12, 0.04)], cap0=False, cap1=False),
                           (cx, y, 1.6)), 'mint_dk', ID_GLOSS)
            m.add(standing(rr_lathe(rr_outline(ww / 2, 0.95, 0.03, 1), [(0.0, 0.035)], cap0=False), (cx, y, 1.6)), 'mint_dk', ID_GLASS, win=1)
            for k in range(1, 3):       # mullions
                xm = a + ww * k / 3
                m.add(standing(rr_lathe(rr_outline(0.03, 0.95, 0.01, 1), [(0.0, 0.0), (0.0, 0.07)], cap0=False), (xm, y, 1.6)), 'mint_dk', ID_GLOSS)
            m.add(standing(rr_lathe(rr_outline(ww / 2 + 0.08, 0.2, 0.05, 1), [(0.0, 0.0), (0.0, 0.06), (-0.015, 0.075)], cap0=False),
                           (cx, y, 0.42)), 'wood', ID_CLAY)                    # the kick panel under it
            m.add(mv(ledge(a - 0.12, b + 0.12, -0.2, 0.0, 0.0, 0.07, 0.025), (0, y, 0.56)), 'cream_lt', ID_GLOSS)  # display shelf
        # the door: wood, a glass panel, a chrome handle, a step
        m.add(standing(rr_lathe(rr_outline(0.62, 1.15, 0.06, 1), [(0.0, 0.0), (-0.015, 0.06), (-0.1, 0.06), (-0.11, 0.03)],
                                cap0=False, cap1=False), (xd, y, 1.15)), 'mint_dk', ID_GLOSS)
        yd = panel(m, xd, y, 1.08, 1.0, 2.1, 'wood', ID_CLAY, t=0.035, re=0.012, rc=0.05)
        m.add(standing(rr_lathe(rr_outline(0.34, 0.45, 0.04, 1), [(0.0, 0.0), (0.0, 0.01)], cap0=False), (xd, yd, 1.45)), 'mint_dk', ID_GLASS, win=2)
        bar(m, (xd + 0.36, yd - 0.04, 0.95), (xd + 0.36, yd - 0.04, 1.25), 0.02)
        m.add(mv(ledge(xd - 0.75, xd + 0.75, -0.32, 0.0, 0.0, 0.12, 0.03), (0, y, 0)), 'stone', ID_CLAY)
        # the sign: a board in the band over the awning, DELI in raised cream letters
        m.add(standing(rr_lathe(rr_outline(1.25, 0.26, 0.08, 1), [(0.0, 0.0), (0.0, 0.05), (-0.02, 0.07)], cap0=False), (xd, y, 2.92)),
              'wood_dk', ID_GLOSS)
        word, lh, t = 'DELI', 0.3, 0.06
        widths = {c: (0.1 if c == 'I' else 0.22) for c in word}
        total = sum(widths[c] for c in word) + 0.08 * (len(word) - 1)
        x = xd - total / 2
        for ch in word:
            wd = widths[ch]
            for a0, b0, a1, b1 in LETTERS[ch]:
                p = (x + t / 2 + a0 * (wd - t), -lh / 2 + t / 2 + b0 * (lh - t))
                q = (x + t / 2 + a1 * (wd - t), -lh / 2 + t / 2 + b1 * (lh - t))
                m.add(standing(mv(stroke((p[0] - xd, p[1]), (q[0] - xd, q[1]), t, 0.016), (0, 0, 0.07)), (xd, y, 2.92)), 'cream_lt', ID_GLOSS)
            x += wd + 0.08
        # the awning: striped cloth sloping out from 2.65 m to 2.25 m, 0.95 m deep, a scalloped valance
        aw0, aw1 = x0 + 0.3, x0 + L - 0.25
        n = max(6, round((aw1 - aw0) / 0.5))
        bm = bmesh.new()
        cl = bm.faces.layers.string.new('col')
        prof = [(0.0, 2.66), (-0.35, 2.6), (-0.7, 2.45), (-0.95, 2.26), (-0.97, 2.1), (-0.96, 2.06)]
        cols = []
        for i in range(n + 1):
            xx = aw0 + (aw1 - aw0) * i / n
            cols.append([bm.verts.new(V((xx, y + dy, z))) for dy, z in prof])
        for i in range(n):
            c = ('mint' if i % 2 == 0 else 'cream_lt').encode()
            for j in range(len(prof) - 1):
                a, b = cols[i], cols[i + 1]
                f = bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
                f[cl] = c
            # (the valance's scallop: its middle hangs lower)
            mid = bm.verts.new(V(((cols[i][-1].co.x + cols[i + 1][-1].co.x) / 2, y - 0.955, 1.96)))
            bm.faces.new((cols[i][-1], mid, cols[i + 1][-1]))[cl] = c
        for e, sgn in ((cols[0], -1), (cols[-1], 1)):       # the ends
            ring = [e[0]] + e[1:]
            corner = bm.verts.new(V((e[0].co.x, y, 2.06)))
            vs = [corner] + ring if sgn > 0 else list(reversed(ring)) + [corner]
            f = bm.faces.new(vs)
            f[cl] = b'mint'
        m.add(bm, None, fcol=lambda f, src: (f[src.faces.layers.string.get('col')].decode(), ID_CLOTH), crease=60.0)
        for xx in (aw0 + 0.05, aw1 - 0.05):      # its arms
            m.add(rod([(xx, y, 2.15), (xx, y - 0.9, 2.2)], 0.025, 5, ends=0.0, cap0=False), 'chrome', ID_CHROME)
    elif kind == 'garage':
        # a workshop: a roller door of ridged steel in a cream surround, a side door, a lamp
        xg, gw = x0 + 3.2, 3.2
        m.add(standing(rr_lathe(rr_outline(gw / 2 + 0.16, 1.4 + 0.08, 0.1, 1), [(0.0, 0.0), (-0.015, 0.08), (-0.15, 0.08), (-0.16, 0.05)],
                                cap0=False, cap1=False), (xg, y, 1.48)), 'cream_lt', ID_GLOSS)
        m.add(standing(rr_lathe(rr_outline(gw / 2, 1.4, 0.03, 1), [(0.0, 0.04)], cap0=False), (xg, y, 1.48)), 'chrome_dk', ID_CHROME)
        for k in range(7):
            z = 0.34 + k * 0.38
            m.add(rod([(xg - gw / 2 + 0.02, y - 0.05, z), (xg + gw / 2 - 0.02, y - 0.05, z)], 0.035, 4, ends=0.0, cap0=False, cap1=False),
                  'chrome', ID_CHROME)
        m.add(standing(rr_lathe(rr_outline(0.42, 0.12, 0.05, 1), [(0.0, 0.0), (0.0, 0.04), (-0.015, 0.055)], cap0=False), (xg, y, 3.02)),
              'mustard', ID_GLOSS)                                             # a sign over it
        xs = xg + gw / 2 + 1.2
        m.add(standing(rr_lathe(rr_outline(0.55, 1.12, 0.06, 1), [(0.0, 0.0), (-0.015, 0.06), (-0.09, 0.06), (-0.1, 0.03)],
                                cap0=False, cap1=False), (xs, y, 1.12)), 'cream_lt', ID_GLOSS)
        yd = panel(m, xs, y, 1.06, 0.9, 2.05, 'mint_dk', ID_GLOSS, t=0.035, re=0.012, rc=0.05)
        m.add(nub((xs + 0.3, yd - 0.02, 1.05), 0.04), 'chrome', ID_CHROME, crease=None)
        m.add(mv(ledge(xs - 0.65, xs + 0.65, -0.3, 0.0, 0.0, 0.12, 0.03), (0, y, 0)), 'stone', ID_CLAY)
    elif kind == 'backdoor':
        # a back door into the alley (game x 28.85): a small canopy, a lamp beside it (lamp glass: it glows at night)
        xd = spec['door']
        m.add(standing(rr_lathe(rr_outline(0.55, 1.12, 0.06, 1), [(0.0, 0.0), (-0.015, 0.06), (-0.09, 0.06), (-0.1, 0.03)],
                                cap0=False, cap1=False), (xd, y, 1.12)), 'cream_lt', ID_GLOSS)
        yd = panel(m, xd, y, 1.06, 0.9, 2.05, 'wood_dk', ID_CLAY, t=0.035, re=0.012, rc=0.05)
        m.add(nub((xd + 0.3, yd - 0.02, 1.05), 0.04), 'chrome', ID_CHROME, crease=None)
        m.add(mv(ledge(xd - 0.65, xd + 0.65, -0.34, 0.0, 0.0, 0.14, 0.03), (0, y, 0)), 'stone', ID_CLAY)
        m.add(soft_box((xd, y - 0.28, 2.42), 0.7, 0.3, 0.1, 0.04, rc=0.06, k=1, n=1), 'mint_dk', ID_GLOSS)
        for sx in (-1, 1):
            m.add(rod([(xd + sx * 0.6, y, 2.1), (xd + sx * 0.6, y - 0.5, 2.43)], 0.022, 5, ends=0.0, cap0=False), 'ink_lt', ID_CLAY)
        lx = xd + 0.85
        m.add(standing(soft_box((0, 0, 0), 0.07, 0.11, 0.03, 0.012, rc=0.03, k=1, n=1), (lx, y, 2.0)), 'ink_lt', ID_CLAY)
        m.add(mv(lathe([(0.0, -0.12), (0.09, -0.09), (0.1, 0.02), (0.07, 0.08), (0.0, 0.1)], 7, cap0=False, cap1=False),
                 (lx, y - 0.16, 2.02)), None,
              fcol=lambda f, src: ('ink_lt', ID_CLAY) if band_of(f, src) >= 2 else ('cream_lt', ID_LAMP))
        m.extras['lamp'] = gl(V((lx, y - 0.16, 1.95)))

def build_block(name):
    s = BLOCKS[name]
    gx, gz, w, d, h = s['at']
    body, trim, frame = s['body'], s['trim'], s['frame']
    rnd = random.Random(sum(map(ord, name)))
    front, side = s.get('front'), s.get('side')
    shop = (front or {}).get('shop')
    fl = floors(h, shop if shop in ('deli', 'garage') else None)
    course = fl[1][0] if shop in ('deli', 'garage') else (fl[1][0] if len(fl) > 2 else None)
    # the strip under the foot where the ground is seen: the front (and the side of the block at the end)
    runs = []
    if shop == 'deli' or shop == 'garage':
        runs.append(([(-w / 2, -d / 2), (w / 2 - CORNER, -d / 2)] +
                     ([(w / 2, -d / 2 + CORNER), (w / 2, d / 2)] if side is not None and not side.get('hide') else [(w / 2, -d / 2 + CORNER)]),
                     0.03, 1.0, True, True))
    if shop == 'backdoor':
        runs.append(([(0.3, -d / 2), (w / 2 - CORNER, -d / 2)], 0.03, 1.0, True, True))
    m = Block(name, runs)
    # the body: the front and the side swept round the rounded corner between them (the plinth, the walls, the
    # string course, the cornice)
    # (rr_outline runs counter-clockwise from the front right corner: its first three points are that corner's arc)
    oc = rr_outline(w / 2, d / 2, CORNER, 1)[:2]
    path = ([(V((-w / 2, -d / 2, 0)), V((0, -1, 0)))] + [(V((p.x, p.y, 0)), V((n.x, n.y, 0))) for p, n in oc] +
            [(V((w / 2, d / 2, 0)), V((1, 0, 0)))])
    H = body_profile(h, trim, body, course)
    m.add(sweep(path, [(r, z) for r, z, _ in H]), None, fcol=lambda f, src: (H[band_of(f, src)][2] or trim, ID_CLAY), crease=60.0)
    # the parapet round the whole roof, its cap, the roof inside it
    ring = rr_outline(w / 2, d / 2, CORNER, 1)
    P = [(0.06, h, body), (0.06, h + 0.18, 'cream_lt'), (0.1, h + 0.24, 'cream_lt'), (0.06, h + PARA, 'cream_lt'),
         (-0.15, h + PARA, 'cream_lt'), (-0.19, h + 0.24, body), (-0.2, h + 0.06, body), (-0.3, h + 0.04, None)]
    m.add(sweep([(V((p.x, p.y, 0)), V((n.x, n.y, 0))) for p, n in ring], [(r, z) for r, z, _ in P], closed=True), None,
          fcol=lambda f, src: (P[band_of(f, src)][2] or s['roof'], ID_CLAY), crease=60.0)
    roof = rr_lathe(rr_outline(w / 2 - 0.3, d / 2 - 0.3, CORNER - 0.3, 1), [(0.0, h + 0.04), (-0.7, h + 0.04)], cap0=False)
    m.add(roof, s['roof'], ID_CLAY)
    # the roofing's laps: low ridges across it every 1.4 m (no flat field wider than that)
    seam = {'ink_lt': 'ink', 'cherry_dk': 'wood_dk', 'stone': 'chrome_dk'}.get(s['roof'], 'stone')
    for k in range(1, int((d - 0.6) / 1.4) + 1):
        yy = -d / 2 + 0.3 + k * 1.4
        if yy > d / 2 - 0.5:
            break
        m.add(box_faces(-w / 2 + 0.32, w / 2 - 0.32, yy - 0.04, yy + 0.04, h + 0.04, h + 0.065, ('top', 'front')), seam, ID_CLAY)
    for kind, x, y in s.get('roof_things', []):
        roof_thing(m, kind, x, y, h + 0.04, rnd)
    # the windows, where the camera sees them; the ground floor of a shop
    for side_name, face in (('front', front), ('side', side)):
        if face is None:
            continue
        o, along, out, L, yaw = face_frame(w, d, 'front' if side_name == 'front' else 'side')
        sh = face.get('shop')
        n = max(1, round(L / WIN_STEP))
        ww = min(1.1, L / n - 1.3)
        for k, (z0, z1) in enumerate(fl):
            if k == 0 and sh in ('deli', 'garage'):
                continue
            wh = min(1.35, (z1 - z0) * 0.5)
            zc = z0 + (z1 - z0) * 0.42 + wh / 2
            for i in range(n):
                u = 0.45 + (L - 0.9) * (i + 0.5) / n
                pu = o + along * u
                if hidden(face, pu.x if side_name == 'front' else pu.y, zc + wh / 2 + 0.05):
                    continue
                if sh == 'backdoor' and k == 0 and abs(pu.x - face['door']) < 1.3:
                    continue
                win = 3 + rnd.randrange(SLOTS - 3)
                window(m, V((pu.x, pu.y, zc)), ww, wh, yaw, frame, win, rnd, box=rnd.random() < face.get('boxes', 0.0))
        if sh:
            shopfront(m, sh, w, d, h, face, rnd)
    m.extras.update(footprint=[w, d], height=round(h + PARA, 3), game_at=[gx, gz])
    m.ao.update(dist=0.6, gain=2.2)
    return m

# (block_4's back door into the alley: game x 28.85, clear of the dumpster at 29.4..31)
BLOCKS['block_4']['front']['door'] = 28.85 - 27.5

# ----------------------------------------------------------------------------------------------
# the street
# ----------------------------------------------------------------------------------------------
class Tree(Model):
    """a street tree: its crown's underside and lower clumps baked darker than the ray-cast occlusion makes them (rays
    from a crown 1.2 m up barely reach anything), so the crown reads lit on top and shaded below in every tier (the low
    one has no shadow map): a share of the occlusion's lilac by the vertex's normal and its height in the crown."""
    def __init__(self, name, crown_z):
        super().__init__(name)
        self.crown_z = crown_z           # (the crown's bottom and top)

    def bake_ao(self, tree):
        super().bake_ao(tree)
        bm, nl, cl, il = self.bm, self.nl, self.cl, self.il
        z0, z1 = self.crown_z
        for f in bm.faces:
            if f[il] != ID_FOLIAGE:
                continue
            for l in f.loops:
                v = l.vert
                under = smoothstep(0.3, -0.75, v[nl][2])                  # (turned down)
                low = 1.0 - smoothstep(z0, z0 + 0.55 * (z1 - z0), v.co.z)  # (the crown's lower part)
                c = l[cl]
                l[cl] = (c[0], c[1], c[2], max(AO_MIN, c[3] * (1.0 - 0.36 * under) * (1.0 - 0.22 * low)))

def clump(c, r, s=(1, 1, 1), segs=12, rings=7, phase=0.0):
    """a soft clump of leaves: a smooth ellipsoid (a lathe round z, its poles up and down: its outline stays round from
    this camera at fewer triangles than an icosphere's)."""
    prof = [(r * math.sin(PI * j / rings), -r * math.cos(PI * j / rings)) for j in range(rings + 1)]
    prof[0], prof[-1] = (0.0, -r), (0.0, r)
    bm = lathe(prof, segs, phase=phase, cap0=False, cap1=False)
    for v in bm.verts:
        v.co.x, v.co.y, v.co.z = v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]
    return mv(bm, c)

def crown(m, clumps):
    """a tree's crown of soft clumps [(centre, r, (sx, sy, sz), segs, rings)], in leaf; the faces buried inside another
    clump are dropped (as diner.py bush())."""
    def inside(p, j):
        c, r, s = clumps[j][:3]
        d = p - V(c)
        return (d.x / (r * s[0])) ** 2 + (d.y / (r * s[1])) ** 2 + (d.z / (r * s[2])) ** 2 < 0.94
    for i, (c, r, s, segs, rings) in enumerate(clumps):
        bm = clump(c, r, s, segs, rings, phase=0.37 * i)
        others = [j for j in range(len(clumps)) if j != i]
        kill = [f for f in bm.faces if any(all(inside(v.co, j) for v in f.verts) for j in others)]
        if kill:
            bmesh.ops.delete(bm, geom=kill, context='FACES')
        m.add(bm, 'leaf', ID_FOLIAGE, crease=None)

def tree_pit(m):
    """the pit the tree stands in, flush with the pavement: a cream_dk kerb round an iron grate (chrome, two rings of
    chrome_dk slots round the trunk), dark soil at the trunk's foot."""
    m.add(rr_lathe(rr_outline(0.58, 0.58, 0.1, 1), [(0.0, 0.0), (0.0, 0.022), (-0.02, 0.036), (-0.075, 0.036), (-0.085, 0.024)],
                   cap0=False, cap1=False), 'cream_dk', ID_CLAY)
    m.add(rr_lathe(rr_outline(0.5, 0.5, 0.04, 1), [(0.0, 0.024, 1.0), (0.0, 0.024, 0.5)], cap0=False, cap1=False), 'chrome', ID_CLAY)
    for k in (0.64, 0.84):                 # the slots: thin square rings a hair over the plate
        m.add(rr_lathe(rr_outline(0.5, 0.5, 0.04, 1), [(0.0, 0.026, k), (0.0, 0.026, k - 0.05)], cap0=False, cap1=False), 'chrome_dk', ID_CLAY)
    m.add(lathe([(0.25, 0.024), (0.0, 0.03)], 8, cap0=False, cap1=False), 'wood_dk', ID_CLAY)

def trunk(m, top, branches=()):
    """a sturdy trunk: a flared foot, tapering to `top`, the branches [(x, y, z)] it forks into inside the crown."""
    m.add(lathe([(0.25, 0.02), (0.2, 0.08), (0.17, 0.22), (0.155, 0.6), (0.13, top)], 8, cap0=False, cap1=True), 'wood', ID_CLAY)
    for b in branches:
        m.add(rod([(0.0, 0.0, top - 0.35), b], 0.085, 5, ends=0.0, cap0=False), 'wood', ID_CLAY)

# the trees' shapes (Blender: z up), each a crown of clumps on its trunk: `tree` a full egg with soft lobes (the target's
# soft egg, fuller), `tree_round` a broad dome of five clumps, `tree_slim` a slender pointed egg with three lobes. Their
# crowns come down to 1.1 to 1.6 m by the trunk (no lollipop stick) and curve up towards their rim: 0.75 m out from the
# trunk they are 1.85 m up or more (a courier rides past the tree at x 36 0.8 m from its trunk). The camera sees their
# +x and -y sides
TREES = {
    'tree': dict(top=1.45, crown=(1.2, 4.15), branches=[(0.3, -0.15, 2.1), (-0.3, -0.1, 2.15), (0.05, 0.3, 2.1)],
                 clumps=[((0.0, 0.0, 2.68), 0.88, (1, 1, 1.66), 18, 10),
                         ((0.4, -0.3, 2.45), 0.6, (1, 1, 0.9), 14, 8), ((-0.44, -0.18, 2.52), 0.57, (1, 1, 0.9), 14, 8),
                         ((0.18, 0.44, 2.48), 0.58, (1, 1, 0.9), 12, 7), ((0.34, 0.22, 3.3), 0.5, (1, 1, 1.0), 12, 7)]),
    'tree_round': dict(top=1.5, crown=(1.55, 3.95), branches=[(0.35, 0.0, 2.2), (-0.3, 0.1, 2.2), (0.0, -0.3, 2.25)],
                       clumps=[((0.0, 0.0, 2.75), 0.92, (1, 1, 1.28), 16, 9),
                               ((0.6, -0.35, 2.47), 0.58, (1, 1, 0.86), 12, 7), ((-0.62, -0.3, 2.5), 0.56, (1, 1, 0.86), 12, 7),
                               ((0.05, 0.62, 2.52), 0.58, (1, 1, 0.86), 12, 7), ((-0.05, -0.62, 2.7), 0.55, (1, 1, 0.86), 12, 7)]),
    'tree_slim': dict(top=1.5, crown=(1.1, 4.45), branches=[(0.15, -0.05, 2.3)],
                      clumps=[((0.0, 0.0, 2.72), 0.64, (1, 1, 2.55), 16, 10),
                              ((0.36, -0.28, 2.38), 0.47, (1, 1, 1.05), 12, 7), ((-0.34, -0.2, 2.7), 0.44, (1, 1, 1.05), 12, 7),
                              ((0.3, 0.2, 3.3), 0.4, (1, 1, 1.15), 12, 7)]),
}

def build_tree(kind='tree'):
    """a street tree in its pit: a sturdy trunk, a full crown of soft clumps (TREES), its underside shaded (Tree)."""
    t = TREES[kind]
    m = Tree(kind, t['crown'])
    tree_pit(m)
    trunk(m, t['top'], t['branches'])
    crown(m, t['clumps'])
    m.extras = dict(top=t['crown'][1])
    m.ao.update(dist=0.6, gain=2.0)
    m.shadow.update(margin=0.25, gain=1.6, dist=1.2, spokes=12)
    return m

def build_tree_egg():
    return build_tree('tree')

def build_tree_round():
    return build_tree('tree_round')

def build_tree_slim():
    return build_tree('tree_slim')

LAMP_H = 3.55        # the lamp's head (today's light-square: 3.6 m, its arm 1.2 m out over the curb)

def build_street_lamp():
    """a street lamp: an ink foot, a chrome post, a swan neck curving out towards the street (+Z), a mint hood over a
    bowl of lamp glass that glows at night."""
    m = Model('street_lamp')
    m.add(lathe([(0.24, 0.0), (0.25, 0.05), (0.19, 0.12), (0.12, 0.42), (0.135, 0.5), (0.135, 0.56), (0.095, 0.62)], 8, cap0=False,
                cap1=True), None, fcol=lambda f, src: ('ink_lt', ID_GLOSS) if band_of(f, src) != 4 else ('chrome', ID_CHROME))
    neck = fillet([(0, 0, 0.6), (0, 0, LAMP_H - 0.1), (0, 0.0, LAMP_H + 0.3), (0, -0.85, LAMP_H + 0.3), (0, -0.85, LAMP_H + 0.14)], 0.32, 3)
    m.add(rod(neck, 0.068, 6, ends=0.0, cap0=False, cap1=False), 'chrome', ID_CHROME)
    m.add(mv(lathe([(0.1, 0.0), (0.12, 0.05), (0.1, 0.1)], 6, cap0=False, cap1=False), (0, 0, 2.3)), 'ink_lt', ID_GLOSS)    # a collar
    hy, hz = -0.85, LAMP_H + 0.12
    m.add(mv(lathe([(0.3, -0.03), (0.32, 0.0), (0.25, 0.1), (0.1, 0.17), (0.0, 0.19)], 8, cap0=False, cap1=False), (0, hy, hz)),
          'mint_dk', ID_GLOSS)
    m.add(nub((0, hy, hz + 0.21), 0.05), 'chrome', ID_CHROME, crease=None)
    m.add(mv(lathe([(0.0, -0.24), (0.19, -0.18), (0.28, -0.03)], 8, cap0=False, cap1=False), (0, hy, hz)), 'cream_lt', ID_LAMP)
    m.extras = dict(head=gl(V((0, hy, hz - 0.1))))
    m.ao.update(dist=0.35)
    m.shadow.update(margin=0.16, gain=1.7, spokes=10)
    return m

CURB_L = 10.0

def build_curb():
    """a 10 m module of the curb (along x; the street on its front, -y): stone, its top edge rounded, 0.11 m over the
    asphalt (origin at the asphalt's level, under the module's middle), a soft strip on the asphalt along its foot."""
    m = Strip('curb', [([(-CURB_L / 2, -0.125), (CURB_L / 2, -0.125)], -0.03, 0.9, False, False)])
    path = [(V((-CURB_L / 2, 0, 0)), V((0, -1, 0))), (V((CURB_L / 2, 0, 0)), V((0, -1, 0)))]
    H = [(0.125, 0.0), (0.125, 0.07), (0.112, 0.098), (0.085, 0.11), (-0.125, 0.11)]
    m.add(sweep(path, H), None, fcol=lambda f, src: ('cream_dk' if band_of(f, src) >= 2 else 'stone', ID_CLAY), crease=None)
    m.extras = dict(run=[-CURB_L / 2, CURB_L / 2], top=0.11)
    m.ao.update(dist=0.2)
    return m

def build_lane_dash():
    """a dash of the centre line: 2.2 x 0.18 m, flat on the asphalt, its ends rounded."""
    m = Model('lane_dash', card=False)
    m.add(rr_lathe(rr_outline(1.1, 0.09, 0.08, 1), [(0.0, 0.0), (-0.012, FLAT)], cap0=False), 'cream', ID_CLAY)
    m.extras = dict(flat=True, top=FLAT)
    m.ao.update(dist=0.02)
    return m

def build_manhole():
    """a manhole cover flush with the asphalt: an ink_lt disc, an ink ring, a grid of ink ribs."""
    m = Model('manhole', card=False)
    m.add(mv(lathe([(0.38, 0.0), (0.36, FLAT), (0.31, FLAT), (0.29, FLAT * 0.6), (0.0, FLAT * 0.6)], 12, cap0=False, cap1=False), (0, 0, 0)),
          None, fcol=lambda f, src: ('ink', ID_CLAY) if band_of(f, src) in (0, 1, 2) else ('ink_lt', ID_CLAY))
    for k in (-1, 0, 1):
        m.add(box_faces(-0.24 + abs(k) * 0.03, 0.24 - abs(k) * 0.03, k * 0.1 - 0.02, k * 0.1 + 0.02, FLAT * 0.6, FLAT, ('top',)), 'ink', ID_CLAY)
    m.extras = dict(flat=True, top=FLAT)
    m.ao.update(dist=0.02)
    return m

def build_hydrant():
    """a cherry fire hydrant: a flanged foot, a barrel, two chrome caps to the sides, a domed top with a nut."""
    m = Model('hydrant')
    prof = [(0.17, 0.0), (0.17, 0.05), (0.12, 0.1), (0.12, 0.5), (0.15, 0.54), (0.15, 0.59), (0.12, 0.64), (0.06, 0.73), (0.0, 0.74)]
    m.add(lathe(prof, 8, cap0=False, cap1=False), None,
          fcol=lambda f, src: ('cherry_dk', ID_GLOSS) if band_of(f, src) in (0, 4) else ('cherry', ID_GLOSS))
    m.add(lathe([(0.035, 0.73), (0.04, 0.8), (0.0, 0.81)], 6, cap0=False, cap1=False), 'chrome', ID_CHROME)
    for a in (0.0, PI):
        d = V((math.cos(a), math.sin(a), 0))
        cap = lathe([(0.06, 0.0), (0.06, 0.1), (0.07, 0.12), (0.0, 0.15)], 6, cap0=False, cap1=False)
        xf(cap, roty(PI / 2))
        xf(cap, rotz(a))
        m.add(mv(cap, (d.x * 0.08, d.y * 0.08, 0.38)), 'chrome', ID_CHROME)
    m.add(mv(xf(lathe([(0.075, 0.0), (0.075, 0.08), (0.06, 0.1), (0.0, 0.1)], 7, cap0=False, cap1=False), rotx(PI / 2)), (0, -0.08, 0.32)),
          'chrome', ID_CHROME)
    m.extras = dict(top=0.81)
    m.ao.update(dist=0.25)
    m.shadow.update(margin=0.12, gain=1.8, spokes=8)
    return m

def build_bench_street():
    """a street bench facing +Z: two ink cast-iron ends, three wooden slats to sit on, two for the back."""
    m = Model('bench_street')
    hw = 0.8
    for sx in (-1, 1):
        x = sx * (hw - 0.12)
        side = fillet([(x, -0.26, 0.0), (x, -0.2, 0.42), (x, 0.18, 0.42), (x, 0.24, 0.9)], 0.08, 2)
        m.add(rod(side, 0.04, 5, ends=0.0, tip=0.01), 'ink_lt', ID_GLOSS)
        m.add(rod([(x, 0.2, 0.0), (x, 0.16, 0.42)], 0.04, 5, ends=0.0, tip=0.01, cap1=False), 'ink_lt', ID_GLOSS)
        m.add(rod([(x, -0.22, 0.62), (x, 0.0, 0.62)], 0.032, 5, ends=0.0), 'ink_lt', ID_GLOSS)       # the arm
    for k, y in enumerate((-0.17, -0.02, 0.13)):
        m.add(mv(slab(hw, 0.065, 0.05, 0.03), (0, y, 0.43)), 'wood' if k != 1 else 'wood_lt', ID_CLAY)
    for k, z in enumerate((0.58, 0.76)):
        m.add(standing(slab(hw, 0.07, 0.045, 0.03), (0, 0.2 + (z - 0.58) * 0.12, z), tilt=0.22), 'wood' if k else 'wood_lt', ID_CLAY)
    m.extras = dict(seat=0.48, faces='+Z')
    m.ao.update(dist=0.35)
    m.shadow.update(margin=0.16, gain=1.7, spokes=12)
    return m

def build_bin_street():
    """a litter bin: a mint_dk barrel on an ink foot, a chrome rim and dome lid with a slot."""
    m = Model('bin_street')
    prof = [(0.19, 0.0), (0.2, 0.05), (0.21, 0.08), (0.22, 0.7), (0.24, 0.72), (0.24, 0.76), (0.2, 0.8), (0.12, 0.86), (0.0, 0.88)]
    m.add(lathe(prof, 10, cap0=False, cap1=False), None,
          fcol=lambda f, src: ('ink_lt', ID_GLOSS) if band_of(f, src) in (0, 1) else
          ('chrome', ID_CHROME) if band_of(f, src) >= 3 else ('mint_dk', ID_GLOSS))
    for k in range(2):
        m.add(mv(lathe([(0.222, 0.0), (0.222, 0.04)], 10, cap0=False, cap1=False), (0, 0, 0.25 + k * 0.25)), 'mint', ID_GLOSS)
    m.extras = dict(top=0.88)
    m.ao.update(dist=0.25)
    m.shadow.update(margin=0.12, gain=1.8, spokes=8)
    return m

def build_bike_rack():
    """three chrome hoops on the pavement and a chunky mint bicycle leaning in one (along x)."""
    m = Model('bike_rack')
    for x in (-0.35, 0.35):
        m.add(rod(fillet([(x, -0.28, 0.0), (x, -0.28, 0.74), (x, 0.28, 0.74), (x, 0.28, 0.0)], 0.16, 2), 0.035, 5, ends=0.0,
                  cap0=False, cap1=False), 'chrome', ID_CHROME)
    # the bicycle, along y through the middle hoop: two wheels, a frame, a seat, the bars
    wy, R = 0.5, 0.3
    for y in (-wy, wy):
        ring = [(0.04, y + R * math.cos(a), R + 0.045 + R * math.sin(a)) for a in (2 * PI * k / 11 for k in range(12))]
        m.add(rod(ring, 0.045, 4, ends=0.0, cap0=False, cap1=False), 'ink', ID_CLAY)
        m.add(rod([(0.0, y, R + 0.045), (0.08, y, R + 0.045)], 0.05, 5, ends=0.0), 'chrome', ID_CHROME)
    z = R + 0.045
    frame = [(0.04, -wy, z), (0.04, -0.05, z + 0.02), (0.04, -0.18, z + 0.4), (0.04, 0.3, z + 0.38), (0.04, wy, z)]
    m.add(rod(frame, 0.034, 4, ends=0.0), 'mint', ID_GLOSS)
    m.add(rod([(0.04, -0.05, z + 0.02), (0.04, 0.3, z + 0.38)], 0.034, 4, ends=0.0), 'mint', ID_GLOSS)
    m.add(soft_box((0.04, -0.21, z + 0.42), 0.06, 0.12, 0.05, 0.02, rc=0.04, k=1, n=1), 'ink_lt', ID_CLOTH)
    m.add(rod([(0.04, 0.3, z + 0.38), (0.04, 0.34, z + 0.5)], 0.028, 5, ends=0.0), 'chrome', ID_CHROME)
    m.add(rod([(-0.2, 0.36, z + 0.52), (0.28, 0.36, z + 0.52)], 0.025, 5, ends=0.0), 'chrome', ID_CHROME)
    m.add(mv(lathe([(0.12, 0.0), (0.13, 0.09), (0.1, 0.09), (0.1, 0.03)], 6, cap0=True, cap1=False), (0.04, wy + 0.05, z + 0.25)), 'wood', ID_CLAY)  # a basket
    m.extras = dict(faces='+X')
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.16, gain=1.6, spokes=12)
    return m

def build_planter_box():
    """a planter in front of the deli: a cream_dk box on short feet, a mint band, a clipped shrub with blossoms."""
    m = Model('deli_planter')
    m.add(rr_lathe(rr_outline(0.42, 0.3, 0.07, 1), [(-0.02, 0.0), (0.0, 0.05), (0.0, 0.42), (0.02, 0.44), (0.02, 0.5),
                                                     (-0.03, 0.5), (-0.03, 0.44)], cap0=False, cap1=True), None,
          fcol=lambda f, src: ('mint_dk', ID_GLOSS) if band_of(f, src) in (2, 3, 4) else
          ('wood_dk', ID_CLAY) if band_of(f, src) == -2 else ('cream_dk', ID_GLOSS))
    m.add(rr_lathe(rr_outline(0.36, 0.24, 0.22, 2), [(-0.04, 0.44), (-0.0, 0.58), (-0.02, 0.78), (-0.09, 0.88), (-0.16, 0.9)]),
          'leaf', ID_FOLIAGE, crease=None)
    rnd = random.Random(4)
    for i in range(5):
        x, y = -0.25 + i * 0.125 + rnd.uniform(-0.02, 0.02), (-0.08, 0.06, -0.02)[i % 3]
        m.add(mv(lathe([(0.04, -0.01), (0.045, 0.012), (0.0, 0.03)], 5, cap0=False, cap1=False), (x, y, 0.88 - 0.3 * max(0.0, abs(y) - 0.05))),
              ('cherry_lt', 'cream_lt', 'mustard')[i % 3], ID_GLOSS)
    m.extras = dict(top=0.9)
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.14, gain=1.6, spokes=8)
    return m

# ----------------------------------------------------------------------------------------------
# across the street and the plot beyond the alley (the edges of the picture)
# ----------------------------------------------------------------------------------------------
GARDEN_L = 5.0       # a module of the garden wall

def build_garden_wall():
    """a 5 m module of the low garden wall that closes the far pavement and the car park beyond the alley (along x,
    its front -y the side the camera sees; origin under its middle): a stone foot, a cream_dk wall to 0.55 m, a rounded
    cream_lt cap, a clipped hedge growing out of its top to about 1.05 m (gently uneven), a pier at its -x end. Only
    the front and the top are built (the camera never sees the back); a strip along its front foot."""
    L = GARDEN_L
    m = Strip('garden_wall', [([(-L / 2, -0.19), (L / 2, -0.19)], 0.0, 1.0, False, False)])
    x0, x1 = -L / 2, L / 2
    W = [(0.19, 0.0, 'stone'), (0.19, 0.1, 'stone'), (0.17, 0.13, 'cream_dk'), (0.17, 0.47, 'cream_lt'), (0.22, 0.5, 'cream_lt'),
         (0.23, 0.55, 'cream_lt'), (0.2, 0.6, 'cream_lt'), (0.12, 0.62, None)]
    m.add(sweep([(V((x0, 0, 0)), V((0, -1, 0))), (V((x1, 0, 0)), V((0, -1, 0)))], [(r, z) for r, z, _ in W]), None,
          fcol=lambda f, src: (W[band_of(f, src)][2] or 'cream_lt', ID_CLAY if W[band_of(f, src)][2] != 'cream_lt' else ID_GLOSS), crease=60.0)
    # the hedge: one row of soft cushions along the wall's top, a little uneven (clipped by hand)
    n = 8
    hp = [(0.13, 0.6), (0.155, 0.72), (0.16, 0.9), (0.12, 1.0), (0.04, 1.04), (-0.08, 1.03), (-0.14, 0.96)]
    rnd = random.Random(21)
    bump = [rnd.uniform(-0.035, 0.035) for _ in range(n + 1)]
    bump[0] = bump[-1] = 0.0                       # (the modules meet without a step)
    path = [(V((x0 + (x1 - x0) * k / n, 0, 0)), V((0, -1, 0))) for k in range(n + 1)]
    bm = sweep(path, hp)
    for v in bm.verts:
        k = round((v.co.x - x0) / (x1 - x0) * n)
        if v.co.z > 0.65:
            v.co.z += bump[k] * (v.co.z - 0.6) / 0.44
    m.add(bm, 'leaf', ID_FOLIAGE, crease=None)
    # a pier at the -x end
    m.add(soft_box((x0 + 0.29, 0, 0), 0.24, 0.24, 0.78, 0.05, rc=0.08, k=1, n=1), None,
          fcol=lambda f, src: ('stone', ID_CLAY) if f.calc_center_median().z < 0.13 else ('cream_dk', ID_CLAY))
    m.add(soft_box((x0 + 0.29, 0, 0.76), 0.29, 0.29, 0.12, 0.05, rc=0.1, k=1, n=1, dome=0.03), 'cream_lt', ID_GLOSS)
    m.extras = dict(run=[x0, x1], height=1.05)
    m.ao.update(dist=0.35)
    return m

def build_car(k):
    """a toy car parked in the car park beyond the alley (3.9 x 1.8 m, along y: its nose to -y): a soft body on four
    chunky ink wheels, a cabin of grey glass under a roof in the body's colour, chrome bumpers, lamp-glass headlamps.
    `car` cream with a mint_dk stripe, `car_2` mint_dk with a cream roof."""
    m = Model('car' if k == 1 else 'car_2')
    body, roof, stripe = (('cream', 'cream', 'mint_dk') if k == 1 else ('mint_dk', 'cream_lt', 'cream_lt'))
    hw, hl = 0.86, 1.92
    m.add(soft_box((0, 0, 0.2), hw, hl, 0.6, 0.16, rc=0.42, k=2, n=1, dome=0.03), body, ID_GLOSS)       # the body
    m.add(mv(box_faces(-hw - 0.004, hw + 0.004, -hl + 0.5, hl - 0.4, 0.5, 0.58, ('left', 'right')), (0, 0, 0)), stripe, ID_GLOSS)
    m.add(soft_box((0, 0.18, 0.76), 0.74, 1.02, 0.5, 0.12, rc=0.3, k=2, n=1), 'chrome_dk', ID_GLASS)  # the cabin's glass
    m.add(soft_box((0, 0.2, 1.2), 0.77, 0.95, 0.1, 0.05, rc=0.28, k=2, n=1, dome=0.02), roof, ID_GLOSS)  # the roof
    for sy in (-1, 1):
        for sx in (-1, 1):
            w = lathe([(0.29, -0.12), (0.31, -0.08), (0.31, 0.08), (0.26, 0.12), (0.0, 0.13)], 8, phase=0.0, cap0=False, cap1=False)
            xf(w, roty(sx * PI / 2))          # (the hub outwards)
            m.add(mv(w, (sx * (hw - 0.1), sy * (hl - 0.62), 0.31)), None,
                  fcol=lambda f, src: ('chrome', ID_CHROME) if band_of(f, src) == 3 else ('ink', ID_CLAY))
        m.add(rod([(-hw + 0.12, sy * (hl + 0.03), 0.34), (hw - 0.12, sy * (hl + 0.03), 0.34)], 0.06, 5, ends=0.0), 'chrome', ID_CHROME)
    for sx in (-1, 1):
        m.add(nub((sx * 0.55, -hl - 0.01, 0.6), 0.1, (1, 0.6, 1)), 'cream_lt', ID_LAMP, crease=None)
        m.add(nub((sx * 0.6, hl + 0.01, 0.6), 0.07, (1, 0.6, 0.8)), 'cherry_dk', ID_GLOSS, crease=None)
    m.extras = dict(faces='-Z')
    m.ao.update(dist=0.35)
    m.shadow.update(margin=0.22, gain=1.5, dist=0.9, spokes=12)
    return m

def build_car_1():
    return build_car(1)

def build_car_2():
    return build_car(2)

def build_parking_sign():
    """the car park's sign at its way in: a chrome post on an ink foot, a mint_dk board with a cream P in raised strokes."""
    m = Model('parking_sign')
    m.add(lathe([(0.12, 0.0), (0.12, 0.05), (0.06, 0.09), (0.0, 0.1)], 6, cap0=False, cap1=False), 'ink_lt', ID_GLOSS)
    m.add(rod([(0, 0, 0.05), (0, 0, 2.1)], 0.04, 6, ends=0.0, cap0=False), 'chrome', ID_CHROME)
    m.add(standing(rr_lathe(rr_outline(0.3, 0.3, 0.08, 1), [(0.0, 0.0), (0.0, 0.04), (-0.015, 0.055)], cap0=False), (0, -0.05, 1.85)),
          'mint_dk', ID_GLOSS)
    for a, b in (((-0.1, -0.2), (-0.1, 0.2)), ((-0.1, 0.2), (0.06, 0.2)), ((0.06, 0.2), (0.12, 0.12)), ((0.12, 0.12), (0.12, 0.04)),
                 ((0.12, 0.04), (0.06, -0.02)), ((0.06, -0.02), (-0.1, -0.02))):
        m.add(standing(mv(stroke(a, b, 0.07, 0.015), (0, 0, 0.055)), (0, -0.05, 1.85)), 'cream_lt', ID_GLOSS)
    m.extras = dict(top=2.15)
    m.ao.update(dist=0.2)
    m.shadow.update(margin=0.12, gain=1.6, spokes=8)
    return m

# ----------------------------------------------------------------------------------------------
# the alley
# ----------------------------------------------------------------------------------------------
WALL_L, WALL_H = 2.0, 0.6        # a module of the alley's low wall (today's: 0.4 x 0.6 m, 22 m long)

def wall_profile():
    """the low wall's cross-section [(out, z)]: a stone foot, a cream_dk body, a thick rounded cream_lt cap."""
    return [(0.2, 0.0, 'stone'), (0.2, 0.12, 'stone'), (0.17, 0.15, 'cream_dk'), (0.17, 0.48, 'cream_lt'), (0.23, 0.5, 'cream_lt'),
            (0.24, 0.55, 'cream_lt'), (0.21, 0.6, 'cream_lt'), (0.12, 0.62, 'cream_lt'), (0.0, 0.625, None)]

def build_low_wall(end=False):
    """a 2 m module of the alley's low wall along x (0.4 m thick, 0.6 m tall; origin under its middle); `end`: the
    module at the street end, rounded off at +x with a pier."""
    W = wall_profile()
    name = 'low_wall_end' if end else 'low_wall'
    m = Strip(name, [([(-WALL_L / 2, -0.17), (WALL_L / 2 - (0.25 if end else 0.0), -0.17)], 0.0, 1.0, False, end),
                     ([(WALL_L / 2 - (0.25 if end else 0.0), 0.17), (-WALL_L / 2, 0.17)], 0.0, 1.0, end, False)])
    x0, x1 = -WALL_L / 2, WALL_L / 2
    for sy in (-1, 1):
        n = V((0, sy, 0))
        path = [(V((x0, 0, 0)), n), (V((x1, 0, 0)), n)] if sy < 0 else [(V((x1, 0, 0)), n), (V((x0, 0, 0)), n)]
        m.add(sweep(path, [(r, z) for r, z, _ in W]), None,
              fcol=lambda f, src: (W[band_of(f, src)][2] or 'cream_lt', ID_CLAY if W[band_of(f, src)][2] != 'cream_lt' else ID_GLOSS), crease=60.0)
    if end:
        # a pier: a square post with a rounded cap at the street end
        m.add(soft_box((x1 - 0.25, 0, 0), 0.26, 0.26, 0.78, 0.05, rc=0.08, k=1, n=1), None,
              fcol=lambda f, src: ('stone', ID_CLAY) if f.calc_center_median().z < 0.13 else ('cream_dk', ID_CLAY))
        m.add(soft_box((x1 - 0.25, 0, 0.76), 0.31, 0.31, 0.12, 0.05, rc=0.1, k=1, n=1, dome=0.03), 'cream_lt', ID_GLOSS)
    m.extras = dict(run=[x0, x1], height=WALL_H)
    m.ao.update(dist=0.35)
    return m

def build_low_wall_plain():
    return build_low_wall(False)

def build_low_wall_end():
    return build_low_wall(True)

def build_dumpster():
    """the alley's dumpster (today's: 1.6 x 1.2 x 1.0 m): a mint_dk bin tapering to its foot on ink castors, chrome
    side bars, an ink_lt lid propped open a little at the back."""
    m = Model('dumpster')
    hw, hd = 0.78, 0.48
    body = rr_lathe(rr_outline(hw, hd, 0.08, 1), [(-0.08, 0.1), (-0.06, 0.14), (0.0, 0.95), (0.02, 0.97), (0.02, 1.02), (-0.01, 1.04),
                                               (-0.04, 1.04)], cap0=True, cap1=False)
    m.add(body, None, fcol=lambda f, src: ('mint', ID_GLOSS) if band_of(f, src) in (2, 3, 4) else ('mint_dk', ID_GLOSS))
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(mv(lathe([(0.0, 0.0), (0.06, 0.015), (0.06, 0.085), (0.0, 0.1)], 6, cap0=False, cap1=False), (sx * (hw - 0.14), sy * (hd - 0.13), 0)),
                  'ink', ID_CLAY)
    for sx in (-1, 1):
        bar(m, (sx * (hw + 0.03), -0.25, 0.7), (sx * (hw + 0.03), 0.25, 0.7), 0.03)
    lid = soft_box((0, 0, 0), hw + 0.03, hd + 0.04, 0.06, 0.025, rc=0.08, k=1, n=1)
    xf(lid, rotx(-0.16))
    m.add(mv(lid, (0, 0.06, 1.03)), 'ink_lt', ID_GLOSS)
    m.add(plate((0.0, -hd - 0.012, 0.6), 0.5, 0.16, rc=0.05, k=1, bump=0.01), 'cream_lt', ID_GLOSS)
    m.extras = dict(size=[1.6, 1.0, 1.2])
    m.ao.update(dist=0.4)
    m.shadow.update(margin=0.2, gain=1.6, spokes=12)
    return m

# ----------------------------------------------------------------------------------------------
# the ruins' junk
# ----------------------------------------------------------------------------------------------
def build_plank(k):
    """a loose plank, 1 m long (the game stretches it to today's 1.2 to 2.2 m), 0.22 x 0.06 m: wood_lt with a darker end
    grain (`junk_plank`), or weathered cream_dk, its far end broken off (`junk_plank_2`).  Its origin under its middle;
    no card: it lies tilted on the floor."""
    m = Model('junk_plank' if k == 1 else 'junk_plank_2', card=False)
    if k == 1:
        ol = rr_outline(0.5, 0.11, 0.025, 1)
    else:
        jag = [(0.5, -0.11), (0.43, -0.05), (0.5, -0.01), (0.41, 0.05), (0.47, 0.11)]
        ol = []
        pts = [V((x, y, 0)) for x, y in jag] + [V((-0.5, 0.11, 0)), V((-0.5, -0.11, 0))]
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            d = (q - p).normalized()
            ol.append((p, V((d.y, -d.x, 0))))
    prof = [(0.0, 0.0), (0.0, 0.045), (-0.014, 0.06)]
    m.add(rr_lathe(ol, prof, cap0=False), None,
          fcol=lambda f, src: ('wood_dk' if abs(f.calc_center_median().x) > 0.48 else 'wood' if k == 1 else 'cream_dk', ID_CLAY), crease=50.0)
    for x in (-0.38, 0.32):
        m.add(nub((x, 0.0, 0.062), 0.016, (1, 1, 0.4)), 'ink_lt', ID_CLAY, crease=None)
    m.extras = dict(length=1.0)
    m.ao.update(dist=0.1)
    m.centre = False
    return m

def build_plank_1():
    return build_plank(1)

def build_plank_2():
    return build_plank(2)

def build_junk_crate():
    """an empty wooden crate left behind, its lid askew on top: 1 m across, 0.5 m tall with the lid (today's KayKit
    crate and lid: the game scales it by 0.45 to 0.8)."""
    m = Model('junk_crate')
    hw = 0.5
    prof = [(0.0, 0.0), (0.0, 0.17), (-0.02, 0.19), (0.0, 0.21), (0.0, 0.36), (-0.02, 0.38), (-0.05, 0.38), (-0.05, 0.08)]
    m.add(rr_lathe(rr_outline(hw, hw, 0.06, 1), prof, cap0=False, cap1=True), None,
          fcol=lambda f, src: ('wood_dk', ID_CLAY) if band_of(f, src) in (1, 2, 6, -2) else ('wood', ID_CLAY))
    lid = rr_lathe(rr_outline(hw, hw * 0.92, 0.05, 1), [(0.0, 0.0), (0.0, 0.06), (-0.02, 0.08)], cap0=True)
    xf(lid, rotz(0.35))
    xf(lid, roty(0.09))
    m.add(mv(lid, (0.06, -0.04, 0.38)), None,
          fcol=lambda f, src: ('wood_lt' if band_of(f, src) == -2 else 'wood', ID_CLAY))
    for y in (-0.22, 0.22):            # the lid's two battens
        bat = mv(box_faces(-0.42, 0.42, y - 0.05, y + 0.05, 0.0, 0.035, ('top', 'front', 'left', 'right', 'back')), (0, 0, 0.08))
        xf(bat, rotz(0.35))
        xf(bat, roty(0.09))
        m.add(mv(bat, (0.06, -0.04, 0.38)), 'wood', ID_CLAY)
    m.extras = dict(size=1.0)
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.18, gain=1.6, spokes=10)
    return m

def build_junk_box(open_=False):
    """a cardboard box (cream_dk card, a strip of tape), shut or with its flaps open: 0.76 m square, 1 m tall (today's
    Kenney boxes: the game scales it by 0.45 to 0.8)."""
    m = Model('junk_box_open' if open_ else 'junk_box')
    hw, H = 0.38, 1.0
    body = rr_lathe(rr_outline(hw, hw, 0.04, 1), [(0.0, 0.0), (0.0, H - 0.03), (-0.02, H)], cap0=False, cap1=not open_)
    for v in body.verts:            # (a little sag)
        if v.co.z > H * 0.6:
            v.co.x *= 1.0 + 0.03 * math.sin(v.co.y * 5)
    m.add(body, 'cream_dk', ID_CLAY)
    if open_:
        m.add(rr_lathe(rr_outline(hw - 0.03, hw - 0.03, 0.02, 1), [(0.0, H - 0.02), (-0.01, H * 0.55)], cap0=False, cap1=True), None,
              fcol=lambda f, src: ('wood' if band_of(f, src) == -2 else 'wood_lt', ID_CLAY))
        for a, tilt in ((0.0, 0.5), (PI / 2, 0.75), (PI, 0.45), (3 * PI / 2, 0.85)):
            fl = rr_lathe(rr_outline(hw - 0.02, hw * 0.46, 0.03, 1), [(0.0, 0.0), (0.0, 0.025)], cap0=True)
            mv(fl, (0, -hw * 0.46, 0))
            xf(fl, rotx(-(PI / 2 - tilt)))
            mv(fl, (0, -hw, H - 0.01))
            xf(fl, rotz(a))
            m.add(fl, 'cream', ID_CLAY)
    else:
        m.add(mv(box_faces(-0.07, 0.07, -hw - 0.004, hw + 0.004, H - 0.001, H + 0.006, ('top', 'front', 'back')), (0, 0, 0)), 'wood_lt', ID_CLAY)
        m.add(plate((0.0, -hw - 0.004, H - 0.1), 0.14, 0.2, rc=0.02, k=1, bump=0.004), 'wood_lt', ID_CLAY)
    m.extras = dict(size=1.0)
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.16, gain=1.6, spokes=10)
    return m

def build_junk_box_shut():
    return build_junk_box(False)

def build_junk_box_open():
    return build_junk_box(True)

def build_junk_heap():
    """a heap of rubble swept together (today's dust heap: 1.17 x 0.16 x 0.9 m): a low lobed mound of stone dust, broken
    plaster in big pale chunks on it, a broken brick."""
    m = Model('junk_heap')
    rnd = random.Random(11)
    prof = [(0.56, 0.0), (0.48, 0.035), (0.34, 0.085), (0.17, 0.13), (0.0, 0.145)]
    bm = lathe(prof, 12, cap0=False, cap1=False)
    for v in bm.verts:
        d = V((v.co.x, v.co.y, 0))
        if d.length > 1e-4:
            a = math.atan2(d.y, d.x)
            k = 1.0 + 0.16 * math.sin(a * 3 + 1.0) + 0.07 * math.sin(a * 5 + 2.0)      # (lobed, not round)
            v.co.x, v.co.y = v.co.x * k, v.co.y * k * 0.78
        v.co.z *= 1.0 + 0.25 * (rnd.random() - 0.5) if 0.01 < v.co.z < 0.14 else 1.0
    m.add(bm, 'stone', ID_CLAY, crease=None)
    for (x, y, r, col, sc, rz) in ((0.2, -0.1, 0.12, 'cream_dk', (1.3, 0.9, 0.55), 0.4), (-0.24, 0.08, 0.1, 'cream', (1.1, 1.3, 0.5), 1.2),
                                   (0.02, 0.16, 0.08, 'cream_dk', (1.2, 0.8, 0.6), 2.0), (-0.05, -0.17, 0.07, 'stone', (1.0, 1.0, 0.8), 0.0)):
        z = 0.145 * max(0.0, 1 - math.hypot(x / 0.56, y / 0.44)) ** 0.7
        ch = blob((0, 0, 0), r, 1, sc, 0.2, int(rz * 10))
        xf(ch, rotz(rz))
        m.add(mv(ch, (x, y, z + r * sc[2] * 0.45)), col, ID_CLAY, crease=None)
    brick = soft_box((0, 0, 0), 0.11, 0.055, 0.07, 0.015, rc=0.02, k=1, n=1)
    xf(brick, roty(0.3))
    xf(brick, rotz(0.6))
    m.add(mv(brick, (0.36, 0.1, 0.02)), 'cherry_dk', ID_CLAY)
    m.extras = dict(size=[1.17, 0.16, 0.9])
    m.ao.update(dist=0.25)
    m.shadow.update(margin=0.16, gain=1.3, spokes=12)
    return m

def build_junk_weeds():
    """a tuft of weeds through the terrace's rubble (today's: a green lump 0.5 x 0.2 x 0.43 m): leaf blades round a low
    clump."""
    m = Model('junk_weeds', card=False)
    rnd = random.Random(7)
    clump = lathe([(0.15, 0.0), (0.14, 0.04), (0.08, 0.09), (0.0, 0.1)], 6, cap0=False, cap1=False)
    for v in clump.verts:
        v.co.x *= 1.3
    m.add(clump, 'leaf', ID_FOLIAGE, crease=None)
    for i in range(6):
        a = 2 * PI * i / 6 + rnd.uniform(-0.3, 0.3)
        r0, L = 0.1, rnd.uniform(0.16, 0.24)
        b = V((math.cos(a), math.sin(a), 0))
        tip = b * (r0 + L * 0.6) + V((0, 0, L))
        m.add(rod([b * r0 * 0.8, b * (r0 + 0.05) + V((0, 0, L * 0.6)), tip], 0.028, 4, ends=0.0, cap0=False, cap1=True), 'leaf', ID_FOLIAGE)
    m.extras = dict(size=[0.5, 0.2, 0.43])
    m.ao.update(dist=0.15)
    return m

def build_junk_tape():
    """the tape across the way into a room in ruins: 1 m long (the game stretches it to the door), 0.08 m tall, mustard
    with ink stripes on both faces; origin at its middle."""
    m = Model('junk_tape', mount='free', card=False)
    m.add(standing(rr_lathe(rr_outline(0.5, 0.04, 0.01, 1), [(0.0, -0.008), (0.0, 0.008)], cap0=True, cap1=True), (0, 0, 0)), 'mustard', ID_GLOSS)
    for sgn in (-1, 1):
        bm = bmesh.new()
        for i in range(9):
            x = -0.45 + i * 0.11
            q = [bm.verts.new(V((x + dx, -0.04 + 0.08 * t, sgn * 0.0085))) for dx, t in ((0.0, 0), (0.045, 0), (0.075, 1), (0.03, 1))]
            bm.faces.new(q if sgn > 0 else list(reversed(q)))
        m.add(standing(bm, (0, 0, 0)), 'ink', ID_GLOSS)
    m.extras = dict(length=1.0)
    m.ao.update(dist=0.02)
    m.centre = False
    return m

# ----------------------------------------------------------------------------------------------
# build + export
# ----------------------------------------------------------------------------------------------
BUILDERS = dict(
    **{name: (lambda name=name: build_block(name)) for name in BLOCKS},
    tree=build_tree_egg, tree_round=build_tree_round, tree_slim=build_tree_slim, street_lamp=build_street_lamp, curb=build_curb, lane_dash=build_lane_dash,
    manhole=build_manhole, hydrant=build_hydrant, bench_street=build_bench_street, bin_street=build_bin_street,
    bike_rack=build_bike_rack, deli_planter=build_planter_box,
    garden_wall=build_garden_wall, car=build_car_1, car_2=build_car_2, parking_sign=build_parking_sign,
    low_wall=build_low_wall_plain, low_wall_end=build_low_wall_end, dumpster=build_dumpster,
    junk_plank=build_plank_1, junk_plank_2=build_plank_2, junk_crate=build_junk_crate, junk_box=build_junk_box_shut,
    junk_box_open=build_junk_box_open, junk_heap=build_junk_heap, junk_weeds=build_junk_weeds, junk_tape=build_junk_tape,
)
BUDGET = dict(block_1=2600, block_2=2600, block_3=4200, block_4=2600, block_5=4200, block_6=1800, block_7=4200,
              tree=900, tree_round=900, tree_slim=900, street_lamp=400, curb=40, lane_dash=40, manhole=120, hydrant=260, bench_street=460,
              bin_street=200, bike_rack=640, deli_planter=330, garden_wall=260, car=640, car_2=640, parking_sign=200, low_wall=80, low_wall_end=260, dumpster=420,
              junk_plank=80, junk_plank_2=80, junk_crate=260, junk_box=120, junk_box_open=260, junk_heap=260,
              junk_weeds=160, junk_tape=90)

if __name__ == '__main__':
    export_kit(BUILDERS, BUDGET, OUT, 'tools/blender/outside.py', ONLY, BLEND, REPORT)
