"""Ferdi's toy diner - the kitchen kit (Blender 5.3, headless, fully procedural).

    blender -b --factory-startup -P tools/blender/kitchen.py -- [--out assets/models/kitchen.glb]
            [--only counter,station_burger] [--blend /tmp/kitchen.blend] [--nodraco] [--report stats.json]

Builds the kitchen's furniture and appliances of the "toy diner" look of Ferdi's (idle4.html?look=toy,
design/ferdis-toy-look.md) and exports ONE Draco GLB: the back row (fridges, the counter module and its variants,
a wall cabinet, a shelf), the prep table, the vegetable crates and a cooking station per dish, at the footprints and
work heights of today's kit pieces (KayKit's Restaurant Bits at the kitchen's scale, world.js KST), so nothing in the
game moves.  Cream bodies, chrome trim, cherry tops on the back row, steel tops on the stations, mint fridges,
wooden crates.
Shares the modelling, occlusion, card and export code of tools/blender/diner.py (imported, not copied): the kit
contract is the same (design doc, "Kit models"; COLOR_0 rgb palette + a occlusion, the surface id in uv.x, a
`toy_shadow` card as the second primitive, origin on the floor at the footprint centre, glTF front +Z).
Kitchen specifics:
  * the back row stands against the back wall (the game places it at z = 0.78 m, 1.26 m apart): `fridge_1..3`
    (the three level variants), `counter` and its variants (`counter_sink`, `counter_sink_splash`, `counter_rack`,
    `counter_pot`, `counter_mixer`, `counter_board`), work top at 0.63 m;
  * `wall_cabinet`, `shelf`, `shelf_deco` hang on the wall (origin at the back centre, like the dining hall's
    pictures; the shelf's extras `board`: its board's top above the origin);
  * `prep_table`, `prep_table_deco` (1.89 x 1.26 m), `crate_tomatoes`, `crate_lettuce`, `crate_onions`,
    `crate_potatoes` (0.68 m);
  * `station_<dish>`, one per dish (burger, hotdog, doner, pizza, noodle, fish, sushi, icecream), 1.2 m square:
    front +Z = the pass side (the side the guests and the camera see; the cook works from -Z), placed unturned on the
    station's spot.  Extras (glTF axes): `top`, the height the dish's food stands at, `post`, the foot of the post
    with the dish's picture.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from props import lathe, mv, xf, rotx, rotz, band_of, gl  # noqa: E402
from diner import (Model, soft_box, standing, rr_outline, rr_lathe, rod, fillet, blob, ring_tube, plate,  # noqa: E402
                   squeeze_bottle, export_kit, ID_CLAY, ID_GLOSS, ID_LAMP, ID_CHROME, ID_FOLIAGE)

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
OUT = os.path.abspath(_arg('--out', os.path.join(ROOT, 'assets', 'models', 'kitchen.glb')))
ONLY = [s for s in (_arg('--only', '') or '').split(',') if s]
BLEND = _arg('--blend')
REPORT = _arg('--report')

V = Vector
PI = math.pi
CT = 0.63            # the kitchen's work tops (today's counters: KayKit's at the kitchen's scale)
SIDE = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # a slab's outline xy -> yz, thickness -> +x

# ----------------------------------------------------------------------------------------------
# kitchen helpers (Blender axes: front -Y, up +Z)
# ----------------------------------------------------------------------------------------------
def slab_prof(h, rb, rt, n=1):
    """profile (for rr_lathe) of a slab h tall: its bottom edge rounded with rb, its top edge with rt."""
    pts = [(-rb + rb * math.cos(a), rb + rb * math.sin(a)) for a in (-PI / 2 + PI / 2 * j / n for j in range(n + 1))]
    pts += [(-rt + rt * math.cos(a), h - rt + rt * math.sin(a)) for a in (PI / 2 * j / n for j in range(n + 1))]
    return pts

def door(w, h, t, re, rc):
    """a door or a drawer front lying flat (outline w x h in xy, t thick along +z), its back (on the cabinet, never
    seen) left open, its front edge rounded with re."""
    return rr_lathe(rr_outline(w / 2, h / 2, rc, 1), [(0.0, 0.0), (0.0, t - re), (-re, t)], cap0=False)

def panel(m, x, y, z, w, h, col='cream_lt', mid=ID_GLOSS, t=0.022, re=0.009, rc=0.03):
    """a door or a drawer front w x h on a face at y (it stands out towards -y), centred on (x, z)."""
    m.add(standing(door(w, h, t, re, rc), (x, y, z)), col, mid)
    return y - t

def side_panel(m, x, y, z, w, h, col='cream_lt', mid=ID_GLOSS, t=0.022, re=0.009, rc=0.03):
    """the same on a face at x, standing out towards +x."""
    m.add(mv(xf(door(w, h, t, re, rc), SIDE), (x, y, z)), col, mid)
    return x + t

def bar(m, p0, p1, r=0.02, col='chrome', mid=ID_CHROME, segs=5):
    """a chrome handle bar (or any straight rod with flat ends)."""
    m.add(rod([p0, p1], r, segs, ends=0.0), col, mid)

def worktop(m, hw, hd, z, col='cherry', mid=ID_GLOSS, rc=0.07, th=0.065, c=(0, 0, 0)):
    """a work top th thick up to height z: a chrome edge band round a laminate (or steel) top."""
    prof = [(-0.035, z - th), (0.0, z - th + 0.008), (0.016, z - th * 0.5), (0.012, z - 0.012), (-0.006, z)]
    m.add(mv(rr_lathe(rr_outline(hw, hd, rc, 2), prof), c), None,
          fcol=lambda f, src: (col, mid) if band_of(f, src) in (3, -2) else ('chrome', ID_CHROME))

def ball(m, c, r, col, mid=ID_GLOSS, segs=6, s=(1, 1, 1), tip=0.0, yaw=0.0):
    """a small round thing (a tomato, an onion, a potato) seen from above: a low lathe, its hidden underside left
    open; tip > 0 draws the top out into a soft point (an onion)."""
    prof = [(0.75 * r, -0.62 * r), (r, 0.0), ((0.72 - 0.15 * tip) * r, 0.7 * r), (0.0, (1.0 + tip) * r)]
    bm = lathe(prof, segs, cap0=False, cap1=False)
    for v in bm.verts:
        v.co = V((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    if yaw:
        xf(bm, rotz(yaw))
    m.add(mv(bm, c), col, mid)

def jar(m, c, r, h, body, lid='chrome', segs=6, bmid=ID_GLOSS):
    """a jar or a canister: its body in the colour of what is in it, a lid."""
    prof = [(r * 0.92, 0.0), (r, 0.012), (r, h - 0.03), (r * 0.9, h - 0.012), (r * 0.94, h - 0.008), (r * 0.94, h + 0.014),
            (r * 0.6, h + 0.024), (0.0, h + 0.026)]
    lmid = ID_CHROME if lid.startswith('chrome') else ID_GLOSS
    m.add(mv(lathe(prof, segs, cap0=False, cap1=False), c), None,
          fcol=lambda f, src: (lid, lmid) if band_of(f, src) >= 4 else (body, bmid))

def plinth(m, hw, hd):
    """the ink kick plinth under a cabinet."""
    m.add(soft_box((0, 0, 0), hw - 0.05, hd - 0.05, 0.09, 0.025, rc=0.05, k=1, n=1), 'ink', ID_CLAY)

# ----------------------------------------------------------------------------------------------
# the back row: fridges (three level variants)
# ----------------------------------------------------------------------------------------------
FRIDGE_H = 1.575     # today's fridges (KayKit's at the kitchen's scale)

def build_fridge(tier):
    """1 plain: one door; 2: a freezer door over the fridge door, a cherry badge; 3: the same with things on top and a
    note on the door.  Retro mint enamel, a soft round top, big chrome bars."""
    m = Model(f'fridge_{tier}')
    hw, hd, H = 0.6, 0.6, FRIDGE_H
    m.add(soft_box((0, 0, 0), hw - 0.06, hd - 0.06, 0.1, 0.03, rc=0.06, k=1, n=1), 'chrome', ID_CHROME)   # kick plate
    m.add(mv(rr_lathe(rr_outline(hw, hd, 0.11, 2), slab_prof(H - 0.07, 0.035, 0.17, 2)), (0, 0, 0.07)), 'mint', ID_GLOSS)
    y = -hd
    t = 0.035
    if tier == 1:
        panel(m, 0, y, 0.775, 1.1, 1.27, 'mint', t=t, re=0.014, rc=0.06)
        bar(m, (0.42, y - t - 0.026, 0.62), (0.42, y - t - 0.026, 1.02), 0.026)
    else:
        panel(m, 0, y, 1.215, 1.1, 0.37, 'mint', t=t, re=0.014, rc=0.06)        # freezer
        panel(m, 0, y, 0.565, 1.1, 0.85, 'mint', t=t, re=0.014, rc=0.06)        # fridge
        bar(m, (0.42, y - t - 0.026, 1.08), (0.42, y - t - 0.026, 1.33), 0.026)
        bar(m, (0.42, y - t - 0.026, 0.62), (0.42, y - t - 0.026, 0.92), 0.026)
        m.add(plate((-0.27, y - t + 0.001, 1.3), 0.24, 0.08, rc=0.04, k=2, bump=0.012), 'cherry', ID_GLOSS)   # badge
    if tier == 3:
        # a note held by a cherry magnet, things on top: a bread bin, a canister, a milk bottle
        m.add(plate((-0.22, y - t + 0.001, 0.78), 0.2, 0.24, rc=0.02, k=1, bump=0.006), 'milk', ID_CLAY)
        m.add(plate((-0.22, y - t - 0.004, 0.88), 0.07, 0.07, rc=0.035, k=2, bump=0.012), 'cherry', ID_GLOSS)
        m.add(soft_box((-0.18, 0.06, H), 0.22, 0.17, 0.15, 0.04, rc=0.06, k=2, n=1, dome=0.02), 'cream_lt', ID_GLOSS)
        m.add(soft_box((-0.18, -0.115, H + 0.07), 0.16, 0.012, 0.035, 0.012, rc=0.015, k=1, n=1), 'cherry', ID_GLOSS)
        jar(m, (0.2, 0.12, H), 0.075, 0.2, 'chrome', 'cherry', bmid=ID_CHROME)
        jar(m, (0.33, -0.12, H), 0.05, 0.16, 'milk', 'cherry')
    m.extras = dict(top=H, tier=tier)
    m.ao.update(dist=0.5)
    m.shadow.update(margin=0.22, gain=1.5)
    return m

def build_fridge_1():
    return build_fridge(1)

def build_fridge_2():
    return build_fridge(2)

def build_fridge_3():
    return build_fridge(3)

# ----------------------------------------------------------------------------------------------
# the back row: the counter module (cream cabinet, chrome trim, cherry top) and its variants
# ----------------------------------------------------------------------------------------------
def counter_body(m):
    hw, hd = 0.61, 0.6
    plinth(m, hw, hd)
    m.add(soft_box((0, 0, 0.06), hw, hd, CT - 0.11, 0.03, rc=0.05, k=2, n=1), 'cream', ID_GLOSS)
    worktop(m, hw, hd + 0.01, CT, c=(0, -0.01, 0))   # (0.626 m out to its chrome edge: modules 1.26 m apart leave a
                                                     # seam; flush with the wall, 0.63 m behind the centre)
    y = -hd
    for sx in (-1, 1):
        x = sx * 0.295
        yd = panel(m, x, y, 0.49, 0.55, 0.1)                                   # drawer
        bar(m, (x - 0.1, yd - 0.02, 0.49), (x + 0.1, yd - 0.02, 0.49))
        yd = panel(m, x, y, 0.255, 0.55, 0.33)                                 # door
        bar(m, (sx * 0.07, yd - 0.02, 0.19), (sx * 0.07, yd - 0.02, 0.33))
    return hd

def sink(m, x, y):
    """a chrome sink in the top (a raised rim round a darker basin: the occlusion makes it read sunk), a gooseneck
    tap and its two knobs (hot cherry, cold mint)."""
    prof = [(0.0, CT - 0.004), (0.014, CT + 0.01), (0.0, CT + 0.022), (-0.03, CT + 0.018), (-0.045, CT + 0.006)]
    m.add(mv(rr_lathe(rr_outline(0.27, 0.2, 0.08, 2), prof, cap0=False), (x, y, 0)), None,
          fcol=lambda f, src: ('chrome_dk', ID_CHROME) if band_of(f, src) in (3, -2) else ('chrome', ID_CHROME))
    m.add(rod(fillet([(x, 0.42, CT), (x, 0.42, CT + 0.3), (x, 0.2, CT + 0.3), (x, 0.2, CT + 0.2)], 0.08, 2), 0.024, 6,
              ends=0.0, cap0=False), 'chrome', ID_CHROME)
    for dx, col in ((-0.13, 'cherry'), (0.13, 'mint')):
        m.add(mv(lathe([(0.03, 0.0), (0.04, 0.03), (0.03, 0.05), (0.0, 0.055)], 6, cap0=False), (x + dx, 0.42, CT)),
              col, ID_GLOSS)

def build_counter():
    m = Model('counter')
    counter_body(m)
    m.extras = dict(top=CT)
    return m

def build_counter_sink(splash=False):
    m = Model('counter_sink_splash' if splash else 'counter_sink')
    counter_body(m)
    sink(m, -0.05, 0.0)
    if splash:   # a milk-tile splash against the wall, a chrome rail on it
        m.add(standing(soft_box((0, 0, 0), 0.6, 0.21, 0.05, 0.02, rc=0.04, k=2, n=1), (0, 0.62, CT + 0.21)), 'milk', ID_GLOSS)
        bar(m, (-0.56, 0.545, CT + 0.32), (0.56, 0.545, CT + 0.32), 0.022)
    m.extras = dict(top=CT)
    return m

def build_counter_sink_splash():
    return build_counter_sink(True)

def build_counter_rack():
    """a dish rack with five plates standing in it, two cups."""
    m = Model('counter_rack')
    counter_body(m)
    x0, y0 = -0.08, 0.04
    m.add(soft_box((x0, y0, CT), 0.3, 0.17, 0.04, 0.016, rc=0.05, k=1, n=1), 'chrome', ID_CHROME)
    for sx in (-1, 1):
        x = x0 + sx * 0.27
        m.add(rod(fillet([(x, y0 - 0.13, CT + 0.03), (x, y0 - 0.13, CT + 0.2), (x, y0 + 0.13, CT + 0.2), (x, y0 + 0.13, CT + 0.03)],
                         0.05, 1), 0.018, 5, ends=0.0), 'chrome', ID_CHROME)
    disc = [(0.0, -0.012), (0.12, -0.012), (0.128, 0.0), (0.12, 0.012), (0.0, 0.012)]
    for i in range(5):
        bm = lathe(disc, 8, cap0=False, cap1=False)
        xf(bm, Matrix.Rotation(PI / 2, 4, 'Y'))
        m.add(mv(bm, (x0 - 0.18 + i * 0.09, y0, CT + 0.15)), 'milk', ID_GLOSS)
    m.extras = dict(top=CT)
    return m

def build_counter_pot():
    """a big chrome stock pot with its lid, a ladle hooked on it."""
    m = Model('counter_pot')
    counter_body(m)
    x, y = 0.02, 0.05
    pot = [(0.19, 0.0), (0.205, 0.012), (0.205, 0.26), (0.218, 0.27), (0.215, 0.285), (0.2, 0.285)]
    m.add(mv(lathe(pot, 14, cap0=False, cap1=False), (x, y, CT)), 'chrome', ID_CHROME)
    lid = [(0.208, 0.27), (0.21, 0.282), (0.17, 0.31), (0.05, 0.325), (0.035, 0.335), (0.04, 0.36), (0.0, 0.37)]
    m.add(mv(lathe(lid, 14, cap0=True, cap1=False), (x, y, CT)), None,
          fcol=lambda f, src: ('ink', ID_GLOSS) if band_of(f, src) >= 4 else ('chrome', ID_CHROME))
    for sx in (-1, 1):
        m.add(rod(fillet([(x + sx * 0.2, y, CT + 0.24), (x + sx * 0.26, y, CT + 0.24), (x + sx * 0.26, y, CT + 0.19),
                          (x + sx * 0.2, y, CT + 0.19)], 0.03, 1), 0.018, 5, ends=0.0), 'ink', ID_CLAY)
    m.extras = dict(top=CT)
    return m

def build_counter_mixer():
    """a cherry stand mixer with its chrome bowl, three canisters with mint lids."""
    m = Model('counter_mixer')
    counter_body(m)
    x, y = -0.3, 0.02
    m.add(soft_box((x, y, CT), 0.13, 0.17, 0.05, 0.02, rc=0.06, k=2, n=1), 'cherry', ID_GLOSS)             # foot
    m.add(soft_box((x, y + 0.11, CT + 0.03), 0.07, 0.06, 0.3, 0.03, rc=0.05, k=2, n=1), 'cherry', ID_GLOSS)  # column
    m.add(mv(xf(soft_box((0, 0, 0), 0.085, 0.07, 0.4, 0.06, rc=0.075, k=2, n=1), rotx(PI / 2)), (x, y + 0.2, CT + 0.32)),
          'cherry', ID_GLOSS)                                                                                 # head
    m.add(mv(lathe([(0.06, 0.0), (0.1, 0.03), (0.12, 0.11), (0.125, 0.13), (0.11, 0.13), (0.0, 0.09)], 8, cap0=True,
                   cap1=False), (x, y - 0.05, CT + 0.05)), 'chrome', ID_CHROME)                                # bowl
    bar(m, (x, y - 0.05, CT + 0.27), (x, y - 0.05, CT + 0.15), 0.022)                                         # beater
    for i, (h, r) in enumerate(((0.27, 0.09), (0.2, 0.08))):
        jar(m, (0.16 + i * 0.2, 0.22 - i * 0.06, CT), r, h, 'cream_lt', 'mint', segs=8)
    m.extras = dict(top=CT)
    return m

def build_counter_board():
    """a wooden cutting board with a knife and tomatoes on it, a lettuce, two jars."""
    m = Model('counter_board')
    counter_body(m)
    bx, by = -0.12, 0.0
    m.add(soft_box((bx, by, CT), 0.24, 0.16, 0.035, 0.014, rc=0.04, k=1, n=1), 'cream_dk', ID_CLAY)   # (maple: pale)
    zb = CT + 0.035
    m.add(soft_box((bx + 0.02, by - 0.09, zb), 0.14, 0.032, 0.02, 0.008, rc=0.03, k=1, n=1), 'chrome', ID_CHROME)  # blade
    bar(m, (bx + 0.16, by - 0.09, zb + 0.022), (bx + 0.3, by - 0.09, zb + 0.022), 0.024, 'ink', ID_CLAY)         # handle
    for i, (dx, dy) in enumerate(((-0.12, 0.06), (-0.02, 0.08), (-0.07, -0.0))):
        ball(m, (bx + dx, by + dy, zb + 0.045), 0.05, 'cherry', yaw=i)
    m.add(blob((0.24, 0.1, CT + 0.09), 0.11, 2, (1, 1, 0.8), 0.18, 4), 'leaf', ID_FOLIAGE, crease=None)
    jar(m, (0.42, 0.28, CT), 0.07, 0.2, 'mustard', 'cherry')
    jar(m, (0.27, 0.32, CT), 0.06, 0.16, 'cherry_lt', 'chrome')
    m.extras = dict(top=CT)
    return m

# ----------------------------------------------------------------------------------------------
# on the wall: a cabinet, a shelf (origin at the back centre: the wall is the plane y = 0, the piece stands out
# towards -y)
# ----------------------------------------------------------------------------------------------
def centre_wall(m, anchor):
    """move the piece so its box is centred on the origin in x and z; returns where `anchor` (a height) ends up."""
    zs = [v.co.z for v in m.bm.verts]
    xs = [v.co.x for v in m.bm.verts]
    d = V(((min(xs) + max(xs)) / 2, 0, (min(zs) + max(zs)) / 2))
    for v in m.bm.verts:
        v.co -= d
    return round(anchor - d.z, 4)

def build_wall_cabinet():
    """a cream wall cabinet with two mint doors, chrome knobs, a light under it (lamp glass: it glows at night)."""
    m = Model('wall_cabinet', mount='wall', card=False)
    hw, d, h = 0.61, 0.4, 1.0
    m.add(soft_box((0, -d / 2, -h / 2), hw, d / 2, h, 0.03, rc=0.05, k=2, n=1), 'cream', ID_GLOSS)
    for sx in (-1, 1):
        yd = panel(m, sx * 0.3, -d, 0.0, 0.56, 0.86, 'mint')
        kn = lathe([(0.026, 0.0), (0.034, 0.02), (0.026, 0.04), (0.0, 0.044)], 6, cap0=False)
        m.add(mv(xf(kn, rotx(PI / 2)), (sx * 0.07, yd, -0.3)), 'chrome', ID_CHROME)
    m.add(soft_box((0, -d + 0.08, -h / 2 - 0.025), hw - 0.08, 0.04, 0.03, 0.012, rc=0.03, k=1, n=1), 'cream_lt', ID_LAMP)
    m.extras = dict(on='wall', size=[2 * hw, h], bottom=centre_wall(m, -h / 2))
    m.ao.update(dist=0.3)
    m.centre = False
    return m

def build_shelf(deco=False):
    """a wooden shelf on two chrome struts: a kitchen-roll, jars; decorated: more jars, a pot of herbs, cookbooks."""
    m = Model('shelf_deco' if deco else 'shelf', mount='wall', card=False)
    d = 0.3
    m.add(soft_box((0, -d / 2, -0.05), 0.6, d / 2, 0.05, 0.02, rc=0.04, k=2, n=1), 'wood', ID_CLAY)
    for sx in (-1, 1):
        bar(m, (sx * 0.45, -0.01, -0.24), (sx * 0.45, -d + 0.04, -0.06), 0.02)
    roll = [(0.03, 0.0), (0.072, 0.0), (0.076, 0.012), (0.076, 0.238), (0.072, 0.25), (0.03, 0.25)]
    m.add(mv(lathe(roll, 8, cap0=False, cap1=False), (-0.44, -0.15, 0.0)), 'milk', ID_CLAY)
    m.add(mv(lathe([(0.03, 0.25), (0.034, 0.27), (0.0, 0.285)], 6, cap0=False), (-0.44, -0.15, 0.0)), 'chrome', ID_CHROME)
    jars = [(-0.24, 0.07, 0.17, 'cherry', 'chrome'), (-0.08, 0.06, 0.13, 'mustard', 'cherry'), (0.06, 0.065, 0.2, 'leaf', 'chrome')]
    if deco:
        jars += [(0.2, 0.055, 0.12, 'cream_lt', 'mint')]
        # cookbooks lying, a pot of herbs
        m.add(soft_box((0.4, -0.15, 0.0), 0.12, 0.09, 0.035, 0.012, rc=0.02, k=1, n=1), 'cherry', ID_CLAY)
        m.add(soft_box((0.39, -0.15, 0.035), 0.11, 0.085, 0.03, 0.012, rc=0.02, k=1, n=1), 'mint', ID_CLAY)
        m.add(mv(lathe([(0.05, 0.0), (0.065, 0.1), (0.07, 0.11), (0.0, 0.1)], 8, cap0=False, cap1=False), (0.4, -0.15, 0.065)),
              'cream', ID_GLOSS)
        m.add(blob((0.4, -0.15, 0.22), 0.09, 2, (1, 1, 0.85), 0.2, 9), 'leaf', ID_FOLIAGE, crease=None)
    for x, r, h, body, lid in jars:
        jar(m, (x, -0.15, 0.0), r, h, body, lid)
    m.extras = dict(on='wall', board=centre_wall(m, 0.0))
    m.ao.update(dist=0.25)
    m.centre = False
    return m

def build_shelf_deco():
    return build_shelf(True)

# ----------------------------------------------------------------------------------------------
# the prep table (steel, a butcher block at one end) and the vegetable crates
# ----------------------------------------------------------------------------------------------
def build_prep_table(deco=False):
    m = Model('prep_table_deco' if deco else 'prep_table')
    hw, hd = 0.94, 0.62
    worktop(m, hw, hd, CT, 'chrome', ID_CHROME, rc=0.09)
    m.add(soft_box((-0.55, 0.0, CT - 0.01), 0.3, 0.5, 0.05, 0.016, rc=0.05, k=1, n=1), 'cream_dk', ID_CLAY)  # butcher block
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(rod([(sx * 0.85, sy * 0.53, 0.0), (sx * 0.85, sy * 0.53, CT - 0.06)], 0.035, 6, ends=0.03, tip=0.012),
                  'chrome', ID_CHROME)
    m.add(soft_box((0, 0, 0.15), 0.87, 0.55, 0.035, 0.015, rc=0.05, k=1, n=1), 'chrome', ID_CHROME)          # shelf
    zb = CT + 0.04
    if deco:
        # on the block a loaf and tomatoes; a cream mixing bowl of lettuce; a mustard jar; pots on the shelf
        m.add(blob((-0.62, 0.12, zb + 0.05), 0.1, 2, (1.5, 0.9, 0.62), 0.08, 2), 'wood_lt', ID_GLOSS, crease=None)
        for i, (dx, dy) in enumerate(((-0.52, -0.2), (-0.42, -0.12), (-0.6, -0.1), (-0.48, -0.3))):
            ball(m, (dx, dy, zb + 0.045), 0.055, 'cherry', yaw=i)
        bowl = [(0.1, 0.0), (0.16, 0.03), (0.2, 0.1), (0.205, 0.13), (0.19, 0.13), (0.0, 0.11)]
        m.add(mv(lathe(bowl, 12, cap0=True, cap1=False), (0.15, 0.05, CT)), 'cream_lt', ID_GLOSS)
        m.add(blob((0.15, 0.05, CT + 0.14), 0.15, 2, (1, 1, 0.55), 0.2, 7), 'leaf', ID_FOLIAGE, crease=None)
        jar(m, (0.62, 0.22, CT), 0.07, 0.2, 'mustard', 'chrome', segs=6)
        pot = [(0.15, 0.0), (0.16, 0.01), (0.16, 0.18), (0.17, 0.19), (0.155, 0.19), (0.0, 0.17)]
        m.add(mv(lathe(pot, 10, cap0=False, cap1=False), (0.45, 0.1, 0.185)), 'chrome', ID_CHROME)
    m.extras = dict(top=CT)
    m.ao.update(dist=0.5)
    m.shadow.update(spokes=12, margin=0.2, gain=1.8)
    return m

def build_prep_table_deco():
    return build_prep_table(True)

def build_crate(kind):
    """a wooden crate (two slats a side, a rim) heaped with tomatoes, lettuces, red onions or potatoes."""
    m = Model(f'crate_{kind}')
    hw = 0.32
    zb = 0.2       # the bed the produce lies on
    prof = [(0.0, 0.0), (0.0, 0.125), (-0.014, 0.14), (0.0, 0.155), (0.0, 0.27), (-0.012, 0.292), (-0.032, 0.29),
            (-0.042, 0.27), (-0.042, zb)]
    m.add(rr_lathe(rr_outline(hw, hw, 0.06, 1), prof, cap0=True, cap1=True), None,
          fcol=lambda f, src: ('wood_dk', ID_CLAY) if band_of(f, src) in (1, 2, 7, -2) else ('wood', ID_CLAY))
    rnd = random.Random(sum(map(ord, kind)))      # (not hash(): Python salts it per run, the GLB must rebuild the same)
    spots = [(-0.17, -0.17), (0.0, -0.18), (0.17, -0.16), (-0.18, 0.0), (0.01, 0.01), (0.17, 0.0), (-0.16, 0.17),
             (0.0, 0.17), (0.18, 0.17)]
    top = [(-0.09, -0.08), (0.09, -0.09), (-0.08, 0.09), (0.09, 0.08)]
    if kind == 'lettuce':
        for i, (x, y) in enumerate(((-0.12, -0.11), (0.12, -0.1), (-0.1, 0.12), (0.12, 0.12))):
            m.add(blob((x, y, zb + 0.06), 0.13, 2, (1, 1, 0.75), 0.22, 3 + i), 'leaf', ID_FOLIAGE, crease=None)
    else:
        r, col, mid, s, tip = {'tomatoes': (0.075, 'cherry', ID_GLOSS, (1, 1, 0.9), 0.0),
                               'onions': (0.078, 'cherry_dk', ID_GLOSS, (1, 1, 1), 0.3),
                               'potatoes': (0.08, 'cream_dk', ID_CLAY, (1.3, 1, 0.78), 0.0)}[kind]
        for i, (x, y) in enumerate(spots):
            ball(m, (x + rnd.uniform(-0.015, 0.015), y + rnd.uniform(-0.015, 0.015), zb + r * 0.4), r, col, mid, s=s, tip=tip,
                 yaw=rnd.uniform(0, PI))
        for i, (x, y) in enumerate(top):
            ball(m, (x, y, zb + r * 1.35), r, col, mid, s=s, tip=tip, yaw=rnd.uniform(0, PI))
    m.extras = dict(produce=kind)
    m.ao.update(dist=0.25)
    m.shadow.update(margin=0.14, gain=1.6)
    return m

def build_crate_tomatoes():
    return build_crate('tomatoes')

def build_crate_lettuce():
    return build_crate('lettuce')

def build_crate_onions():
    return build_crate('onions')

def build_crate_potatoes():
    return build_crate('potatoes')

# ----------------------------------------------------------------------------------------------
# the cooking stations along the pass: front -y (glTF +Z) to the pass, the cook behind +y.  The camera sees their
# tops, their +x side and what stands up over the pass (whose top is at 0.77 m), never the cook's side.
# ----------------------------------------------------------------------------------------------
def st_base(m, col='cream'):
    """a station's cabinet: an ink plinth, a cream body, a steel top at 0.63 m, a door on the side the camera sees."""
    hw, hd = 0.6, 0.6
    plinth(m, hw, hd)
    m.add(soft_box((0, 0, 0.06), hw, hd, CT - 0.11, 0.03, rc=0.05, k=2, n=1), col, ID_GLOSS)
    worktop(m, hw + 0.015, hd + 0.02, CT, 'chrome', ID_CHROME)
    xd = side_panel(m, hw, 0.0, 0.3, 0.9, 0.36, 'cream_lt')
    bar(m, (xd + 0.02, -0.3, 0.42), (xd + 0.02, 0.3, 0.42))

