"""Ferdi's toy diner - the food kit: every dish on the menu plated, the dirty plate, the delivery bag, the food on the
kitchen's stations and the dish signs over them (Blender 5.3, headless, fully procedural).

    blender -b --factory-startup -P tools/blender/food.py -- [--out assets/models/meals.glb]
            [--only dish_burger,bag] [--blend /tmp/meals.blend] [--nodraco] [--report stats.json]

Builds the food of the "toy diner" look of Ferdi's (idle4.html?look=toy, design/ferdis-toy-look.md) and exports ONE
Draco GLB, at the sizes and places of today's food (world.js plated, the stations, syncPass, syncDirty, syncBags, carry),
so nothing in the game moves.  Chunky toy food in big simple shapes and strong colours: each dish has to read as itself
where a plate is a few pixels wide.  The food has its own small palette (FOOD, below) next to the locked one.
Shares the modelling, occlusion, card and export code of tools/blender/diner.py and the small helpers of kitchen.py and
rooms.py (imported, not copied): the kit contract is the same (design doc, "Kit models"; COLOR_0 rgb palette + a
occlusion, the surface id in uv.x, a `toy_shadow` card as the second primitive, glTF front +Z).
The models:
  * `dish_<id>` for every dish on the menu (burger, hotdog, doner, pizza, noodle, fish, sushi, icecream): the dish on
    its plate (or tray, bowl, basket, board, coupe), standing on a table top (origin at the middle of its foot, a card).
    Within 0.31 m along x (the waiter's mittens are 0.316 m apart; plates sit 0.24 m out from a table's middle, and
    0.35 m apart on the pass) and along z, as low as it can be (it is carried under the chin).  Extras `carry`: where
    the dish's origin goes from the people's hold point (people.glb rig extras `hold`) when it is carried, in glTF axes:
    a little lower and further out, so it clears the carrier's belly and chin.
  * `dish_dirty`: the plate left on a table with crumbs, a smear of ketchup, a napkin and a soda cup.
  * `bag`: the delivery bag (kraft paper, Ferdi's cherry band and badge), on the bay's counter and carried; extras `carry`.
  * `prep_<id>`: what stands on the dish's station while it cooks (patties on the griddle, sausages on the rollers, a
    raw pizza on the peel, noodles in the wok, fries and fish by the fryer, a roll on the sushi board, cones on the
    ice-cream shelf): origin at the station's own (kitchen.glb `station_<id>`), placed with it unturned, no card (the
    station's card is under it); its occlusion is baked against the station.
  * `dish_sign`: the enamel sign on its post that stands at the station's `post` foot: a cherry disc on a chrome post,
    turned to the camera (45 degrees about y) and leaning back a little; its cream face carries the dish's picture (the
    game lays a disc with the picture over it).  Extras `face` (the face's middle over the origin, glTF), `face_r`,
    `face_yaw`, `face_tilt` (the turn of a +z-facing disc onto the face: Euler 'YXZ' (-tilt, yaw, 0)).
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from props import lathe, mv, xf, rotx, rotz, roty, band_of, seg_of  # noqa: E402
import diner as _dn  # noqa: E402
from diner import Model, standing, rr_lathe, pillow, export_kit, ID_CLAY, ID_GLOSS, ID_CHROME  # noqa: E402
import kitchen as _kt  # noqa: E402
from rooms import stroke, box_faces  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
OUT = os.path.abspath(_arg('--out', os.path.join(ROOT, 'assets', 'models', 'meals.glb')))
ONLY = [s for s in (_arg('--only', '') or '').split(',') if s]
BLEND = _arg('--blend')
REPORT = _arg('--report')
FINE = int(_arg('--fine', '1'))   # (the dish pictures: every round part FINE times as many sides, for a smooth large render)

V = Vector
PI = math.pi

# The food's colours (design doc, "The food as built"): what the locked palette lacks to make food look like food, in
# the toy look's soft saturated tone; one value each (the shader does the light and the shade).  The food also takes
# the locked palette's: cherry and cherry_lt (ketchup, sauce, tomato, pepperoni cherry_dk), mustard (cheese, mustard,
# yolk, lemon), leaf (basil, nori sheet's edge), milk and cream (plates, rice, egg white, vanilla, cream), the wood
# family (doner meat, boards, chopsticks, chocolate wood_dk), ink (nori), mint (the noodle bowl, a mint scoop), chrome
# (trays, the coupe).  The kit check allows these in this kit only.
FOOD = {
    'bun': '#e0974c',      # a toasted bun, the pizza's crust, the cone, the broth
    'bun_lt': '#f3c98b',   # crumb, tortilla, raw dough, the wafer
    'patty': '#6b3b29',    # a grilled patty
    'lettuce': '#86c447',  # lettuce, scallions, wasabi
    'sausage': '#c55a3b',  # the hot dog's sausage
    'fries': '#f6cd5c',    # fries, the lemon
    'batter': '#e9a94a',   # the fish's golden batter
    'noodle': '#f2d98f',   # noodles
    'salmon': '#f58a63',   # salmon
    'berry': '#f39cb4',    # a strawberry scoop, pickled ginger
    'kraft': '#c9985f',    # paper: the delivery bag, the wrap's sleeve
}
_dn.PAL.update(FOOD)

# ----------------------------------------------------------------------------------------------
# shapes (Blender axes: front -Y, up +Z; the camera sees +x and -y)
# ----------------------------------------------------------------------------------------------
# (diner.py's, with FINE times the sides: the game's kit is built with FINE 1, the pictures with more)
def rr_outline(hw, hd, rc, k=3):
    return _dn.rr_outline(hw, hd, rc, k * FINE)

def soft_box(c, hw, hd, h, re, rc=None, k=3, n=2, **kw):
    return _dn.soft_box(c, hw, hd, h, re, rc, k * FINE, n, **kw)

def rod(pts, r, segs=6, **kw):
    return _dn.rod(pts, r, segs * FINE, **kw)

def blob(c, r, sub=2, s=(1, 1, 1), lump=0.0, seed=0):
    return _dn.blob(c, r, sub + (FINE > 1), s, lump, seed)

def nub(c, r, s=(1, 1, 1)):
    return blob(c, r, 1, s)

def turn(bm, yaw=0.0, tilt=0.0, roll=0.0):
    """turn a shape built round its own origin: roll about y, tilt about x, then yaw about z."""
    if roll:
        xf(bm, roty(roll))
    if tilt:
        xf(bm, rotx(tilt))
    if yaw:
        xf(bm, rotz(yaw))
    return bm

def lath(prof, segs, c=(0, 0, 0), s=(1, 1, 1), cap0=False, cap1=False, phase=None, yaw=0.0):
    """a lathe (props.lathe: 'band' per profile segment, 'seg' per sector) scaled by s, turned by yaw, moved to c."""
    bm = lathe(prof, segs * FINE, phase=None if phase is None else phase / FINE, cap0=cap0, cap1=cap1)
    if s != (1, 1, 1):
        for v in bm.verts:
            v.co = V((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    if yaw:
        xf(bm, rotz(yaw))
    return mv(bm, c)

def lumpy(bm, k, seed, c=(0, 0, 0)):
    """push each vertex in or out a little (a mound of noodles, batter, a crumpled napkin): k of its distance from c."""
    rnd = random.Random(seed)
    c = V(c)
    seen = {}
    for v in bm.verts:
        key = (round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4))
        if key not in seen:
            seen[key] = 1.0 + rnd.uniform(-k, k)
        v.co = c + (v.co - c) * seen[key]
    return bm

def capsule(a, b, r, segs=8, sz=1.0):
    """a rounded rod from a to b (a sausage, a bun half, a fry): soft half-domes at both ends, squashed in z by sz."""
    a, b = V(a), V(b)
    L = (b - a).length
    prof = [(0.0, -r), (0.72 * r, -0.7 * r), (r, 0.0), (r, L), (0.72 * r, L + 0.7 * r), (0.0, L + r)]
    bm = lathe(prof, segs * FINE, cap0=False, cap1=False)
    for v in bm.verts:
        v.co = V((v.co.x, v.co.y * sz, v.co.z))     # (squashed across, before it is laid along a..b)
    d = (b - a).normalized()
    xf(bm, V((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4())
    return mv(bm, a)

def fan(pts, c, z=None):
    """a flat polygon fanned from its middle (a cheese slice, a smear): pts [(x, y, z)], c the middle."""
    bm = bmesh.new()
    mid = bm.verts.new(V(c))
    ring = [bm.verts.new(V(p)) for p in pts]
    for i in range(len(ring)):
        bm.faces.new((mid, ring[i], ring[(i + 1) % len(ring)]))
    return bm

def stick(c, w, L, yaw=0.0, tilt=0.0):
    """a fry: a square stick w thick, L long along x (its top and sides only: it lies on something)."""
    bm = box_faces(-L / 2, L / 2, -w / 2, w / 2, -w / 2, w / 2, ('top', 'front', 'left', 'right', 'back'))
    turn(bm, yaw, tilt)
    return mv(bm, c)

# ---- the plate and the other vessels ---------------------------------------------------------
PLATE_R = 0.15
WELL = 0.019          # the plate's well (where the food stands)

def plate(m, r=PLATE_R, s=(1, 1), col='milk', segs=12, c=(0, 0, 0)):
    """a chunky diner plate: a foot, a thick rolled rim, a shallow well; oval with s.  Returns the well's height."""
    prof = [(0.62 * r, 0.0), (0.9 * r, 0.015), (r, 0.025), (0.95 * r, 0.034), (0.8 * r, 0.031), (0.6 * r, WELL), (0.0, WELL - 0.001)]
    m.add(lath(prof, segs, c, (s[0], s[1], 1)), col, ID_GLOSS)
    return c[2] + WELL

