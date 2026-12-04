"""Ferdi's toy diner - the front-of-house kit: the entrance and the cashier (Blender 5.3, headless, fully procedural).

    blender -b --factory-startup -P tools/blender/front.py -- [--out assets/models/front.glb]
            [--only bench,register] [--blend /tmp/front.blend] [--nodraco] [--report stats.json]

Builds the furniture of the entrance (the waiting area) and of the cashier in the "toy diner" look of Ferdi's
(idle4.html?look=toy, design/ferdis-toy-look.md) and exports ONE Draco GLB, at the footprints and work heights of
today's pieces (world.js FURNISH.entrance, FURNISH.cashier), so nothing in the game moves.  Cream and chrome with mint
and a little cherry, wood where it warms; no large red surfaces (the kitchen has those).
Shares the modelling, occlusion, card and export code of tools/blender/diner.py and the kitchen's small helpers
(tools/blender/kitchen.py), imported, not copied: the kit contract is the same (design doc, "Kit models"; COLOR_0 rgb
palette + a occlusion, the surface id in uv.x, a `toy_shadow` card as the second primitive, glTF front +Z).
The entrance:
  * `bench`, `bench_cushions` (level 3): a booth bench for two waiting guests against a wall, 1.5 x 0.84 m, seat
    tops at 0.27 m like the dining chairs (the sitters face +Z, 0.4 m either side of the middle);
  * `host_stand`, `host_stand_3` (level 3): the host's podium, its top at 0.85 m, its front (+Z) to the street;
  * `rug`, `rug_stripes` (level 2): 2.6 x 3.6 m, 7 mm thick, no card (it lies flat; the cards of what stands on it
    and the characters' blobs draw over it);
  * `menu_stand`: the A-frame chalk board by the door; `menu_board`: the menu on the wall (origin at its back
    centre, like the dining hall's pictures);
  * `plant_flowers_<colour>` for pink, yellow, white, red, blue: the dining hall's flowering plant, one blossom
    colour each, in a cream pot (the plain plant is the dining kit's `plant_pot`).
The cashier:
  * `cash_counter`, `cash_counter_3` (level 3), `cash_counter_end`: modules of one counter, 1.35 m long (the game
    stands four of them in a row along z, turned so their front, +Z, faces the guests), 0.9 m deep, the top at
    0.62 m.  The body is one cross-section swept along the module (ink kick, mint front, chrome trim, cream band,
    chrome edge, milk top), so a module costs little; `cash_counter_end` rounds the run off at its -X end (the end
    the camera sees).  The modules' contact cards run along the front and back and stay open where the next module
    butts on, baked with the neighbours in place, so the run's shadow has no seams.  Extras `run`: the module's slot
    [x0, x1] (glTF x), `top`.
  * `register` (stands on the counter, its keys to the cashier, -Z; the display to the guest, +Z);
  * `cake_case` (a pedestal at counter height with a cake stand on it; extras `plate`: the stand's top), `cake`,
    `cake_birthday` (stand on the plate), `cake_dome` (the glass over them: the game draws it see-through);
  * `queue_post`, `queue_post_3` (level 3): the stanchions along the line (no rope: the walks into the line cross
    between them).
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from props import lathe, mv, band_of  # noqa: E402
from diner import (Model, soft_box, standing, rr_outline, rr_lathe, rod, blob, plate, pillow, bush,  # noqa: E402
                   export_kit, RAYS, CARD_Z, CARD_MAX, ID_CLAY, ID_GLOSS, ID_GLASS, ID_LAMP, ID_CHROME, ID_CLOTH)
from kitchen import SIDE, jar, panel  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
OUT = os.path.abspath(_arg('--out', os.path.join(ROOT, 'assets', 'models', 'front.glb')))
ONLY = [s for s in (_arg('--only', '') or '').split(',') if s]
BLEND = _arg('--blend')
REPORT = _arg('--report')

V = Vector
PI = math.pi
SEAT = 0.27          # scene facts: seat tops (sim: H.seat; the benches' sitters too)
CT = 0.62            # the cash counter's top (today's: KayKit's counters at the cashier's scale; the registers stand on it)
MOD = 1.35           # a counter module's length (today's four counters stand 1.35 m apart)

def surface(col):
    """the kit's surface for a palette colour on furniture: chrome is metal, ink and wood matte, the rest glossy
    (laminate, vinyl, enamel)."""
    return ID_CHROME if col.startswith('chrome') else ID_CLAY if col.startswith(('ink', 'wood', 'stone')) else ID_GLOSS

# ----------------------------------------------------------------------------------------------
# a body swept along a path in plan (the cash counter, the cake case)
# ----------------------------------------------------------------------------------------------
def sweep(path, H, closed=False, skip=()):
    """sweep a half cross-section H [(r, z)] (from the foot of the front up to the middle of the top, r out from the
    centre line) along a path in plan [(p, n)]: the point at r is p + n * r.  The path runs counter-clockwise seen
    from above; steps listed in `skip` are left open.  Corners that fall together (the top's middle line, the pole
    of a rounded end) make triangles.  Faces carry 'band' = the segment of H."""
    bm = bmesh.new()
    bl = bm.faces.layers.int.new('band')
    rows = [[bm.verts.new(V((p.x + n.x * r, p.y + n.y * r, z))) for p, n in path] for r, z in H]
    m = len(path)
    for i in range(len(H) - 1):
        for k in range(m if closed else m - 1):
            if k in skip:
                continue
            k1 = (k + 1) % m
            vs = [rows[i][k], rows[i][k1], rows[i + 1][k1], rows[i + 1][k]]
            out = []
            for v in vs:
                if not out or (out[-1].co - v.co).length > 1e-7:
                    out.append(v)
            if len(out) > 2 and (out[0].co - out[-1].co).length < 1e-7:
                out.pop()
            if len(out) < 3:
                continue
            bm.faces.new(out)[bl] = i
    return bm

def side_path(x0, x1, n=1):
    """the plan path of a straight body from x0 to x1: the front (-y) left to right, the back right to left; n steps
    a side."""
    xs = [x0 + (x1 - x0) * j / n for j in range(n + 1)]
    return ([(V((x, 0, 0)), V((0, -1, 0))) for x in xs] + [(V((x, 0, 0)), V((0, 1, 0))) for x in reversed(xs)])

def round_path(xa, x1, segs=8, n=1):
    """the same with its -x end rounded off round a vertical axis at xa: the front from xa to x1, the back back to
    xa, then half round to the front again."""
    xs = [xa + (x1 - xa) * j / n for j in range(n + 1)]
    p = [(V((x, 0, 0)), V((0, -1, 0))) for x in xs] + [(V((x, 0, 0)), V((0, 1, 0))) for x in reversed(xs)]
    p += [(V((xa, 0, 0)), V((-math.sin(PI * k / segs), math.cos(PI * k / segs), 0))) for k in range(1, segs)]
    return p

# ----------------------------------------------------------------------------------------------
# the cash counter: modules of one run
# ----------------------------------------------------------------------------------------------
# its cross-section, half of it, (r, z): ink kick, the mint front, a chrome trim, a cream band, the chrome edge of the
# top, the milk top (0.45 m out: today's 0.9 m depth)
COUNTER = [(0.35, 0.0), (0.35, 0.05), (0.385, 0.068), (0.41, 0.1), (0.41, 0.42), (0.422, 0.434), (0.422, 0.46),
           (0.41, 0.474), (0.41, 0.528), (0.44, 0.545), (0.45, 0.572), (0.444, 0.602), (0.424, CT), (0.0, CT)]
COUNTER_COL = ['ink', 'ink', 'mint', 'mint', 'chrome', 'chrome', 'chrome', 'cream', 'chrome', 'chrome', 'chrome', 'chrome',
               'milk']

class Run(Model):
    """a module of a run (the cash counter): origin at the middle of its slot [x0, x1] (not the middle of what
    touches the floor: the rounded end leaves its slot's end bare); the contact card follows the run's outline (the
    plan path at the foot and at the top's edge), open at the ends where the next module butts on, its strengths baked
    with the neighbours in place (`nbr`: a straight module's geometry, added at +-MOD)."""
    def __init__(self, name, path, nbr):
        super().__init__(name)
        self.path, self.nbr = path, nbr
        self.centre = False

    def contact_card(self, tree, lo, hi):
        p = self.shadow
        bm = self.bm
        vs = [v.co.copy() for v in bm.verts]
        ps = [[v.index for v in f.verts] for f in bm.faces]
        for dx in (-MOD, MOD):          # the neighbours
            i = len(vs)
            vs += [c + V((dx, 0, 0)) for c in self.nbr[0]]
            ps += [[i + j for j in f] for f in self.nbr[1]]
        tree = BVHTree.FromPolygons(vs, ps, epsilon=0.0)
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
        rings = [(COUNTER[0][0] + 0.012, 1.0), (COUNTER[10][0] + 0.012, 1.0), (COUNTER[10][0] + 0.012 + p['margin'], 0.0)]
        R = []
        for pp, n in self.path:
            row = []
            for r, fade in rings:
                q = pp + n * r
                v = bm.verts.new(V((q.x, q.y, CARD_Z)))
                v[self.nl] = V((0, 0, 1))
                row.append((v, strength(q, fade)))
            R.append(row)
        cnt = 0
        m = len(R)
        for k in range(m):
            k1 = (k + 1) % m
            if self.path[k][1].dot(self.path[k1][1]) < -0.5:
                continue            # (front to back across an end: open, the next module's card goes on)
            a, b = R[k], R[k1]
            for j in range(2):
                for tri in ((a[j], a[j + 1], b[j + 1]), (a[j], b[j + 1], b[j])):
                    if max(s for _, s in tri) <= 0.0:
                        continue
                    f = bm.faces.new([v for v, _ in tri])
                    f.material_index = 1
                    f.smooth = True
                    f[self.il] = ID_CLAY
                    for l, (_, s) in zip(f.loops, tri):
                        l[self.cl] = (1.0, 1.0, 1.0, s)
                    cnt += 1
        self.stats['card_max'] = round(max(s for row in R for _, s in row), 3)
        return cnt

def counter_shell(round_end=False, cap=True):
    """the counter's body for one module (Blender: along x, the front -y): swept, its +x end capped or open."""
    x0, x1 = -MOD / 2, MOD / 2
    if round_end:
        path = round_path(x0 + COUNTER[10][0], x1, 8)
        return sweep(path, COUNTER, closed=True, skip=(1,)), path
    path = side_path(x0, x1)
    return sweep(path, COUNTER, closed=True, skip=() if cap else (1,)), path

def counter_stile(m, x):
    """a cream stile up the front where a module ends (the modules read as panels of one counter)."""
    m.add(plate((x, -0.41, 0.265), 0.07, 0.37, rc=0.025, k=1, bump=0.014), 'cream', ID_GLOSS)

_NBR = None
def straight_geometry():
    """a straight module's geometry (verts, faces) for the neighbours of a card bake."""
    global _NBR
    if _NBR is None:
        bm, _ = counter_shell(False, True)
        bm.verts.index_update()
        _NBR = ([v.co.copy() for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces])
        bm.free()
    return _NBR

def build_counter(name, round_end=False, deco=False):
    shell, path = counter_shell(round_end, cap=not round_end)
    # the card's outline: the front and the back, a step every 0.34 m, half round the rounded end
    if round_end:
        cpath = round_path(-MOD / 2 + COUNTER[10][0], MOD / 2, 8, 3)
    else:
        cpath = side_path(-MOD / 2, MOD / 2, 4)
    m = Run(name, cpath, straight_geometry())
    m.add(shell, None, fcol=lambda f, src: (COUNTER_COL[band_of(f, src)], surface(COUNTER_COL[band_of(f, src)])))
    counter_stile(m, MOD / 2 - 0.04)
    if deco:
        # level 3: a cherry badge on the front, a chrome bell and a jar for tips on the top (clear of the registers
        # either side: the game stands one on each of the module's ends' neighbours)
        m.add(plate((0.0, -0.412, 0.27), 0.18, 0.18, rc=0.09, k=1, bump=0.014), 'cherry', ID_GLOSS)
        bell = [(0.058, 0.0), (0.06, 0.014), (0.045, 0.04), (0.02, 0.07), (0.022, 0.085), (0.0, 0.092)]
        m.add(mv(lathe(bell, 6, cap0=False, cap1=False), (0.36, -0.2, CT)), None,
              fcol=lambda f, src: ('ink', ID_CLAY) if band_of(f, src) == 0 else ('chrome', ID_CHROME))
        jar(m, (0.12, -0.17, CT), 0.055, 0.13, 'mustard', 'cherry', segs=6)
    m.extras = dict(top=CT, run=[-MOD / 2, MOD / 2], faces='+Z guests')
    m.ao.update(dist=0.4)
    m.shadow.update(margin=0.2, gain=1.4, dist=0.8)
    return m

def build_cash_counter():
    return build_counter('cash_counter')

def build_cash_counter_3():
    return build_counter('cash_counter_3', deco=True)

def build_cash_counter_end():
    return build_counter('cash_counter_end', round_end=True)

# ----------------------------------------------------------------------------------------------
# the register: a mint body whose back slopes down to the keys (the cashier's side, +y), a cream drawer under it,
# a chrome crest on top with the amount (lamp glass: it glows) to the guest (-y), a crank on its side
# ----------------------------------------------------------------------------------------------
def build_register():
    m = Model('register', mount='table')
    m.add(soft_box((0, 0, 0), 0.2, 0.19, 0.085, 0.02, rc=0.04, k=1, n=1), 'cream_lt', ID_GLOSS)           # drawer
    body = soft_box((0, 0, 0), 0.175, 0.1, 0.34, 0.025, rc=(0.03, 0.15, 0.04, 0.03), k=1, n=1, M=SIDE)
    m.add(mv(body, (-0.17, 0.0, 0.18)), 'mint', ID_GLOSS)
    m.add(standing(soft_box((0, 0, 0), 0.12, 0.055, 0.045, 0.015, rc=(0.02, 0.05, 0.05, 0.02), k=1, n=1), (0, -0.07, 0.315)),
          'chrome', ID_CHROME)                                                                              # the crest
    m.add(plate((0, -0.116, 0.325), 0.15, 0.055, rc=0.02, k=1, bump=0.006), 'mustard', ID_LAMP)          # the amount
    m.add(blob((-0.19, 0.03, 0.2), 0.034, 1), 'cherry', ID_GLOSS, crease=None)                           # the crank's knob
    m.extras = dict(on='counter', faces='+Z guest')
    m.ao.update(dist=0.15)
    m.shadow.update(margin=0.07, dist=0.4, gain=1.8, near=0.04, spokes=6)
    m.centre = False
    return m

def bottle(m, c, body, tip):
    """a squeeze bottle (ketchup, mustard): a body, a pointed cap."""
    prof = [(0.04, 0.0), (0.044, 0.014), (0.044, 0.1), (0.03, 0.128), (0.022, 0.138), (0.012, 0.165), (0.0, 0.175)]
    m.add(mv(lathe(prof, 6, cap0=False, cap1=False), c), None,
          fcol=lambda f, src: (tip if band_of(f, src) >= 3 else body, ID_GLOSS))

def build_condiments():
    """ketchup and mustard on the counter (the guest's side, +Z, the ketchup)."""
    m = Model('condiments', mount='table')
    bottle(m, (0.0, -0.06, 0.0), 'cherry', 'cherry_dk')
    bottle(m, (0.0, 0.06, 0.0), 'mustard', 'wood_lt')
    m.extras = dict(on='counter')
    m.ao.update(dist=0.12)
    m.shadow.update(margin=0.05, dist=0.35, gain=1.7, near=0.04, spokes=6)
    m.centre = False
    return m

# ----------------------------------------------------------------------------------------------
# the cake display: a pedestal at counter height (the counter's family: ink kick, mint, chrome, cream, milk top),
# a cake stand on it; the cakes; the glass dome (drawn see-through by the game)
# ----------------------------------------------------------------------------------------------
PEDESTAL = [(-0.09, 0.0), (-0.09, 0.05), (-0.04, 0.09), (-0.04, 0.42), (-0.028, 0.447), (-0.04, 0.474), (-0.04, 0.528),
            (0.0, 0.56), (-0.026, CT)]
PEDESTAL_COL = ['ink', 'mint', 'mint', 'chrome', 'chrome', 'cream', 'chrome', 'chrome']
STAND = [(0.07, 0.0), (0.03, 0.03), (0.026, 0.065), (0.172, 0.072), (0.176, 0.086), (0.0, 0.09)]
PLATE = CT + 0.09

def build_cake_case():
    m = Model('cake_case')
    m.add(rr_lathe(rr_outline(0.33, 0.28, 0.12, 2), PEDESTAL, cap0=False), None,
          fcol=lambda f, src: ('milk', ID_GLOSS) if band_of(f, src) == -2 else
          (PEDESTAL_COL[band_of(f, src)], surface(PEDESTAL_COL[band_of(f, src)])))
    m.add(mv(lathe(STAND, 8, cap0=False, cap1=False), (0, 0, CT)), None,
          fcol=lambda f, src: ('chrome', ID_CHROME) if band_of(f, src) <= 1 else ('milk', ID_GLOSS))
    m.extras = dict(top=CT, plate=round(PLATE, 4), faces='+Z guests')
    m.ao.update(dist=0.35)
    m.shadow.update(margin=0.16, gain=1.6)
    return m

def build_cake(birthday=False):
    """a frosted layer cake with a jam stripe and a cherry on top; the birthday cake has two tiers and two candles
    (their flames are lamp glass)."""
    m = Model('cake_birthday' if birthday else 'cake', mount='table')
    if birthday:
        prof = [(0.13, 0.0), (0.13, 0.04), (0.133, 0.052), (0.13, 0.064), (0.13, 0.084), (0.09, 0.09), (0.088, 0.148),
                (0.0, 0.16)]
        cols = ['cream_lt', 'cherry_lt', 'cherry_lt', 'cream_lt', 'cream_lt', 'cherry_lt', 'cream_lt']
        top = 0.16
        for k in range(2):
            x, y = 0.035 * (2 * k - 1), 0.012 * (1 - 2 * k)
            m.add(rod([(x, y, top - 0.005), (x, y, top + 0.065)], 0.02, 5, ends=0.0, cap0=False), 'milk', ID_GLOSS)
            m.add(blob((x, y, top + 0.088), 0.022, 1, (1, 1, 1.35)), 'mustard', ID_LAMP, crease=None)
    else:
        prof = [(0.128, 0.0), (0.128, 0.045), (0.131, 0.058), (0.128, 0.07), (0.128, 0.1), (0.114, 0.11), (0.0, 0.113)]
        cols = ['cream_lt', 'cherry_lt', 'cherry_lt', 'cream_lt', 'cherry_lt', 'milk']
        top = 0.113
        m.add(blob((0.0, 0.0, top + 0.024), 0.03, 1), 'cherry', ID_GLOSS, crease=None)
    m.add(lathe(prof, 8, cap0=False, cap1=False), None, fcol=lambda f, src: (cols[band_of(f, src)], ID_GLOSS))
    m.extras = dict(on='cake_case plate')
    m.ao.update(dist=0.1)
    m.shadow.update(margin=0.05, dist=0.3, gain=1.6, near=0.03, spokes=6)
    m.centre = False
    return m

def build_cake_plain():
    return build_cake(False)

def build_cake_birthday():
    return build_cake(True)

def build_cake_dome():
    """the glass over the cake: a bell with a knob, open below (it stands on the cake stand's plate)."""
    m = Model('cake_dome', mount='table', card=False)
    prof = [(0.17, 0.0), (0.166, 0.14), (0.145, 0.235), (0.1, 0.3), (0.035, 0.33), (0.036, 0.355), (0.0, 0.372)]
    m.add(lathe(prof, 10, cap0=False, cap1=False), 'chrome_lt', ID_GLASS)
    m.extras = dict(on='cake_case plate', glass=True)
    m.ao.update(dist=0.1)
    m.centre = False
    return m

# ----------------------------------------------------------------------------------------------
# the queue's stanchions
# ----------------------------------------------------------------------------------------------
def build_queue_post(tier=1):
    """1: a chrome post on a round ink foot; 3: a domed chrome foot ringed in cherry, a cherry knob on top."""
    m = Model('queue_post_3' if tier == 3 else 'queue_post')
    if tier == 3:
        prof = [(0.125, 0.0), (0.128, 0.02), (0.07, 0.05), (0.034, 0.075), (0.034, 0.85), (0.0, 0.862)]
        m.add(lathe(prof, 6, cap0=False, cap1=False), None,
              fcol=lambda f, src: ('cherry', ID_GLOSS) if band_of(f, src) == 0 else ('chrome', ID_CHROME))
        m.add(blob((0, 0, 0.9), 0.058, 1), 'cherry', ID_GLOSS, crease=None)
    else:
        prof = [(0.115, 0.0), (0.118, 0.016), (0.06, 0.046), (0.032, 0.066), (0.032, 0.86), (0.048, 0.88), (0.0, 0.92)]
        m.add(lathe(prof, 6, cap0=False, cap1=False), None,
              fcol=lambda f, src: ('ink', ID_CLAY) if band_of(f, src) <= 1 else ('chrome', ID_CHROME))
    m.extras = dict(tier=tier)
    m.ao.update(dist=0.25)
    m.shadow.update(margin=0.1, dist=0.6, gain=1.6, spokes=5)
    return m

def build_queue_post_1():
    return build_queue_post(1)

def build_queue_post_3():
    return build_queue_post(3)

# ----------------------------------------------------------------------------------------------
# the entrance: the booth bench for two waiting guests (its back to a wall, +y; the sitters face -y, 0.4 m either side
# of the middle, their spots 0.05 m behind it)
# ----------------------------------------------------------------------------------------------
BENCH_HW, BENCH_HD = 0.75, 0.42

def build_bench(cushions=False):
    """a wooden booth bench: an ink kick, a wooden body, back panel and rounded arms, a mint vinyl seat cushion and
    a cream vinyl back cushion per sitter, a chrome rail along the back's top; level 3: buttoned backs and a cherry
    velvet cushion between the two sitters.  (The cushions' backs, against the panel, are left open.)"""
    m = Model('bench_cushions' if cushions else 'bench')
    hw, hd = BENCH_HW, BENCH_HD
    m.add(soft_box((0, 0.02, 0), hw - 0.07, hd - 0.06, 0.06, 0.02, rc=0.05, k=1, n=1), 'ink', ID_CLAY)          # kick
    m.add(soft_box((0, 0.0, 0.05), hw - 0.04, hd - 0.01, 0.125, 0.03, rc=0.05, k=1, n=1), 'wood', ID_CLAY)      # body
    m.add(soft_box((0, hd - 0.06, 0.05), hw - 0.04, 0.06, 0.88, 0.03, rc=0.05, k=1, n=1), 'wood', ID_CLAY)     # back panel
    for sx in (-1, 1):   # the arms: rounded wooden ends, the front's top rounded off
        arm = soft_box((0, 0, 0), hd, 0.3, 0.07, 0.03, rc=(0.06, 0.06, 0.22, 0.09), k=2, n=1, M=SIDE)
        m.add(mv(arm, (sx * (hw - 0.035) - 0.035, 0.0, 0.3)), 'wood', ID_CLAY)
    yb = hd - 0.085      # the back cushions' back face
    front = lambda z: yb - 0.0995 + (z - 0.6) * 0.0998     # (their front face at height z: 0.1 thick, leaning 0.1)
    for sx in (-1, 1):   # a seat and a back each
        x = sx * 0.34
        prof, _ = pillow(0.1, 0.035, 0.17, 1)
        m.add(mv(rr_lathe(rr_outline(0.325, 0.29, 0.08, 2), prof, cap0=False), (x, -0.08, 0)), 'mint', ID_GLOSS)
        bk = rr_lathe(rr_outline(0.31, 0.27, (0.05, 0.12, 0.12, 0.05), 2), pillow(0.1, 0.035, 0.0, 1)[0], cap0=False)
        m.add(standing(bk, (x, yb, 0.6), 0.1), 'cream_lt', ID_GLOSS)
        if cushions:
            m.add(blob((x, front(0.64) + 0.004, 0.64), 0.026, 1, (1, 0.55, 1)), 'cherry', ID_GLOSS, crease=None)
    m.add(rod([(-hw + 0.06, hd - 0.12, 0.905), (hw - 0.06, hd - 0.12, 0.905)], 0.03, 6, ends=0.0), 'chrome', ID_CHROME)
    if cushions:   # a plump cherry cushion between the sitters, leaning on the backs
        c = rr_lathe(rr_outline(0.15, 0.14, 0.08, 2), pillow(0.11, 0.05, 0.0, 1)[0], cap0=False)
        m.add(standing(c, (0.0, front(0.42) + 0.01, 0.41), 0.35), 'cherry', ID_CLOTH)
    m.extras = dict(seat_top=SEAT, seats=[[-0.4, SEAT, -0.05], [0.4, SEAT, -0.05]], faces='+Z', tier=3 if cushions else 1)
    m.ao.update(dist=0.35)
    m.shadow.update(margin=0.18, gain=1.6, spokes=12)
    return m

def build_bench_plain():
    return build_bench(False)

def build_bench_cushions():
    return build_bench(True)

# ----------------------------------------------------------------------------------------------
# the host's podium (its front, -y, to the street; the host stands behind it), the rug, the menus
# ----------------------------------------------------------------------------------------------
def build_host_stand(tier=1):
    """a cream podium on an ink kick, a mint front panel, a chrome band under a wooden top, the reservations book
    open on it; level 3: a cherry badge on the front, a reading lamp (lamp glass) and a bell."""
    m = Model('host_stand_3' if tier == 3 else 'host_stand')
    hw, hd = 0.35, 0.23
    m.add(soft_box((0, 0, 0), hw - 0.05, hd - 0.05, 0.06, 0.02, rc=0.05, k=1, n=1), 'ink', ID_CLAY)
    m.add(soft_box((0, 0, 0.05), hw, hd, 0.7, 0.035, rc=0.09, k=2, n=1), 'cream', ID_GLOSS)
    panel(m, 0, -hd, 0.4, 0.52, 0.48, 'mint', t=0.022, re=0.01, rc=0.05)
    m.add(rr_lathe(rr_outline(hw, hd, 0.09, 2), [(-0.004, 0.66), (0.012, 0.672), (0.012, 0.7), (-0.004, 0.712)], cap0=False,
                   cap1=False), 'chrome', ID_CHROME)
    m.add(soft_box((0, 0.0, 0.75), hw + 0.05, hd + 0.05, 0.1, 0.035, rc=0.1, k=2, n=1), 'wood', ID_CLAY)          # top 0.85
    zt = 0.85
    m.add(soft_box((0.02, 0.02, zt), 0.2, 0.15, 0.018, 0.008, rc=0.02, k=1, n=1), 'cherry', ID_GLOSS)              # the book
    pg = rr_lathe(rr_outline(0.19, 0.14, 0.02, 1), [(0.0, 0.0), (0.0, 0.012), (-0.03, 0.02)], apex1=0.024, cap0=False)
    for v in pg.verts:      # (open: the pages dip to the spine)
        v.co.z -= 0.012 * (1.0 - abs(v.co.x) / 0.19) if v.co.z > 0.005 else 0.0
    m.add(mv(pg, (0.02, 0.02, zt + 0.014)), 'milk', ID_CLAY)
    if tier == 3:
        m.add(plate((0.0, -hd - 0.023, 0.4), 0.16, 0.16, rc=0.08, k=2, bump=0.014), 'cherry', ID_GLOSS)
        m.add(rod([(-0.27, 0.12, zt), (-0.27, 0.12, zt + 0.26), (-0.27, 0.0, zt + 0.3)], 0.022, 6, ends=0.0, tip=0.0),
              'chrome', ID_CHROME)
        m.add(mv(lathe([(0.06, 0.0), (0.075, 0.03), (0.04, 0.075), (0.02, 0.085), (0.0, 0.088)], 8, cap0=False, cap1=False),
                 (-0.27, -0.04, zt + 0.22)), 'mustard', ID_LAMP)
        m.add(mv(lathe([(0.052, 0.0), (0.054, 0.014), (0.045, 0.03), (0.03, 0.052), (0.0, 0.06)], 8, cap0=False,
                       cap1=False), (0.27, -0.1, zt)), None,
              fcol=lambda f, src: ('ink', ID_CLAY) if band_of(f, src) == 0 else ('chrome', ID_CHROME))
    m.extras = dict(top=zt, tier=tier, faces='+Z street')
    m.ao.update(dist=0.35)
    m.shadow.update(margin=0.16, gain=1.6)
    return m

def build_host_stand_1():
    return build_host_stand(1)

def build_host_stand_3():
    return build_host_stand(3)

def flat_bands(hw, hd, rc, bands, k=2):
    """a flat rounded rectangle in bands from its edge in: [(inset, z, colour)] (each band runs from the previous
    ring to this one; the innermost ring is closed by a flat face in the last colour).  Faces carry the colour."""
    bm = bmesh.new()
    cl = bm.faces.layers.string.new('col')
    rings = []
    for d, z, _ in bands:
        ol = rr_outline(hw - d, hd - d, max(0.03, rc - d), k)
        rings.append([bm.verts.new(V((p.x, p.y, z))) for p, _ in ol])
    n = len(rings[0])
    for j in range(1, len(rings)):
        assert len(rings[j]) == n
        for i in range(n):
            i1 = (i + 1) % n
            bm.faces.new((rings[j - 1][i], rings[j - 1][i1], rings[j][i1], rings[j][i]))[cl] = bands[j][2].encode()
    bm.faces.new(rings[-1])[cl] = bands[-1][2].encode()
    return bm

def by_col(f, src):
    c = f[src.faces.layers.string.get('col')].decode()
    return c, surface(c)

RUG_W, RUG_D, RUG_T = 1.3, 1.8, 0.007      # half sizes (2.6 x 3.6 m: today's rug) and the thickness

def build_rug(stripes=False):
    """the waiting area's rug: a cream border with a cherry line, a mint field (plain: a cream line round a lighter
    middle; striped (level 2): cream stripes across it)."""
    m = Model('rug_stripes' if stripes else 'rug', card=False)
    t = RUG_T
    bands = [(0.0, 0.0, 'cream_dk'), (0.0, t * 0.6, 'cream_dk'), (0.008, t, 'cream_lt'), (0.15, t, 'cream_lt'),
             (0.18, t, 'cherry'), (0.5 if not stripes else 0.18, t, 'mint')]
    if not stripes:
        bands += [(0.53, t, 'cream_lt'), (0.56, t, 'mint_lt')]
    m.add(flat_bands(RUG_W, RUG_D, 0.16, bands), None, fcol=by_col)
    if stripes:
        for j in range(-3, 4):
            st = rr_lathe(rr_outline(RUG_W - 0.24, 0.06, 0.03, 1), [(0.0, t - 0.001), (-0.006, t + 0.0016)], cap0=False)
            m.add(mv(st, (0, j * 0.45, 0)), 'cream_lt', ID_CLAY)
    else:
        med = rr_lathe(rr_outline(0.32, 0.5, 0.3, 3), [(0.0, t - 0.001), (-0.01, t + 0.0016)], cap0=False)
        m.add(med, 'cream_lt', ID_CLAY)
        m.add(rr_lathe(rr_outline(0.16, 0.3, 0.15, 3), [(0.0, t), (-0.01, t + 0.003)], cap0=False), 'cherry', ID_CLAY)
    m.extras = dict(flat=True, top=t)
    m.ao.update(dist=0.05)
    return m

def build_rug_plain():
    return build_rug(False)

def build_rug_stripes():
    return build_rug(True)

def decal(c, hw, hd, rc, h=0.006, k=1):
    """a flat rounded shape lying on a face (outline in xy at c, a low dome up to h along +z, its underside open):
    a chalk line, a header on a board built flat, before it is stood up."""
    return mv(rr_lathe(rr_outline(hw, hd, rc, k), [(0.0, 0.0), (-min(hw, hd) * 0.3, h * 0.7)], apex1=h, cap0=False), c)

def build_menu_stand():
    """the A-frame chalk board by the door: two wooden boards leaning together, the front one an ink board with a
    cherry header and chalk lines."""
    m = Model('menu_stand')
    tilt, zc = 0.2, 0.405     # (the boards' feet on the floor)
    for s in (-1, 1):
        yaw = 0.0 if s < 0 else PI
        m.add(standing(soft_box((0, 0, 0), 0.24, 0.42, 0.035, 0.014, rc=(0.04, 0.1, 0.1, 0.04), k=1, n=1),
                       (0, s * 0.07, zc), tilt, yaw), 'wood', ID_CLAY)
    lay = lambda bm: standing(bm, (0, -0.07, zc), tilt)
    m.add(lay(decal((0, -0.02, 0.034), 0.19, 0.3, 0.03, 0.008)), 'ink', ID_CLAY)
    m.add(lay(decal((0, 0.215, 0.041), 0.15, 0.04, 0.02)), 'cherry', ID_CLAY)
    for i, w in enumerate((0.13, 0.1, 0.13)):
        m.add(lay(decal((-(0.13 - w) * 0.5, 0.08 - i * 0.12, 0.041), w, 0.017, 0.012)), 'cream_lt', ID_CLAY)
    m.extras = dict(faces='+Z')
    m.ao.update(dist=0.2)
    m.shadow.update(margin=0.12, gain=1.6, spokes=8)
    return m

def build_menu_board():
    """the menu on the wall: a wooden frame, an ink board, a cherry header and chalk lines."""
    m = Model('menu_board', mount='wall', card=False)
    w, h = 0.72, 0.5
    fr = rr_lathe(rr_outline(w / 2, h / 2, 0.04, 1), [(-0.004, 0.0), (0.0, 0.03), (-0.03, 0.05), (-0.055, 0.035)],
                  cap0=False, cap1=False)
    m.add(standing(fr, (0, 0, 0)), 'wood', ID_CLAY)
    m.add(standing(rr_lathe(rr_outline(w / 2 - 0.05, h / 2 - 0.05, 0.02, 1), [(0.0, 0.0), (0.0, 0.02)], cap0=False),
                   (0, 0, 0)), 'ink', ID_CLAY)
    y = -0.02
    m.add(plate((0.0, y - 0.004, h / 2 - 0.105), w - 0.2, 0.07, rc=0.02, k=1), 'cherry', ID_CLAY)
    for i, (dx, ww) in enumerate(((-0.05, 0.36), (0.0, 0.46), (-0.07, 0.32))):
        m.add(plate((dx, y - 0.004, 0.035 - i * 0.075), ww, 0.035, rc=0.012, k=1), 'cream_lt', ID_CLAY)
    m.extras = dict(size=[w, h], on='wall')
    m.ao.update(dist=0.08)
    m.centre = False
    return m

# ----------------------------------------------------------------------------------------------
# flowering plants, one blossom colour each (the five of today's entrance; the palette has no purple: mint_lt)
# ----------------------------------------------------------------------------------------------
FLOWERS = {'pink': 'cherry_lt', 'yellow': 'mustard', 'white': 'milk', 'red': 'cherry', 'blue': 'mint_lt'}

def small_pot(m, h, r, body, rim, segs=8):
    """the dining kit's pot (diner.pot) in fewer rings: a glazed body, a rolled rim, the soil."""
    prof = [(r * 0.76, 0.0), (r * 0.9, h * 0.5), (r * 0.98, h - 0.045), (r * 1.1, h - 0.012), (r * 0.95, h), (r * 0.9, h - 0.02),
            (0.0, h - 0.024)]
    m.add(lathe(prof, segs, cap0=False, cap1=False), None,
          fcol=lambda f, src: ('wood_dk', ID_CLAY) if band_of(f, src) >= 5 else ((rim if band_of(f, src) >= 2 else body), ID_GLOSS))

def build_plant_flowers(colour):
    m = Model(f'plant_flowers_{colour}')
    small_pot(m, 0.34, 0.175, 'cream', 'mint')
    blobs = [((0.0, 0.0, 0.58), 0.21, (1.05, 1.05, 0.95)), ((0.12, -0.05, 0.47), 0.13, (1, 1, 0.9)),
             ((-0.11, -0.06, 0.48), 0.13, (1, 1, 0.9)), ((0.0, 0.12, 0.47), 0.13, (1, 1, 0.9))]
    bush(m, blobs, 'leaf', seed=11)
    rnd = random.Random(7)
    col = FLOWERS[colour]
    for i in range(7):
        a = 2 * PI * i / 6 + rnd.uniform(-0.2, 0.2)
        e = rnd.uniform(0.2, 0.9) if i < 6 else 1.5
        d = V((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        p = V((0, 0, 0.56)) + V((d.x * 0.215, d.y * 0.215, d.z * 0.2))
        m.add(blob(p, 0.045, 1, (1, 1, 0.8)), col, ID_GLOSS if col != 'milk' else ID_CLAY, crease=None)
    m.extras = dict(flowers=colour)
    m.ao.update(dist=0.25)
    m.shadow.update(margin=0.15, gain=1.6)
    return m

# ----------------------------------------------------------------------------------------------
# build + export
# ----------------------------------------------------------------------------------------------
BUILDERS = dict(
    bench=build_bench_plain, bench_cushions=build_bench_cushions,
    host_stand=build_host_stand_1, host_stand_3=build_host_stand_3,
    rug=build_rug_plain, rug_stripes=build_rug_stripes, menu_stand=build_menu_stand, menu_board=build_menu_board,
    **{f'plant_flowers_{c}': (lambda c=c: build_plant_flowers(c)) for c in FLOWERS},
    cash_counter=build_cash_counter, cash_counter_3=build_cash_counter_3, cash_counter_end=build_cash_counter_end,
    register=build_register, condiments=build_condiments, cake_case=build_cake_case, cake=build_cake_plain, cake_birthday=build_cake_birthday,
    cake_dome=build_cake_dome, queue_post=build_queue_post_1, queue_post_3=build_queue_post_3,
)
BUDGET = dict(bench=900, bench_cushions=1100, host_stand=600, host_stand_3=900, rug=300, rug_stripes=400,
              menu_stand=500, menu_board=400, **{f'plant_flowers_{c}': 600 for c in FLOWERS},
              cash_counter=250, cash_counter_3=450, cash_counter_end=400, register=300, condiments=200, cake_case=350, cake=250,
              cake_birthday=350, cake_dome=250, queue_post=150, queue_post_3=200)

if __name__ == '__main__':
    export_kit(BUILDERS, BUDGET, OUT, 'tools/blender/front.py', ONLY, BLEND, REPORT)