def station(m, top, post):
    m.extras = dict(top=round(top, 4), post=gl(V(post)), faces='+Z pass')
    m.ao.update(dist=0.4)
    m.shadow.update(margin=0.18, gain=1.5, spokes=12)
    return m

def build_station_burger():
    """the grill: a griddle (an ink plate in a chrome block, low guards on three sides) and a melting cloche."""
    m = Model('station_burger')
    st_base(m)
    yc = 0.03
    m.add(soft_box((0, yc, CT), 0.56, 0.53, 0.06, 0.02, rc=0.06, k=2, n=1), 'chrome', ID_CHROME)
    zp = CT + 0.06
    m.add(mv(rr_lathe(rr_outline(0.5, 0.43, 0.05, 2), [(0.0, zp - 0.004), (-0.008, zp + 0.012)], cap0=False), (0, yc, 0)),
          'ink', ID_GLOSS)
    m.add(soft_box((0, yc - 0.48, zp), 0.54, 0.025, 0.09, 0.012, rc=0.02, k=1, n=1), 'chrome', ID_CHROME)
    for sx in (-1, 1):
        m.add(soft_box((sx * 0.53, yc - 0.02, zp), 0.025, 0.46, 0.09, 0.012, rc=0.02, k=1, n=1), 'chrome', ID_CHROME)
    cl = [(0.115, 0.0), (0.12, 0.012), (0.11, 0.06), (0.08, 0.1), (0.03, 0.118), (0.0, 0.12)]
    m.add(mv(lathe(cl, 10, cap0=False, cap1=False), (-0.27, -0.22, zp + 0.012)), 'chrome', ID_CHROME)
    m.add(blob((-0.27, -0.22, zp + 0.145), 0.028, 1), 'ink', ID_GLOSS, crease=None)
    return station(m, zp + 0.012, (0.0, -0.565, CT))