def scoop(m, c, r, col, segs=8, mid=ID_GLOSS, sz=1.0):
    """a round scoop or ball seen from above (kitchen.py's ball with a soft underside)."""
    prof = [(0.7 * r, -0.62 * r * sz), (r, 0.0), (0.72 * r, 0.7 * r * sz), (0.0, r * sz)]
    m.add(lath(prof, segs, c), col, mid)

# ----------------------------------------------------------------------------------------------
# the dishes, plated (mount 'table': origin at the middle of the foot, standing on the table top)
# ----------------------------------------------------------------------------------------------
CARRY = [0.0, -0.11, 0.075]      # (glTF) the dish's origin from the people's hold point, carried: lower, further out

def dish(name, card=True):
    m = Model(name, mount='table', card=card)
    m.ao.update(dist=0.12, gain=2.2)
    m.shadow.update(margin=0.05, dist=0.3, gain=1.5, gamma=0.8, near=0.03, spokes=8)
    m.extras = dict(on='table_top', carry=list(CARRY))
    return m

def build_dish_burger():
    """a tall chunky burger on a plate: a glazed bun, lettuce, a tomato, a drooping cheese slice, a thick patty."""
    m = dish('dish_burger')
    z = plate(m)
    seg = 10
    m.add(lath([(0.074, z - 0.001), (0.082, z + 0.012), (0.08, z + 0.027)], seg), 'bun', ID_CLAY)              # bottom bun
    m.add(lath([(0.083, z + 0.024), (0.091, z + 0.037), (0.086, z + 0.05)], seg), 'patty', ID_CLAY)            # patty
    zc = z + 0.052                                                                                             # cheese
    pts = []
    for k in range(8):
        a = PI / 4 * k + PI / 8
        corner = k % 2 == 0
        rr = 0.112 if corner else 0.08
        pts.append((rr * math.cos(a), rr * math.sin(a), zc - (0.022 if corner else 0.0)))
    m.add(fan(pts, (0, 0, zc + 0.004)), 'mustard', ID_GLOSS)
    # lettuce: a frilled ring, its edge waving up and down
    zl = zc + 0.006
    bm = bmesh.new()
    nk = 8 * FINE
    inner = [bm.verts.new(V((0.06 * math.cos(2 * PI * k / nk), 0.06 * math.sin(2 * PI * k / nk), zl + 0.004))) for k in range(nk)]
    outer = [bm.verts.new(V(((0.1 if k % 2 else 0.093) * math.cos(2 * PI * k / (2 * nk) + 0.1), (0.1 if k % 2 else 0.093) * math.sin(2 * PI * k / (2 * nk) + 0.1),
                             zl + (0.006 if k % 2 else -0.008)))) for k in range(2 * nk)]
    for k in range(nk):
        a, b = inner[k], inner[(k + 1) % nk]
        o0, o1, o2 = outer[2 * k], outer[2 * k + 1], outer[(2 * k + 2) % (2 * nk)]
        bm.faces.new((a, o0, o1))
        bm.faces.new((a, o1, b))
        bm.faces.new((b, o1, o2))
    m.add(bm, 'lettuce', ID_GLOSS, crease=None)
    zt = zl + 0.008
    m.add(lath([(0.08, zt - 0.004), (0.084, zt + 0.006), (0.08, zt + 0.012)], seg), 'cherry_lt', ID_GLOSS)      # tomato
    zb = zt + 0.01                                                                                             # top bun
    m.add(lath([(0.084, zb), (0.091, zb + 0.018), (0.078, zb + 0.045), (0.045, zb + 0.062), (0.0, zb + 0.067)], seg), 'bun', ID_GLOSS)
    return m