def build_station_hotdog():
    """the sausage grill: chrome rollers between cherry cheeks, ketchup and mustard."""
    m = Model('station_hotdog')
    st_base(m)
    yc = 0.05
    m.add(soft_box((0, yc, CT), 0.44, 0.26, 0.08, 0.025, rc=0.05, k=2, n=1), 'chrome', ID_CHROME)
    for sx in (-1, 1):
        ch = soft_box((0, 0, 0), 0.29, 0.11, 0.06, 0.025, rc=(0.03, 0.09, 0.09, 0.03), k=2, n=1, M=SIDE)
        m.add(mv(ch, (0.44 if sx > 0 else -0.5, yc, CT + 0.11)), 'cherry', ID_GLOSS)
    zr, rr = CT + 0.125, 0.038
    for i in range(6):
        y = yc - 0.2 + i * 0.08
        bar(m, (-0.44, y, zr), (0.44, y, zr), rr, segs=6)
    squeeze_bottle(m, (0.3, -0.46, CT), 'cherry', 'cherry_dk')
    squeeze_bottle(m, (0.45, -0.42, CT), 'mustard', 'wood_lt')
    return station(m, zr + rr, (0.0, -0.5, CT))

def build_station_doner():
    """the doner spit: a layered cone of meat on a chrome spit over a drip tray, an ink heater with glowing bars
    beside it (to the left: the camera sees the meat in front of it)."""
    m = Model('station_doner')
    st_base(m)
    hx = -0.46
    m.add(mv(soft_box((0, 0, 0), 0.26, 0.42, 0.1, 0.03, rc=(0.03, 0.1, 0.1, 0.03), k=2, n=1, M=SIDE), (hx, 0.0, CT + 0.42)),
          'ink', ID_GLOSS)
    for z in (0.25, 0.45, 0.65):
        bar(m, (hx + 0.118, -0.19, CT + z), (hx + 0.118, 0.19, CT + z), 0.022, 'cherry_lt', ID_LAMP)
    cx = 0.06
    m.add(mv(lathe([(0.15, 0.0), (0.19, 0.03), (0.2, 0.045), (0.17, 0.045), (0.0, 0.035)], 10, cap0=True, cap1=False),
             (cx, 0, CT)), 'chrome', ID_CHROME)
    meat = [(0.1, 0.0), (0.13, 0.03), (0.145, 0.1), (0.135, 0.13), (0.16, 0.17), (0.17, 0.27), (0.158, 0.3),
            (0.185, 0.34), (0.195, 0.46), (0.18, 0.5), (0.15, 0.55), (0.05, 0.57), (0.0, 0.575)]
    m.add(mv(lathe(meat, 10, cap0=False, cap1=False), (cx, 0, CT + 0.07)), None,
          fcol=lambda f, src: ('wood_dk', ID_CLAY) if band_of(f, src) in (2, 5) else
          ('wood_lt', ID_CLAY) if band_of(f, src) >= 10 else ('wood', ID_CLAY))
    bar(m, (cx, 0, CT + 0.64), (cx, 0, CT + 0.8), 0.022)
    m.add(soft_box((cx, 0, CT + 0.78), 0.07, 0.07, 0.09, 0.03, rc=0.04, k=1, n=1), 'ink', ID_GLOSS)          # motor
    bar(m, (hx + 0.1, 0, CT + 0.83), (cx - 0.07, 0, CT + 0.83), 0.024)                                       # its arm
    return station(m, CT, (0.0, -0.5, CT))