def build_dish_hotdog():
    """a hot dog on an oval plate (long along x): a split bun, a glossy sausage poking out, a mustard zigzag."""
    m = dish('dish_hotdog')
    z = plate(m, s=(1.0, 0.7))
    for sy in (-1, 1):            # the bun's two halves
        m.add(capsule((-0.1, sy * 0.022, z + 0.022), (0.1, sy * 0.022, z + 0.022), 0.029, 8, sz=0.85), 'bun', ID_CLAY)
    m.add(capsule((-0.118, 0.0, z + 0.04), (0.118, 0.0, z + 0.04), 0.022, 8), 'sausage', ID_GLOSS)
    zig = [(-0.105 + 0.03 * k, (-1) ** k * 0.012, z + 0.06 + (0.002 if k % 2 else 0.0)) for k in range(8)]
    m.add(rod(zig, 0.0055, 4, ends=0.0), 'mustard', ID_GLOSS)
    return m

def wrap(m, c, yaw, tilt=0.0, L=0.15, r=0.045, sleeve=True):
    """a dürüm: a tortilla roll lying along its length (from c towards yaw), its open end heaped with meat, lettuce and
    tomato, the back half in a kraft paper sleeve with a cherry band."""
    seg = 8
    bm = lath([(0.0, -0.006), (r * 0.8, 0.0), (r, 0.02), (r * 1.03, L), (r * 0.98, L + 0.004)], seg)
    def fc(f, src):
        return 'bun_lt', ID_CLAY
    filling = lumpy(lath([(r * 0.96, L), (r * 0.9, L + 0.02), (r * 0.5, L + 0.038), (0.0, L + 0.042)], seg, phase=0.0), 0.08, 17, (0, 0, L))
    paper = lath([(r * 1.06, 0.0), (r * 1.1, L * 0.5), (r * 1.14, L * 0.56)], seg) if sleeve else None
    band = lath([(r * 1.09, L * 0.3), (r * 1.11, L * 0.42)], seg) if sleeve else None
    M = Matrix.Translation(V(c)) @ rotz(yaw) @ roty(PI / 2 - tilt) @ Matrix.Translation(V((0, 0, 0)))
    for part in (bm, filling, paper, band):
        if part is not None:
            xf(part, M)
    m.add(bm, None, fcol=fc)
    cols = ['wood', 'wood_dk', 'lettuce', 'wood', 'cherry_lt', 'wood_dk', 'wood', 'lettuce']
    m.add(filling, None, fcol=lambda f, src: (cols[(seg_of(f, src) // FINE + 3 * max(0, band_of(f, src))) % 8], ID_CLAY), crease=None)
    if sleeve:
        m.add(paper, 'kraft', ID_CLAY)
        m.add(band, 'cherry', ID_CLAY)

def build_dish_doner():
    """a dürüm (the doner wrap) lying across a plate, its open end to the camera, the back half in a paper sleeve, a heap
    of salad beside it."""
    m = dish('dish_doner')
    z = plate(m)
    r = 0.05
    wrap(m, (-0.09, 0.06, z + r * 0.92), -0.62, L=0.17, r=r)
    # a little salad: lettuce and two tomato wedges, a dollop of yoghurt sauce
    m.add(lumpy(lath([(0.05, z - 0.002), (0.04, z + 0.016), (0.0, z + 0.024)], 7, (0.05, -0.06, 0)), 0.18, 4, (0.05, -0.06, z)),
          'lettuce', ID_CLAY, crease=None)
    for k, (x, y, yaw) in enumerate(((0.065, -0.035, 0.4), (0.03, -0.085, 1.9))):
        bm = lath([(0.0, 0.0), (0.022, 0.006), (0.024, 0.022)], 5, s=(1.0, 0.55, 1.0))
        m.add(mv(turn(bm, yaw, 0.0, PI / 2), (x, y, z + 0.03)), 'cherry_lt', ID_GLOSS)
    m.add(lath([(0.024, z - 0.001), (0.02, z + 0.012), (0.0, z + 0.017)], 6, (-0.04, -0.085, 0)), 'milk', ID_GLOSS)
    return m

def build_dish_pizza():
    """a whole pizza on a round chrome tray: a golden crust, red sauce showing at its edge, melted cheese, pepperoni,
    basil."""
    m = dish('dish_pizza')
    seg = 12
    m.add(lath([(0.118, 0.0), (0.146, 0.008), (0.152, 0.016), (0.146, 0.019), (0.13, 0.013)], seg), 'chrome', ID_CHROME)
    z = 0.012
    prof = [(0.134, z), (0.142, z + 0.012), (0.137, z + 0.025), (0.123, z + 0.027), (0.114, z + 0.02), (0.104, z + 0.019), (0.0, z + 0.019)]
    cols = ['bun', 'bun', 'bun', 'bun', 'cherry', 'mustard']
    m.add(lath(prof, seg), None, fcol=lambda f, src: (cols[min(5, max(0, band_of(f, src)))], ID_CLAY if band_of(f, src) < 3 else ID_GLOSS))
    zt = z + 0.019
    rnd = random.Random(5)
    for k in range(6):          # pepperoni: a ring of five and one in the middle
        a = 2 * PI * k / 5 + 0.3
        rr = 0.07 if k < 5 else 0.0
        x, y = rr * math.cos(a) + rnd.uniform(-0.008, 0.008), rr * math.sin(a) + rnd.uniform(-0.008, 0.008)
        m.add(lath([(0.022, zt - 0.001), (0.021, zt + 0.004), (0.0, zt + 0.006)], 6, (x, y, 0)), 'cherry_dk', ID_GLOSS)
    for x, y, yaw in ((0.035, -0.03, 0.5), (-0.04, 0.045, 2.2)):   # basil leaves
        bm = fan([(0.022, 0, zt + 0.004), (0.006, 0.011, zt + 0.006), (-0.022, 0.0, zt + 0.004), (0.006, -0.011, zt + 0.006)], (0, 0, zt + 0.008))
        m.add(mv(turn(bm, yaw), (x, y, 0)), 'leaf', ID_GLOSS, crease=None)
    return m

def noodles(m, c, r, n, seed=4):
    """wavy strands over a heap of noodles: n loops of a thin tube, each wandering up and down round the middle."""
    rnd = random.Random(seed)
    for k in range(n):
        rr = r * (0.45 + 0.3 * k)
        a0 = rnd.uniform(0, 2 * PI)
        pts = []
        for j in range(10):
            a = a0 + 2 * PI * j / 9
            pts.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a) * 0.9, c[2] + 0.014 * (1.2 - k * 0.6) + 0.006 * math.sin(3 * a + k)))
        m.add(rod(pts, 0.007, 3, ends=0.0, cap0=False, cap1=False), 'noodle', ID_CLAY)

def build_dish_noodle():
    """a bowl of noodles: a mint bowl, a heap of noodles in the broth, half an egg, a sheet of nori standing up at the
    back, scallions, chopsticks across the rim."""
    m = dish('dish_noodle')
    seg = 11
    prof = [(0.062, 0.0), (0.072, 0.012), (0.105, 0.04), (0.124, 0.072), (0.128, 0.084), (0.12, 0.088), (0.112, 0.08)]
    m.add(lath(prof, seg), None, fcol=lambda f, src: ('mint', ID_GLOSS) if band_of(f, src) <= 2 else ('cream_lt', ID_GLOSS))
    zb = 0.074
    m.add(lath([(0.113, zb), (0.0, zb)], seg), 'wood_lt', ID_GLOSS)                                # the broth
    # the noodles: a lumpy heap, scallions on it (a few faces)
    heap = lumpy(lath([(0.098, zb - 0.002), (0.085, zb + 0.016), (0.05, zb + 0.03), (0.0, zb + 0.034)], 8, (0.0, 0.01, 0)), 0.1, 9, (0.0, 0.01, zb))
    m.add(heap, 'noodle', ID_CLAY, crease=None)
    noodles(m, (0.0, 0.01, zb + 0.018), 0.075, 2)
    for x, y in ((-0.05, -0.035), (0.0, 0.055), (0.07, 0.03)):      # scallions
        m.add(lath([(0.0, 0.0), (0.009, 0.002), (0.0, 0.006)], 4, (x, y, zb + 0.03 + 0.004 * (x > 0))), 'lettuce', ID_GLOSS)
    # half a soft egg: white, a yolk
    egg = lath([(0.0, -0.003), (0.03, 0.0), (0.028, 0.012), (0.019, 0.016), (0.0, 0.017)], 7, s=(1.0, 0.8, 1.0))
    m.add(mv(turn(egg, 0.6, 0.35), (0.042, -0.04, zb + 0.022)), None,
          fcol=lambda f, src: ('mustard', ID_GLOSS) if band_of(f, src) >= 3 else ('milk', ID_GLOSS))
    # a sheet of nori standing at the back
    m.add(standing(box_faces(-0.032, 0.032, -0.04, 0.04, 0.0, 0.006, ('top', 'front', 'left', 'right', 'back')), (-0.03, 0.065, zb + 0.035), -0.25, 0.35),
          'ink', ID_CLAY)
    # chopsticks across the rim (lacquered cherry)
    for dy in (-0.012, 0.012):
        m.add(rod([(-0.15, 0.03 + dy, 0.094), (0.15, -0.025 + dy * 0.6, 0.094)], 0.0065, 4, ends=0.0), 'cherry', ID_GLOSS)
    return m

def fillet(m, c, yaw, k, L=0.085, w=0.045):
    """a battered fish fillet lying down: a lumpy golden body (L x w half sizes) and a tail fanned out at its -x end, so
    it reads as a fish, not as a carrot."""
    bm = rr_lathe(rr_outline(L, w, w * 0.95, 1), [(-0.006, 0.0), (0.0, 0.015), (-0.013, 0.03), (-0.028, 0.035)], cap0=False, cap1=True)
    lumpy(bm, 0.07, 40 + k, (0, 0, 0.014))
    t = bmesh.new()
    x0, x1 = -L * 0.82, -L - 0.045
    vs = [t.verts.new(V(p)) for p in ((x0, -0.014, 0.02), (x1, -0.038, 0.008), (x1 + 0.016, 0.0, 0.012), (x1, 0.038, 0.008), (x0, 0.014, 0.02))]
    t.faces.new((vs[0], vs[2], vs[1]))
    t.faces.new((vs[0], vs[4], vs[2]))
    t.faces.new((vs[4], vs[3], vs[2]))
    for part in (bm, t):
        m.add(mv(turn(part, yaw), c), 'batter', ID_CLAY, crease=None)

def build_dish_fish():
    """fish & chips in a cherry diner basket lined with checked paper: two golden battered fillets, a heap of fries, a
    lemon wedge."""
    m = dish('dish_fish')
    hw, hd, h = 0.14, 0.105, 0.052
    prof = [(-0.018, 0.0), (0.0, 0.01), (0.002, h), (-0.004, h + 0.008), (-0.012, h + 0.004), (-0.014, h - 0.014)]
    m.add(rr_lathe(rr_outline(hw, hd, 0.05, 2), prof, cap0=False, cap1=True), 'cherry', ID_GLOSS)
    # the paper: its corners up over the rim at the back, checked cherry and milk
    for sx in (-1, 1):
        bm = bmesh.new()
        q = [[bm.verts.new(V((sx * (0.06 + 0.03 * i + 0.012 * j), 0.05 + 0.028 * j - 0.004 * i, h - 0.02 + 0.026 * j + 0.004 * i))) for i in range(3)]
             for j in range(3)]
        for j in range(2):
            for i in range(2):
                vs = (q[j][i], q[j][i + 1], q[j + 1][i + 1], q[j + 1][i])
                f = bm.faces.new(vs if sx > 0 else tuple(reversed(vs)))
        fl = bm.faces.layers.int.new('band')
        for k, f in enumerate(bm.faces):
            f[fl] = k
        m.add(bm, None, fcol=lambda f, src: ('cherry_lt' if band_of(f, src) in (0, 3) else 'milk', ID_CLAY), crease=None)
    zf = h - 0.016
    # fries: a heap of chunky sticks at the back
    rnd = random.Random(3)
    for k in range(8):
        x = -0.07 + 0.02 * k + rnd.uniform(-0.006, 0.006)
        y = 0.035 + rnd.uniform(-0.02, 0.02)
        z = zf + 0.008 + (0.012 if k % 3 == 1 else 0.0)
        m.add(stick((x, y, z), 0.017, 0.085, PI / 2 + rnd.uniform(-0.5, 0.5), rnd.uniform(-0.25, 0.25)), 'fries', ID_CLAY)
    # two battered fillets lying across the front, their tails out to the sides
    for k, (x, y, yaw) in enumerate(((-0.025, -0.035, 0.25), (0.035, -0.02, PI - 0.3))):
        fillet(m, (x, y, zf + 0.004 + 0.006 * k), yaw, 20 + k, 0.058, 0.03)
    # a lemon wedge
    lem = lath([(0.0, 0.0), (0.02, 0.004), (0.021, 0.018), (0.0, 0.022)], 5, s=(1.0, 0.6, 1.0))
    m.add(mv(turn(lem, 0.4, 0.0, PI / 2), (0.098, -0.06, zf + 0.022)), 'fries', ID_GLOSS)
    return m

def build_dish_sushi():
    """sushi on a wooden geta (long along x): three maki (nori, rice, salmon), two salmon nigiri, wasabi and ginger."""
    m = dish('dish_sushi')
    hw, hd = 0.145, 0.08
    for sx in (-1, 1):            # the two feet under the board
        m.add(box_faces(sx * 0.1 - 0.018, sx * 0.1 + 0.018, -hd + 0.01, hd - 0.01, 0.0, 0.018, ('front', 'left', 'right', 'back')), 'wood', ID_CLAY)
    m.add(soft_box((0, 0, 0.018), hw, hd, 0.022, 0.008, rc=0.02, k=1, n=1), 'cream_dk', ID_CLAY)
    z = 0.04
    seg = 7
    for k in range(3):            # maki across the front
        x = -0.088 + 0.06 * k
        prof = [(0.027, z), (0.027, z + 0.034), (0.02, z + 0.036), (0.009, z + 0.037), (0.0, z + 0.037)]
        cols = ['ink', 'ink', 'milk', 'salmon' if k != 1 else 'lettuce']
        m.add(lath(prof, seg, (x, -0.032, 0)), None, fcol=lambda f, src, cols=cols: (cols[min(3, band_of(f, src))], ID_CLAY if band_of(f, src) < 2 else ID_GLOSS))
    for k in range(2):            # nigiri at the back
        x = -0.06 + 0.075 * k
        rice = lath([(0.025, z), (0.026, z + 0.012), (0.015, z + 0.021), (0.0, z + 0.023)], 6, (x, 0.04, 0), (1.45, 1.0, 1.0))
        m.add(rice, 'milk', ID_CLAY)
        fish = rr_lathe(rr_outline(0.044, 0.025, 0.02, 1), [(0.0, 0.0), (-0.004, 0.009), (-0.014, 0.012)], cap0=False, cap1=True)
        for v in fish.verts:
            v.co.z -= 2.2 * v.co.x * v.co.x      # (draped over the rice)
        m.add(mv(fish, (x, 0.04, z + 0.017)), 'salmon', ID_GLOSS)
    # wasabi and ginger at the right end
    m.add(lumpy(lath([(0.016, z - 0.001), (0.014, z + 0.012), (0.0, z + 0.02)], 6, (0.105, 0.035, 0)), 0.12, 2, (0.105, 0.035, z)), 'lettuce', ID_CLAY, crease=None)
    m.add(lumpy(lath([(0.022, z - 0.001), (0.019, z + 0.01), (0.0, z + 0.016)], 6, (0.108, -0.03, 0)), 0.15, 6, (0.108, -0.03, z)), 'berry', ID_GLOSS, crease=None)
    m.extras['long'] = 'x'
    return m

def build_dish_icecream():
    """a sundae: a chrome coupe on a milk saucer, strawberry, vanilla and chocolate scoops, cream, a cherry, a wafer."""
    m = dish('dish_icecream')
    m.add(lath([(0.06, 0.0), (0.094, 0.01), (0.1, 0.016), (0.09, 0.019), (0.05, 0.012), (0.0, 0.011)], 10), 'milk', ID_GLOSS)
    z = 0.011
    coupe = [(0.042, z - 0.001), (0.04, z + 0.008), (0.016, z + 0.016), (0.012, z + 0.036), (0.03, z + 0.05), (0.06, z + 0.07),
             (0.066, z + 0.077), (0.058, z + 0.077)]
    m.add(lath(coupe, 9), 'chrome', ID_CHROME)
    zs = z + 0.078
    r = 0.036
    scoop(m, (-0.026, 0.012, zs + 0.012), r, 'berry')
    scoop(m, (0.028, 0.006, zs + 0.012), r, 'cream_lt')
    scoop(m, (0.0, -0.002, zs + 0.046), r * 0.95, 'wood_dk')
    zc = zs + 0.046 + r * 0.8
    m.add(lath([(0.026, zc - 0.006), (0.022, zc + 0.01), (0.012, zc + 0.022), (0.0, zc + 0.03)], 8, phase=0.0), 'milk', ID_CLAY)
    m.add(nub((0.004, -0.004, zc + 0.04), 0.014), 'cherry', ID_GLOSS, crease=None)
    m.add(stick((0.05, 0.01, zs + 0.05), 0.012, 0.07, 0.3, -1.1), 'bun_lt', ID_CLAY)
    return m

def build_dish_dirty():
    """the plate left behind: crumbs, a smear of ketchup, a crumpled napkin; a soda cup with a straw beside it."""
    m = dish('dish_dirty')
    z = plate(m)
    m.add(fan([(0.036 * math.cos(a) * (1.25 if k % 2 else 0.8), 0.022 * math.sin(a), z + 0.001) for k, a in enumerate(2 * PI * j / 6 for j in range(6))],
              (0.035, 0.03, z + 0.002)), 'cherry_dk', ID_GLOSS, crease=None)
    m.add(capsule((-0.03, 0.05, z + 0.01), (0.05, 0.06, z + 0.012), 0.013, 5, sz=0.8), 'bun', ID_CLAY)     # a crust
    for k, (x, y, col) in enumerate(((0.06, -0.04, 'bun'), (-0.07, 0.0, 'patty'))):
        m.add(lath([(0.0, -0.002), (0.012, 0.002), (0.008, 0.01), (0.0, 0.012)], 5, (x, y, z)), col, ID_CLAY)
    nap = lumpy(lath([(0.038, -0.002), (0.034, 0.014), (0.015, 0.026), (0.0, 0.028)], 6, (0, 0, 0), (1.2, 0.9, 1.0)), 0.22, 13)
    m.add(mv(nap, (-0.05, -0.045, z)), 'cream_lt', ID_CLAY, crease=None)
    # the soda cup (behind and to the right, as today's), empty: its inside cream, a mint straw
    cx, cy = 0.11, 0.1
    cup = [(0.026, 0.0), (0.031, 0.04), (0.033, 0.065), (0.036, 0.098), (0.03, 0.092), (0.0, 0.09)]
    m.add(lath(cup, 7, (cx, cy, 0)), None,
          fcol=lambda f, src: ('cherry', ID_GLOSS) if band_of(f, src) == 1 else ('cream_dk', ID_CLAY) if band_of(f, src) >= 3 else ('milk', ID_GLOSS))
    m.add(rod([(cx - 0.008, cy + 0.004, 0.08), (cx + 0.012, cy - 0.006, 0.14)], 0.0055, 4, ends=0.0), 'mint', ID_GLOSS)
    m.extras.pop('carry')
    return m

# ----------------------------------------------------------------------------------------------
# the delivery bag (on the bay's counter and in a courier's hands; a motor's box takes it)
# ----------------------------------------------------------------------------------------------
def build_bag():
    """a kraft paper bag, its top rolled down, Ferdi's cherry band round it and a cream badge with a cherry F on its
    front."""
    m = Model('bag', mount='table')
    hw, hd, h = 0.115, 0.07, 0.15
    prof = [(-0.008, 0.0), (0.0, 0.01), (0.0, 0.06), (0.0, 0.1), (0.0, h - 0.012), (-0.01, h)]
    m.add(rr_lathe(rr_outline(hw, hd, 0.025, 2), prof, cap0=False, cap1=True), None,
          fcol=lambda f, src: ('cherry', ID_CLAY) if band_of(f, src) == 2 else ('kraft', ID_CLAY))
    # the top folded over towards the front: a flap from the back edge, a crease along it
    flap = soft_box((0, 0, 0), hw - 0.004, 0.05, 0.014, 0.006, rc=0.012, k=1, n=1)
    m.add(mv(turn(flap, 0.0, -0.35), (0.0, -0.012, h - 0.006)), 'kraft', ID_CLAY)
    # the badge on the front, over the band: cream, a cherry F
    yb = -hd - 0.003
    bm = lath([(0.034, 0.0), (0.032, 0.004), (0.0, 0.005)], 10)
    m.add(mv(xf(bm, rotx(PI / 2)), (0.0, yb + 0.001, 0.08)), 'cream_lt', ID_GLOSS)
    for a, b in (((-0.008, -0.018), (-0.008, 0.017)), ((-0.008, 0.017), (0.012, 0.017)), ((-0.008, 0.0), (0.008, 0.0))):
        s = stroke(a, b, 0.0085, 0.004)
        m.add(mv(xf(s, rotx(PI / 2)), (0.0, yb - 0.004, 0.08)), 'cherry', ID_GLOSS)
    m.extras = dict(on='counter top', carry=[0.0, -0.09, 0.06])
    m.ao.update(dist=0.12, gain=2.2)
    m.shadow.update(margin=0.05, dist=0.3, gain=1.6, near=0.03, spokes=8)
    return m

# ----------------------------------------------------------------------------------------------
# what stands on the stations (origin: the station's; occlusion baked against the station from kitchen.py)
# ----------------------------------------------------------------------------------------------
class Prep(Model):
    """a model at a station's origin, with no card: its occlusion sees the station (kitchen.py's builder) too."""
    def __init__(self, name, station):
        super().__init__(name, mount='floor', card=False)
        self.centre = False
        self.station = station
        self.ao.update(dist=0.12, gain=2.2)

    def finish(self, col):
        st = getattr(_kt, f'build_{self.station}')().bm
        st.verts.index_update()
        svs = [v.co.copy() for v in st.verts]
        sps = [[v.index for v in f.verts] for f in st.faces]
        orig = _dn._occluder
        def occluder(bm, plane):
            bm.verts.index_update()
            vs = [v.co.copy() for v in bm.verts]
            ps = [[v.index for v in f.verts] for f in bm.faces]
            n = len(vs)
            return BVHTree.FromPolygons(vs + svs, ps + [[i + n for i in p] for p in sps], epsilon=0.0)
        _dn._occluder = occluder
        try:
            return super().finish(col)
        finally:
            _dn._occluder = orig
            st.free()

CT = _kt.CT        # the stations' steel tops (0.63)

def patty(m, c, r=0.072, cheese=False):
    x, y, z = c
    m.add(lath([(r, z - 0.001), (r + 0.004, z + 0.011), (r - 0.002, z + 0.022), (0.0, z + 0.024)], 8, (x, y, 0)), 'patty', ID_CLAY)
    if cheese:
        pts = [((0.092 if k % 2 == 0 else 0.07) * math.cos(PI / 4 * k + PI / 8), (0.092 if k % 2 == 0 else 0.07) * math.sin(PI / 4 * k + PI / 8),
                z + 0.03 - (0.018 if k % 2 == 0 else 0.0)) for k in range(8)]
        m.add(mv(fan(pts, (0, 0, z + 0.033)), (x, y, 0)), 'mustard', ID_GLOSS)

def build_prep_burger():
    """the grill: three patties on the griddle (one with its cheese melting), a bun's two halves toasting."""
    m = Prep('prep_burger', 'station_burger')
    T = 0.702                     # the griddle's top (station_burger extras `top`)
    patty(m, (0.27, -0.2, T))
    patty(m, (0.27, 0.15, T), cheese=True)
    patty(m, (0.0, 0.17, T))
    m.add(lath([(0.08, T - 0.001), (0.084, T + 0.014), (0.07, T + 0.036), (0.04, T + 0.048), (0.0, T + 0.051)], 9, (0.0, -0.2, 0)), 'bun', ID_GLOSS)
    m.add(lath([(0.078, T - 0.001), (0.082, T + 0.014), (0.077, T + 0.022), (0.0, T + 0.024)], 9, (-0.27, 0.2, 0)), None,
          fcol=lambda f, src: ('bun_lt', ID_CLAY) if band_of(f, src) >= 2 else ('bun', ID_CLAY))
    return m

def build_prep_hotdog():
    """the sausage grill: four sausages in the grooves between the rollers, a bun waiting on the cheek's end."""
    m = Prep('prep_hotdog', 'station_hotdog')
    zr, rr = CT + 0.125, 0.038
    r = 0.026
    zc = zr + math.sqrt((rr + r) ** 2 - 0.04 ** 2)   # resting on two rollers 0.08 apart
    for k, (y, x0) in enumerate(((-0.11, -0.3), (-0.03, 0.02), (0.05, -0.22), (0.13, 0.08))):
        m.add(capsule((x0, y, zc), (x0 + 0.22, y, zc), r, 7), 'sausage', ID_GLOSS)
    return m

def build_prep_doner():
    """the doner spit's counter: a dürüm being wrapped on a sheet of kraft paper, to the right of the cone."""
    m = Prep('prep_doner', 'station_doner')
    x, y = 0.4, -0.24
    bm = fan([(0.13, 0.0, CT + 0.002), (0.0, 0.12, CT + 0.002), (-0.13, 0.0, CT + 0.002), (0.0, -0.12, CT + 0.002)], (0, 0, CT + 0.003))
    m.add(mv(turn(bm, 0.5), (x, y, 0)), 'kraft', ID_CLAY, crease=None)
    wrap(m, (x - 0.06, y + 0.06, CT + 0.045), -0.75, L=0.15, r=0.042, sleeve=False)
    return m

def build_prep_pizza():
    """the pizza oven's peel: a raw pizza on it (pale dough, red sauce, white cheese, pepperoni)."""
    m = Prep('prep_pizza', 'station_pizza')
    T = CT + 0.022
    cx, cy = -0.02, -0.37
    prof = [(0.188, T - 0.001), (0.194, T + 0.008), (0.186, T + 0.016), (0.168, T + 0.015), (0.0, T + 0.014)]
    m.add(lath(prof, 12, (cx, cy, 0)), None,
          fcol=lambda f, src: ('cherry', ID_GLOSS) if band_of(f, src) >= 3 else ('bun_lt', ID_CLAY))
    zt = T + 0.014
    rnd = random.Random(8)
    for k in range(7):           # cheese and pepperoni scattered on the sauce
        a = 2 * PI * k / 7 + 0.2
        rr = 0.11 if k % 2 else 0.065
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        if k % 3 == 0:
            m.add(lath([(0.02, zt - 0.001), (0.019, zt + 0.004), (0.0, zt + 0.006)], 6, (x, y, 0)), 'cherry_dk', ID_GLOSS)
        else:
            m.add(lumpy(lath([(0.024, zt - 0.001), (0.018, zt + 0.006), (0.0, zt + 0.009)], 5, (x, y, 0)), 0.2, 30 + k, (x, y, zt)), 'cream_lt', ID_CLAY)
    return m

def build_prep_noodle():
    """the wok on its burner, tossing noodles and vegetables; a takeaway box beside it."""
    m = Prep('prep_noodle', 'station_noodle')
    zt = CT + 0.06
    z0 = zt + 0.055               # where the wok rests in its ring
    m.add(lath([(0.05, z0), (0.13, z0 + 0.025), (0.185, z0 + 0.07), (0.192, z0 + 0.082), (0.18, z0 + 0.078)], 12), 'chrome', ID_CHROME)
    m.add(rod([(0.17, 0.08, z0 + 0.075), (0.34, 0.16, z0 + 0.11)], 0.018, 6, ends=0.0), 'wood_dk', ID_CLAY)          # the handle
    heap = lumpy(lath([(0.17, z0 + 0.06), (0.13, z0 + 0.08), (0.06, z0 + 0.095), (0.0, z0 + 0.1)], 10), 0.12, 12, (0, 0, z0 + 0.06))
    m.add(heap, 'noodle', ID_CLAY, crease=None)
    noodles(m, (0.0, 0.0, z0 + 0.075), 0.11, 2, seed=7)
    for k, (x, y) in enumerate(((-0.08, -0.05), (0.05, 0.08), (0.09, -0.04), (-0.04, 0.07))):     # peppers and greens
        m.add(lath([(0.0, 0.0), (0.014, 0.003), (0.0, 0.01)], 4, (x, y, z0 + 0.088)), 'cherry_lt' if k % 2 else 'lettuce', ID_GLOSS)
    # the takeaway box: a milk carton, a cherry stripe, its flaps folded shut
    bx, by = 0.4, -0.3
    box = lath([(0.05, 0.0), (0.06, 0.08), (0.06, 0.084)], 4, (bx, by, zt), (1.0, 0.8, 1.0), cap1=True, phase=PI / 4)
    m.add(box, None, fcol=lambda f, src: ('cherry', ID_CLAY) if band_of(f, src) == 1 else ('milk', ID_CLAY))
    roof = bmesh.new()
    a = [roof.verts.new(V((bx + sx * 0.042, by + sy * 0.034, zt + 0.084))) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    t0, t1 = roof.verts.new(V((bx - 0.042, by, zt + 0.11))), roof.verts.new(V((bx + 0.042, by, zt + 0.11)))
    roof.faces.new((a[0], a[1], t1, t0))
    roof.faces.new((a[2], a[3], t0, t1))
    roof.faces.new((a[1], a[2], t1))
    roof.faces.new((a[3], a[0], t0))
    m.add(roof, 'milk', ID_CLAY)
    m.add(rod([(bx - 0.03, by, zt + 0.11), (bx - 0.015, by, zt + 0.15), (bx + 0.015, by, zt + 0.15), (bx + 0.03, by, zt + 0.11)], 0.004, 4, ends=0.0),
          'chrome', ID_CHROME)
    return m

def build_prep_fish():
    """the fryer: fries piled in the left basket, a fillet in the right; fish and fries draining on the tray."""
    m = Prep('prep_fish', 'station_fish')
    zo = CT + 0.17
    ztop = zo + 0.07              # the baskets' tops
    rnd = random.Random(11)
    def fries(cx, cy, z, n, spread=0.06):
        for k in range(n):
            x = cx + rnd.uniform(-spread, spread)
            y = cy + rnd.uniform(-spread * 1.4, spread * 1.4)
            m.add(stick((x, y, z + 0.011 + 0.018 * (k // 4)), 0.022, 0.095, PI / 2 + rnd.uniform(-0.7, 0.7), rnd.uniform(-0.2, 0.2)),
                  'fries', ID_CLAY)
    fries(-0.355, -0.04, ztop, 8, 0.045)
    fillet(m, (-0.04, -0.02, ztop), PI / 2 + 0.2, 0, 0.085, 0.045)
    fries(0.39, 0.15, CT + 0.03, 9, 0.045)
    fillet(m, (0.42, -0.1, CT + 0.03), 0.15, 1, 0.09, 0.05)
    fillet(m, (0.41, -0.28, CT + 0.03), -0.1, 2, 0.09, 0.05)
    return m

def build_prep_sushi():
    """the sushi bar: a board with a long roll and four cut maki, a block of salmon, two nigiri; a knife."""
    m = Prep('prep_sushi', 'station_sushi')
    zt = 0.665
    bx, by = -0.2, 0.0
    m.add(soft_box((bx, by, zt), 0.26, 0.15, 0.025, 0.008, rc=0.02, k=1, n=1), 'cream_dk', ID_CLAY)
    z = zt + 0.025
    m.add(capsule((bx - 0.2, by + 0.07, z + 0.034), (bx - 0.02, by + 0.07, z + 0.034), 0.034, 6), 'ink', ID_CLAY)
    for k in range(3):
        x = bx - 0.16 + 0.06 * k
        prof = [(0.026, z), (0.026, z + 0.032), (0.019, z + 0.034), (0.009, z + 0.035), (0.0, z + 0.035)]
        cols = ['ink', 'ink', 'milk', 'salmon' if k % 2 == 0 else 'lettuce']
        m.add(lath(prof, 6, (x, by - 0.06, 0)), None, fcol=lambda f, src, cols=cols: (cols[min(3, band_of(f, src))], ID_CLAY if band_of(f, src) < 2 else ID_GLOSS))
    m.add(box_faces(bx + 0.05, bx + 0.19, by + 0.035, by + 0.11, z, z + 0.04), 'salmon', ID_GLOSS)
    for k in range(2):
        x = bx + 0.07 + 0.075 * k
        m.add(lath([(0.025, z), (0.026, z + 0.012), (0.015, z + 0.021), (0.0, z + 0.023)], 6, (x, by - 0.07, 0), (1.45, 1.0, 1.0)), 'milk', ID_CLAY)
        fish = rr_lathe(rr_outline(0.044, 0.025, 0.02, 1), [(0.0, 0.0), (-0.004, 0.009), (-0.014, 0.012)], cap0=False, cap1=True)
        for v in fish.verts:
            v.co.z -= 2.2 * v.co.x * v.co.x
        m.add(mv(fish, (x, by - 0.07, z + 0.017)), 'salmon', ID_GLOSS)
    # the knife, on the lacquer beside the board
    m.add(box_faces(0.02, 0.22, -0.2, -0.165, zt, zt + 0.006), 'chrome', ID_CHROME)
    m.add(box_faces(0.21, 0.3, -0.197, -0.168, zt, zt + 0.022), 'wood_dk', ID_CLAY)
    return m

def build_prep_icecream():
    """the ice-cream bar's shelf: three cones in a chrome stand (strawberry, mint, chocolate), a stack of cones, cups."""
    m = Prep('prep_icecream', 'station_icecream')
    zs = 0.86                     # the shelf's top
    y = 0.42
    m.add(soft_box((-0.12, y, zs), 0.2, 0.05, 0.05, 0.012, rc=0.03, k=1, n=1), 'chrome', ID_CHROME)
    for k, col in enumerate(('berry', 'mint_lt', 'wood_dk')):
        x = -0.24 + 0.12 * k
        m.add(lath([(0.0, zs + 0.0), (0.024, zs + 0.085), (0.03, zs + 0.095)], 6, (x, y, 0)), 'bun', ID_CLAY)
        scoop(m, (x, y, zs + 0.115), 0.034, col, 7)
    # two stacks of milk cups with a cherry band, a scoop on the shelf
    for x, n in ((0.16, 3), (0.3, 2)):
        h = 0.05 + 0.012 * n
        m.add(lath([(0.03, zs), (0.036, zs + h - 0.016), (0.039, zs + h - 0.008), (0.036, zs + h), (0.0, zs + h - 0.002)], 7, (x, y + 0.01, 0)), None,
              fcol=lambda f, src: ('cherry', ID_GLOSS) if band_of(f, src) == 1 else ('milk', ID_GLOSS))
    m.add(rod([(0.0, y - 0.07, zs + 0.012), (0.09, y - 0.1, zs + 0.012)], 0.01, 4, ends=0.0), 'chrome', ID_CHROME)
    m.add(blob((-0.005, y - 0.065, zs + 0.02), 0.022, 1, (1, 1, 0.8)), 'chrome', ID_CHROME, crease=None)
    return m

# ----------------------------------------------------------------------------------------------
# the dish sign: an enamel disc on a chrome post, at a station's `post` foot (origin there, on the station's top)
# ----------------------------------------------------------------------------------------------
SIGN = dict(h=1.15, r=0.24, face_r=0.195, yaw=PI / 4, tilt=math.radians(14))

def build_dish_sign():
    """a cherry enamel disc with a cream face (the game lays the dish's picture on it) and a mustard knob, on a chrome
    post with a foot; turned to the camera and leaning back a little."""
    m = Model('dish_sign', mount='table', card=False)
    h, r, fr, yaw, tilt = SIGN['h'], SIGN['r'], SIGN['face_r'], SIGN['yaw'], SIGN['tilt']
    m.add(lath([(0.06, 0.0), (0.062, 0.008), (0.04, 0.02), (0.024, 0.03)], 8), 'chrome', ID_CHROME)               # the foot
    m.add(rod([(0.0, 0.0, 0.025), (0.0, 0.0, h - r * 0.7)], 0.024, 6, ends=0.0, cap0=False, cap1=False), 'chrome', ID_CHROME)
    th = 0.045
    disc = rr_lathe(rr_outline(r, r, r, 3), pillow(th, 0.018, 0.0, 2)[0], cap0=True)     # a round enamel slab
    face = lath([(fr, 0.0), (fr - 0.004, 0.003), (0.0, 0.004)], 16, phase=0.0)
    knob = blob((0.0, 0.0, 0.0), 0.034, 1)
    M = Matrix.Translation(V((0.0, 0.0, h))) @ rotz(yaw) @ rotx(-tilt) @ rotx(PI / 2)   # (slab: outline xy -> xz, thickness -> -y)
    xf(disc, M @ Matrix.Translation(V((0, 0, -th * 0.5))))
    xf(face, M @ Matrix.Translation(V((0, 0, th * 0.5))))
    xf(knob, Matrix.Translation(V((0.0, 0.0, h))) @ rotz(yaw) @ rotx(-tilt) @ Matrix.Translation(V((0, 0, r + 0.02))))
    # (rotx(pi/2) stands the slab with its +z face to -y: Blender's front; rotx(-tilt) leans its top back, rotz(yaw) turns it)
    m.add(disc, 'cherry', ID_GLOSS)
    m.add(face, 'cream_lt', ID_GLOSS)
    m.add(knob, 'mustard', ID_GLOSS, crease=None)
    # where the picture goes: the face's middle, 2 mm in front of it (glTF axes)
    n = (rotz(yaw) @ rotx(-tilt) @ rotx(PI / 2)).to_3x3() @ V((0, 0, 1))
    cen = V((0.0, 0.0, h)) + n * (th * 0.5 + 0.004 + 0.002)
    m.extras = dict(on='station post', face=[round(cen.x, 4), round(cen.z, 4), round(-cen.y, 4)], face_r=fr - 0.004,
                    face_yaw=round(yaw, 4), face_tilt=round(tilt, 4))
    m.ao.update(dist=0.2)
    return m

# ----------------------------------------------------------------------------------------------
# build + export
# ----------------------------------------------------------------------------------------------
DISHES = ['burger', 'hotdog', 'doner', 'pizza', 'noodle', 'fish', 'sushi', 'icecream']
BUILDERS = dict(
    **{f'dish_{d}': globals()[f'build_dish_{d}'] for d in DISHES},
    dish_dirty=build_dish_dirty, bag=build_bag,
    **{f'prep_{d}': globals()[f'build_prep_{d}'] for d in DISHES},
    dish_sign=build_dish_sign,
)
BUDGET = dict(**{f'dish_{d}': 420 for d in DISHES}, dish_dirty=330, bag=300, **{f'prep_{d}': 420 for d in DISHES}, dish_sign=280)

if __name__ == '__main__':
    export_kit(BUILDERS, BUDGET, OUT, 'tools/blender/food.py', ONLY, BLEND, REPORT)