def build_station_pizza():
    """the pizza oven: a cherry dome on a stone hearth, its mouth (cream arch, glowing embers) to the pass, a chrome
    flue; in front of it the landing with a wooden peel the pizza comes out on."""
    m = Model('station_pizza')
    st_base(m)
    cy, sy = 0.28, 0.74
    m.add(soft_box((0, cy - 0.02, CT), 0.5, 0.35, 0.04, 0.015, rc=0.14, k=2, n=1), 'cream_dk', ID_CLAY)     # hearth
    z0 = CT + 0.04
    dome = lathe([(0.46, 0.0), (0.465, 0.05), (0.445, 0.16), (0.39, 0.29), (0.29, 0.41), (0.15, 0.49), (0.0, 0.52)], 14,
                 cap0=False, cap1=False)
    for v in dome.verts:
        v.co.y *= sy
    m.add(mv(dome, (0, cy, z0)), 'cherry', ID_GLOSS)
    mo = rr_outline(0.18, 0.12, (0.015, 0.11, 0.11, 0.015), 2)
    zm = z0 + 0.12
    m.add(standing(soft_box((0, 0, 0), 0.18, 0.12, 0.18, 0.02, rc=(0.015, 0.11, 0.11, 0.015), k=2, n=1), (0, 0.1, zm)),
          'ink', ID_CLAY)                                                                                     # the mouth
    m.add(ring_tube([V((p.x + n.x * 0.022, -0.075, zm + p.y + n.y * 0.022)) for p, n in mo], 0.026, 4, nrm=(0, -1, 0)),
          'cream_lt', ID_GLOSS)                                                                               # its arch
    m.add(soft_box((0, -0.085, z0), 0.13, 0.025, 0.035, 0.014, rc=0.025, k=1, n=1), 'mustard', ID_LAMP)       # embers
    m.add(mv(lathe([(0.075, 0.0), (0.075, 0.5), (0.095, 0.52), (0.1, 0.56), (0.0, 0.58)], 8, cap0=False, cap1=False),
             (0, cy + 0.18, z0 + 0.3)), 'chrome', ID_CHROME)                                                 # flue
    m.add(mv(lathe([(0.25, 0.0), (0.262, 0.01), (0.25, 0.022), (0.0, 0.022)], 14, cap0=False, cap1=False), (0, -0.37, CT)),
          'cream_dk', ID_CLAY)                                                                                # the peel
    bar(m, (0.25, -0.37, CT + 0.012), (0.5, -0.37, CT + 0.012), 0.024, 'cream_dk', ID_CLAY)
    return station(m, CT + 0.022, (0.5, -0.53, CT))

def build_station_noodle():
    """the wok range: a round burner with a glowing flame ring and a chrome wok ring, a swing tap, sauces."""
    m = Model('station_noodle')
    st_base(m)
    yc = 0.03
    m.add(soft_box((0, yc, CT), 0.56, 0.53, 0.06, 0.02, rc=0.06, k=2, n=1), 'chrome', ID_CHROME)
    zt = CT + 0.06
    m.add(mv(lathe([(0.28, -0.002), (0.27, 0.01), (0.0, 0.012)], 12, cap0=False, cap1=False), (0, 0, zt)), 'ink', ID_GLOSS)
    ring = lambda r, z: [V((r * math.cos(2 * PI * k / 12), r * math.sin(2 * PI * k / 12), z)) for k in range(12)]
    m.add(ring_tube(ring(0.21, zt + 0.03), 0.024, 4), 'mustard', ID_LAMP)                                    # flames
    m.add(ring_tube(ring(0.15, zt + 0.07), 0.02, 4), 'chrome', ID_CHROME)                                    # wok ring
    for k in range(3):
        a = 2 * PI * k / 3 + PI / 6
        bar(m, (0.15 * math.cos(a), 0.15 * math.sin(a), zt + 0.075), (0.26 * math.cos(a), 0.26 * math.sin(a), zt + 0.015), 0.02)
    m.add(rod(fillet([(0.48, 0.45, zt), (0.48, 0.45, zt + 0.42), (0.2, 0.45, zt + 0.42), (0.2, 0.45, zt + 0.33)], 0.1, 2),
              0.024, 6, ends=0.0, cap0=False), 'chrome', ID_CHROME)                                         # swing tap
    for i, (col, cap) in enumerate((('ink', 'cherry'), ('cherry', 'cherry_dk'), ('mustard', 'wood_lt'))):
        prof = [(0.036, 0.0), (0.042, 0.012), (0.042, 0.11), (0.026, 0.14), (0.018, 0.16), (0.0, 0.17)]
        m.add(mv(lathe(prof, 6, cap0=False, cap1=False), (-0.46 + i * 0.1, -0.42 + (i % 2) * 0.05, zt)), None,
              fcol=lambda f, src, col=col, cap=cap: (cap if band_of(f, src) >= 3 else col, ID_GLOSS))
    return station(m, zt + 0.08, (0.0, -0.565, CT))

def build_station_fish():
    """the fryer: a chrome well of golden oil with two baskets, ink handles to the cook; a draining tray."""
    m = Model('station_fish')
    st_base(m)
    fx = -0.2
    m.add(soft_box((fx, 0.0, CT), 0.36, 0.44, 0.17, 0.03, rc=0.07, k=2, n=1), 'chrome', ID_CHROME)
    zo = CT + 0.17
    m.add(mv(rr_lathe(rr_outline(0.3, 0.38, 0.05, 2), [(0.0, zo - 0.003), (-0.006, zo + 0.006)], cap0=False), (fx, 0, 0)),
          'mustard', ID_GLOSS)
    for sx in (-1, 1):
        bx = fx + sx * 0.155
        m.add(soft_box((bx, -0.04, zo - 0.06), 0.13, 0.27, 0.13, 0.02, rc=0.04, k=1, n=1), 'chrome', ID_CHROME)
        bar(m, (bx, 0.22, zo + 0.06), (bx, 0.46, zo + 0.2), 0.022, 'ink', ID_CLAY)
    m.add(soft_box((0.39, -0.05, CT), 0.2, 0.4, 0.03, 0.012, rc=0.04, k=1, n=1), 'chrome', ID_CHROME)          # tray
    return station(m, CT + 0.03, (0.0, -0.53, CT))

def build_station_sushi():
    """the sushi bar: an open steel table with a thick ink lacquer top (the wooden board, the rice and the fish stand out
    on it), a tub of rice, soy; lacquer boxes below."""
    m = Model('station_sushi')
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(rod([(sx * 0.52, sy * 0.51, 0.0), (sx * 0.52, sy * 0.51, 0.6)], 0.035, 6, ends=0.03, tip=0.012),
                  'chrome', ID_CHROME)
    m.add(soft_box((0, 0, 0.15), 0.56, 0.55, 0.035, 0.015, rc=0.05, k=1, n=1), 'chrome', ID_CHROME)
    m.add(soft_box((0, 0, 0.59), 0.61, 0.61, 0.075, 0.03, rc=0.07, k=2, n=1), 'ink', ID_GLOSS)
    zt = 0.665
    tub = [(0.15, 0.0), (0.172, 0.012), (0.178, 0.08), (0.17, 0.09), (0.15, 0.085)]
    m.add(mv(lathe(tub, 12, cap0=True, cap1=False), (0.36, -0.33, zt)), None,
          fcol=lambda f, src: ('chrome', ID_CHROME) if band_of(f, src) == 1 else ('wood', ID_CLAY))
    m.add(mv(lathe([(0.152, 0.083), (0.12, 0.11), (0.0, 0.122)], 12, cap0=False, cap1=False), (0.36, -0.33, zt)),
          'milk', ID_CLAY)
    m.add(mv(lathe([(0.035, 0.0), (0.04, 0.012), (0.04, 0.1), (0.022, 0.13), (0.018, 0.15), (0.0, 0.155)], 6, cap0=False,
                   cap1=False), (0.5, 0.42, zt)), None,
          fcol=lambda f, src: ('cherry', ID_GLOSS) if band_of(f, src) >= 3 else ('cream_lt', ID_GLOSS))
    m.add(soft_box((0.1, 0.05, 0.185), 0.2, 0.15, 0.1, 0.025, rc=0.04, k=1, n=1), 'cherry', ID_GLOSS)
    m.add(soft_box((0.12, 0.05, 0.285), 0.17, 0.13, 0.08, 0.025, rc=0.04, k=1, n=1), 'cream_lt', ID_GLOSS)
    return station(m, zt, (0.0, -0.5, zt))

def build_station_icecream():
    """the ice-cream bar: a mint chest of six colourful tubs under a cream rim, a cream shelf at the back where the
    cones stand."""
    m = Model('station_icecream')
    hw, hd = 0.6, 0.6
    plinth(m, hw, hd)
    m.add(soft_box((0, 0, 0.06), hw, hd, 0.54, 0.03, rc=0.06, k=2, n=1), 'mint', ID_GLOSS)
    m.add(rr_lathe(rr_outline(hw, hd, 0.06, 2), [(0.0, 0.4), (0.012, 0.41), (0.012, 0.44), (0.0, 0.45)], cap0=False,
                   cap1=False), 'chrome', ID_CHROME)                                                       # a trim band
    m.add(rr_lathe(rr_outline(hw + 0.01, hd + 0.01, 0.08, 2), [(-0.002, 0.57), (0.012, 0.6), (0.01, 0.66), (-0.012, 0.675),
                                                                (-0.04, 0.665), (-0.052, 0.63)], cap0=False, cap1=False),
          'cream_lt', ID_GLOSS)                                                                            # the rim
    flavours = ['milk', 'cherry_lt', 'wood_dk', 'mint_lt', 'mustard', 'cream']
    for i, col in enumerate(flavours):
        x, y = -0.37 + (i % 3) * 0.37, -0.36 + (i // 3) * 0.32
        m.add(mv(rr_lathe(rr_outline(0.17, 0.145, 0.04, 1), [(0.0, 0.6), (0.008, 0.655), (-0.01, 0.662)], cap0=False,
                          cap1=False), (x, y, 0)), 'chrome', ID_CHROME)
        m.add(mv(rr_lathe(rr_outline(0.155, 0.13, 0.05, 1), [(0.0, 0.64), (-0.02, 0.695), (-0.075, 0.712)], cap0=False),
                 (x, y, 0)), col, ID_GLOSS)
    m.add(soft_box((0, 0.44, 0.6), 0.58, 0.15, 0.26, 0.03, rc=0.05, k=2, n=1), 'cream_lt', ID_GLOSS)       # the shelf
    return station(m, 0.86, (0.0, -0.6, 0.665))

# ----------------------------------------------------------------------------------------------
# build + export
# ----------------------------------------------------------------------------------------------
BUILDERS = dict(
    fridge_1=build_fridge_1, fridge_2=build_fridge_2, fridge_3=build_fridge_3,
    counter=build_counter, counter_sink=build_counter_sink, counter_sink_splash=build_counter_sink_splash,
    counter_rack=build_counter_rack, counter_pot=build_counter_pot, counter_mixer=build_counter_mixer,
    counter_board=build_counter_board,
    wall_cabinet=build_wall_cabinet, shelf=build_shelf, shelf_deco=build_shelf_deco,
    prep_table=build_prep_table, prep_table_deco=build_prep_table_deco,
    crate_tomatoes=build_crate_tomatoes, crate_lettuce=build_crate_lettuce, crate_onions=build_crate_onions,
    crate_potatoes=build_crate_potatoes,
    station_burger=build_station_burger, station_hotdog=build_station_hotdog, station_doner=build_station_doner,
    station_pizza=build_station_pizza, station_noodle=build_station_noodle, station_fish=build_station_fish,
    station_sushi=build_station_sushi, station_icecream=build_station_icecream,
)
BUDGET = dict(fridge_1=600, fridge_2=700, fridge_3=1000, counter=600, counter_sink=800, counter_sink_splash=900,
              counter_rack=1000, counter_pot=900, counter_mixer=1000, counter_board=900, wall_cabinet=400, shelf=500,
              shelf_deco=800, prep_table=600, prep_table_deco=1100, crate_tomatoes=550, crate_lettuce=550,
              crate_onions=600, crate_potatoes=550, station_burger=900, station_hotdog=1000, station_doner=1000,
              station_pizza=1100, station_noodle=1100, station_fish=900, station_sushi=900, station_icecream=1100)

if __name__ == '__main__':
    export_kit(BUILDERS, BUDGET, OUT, 'tools/blender/kitchen.py', ONLY, BLEND, REPORT)
