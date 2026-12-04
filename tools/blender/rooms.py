"""Ferdi's toy diner - the back rooms' kit: the office, the staff room, the terrace and the courier bay (Blender 5.3,
headless, fully procedural).

    blender -b --factory-startup -P tools/blender/rooms.py -- [--out assets/models/rooms.glb]
            [--only office_desk,locker] [--blend /tmp/rooms.blend] [--nodraco] [--report stats.json]

Builds the furniture of the last four rooms in the "toy diner" look of Ferdi's (idle4.html?look=toy,
design/ferdis-toy-look.md) and exports ONE Draco GLB, at the footprints and heights of today's pieces (world.js
FURNISH.office, .staff, .terrace, .bay), so nothing in the game moves.  What the other kits already have is reused by
the game, not modelled again here: the dining kit's round table, chairs, plant and pictures, the kitchen's counter and
shelf, the front kit's booth bench (the staff room's sofa).
Shares the modelling, occlusion, card and export code of tools/blender/diner.py and the small helpers of kitchen.py and
front.py (imported, not copied): the kit contract is the same (design doc, "Kit models"; COLOR_0 rgb palette + a
occlusion, the surface id in uv.x, a `toy_shadow` card as the second primitive, glTF front +Z).
Colours: the office is the building's one darker, richer room (wood, cherry, a little mustard for the brass and the
gold); the staff room plain and friendly (mint, wood, cream); the terrace leaf and cream under the parasols, wood and
mint; cherry only as an accent outside the office.
The office (the owner faces +Z from his chair, the desk's front, +Z, to the room):
  * `desk_sheet` (level 0: the desk under a dust sheet), `office_desk` (a wooden pedestal desk, its top at 0.87 m, the
    computer, keyboard, coffee and a banker's lamp on it), `desk_chair` (its seat at 0.47 m: world.js seats the owner at
    H.seat + 0.2);
  * `bookcase`, `bookcase_full` (level 2: more books, things on top), against the back wall;
  * `portrait_frame` (on the wall, origin at its back centre: the gold frame round Uncle Ferdi's portrait, which the
    game draws itself, a picture light over it and a plaque under it), `safe`, `floor_lamp`, `armchair`, `low_table`,
    `tv_console` (a 50s television on legs);
  * `rug_oval_2` .. `rug_oval_5`: the oval rug of each level (flat, 7 mm, no card).
The staff room:
  * `locker`, `locker_3` (level 3): 0.47 x 0.4 m, 1.35 m tall, their front +Z;
  * `table_wood` (round, its top at 0.55 m: also the terrace's, `table_wood_4` its enamel-topped level-4 variant there),
    `chair_bistro` (its seat at 0.27 m, chunky mint
    enamel: also the terrace's, with `chair_bistro_2` and `_3` as the parasols' tiers), `mug` (stands on a table);
  * `coffee_machine` (stands on the kitchen kit's counter), `coat_rack_uniforms`, `rug_staff` (flat), `tv_cabinet`.
The terrace:
  * `parasol`, `parasol_3` (level 3): stand on a table top (origin there; no card: the canopy's real shadow and the
    table's card do that work), leaf and cream gores;
  * `hedge`, `hedge_flowers` (level 3): the planter boxes along the street and the alley, 1.6 x 0.42 m;
  * `light_post` (2.7 m), `string_lights` (hangs from its two ends at y = 0, origin between them: 16 m of cable,
    eighteen bulbs of lamp glass that glow at night).
The courier bay:
  * `delivery_sign` (on the wall), `app_stand` (a kiosk with the app's screen), `tyres`, `tool_chest`,
    `coat_rack_helmets`, `hazard_stripe` (flat, at the garage door).
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from props import lathe, mv, xf, rotx, rotz, roty, band_of, seg_of, gl  # noqa: E402
from diner import (Model, soft_box, standing, rr_outline, rr_lathe, rod, blob, plate, pillow, fillet,  # noqa: E402
                   export_kit, ID_CLAY, ID_GLOSS, ID_LAMP, ID_CHROME, ID_FOLIAGE, ID_CLOTH)
from kitchen import SIDE, panel, bar, centre_wall, slab_prof  # noqa: E402
from front import by_col  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
OUT = os.path.abspath(_arg('--out', os.path.join(ROOT, 'assets', 'models', 'rooms.glb')))
ONLY = [s for s in (_arg('--only', '') or '').split(',') if s]
BLEND = _arg('--blend')
REPORT = _arg('--report')

V = Vector
PI = math.pi
DESK_TOP = 0.87      # the office desk's top (today's: Kenney's desk at the office's scale; the computer stands on it)
CHAIR_SEAT = 0.47    # the owner's seat (world.js syncStaff: a sitting member of staff is at H.seat + 0.2)
TABLE_TOP = 0.55     # scene facts: table tops (the staff room's table, the terrace's)
RUG_T = 0.007        # flat pieces: 7 mm, under the contact cards at 0.012

# ----------------------------------------------------------------------------------------------
# small helpers (Blender axes: front -Y, up +Z)
# ----------------------------------------------------------------------------------------------
def flat_rings(outline, bands, cap=None):
    """a flat piece over any closed outline [(p, n)] in bands from its edge in, [(inset, z, colour)] (front.flat_bands
    over a rounded rectangle; here an oval too): each band runs from the previous ring to this one, the innermost ring
    is closed flat (in `cap`, else the last band's colour).  Faces carry the colour (front.by_col)."""
    bm = bmesh.new()
    cl = bm.faces.layers.string.new('col')
    rings = [[bm.verts.new(V((p.x - n.x * d, p.y - n.y * d, z))) for p, n in outline] for d, z, _ in bands]
    N = len(outline)
    for j in range(1, len(rings)):
        for i in range(N):
            i1 = (i + 1) % N
            bm.faces.new((rings[j - 1][i], rings[j - 1][i1], rings[j][i1], rings[j][i]))[cl] = bands[j][2].encode()
    bm.faces.new(rings[-1])[cl] = (cap or bands[-1][2]).encode()
    return bm

def rug_bands(spec, t=RUG_T):
    """flat_rings' bands for a rug: spec [(colour, width)] from the rim in, the last colour the field's (width None):
    a bevelled rim in the first colour, then each band, then the field."""
    c0 = spec[0][0]
    bands, d = [(0.0, 0.0, c0), (0.008, t, c0)], 0.008
    for c, w in spec[:-1]:
        d += w
        bands.append((d, t, c))
    return bands       # (the field: flat_rings' cap, spec[-1][0])

def oval(rx, ry, n=32):
    """an ellipse in XY, counter-clockwise from the front: [(point, outward normal)]."""
    out = []
    for i in range(n):
        a = -PI / 2 + 2 * PI * i / n
        out.append((V((rx * math.cos(a), ry * math.sin(a), 0)), V((math.cos(a) / rx, math.sin(a) / ry, 0)).normalized()))
    return out

def dense(outline, step):
    """an outline with points added along its straight runs every `step` (room for folds)."""
    out = []
    for i, (p, n) in enumerate(outline):
        q, nq = outline[(i + 1) % len(outline)]
        out.append((p, n))
        L = (q - p).length
        if L > step * 1.3 and n.dot(nq) > 0.999:
            k = round(L / step)
            out += [(p.lerp(q, j / k), n.copy()) for j in range(1, k)]
    return out

def stroke(a, b, t, h):
    """a rounded stroke from a to b (in XY), t wide, standing h out along +Z with a bevelled top: the toy sign's
    letters are made of these."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    d = b - a
    L = d.length
    bm = rr_lathe(rr_outline(L / 2 + t / 2, t / 2, t / 2, 1), [(0.0, 0.0), (-t * 0.22, h)], cap0=False)
    xf(bm, rotz(math.atan2(d.y, d.x)))
    return mv(bm, (a + b) / 2)

def box_faces(x0, x1, y0, y1, z0, z1, faces=('top', 'front', 'left', 'right')):
    """an unbevelled box with only the faces the camera can see (a book on a shelf: its back is on the bookcase's
    back panel, its bottom on the shelf).  Faces carry 'band' 0 for the top, 1 for the rest."""
    bm = bmesh.new()
    bl = bm.faces.layers.int.new('band')
    v = {(i, j, k): bm.verts.new(V(((x0, x1)[i], (y0, y1)[j], (z0, z1)[k]))) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    quads = {'top': ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), 'front': ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
             'left': ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)), 'right': ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)),
             'back': ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)), 'bottom': ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0))}
    for f in faces:
        bm.faces.new([v[c] for c in quads[f]])[bl] = 0 if f == 'top' else 1
    return bm

def nub(c, r, s=(1, 1, 1)):
    """a small round thing (a knob, a caster, a button, a peg's tip): an icosahedron, 20 triangles (smooth normals make
    it read round at the few pixels it covers)."""
    return blob(c, r, 1, s)

def turned(bm, yaw):
    """a bmesh turned about Z (the pieces built facing -Y that face elsewhere)."""
    return xf(bm, rotz(yaw))

def mug(m, c, body='milk', band='mint', r=0.042, h=0.09, segs=7):
    """a chunky mug (a band round it, a thick handle on +x)."""
    prof = [(r * 0.85, 0.0), (r, 0.008), (r, h * 0.45), (r, h * 0.62), (r, h), (r * 0.86, h), (0.0, h - 0.012)]
    m.add(mv(lathe(prof, segs, cap0=False, cap1=False), c), None,
          fcol=lambda f, src: ('wood_dk', ID_CLAY) if band_of(f, src) >= 5 else
          ((band if band_of(f, src) == 2 else body), ID_GLOSS))
    x, y, z = c
    m.add(rod(fillet([(x + r - 0.006, y, z + h * 0.78), (x + r + 0.035, y, z + h * 0.74), (x + r + 0.035, y, z + h * 0.28),
                      (x + r - 0.006, y, z + h * 0.24)], 0.02, 1), 0.012, 5, ends=0.0, cap0=False, cap1=False), body, ID_GLOSS)

def tv_set(m, c, w=0.9, d=0.56, h=0.42):
    """a 50s television: a wooden cabinet with round corners, the screen (lamp glass: it glows at night) and a speaker
    on its front (-y), rabbit ears on top.  Plain: the camera sees the backs of both (the office's stands behind a wall)."""
    x, y, z = c
    m.add(soft_box((x, y, z), w / 2, d / 2, h, 0.05, rc=0.12, k=1, n=1), 'wood', ID_CLAY)
    yf = y - d / 2
    m.add(plate((x - 0.1, yf + 0.004, z + h * 0.5), w * 0.6, h * 0.66, rc=0.07, k=1, bump=0.014), 'mint_dk', ID_LAMP)
    m.add(plate((x + w * 0.34, yf + 0.002, z + h * 0.6), w * 0.15, h * 0.4, rc=0.03, k=1, bump=0.008), 'cream_dk', ID_CLAY)
    zt = z + h
    for sx in (-1, 1):
        m.add(rod([(x + 0.12, y + 0.05, zt - 0.01), (x + 0.12 + sx * 0.12, y + 0.08, zt + 0.15)], 0.02, 4, ends=0.0, cap0=False),
              'chrome', ID_CHROME)

def coat_rack(m, h=1.8):
    """a wooden standing rack: a round foot, the pole, a knob, four pegs (returns the pegs' tips)."""
    m.add(lathe([(0.26, 0.0), (0.22, 0.05), (0.08, 0.085), (0.045, 0.1)], 7, cap0=False, cap1=False), 'wood_dk', ID_CLAY)
    m.add(rod([(0, 0, 0.08), (0, 0, h)], 0.035, 6, ends=0.0, cap1=False), 'wood', ID_CLAY)
    m.add(blob((0, 0, h + 0.02), 0.055, 1), 'wood', ID_CLAY, crease=None)
    tips = []
    for k in range(4):
        a = PI / 4 + PI / 2 * k
        tip = V((0.16 * math.cos(a), 0.16 * math.sin(a), h - 0.04))
        m.add(rod([(0, 0, h - 0.13), tip], 0.022, 5, ends=0.0, cap0=False, cap1=False), 'wood_dk', ID_CLAY)
        m.add(nub(tip, 0.032), 'wood_dk', ID_CLAY, crease=None)
        tips.append((a, tip))
    return tips

def garment(m, a, tip, col, trim, h=0.62, w=0.34):
    """a jacket or an apron hanging from a peg (a soft slab, wider at its hem), facing out along the peg."""
    bm = rr_lathe(rr_outline(w / 2, h / 2, (0.05, 0.12, 0.12, 0.05), 1), pillow(0.07, 0.03, 0.0, 1)[0])
    for v in bm.verts:      # (narrower at the shoulders)
        v.co.x *= 0.78 + 0.22 * (0.5 - v.co.y / h)
    xf(bm, rotx(PI / 2))
    mv(bm, (0, 0.035, 0))
    xf(bm, rotz(a + PI / 2))
    out = V((math.cos(a), math.sin(a), 0))
    c = tip + out * 0.07 + V((0, 0, -h / 2 + 0.02))
    m.add(mv(bm, c), col, ID_CLOTH)
    if trim:
        m.add(blob(tip + out * 0.115 + V((0, 0, -0.05)), 0.05, 1, (1, 1, 0.7)), trim, ID_CLOTH, crease=None)

# ----------------------------------------------------------------------------------------------
# the office
# ----------------------------------------------------------------------------------------------
def build_desk_sheet():
    """level 0: the desk under a dust sheet, folds round its hem, the computer a lump under it."""
    m = Model('desk_sheet')
    ol = dense(rr_outline(0.92, 0.45, 0.12, 2), 0.24)
    s, acc = [], 0.0
    for i, (p, n) in enumerate(ol):
        s.append(acc)
        acc += (ol[(i + 1) % len(ol)][0] - p).length
    per = acc / round(acc / 0.32)       # (a whole number of folds round the hem)
    rings = [(0.05, 0.0, 0.035), (0.03, 0.16, 0.026), (0.0, 0.55, 0.008), (0.0, 0.76, 0.0), (-0.045, 0.83, 0.0),
             (-0.13, 0.85, 0.0)]
    bm = bmesh.new()
    R = []
    for off, z, fold in rings:
        R.append([bm.verts.new(V((p.x + n.x * (off + fold * math.sin(2 * PI * si / per)),
                                  p.y + n.y * (off + fold * math.sin(2 * PI * si / per)), z)))
                  for (p, n), si in zip(ol, s)])
    N = len(ol)
    for a, b in zip(R[:-1], R[1:]):
        for i in range(N):
            bm.faces.new((a[i], a[(i + 1) % N], b[(i + 1) % N], b[i]))
    bm.faces.new(R[-1])
    m.add(bm, 'cream_dk', ID_CLOTH, crease=None)
    m.add(soft_box((-0.3, 0.05, 0.8), 0.24, 0.17, 0.33, 0.12, rc=0.15, k=2, n=2), 'cream_dk', ID_CLOTH, crease=None)
    m.add(soft_box((0.42, -0.05, 0.84), 0.2, 0.14, 0.1, 0.04, rc=0.06, k=1, n=1), 'wood_lt', ID_CLAY)    # a box left on it
    m.extras = dict(level=0)
    m.ao.update(dist=0.4)
    m.shadow.update(margin=0.2, gain=1.6, spokes=12)
    return m

def build_office_desk():
    """a wooden pedestal desk on dark kicks, raised panels on the side the room sees (+Z), a leather blotter; a cream
    computer (its screen to the owner, -Z), the keyboard, a mug of coffee, a banker's lamp, a brass name plate."""
    m = Model('office_desk')
    zt = DESK_TOP
    m.add(soft_box((0, 0, zt - 0.08), 0.84, 0.45, 0.08, 0.03, rc=0.09, k=2, n=1), 'wood', ID_CLAY)
    for sx in (-1, 1):
        x = sx * 0.58
        m.add(soft_box((x, 0.0, 0.0), 0.21, 0.36, 0.07, 0.02, rc=0.04, k=1, n=1), 'wood_dk', ID_CLAY)
        m.add(soft_box((x, 0.0, 0.05), 0.24, 0.39, zt - 0.12, 0.03, rc=0.05, k=1, n=1), 'wood', ID_CLAY)
        y = panel(m, x, -0.39, 0.43, 0.36, 0.58, 'wood_lt', ID_CLAY, t=0.02, re=0.008, rc=0.05)
        m.add(nub((x, y - 0.012, 0.62), 0.026), 'mustard', ID_GLOSS, crease=None)
    m.add(soft_box((0, -0.22, 0.24), 0.36, 0.025, 0.56, 0.012, rc=0.025, k=1, n=1), 'wood_dk', ID_CLAY)   # (between them)
    m.add(rr_lathe(rr_outline(0.36, 0.2, 0.04, 1), [(0.0, zt - 0.002), (-0.01, zt + 0.006)], cap0=False), 'cherry_dk', ID_CLOTH)
    # the computer: a cream box, its round back to the room, the screen (lamp glass) to the owner
    mx, my = -0.35, -0.08
    m.add(soft_box((mx, my, zt), 0.13, 0.1, 0.035, 0.014, rc=0.04, k=1, n=1), 'cream_dk', ID_GLOSS)
    m.add(soft_box((mx, my + 0.02, zt + 0.03), 0.22, 0.13, 0.34, 0.05, rc=0.06, k=2, n=1), 'cream_lt', ID_GLOSS)
    m.add(soft_box((mx, my - 0.13, zt + 0.08), 0.16, 0.08, 0.24, 0.06, rc=0.07, k=1, n=1), 'cream_lt', ID_GLOSS)
    m.add(mv(turned(plate((0, 0, 0), 0.34, 0.24, rc=0.05, k=2, bump=0.012), PI), (mx, my + 0.151, zt + 0.2)), 'mint_dk', ID_LAMP)
    m.add(soft_box((mx, 0.26, zt), 0.2, 0.07, 0.028, 0.012, rc=0.025, k=1, n=1), 'cream_lt', ID_GLOSS)    # keyboard
    m.add(mv(rr_lathe(rr_outline(0.17, 0.05, 0.02, 1), [(0.0, zt + 0.027), (-0.008, zt + 0.034)], cap0=False), (mx, 0.26, 0)),
          'cream_dk', ID_CLAY)
    mug(m, (0.65, -0.05, zt), 'milk', 'cherry', segs=6)
    # the banker's lamp: a brass foot and stem, a green glass shade lying along x (it glows at night)
    lx, ly = 0.5, -0.28
    m.add(mv(lathe([(0.08, 0.0), (0.08, 0.015), (0.05, 0.03), (0.0, 0.035)], 8, cap0=False, cap1=False), (lx, ly, zt)), 'mustard', ID_GLOSS)
    m.add(rod([(lx, ly, zt + 0.03), (lx, ly, zt + 0.24)], 0.02, 5, ends=0.0, cap0=False), 'mustard', ID_GLOSS)
    m.add(soft_box((lx, ly, zt + 0.23), 0.14, 0.065, 0.06, 0.03, rc=0.06, k=2, n=1, dome=0.02), 'mint_dk', ID_LAMP)
    m.add(soft_box((0.08, -0.36, zt), 0.12, 0.025, 0.05, 0.012, rc=0.02, k=1, n=1), 'wood_dk', ID_CLAY)   # name plate
    m.add(plate((0.08, -0.386, zt + 0.026), 0.19, 0.035, rc=0.012, k=1, bump=0.004), 'mustard', ID_GLOSS)
    m.extras = dict(top=zt, faces='+Z room')
    m.ao.update(dist=0.45)
    m.shadow.update(margin=0.2, gain=1.6, spokes=12)
    return m

def build_desk_chair():
    """the owner's swivel chair: an ink five-star foot on chrome casters, a chrome column, a buttoned seat and a tall
    back in brown leather, chrome arms with ink pads.  The sitter faces +Z."""
    m = Model('desk_chair')
    S = CHAIR_SEAT
    for k in range(5):
        a = PI / 2 + 2 * PI * k / 5
        d = V((math.cos(a), math.sin(a), 0))
        m.add(rod([(0, 0, 0.1), (d.x * 0.27, d.y * 0.27, 0.06), (d.x * 0.3, d.y * 0.3, 0.0)], 0.032, 5, ends=0.0, cap0=False, cap1=False),
              'ink', ID_CLAY)
    m.add(lathe([(0.075, 0.07), (0.08, 0.1), (0.04, 0.13), (0.034, 0.14), (0.034, S - 0.12), (0.06, S - 0.1)], 8,
                cap0=True, cap1=True), 'chrome', ID_CHROME)
    m.add(rr_lathe(rr_outline(0.25, 0.24, 0.1, 1), pillow(0.11, 0.045, S - 0.122, 1, dome=0.012)[0]), 'wood_dk', ID_GLOSS)
    yb = 0.27
    back = soft_box((0, 0, 0), 0.24, 0.3, 0.09, 0.04, rc=(0.07, 0.2, 0.2, 0.07), k=2, n=1, dome=0.012)
    m.add(standing(back, (0, yb + 0.09, 0.88), 0.12), 'wood_dk', ID_GLOSS)
    m.add(rod([(0, 0.12, S - 0.08), (0, 0.3, S - 0.04), (0, 0.33, 0.62)], 0.03, 5, ends=0.0), 'chrome', ID_CHROME)
    for sx in (-1, 1):
        x = sx * 0.27
        m.add(rod([(x * 0.85, 0.05, S - 0.04), (x, 0.05, S - 0.02), (x, 0.0, S + 0.16)], 0.022, 5, ends=0.0), 'chrome', ID_CHROME)
        m.add(soft_box((x, -0.02, S + 0.15), 0.035, 0.14, 0.04, 0.016, rc=0.03, k=1, n=1), 'ink', ID_CLAY)
        for z in (0.78, 0.98):
            m.add(nub((sx * 0.1, yb - 0.014 + (z - 0.88) * 0.12, z), 0.022, (1, 0.5, 1)), 'mustard', ID_GLOSS, crease=None)
    m.extras = dict(seat_top=S, faces='+Z', sitter='the owner, at H.seat + 0.2')
    m.ao.update(dist=0.35)
    m.shadow.update(margin=0.14, dist=0.5, gain=1.8)
    return m

def book_row(m, x0, x1, yf, z, rnd, cols, depth=(0.17, 0.22), height=(0.19, 0.27)):
    """books standing on a shelf from x0 to x1, their spines near its front edge (yf: the camera looks 44 degrees down
    and sees about 0.3 m into a shelf): page-coloured tops, coloured spines, no bevel (a book's edges are under a
    centimetre)."""
    x = x0
    while x < x1 - 0.035:
        w = rnd.uniform(0.035, 0.065)
        if x + w > x1:
            break
        dd, hh = rnd.uniform(*depth), rnd.uniform(*height)
        col = rnd.choice(cols)
        y0 = yf + rnd.uniform(0.0, 0.025)
        bm = box_faces(x, x + w, y0, y0 + dd, z, z + hh)
        m.add(bm, None, fcol=lambda f, src, col=col: ('cream_lt' if band_of(f, src) == 0 else col, ID_CLAY))
        x += w + rnd.uniform(0.0, 0.006)

def build_bookcase(full=False):
    """a wooden bookcase against the back wall (+y): a dark plinth, closed doors below, three open shelves of books
    above, a cornice; full (level 2): every shelf full, books lying on top, a brass trophy."""
    m = Model('bookcase_full' if full else 'bookcase')
    hw, hd, H = 0.92, 0.29, 1.82
    m.add(soft_box((0, 0.0, 0.0), hw - 0.06, hd - 0.03, 0.1, 0.02, rc=0.03, k=1, n=1), 'wood_dk', ID_CLAY)
    for sx in (-1, 1):
        m.add(soft_box((sx * (hw - 0.05), 0, 0.06), 0.05, hd, H - 0.14, 0.02, rc=0.03, k=1, n=1), 'wood', ID_CLAY)
    m.add(soft_box((0, 0, H - 0.09), hw, hd + 0.01, 0.09, 0.035, rc=0.05, k=1, n=1), 'wood', ID_CLAY)           # cornice
    m.add(soft_box((0, hd - 0.03, 0.7), hw - 0.08, 0.03, H - 0.8, 0.01, rc=0.01, k=1, n=1), 'wood_dk', ID_CLAY)  # back
    m.add(soft_box((0, 0, 0.08), hw - 0.08, hd - 0.02, 0.64, 0.02, rc=0.02, k=1, n=1), 'wood', ID_CLAY)          # cupboard
    for sx in (-1, 1):
        y = panel(m, sx * 0.42, -hd + 0.02, 0.4, 0.8, 0.54, 'wood_lt', ID_CLAY, t=0.02, re=0.008, rc=0.04)
        m.add(nub((sx * 0.06, y - 0.01, 0.48), 0.026), 'mustard', ID_GLOSS, crease=None)
    shelves = (0.72, 1.06, 1.4)
    for z in shelves[1:]:
        m.add(soft_box((0, -0.01, z - 0.035), hw - 0.08, hd - 0.02, 0.035, 0.012, rc=0.02, k=1, n=1), 'wood', ID_CLAY)
    rnd = random.Random(5 if full else 3)
    cols = ['cherry', 'cherry_dk', 'mint_dk', 'mint', 'cream', 'wood_lt', 'ink_lt', 'mustard']
    yb = -hd + 0.05
    if full:
        book_row(m, -hw + 0.12, 0.3, yb, shelves[0], rnd, cols)
        for z in shelves[1:]:
            book_row(m, -hw + 0.12, hw - 0.12, yb, z, rnd, cols)
        # books lying on top, a brass cup
        for i, (w, d, col) in enumerate(((0.26, 0.19, 'cherry_dk'), (0.24, 0.17, 'mint_dk'), (0.2, 0.15, 'cream'))):
            z, x = H + i * 0.045, -0.45 + i * 0.01
            m.add(box_faces(x - w / 2, x + w / 2, 0.02 - d / 2, 0.02 + d / 2, z, z + 0.045), None,
                  fcol=lambda f, src, col=col: ('cream_lt' if band_of(f, src) == 0 and col != 'cream' else col, ID_CLAY))
        cup = [(0.07, 0.0), (0.075, 0.02), (0.03, 0.05), (0.03, 0.09), (0.1, 0.16), (0.1, 0.23), (0.0, 0.2)]
        m.add(mv(lathe(cup, 7, cap0=False, cap1=False), (0.4, 0.02, H)), 'mustard', ID_GLOSS)
    else:
        book_row(m, -hw + 0.12, -0.1, yb, shelves[1], rnd, cols)
        book_row(m, 0.15, hw - 0.12, yb, shelves[2], rnd, cols)
        book_row(m, -hw + 0.12, 0.2, yb, shelves[0], rnd, cols)
    m.extras = dict(top=H, against='the wall behind (-Z)')
    m.ao.update(dist=0.4)
    m.shadow.update(margin=0.16, gain=1.5, spokes=12)
    return m

def build_bookcase_plain():
    return build_bookcase(False)

def build_bookcase_full():
    return build_bookcase(True)

FRAME = 1.1          # the portrait's frame outside (today's gold box) ...
FRAME_IN = 0.455     # ... and the opening's half width (the portrait is 0.95 square: its edge hides under the moulding)

def build_portrait_frame():
    """the gold frame round Uncle Ferdi's portrait (the picture is the game's own plane, 0.02 m out from the wall): a
    rounded moulding of two beads round a cove, a picture light over it, a brass plaque under it."""
    m = Model('portrait_frame', mount='wall', card=False)
    o = FRAME / 2
    d = o - FRAME_IN
    prof = [(-0.005, 0.0), (0.0, 0.03), (-0.018, 0.058), (-0.04, 0.056), (-0.058, 0.044), (-0.074, 0.054), (-d, 0.036),
            (-d, 0.024)]
    m.add(standing(rr_lathe(rr_outline(o, o, 0.07, 2), prof, cap0=False, cap1=False), (0, 0, 0)), 'mustard', ID_GLOSS)
    # the picture light: a brass arm out over the frame, a lamp-glass bar
    zl = o + 0.08
    for sx in (-1, 1):
        m.add(rod([(sx * 0.12, -0.022, o + 0.02), (sx * 0.12, -0.06, zl), (sx * 0.12, -0.13, zl)], 0.018, 5, ends=0.0, cap0=False),
              'mustard', ID_GLOSS)
    m.add(mv(xf(soft_box((0, 0, -0.2), 0.04, 0.04, 0.4, 0.018, rc=0.035, k=1, n=1), roty(PI / 2)), (0, -0.14, zl)), 'mustard', ID_GLOSS)
    m.add(mv(xf(soft_box((0, 0, -0.18), 0.022, 0.03, 0.36, 0.012, rc=0.02, k=1, n=1), roty(PI / 2)), (0, -0.14, zl - 0.035)),
          'cream_lt', ID_LAMP)
    # the plaque (the same distance under it: the frame stays at the piece's centre)
    m.add(standing(soft_box((0, 0, 0), 0.13, 0.035, 0.02, 0.008, rc=0.015, k=1, n=1), (0, 0.0, -zl)), 'mustard', ID_GLOSS)
    m.extras = dict(on='wall', size=[FRAME, FRAME], opening=round(2 * FRAME_IN, 3), picture_out=0.02,
                    frame=centre_wall(m, 0.0))       # (the frame's centre over the origin: the light and the plaque balance)
    m.ao.update(dist=0.1)
    m.centre = False
    return m

def build_safe():
    """a squat ink safe on chrome feet: a door with a brass line round it, a chrome dial and wheel, brass hinges and a
    plaque.  Its door is its front (+Z)."""
    m = Model('safe')
    hw, hd, H = 0.3, 0.33, 0.8
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(mv(lathe([(0.05, 0.0), (0.035, 0.06)], 5, cap0=False, cap1=False), (sx * 0.22, sy * 0.25, 0)), 'chrome', ID_CHROME)
    m.add(soft_box((0, 0, 0.05), hw, hd, H - 0.05, 0.05, rc=0.07, k=1, n=1), 'ink_lt', ID_GLOSS)
    yf = -hd
    m.add(plate((0, yf + 0.004, 0.44), 0.5, 0.6, rc=0.05, k=2, bump=0.012), 'mustard', ID_GLOSS)
    m.add(plate((0, yf - 0.004, 0.44), 0.46, 0.56, rc=0.045, k=2, bump=0.014), 'ink_lt', ID_GLOSS)
    dial = lathe([(0.075, 0.0), (0.075, 0.02), (0.05, 0.035), (0.0, 0.04)], 10, cap0=False, cap1=False)
    m.add(mv(xf(dial, rotx(PI / 2)), (0.06, yf - 0.016, 0.56)), 'chrome', ID_CHROME)
    for k in range(3):
        a = PI / 2 + 2 * PI * k / 3
        m.add(rod([(-0.1, yf - 0.02, 0.38), (-0.1 + 0.08 * math.cos(a), yf - 0.05, 0.38 + 0.08 * math.sin(a))], 0.02, 5,
                  ends=0.0, cap0=False), 'chrome', ID_CHROME)
    for z in (0.25, 0.63):
        m.add(rod([(-hw + 0.02, yf - 0.012, z - 0.05), (-hw + 0.02, yf - 0.012, z + 0.05)], 0.022, 6, ends=0.0), 'mustard', ID_GLOSS)
    m.add(plate((0.1, yf - 0.018, 0.68), 0.12, 0.05, rc=0.02, k=1, bump=0.006), 'mustard', ID_GLOSS)
    m.extras = dict(faces='+Z door')
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.15, gain=1.6)
    return m

def build_floor_lamp():
    """a standing lamp: a dark round foot, a chrome stem, a cream drum shade of lamp glass (it glows at night) banded
    in brass."""
    m = Model('floor_lamp')
    m.add(lathe([(0.16, 0.0), (0.17, 0.02), (0.14, 0.045), (0.05, 0.065), (0.03, 0.08)], 10, cap0=False, cap1=False), 'wood_dk', ID_GLOSS)
    m.add(rod([(0, 0, 0.07), (0, 0, 1.1)], 0.022, 6, ends=0.0, cap0=False), 'chrome', ID_CHROME)
    prof = [(0.2, 1.03), (0.208, 1.045), (0.2, 1.06), (0.168, 1.3), (0.172, 1.315), (0.16, 1.33), (0.0, 1.345)]
    m.add(lathe(prof, 12, cap0=True, cap1=False), None,
          fcol=lambda f, src: ('mustard', ID_GLOSS) if band_of(f, src) in (0, 1, 3, 4) else ('cream_lt', ID_LAMP))
    m.extras = dict(lamp=[0.0, 1.18, 0.0])
    m.ao.update(dist=0.25)
    m.shadow.update(margin=0.14, gain=1.7, spokes=10)
    return m

RUGS = {   # the office's oval rug per level: [(colour, width)] from the rim in, the field last (rug_bands)
    2: [('wood', 0.12), ('cream_lt', 0.04), ('cream_dk', None)],
    3: [('cream', 0.13), ('mustard', 0.05), ('mint_dk', 0.4), ('cream', 0.04), ('mint_dk', None)],
    4: [('mustard', 0.15), ('cream', 0.04), ('cherry_dk', 0.36), ('mustard', 0.04), ('cherry_dk', None)],
    5: [('mustard', 0.16), ('cherry_dk', 0.04), ('cream_lt', 0.32), ('mustard', 0.06), ('cherry', None)],
}
RUG_RX, RUG_RY = 1.75, 1.35     # today's oval rug (3.5 x 2.7 m)

def build_rug_oval(lv):
    m = Model(f'rug_oval_{lv}', card=False)
    m.add(flat_rings(oval(RUG_RX, RUG_RY, 28), rug_bands(RUGS[lv]), RUGS[lv][-1][0]), None, fcol=by_col)
    m.extras = dict(flat=True, top=RUG_T, level=lv)
    m.ao.update(dist=0.05)
    return m

def build_armchair():
    """a club armchair in mustard velvet: dark legs, a plump seat, rolled arms, a round-shouldered back, a cherry
    cushion.  It faces +Z."""
    m = Model('armchair')
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(rod([(sx * 0.4, sy * 0.33, 0.0), (sx * 0.37, sy * 0.31, 0.11)], 0.035, 6, ends=0.0, tip=0.01), 'wood_dk', ID_CLAY)
    m.add(soft_box((0, 0.0, 0.08), 0.43, 0.42, 0.2, 0.06, rc=0.1, k=1, n=1), 'mustard', ID_CLOTH)
    m.add(rr_lathe(rr_outline(0.28, 0.3, 0.1, 1), pillow(0.12, 0.05, 0.25, 1, dome=0.012)[0]), 'mustard', ID_CLOTH)
    for sx in (-1, 1):
        arm = soft_box((0, 0, 0), 0.42, 0.25, 0.15, 0.06, rc=(0.06, 0.2, 0.2, 0.06), k=2, n=1, M=SIDE)
        m.add(mv(arm, (sx * 0.425 - 0.075, 0.0, 0.33)), 'mustard', ID_CLOTH)
    back = soft_box((0, 0, 0), 0.5, 0.27, 0.17, 0.07, rc=(0.07, 0.22, 0.22, 0.07), k=2, n=1, dome=0.01)
    m.add(standing(back, (0, 0.44, 0.42), 0.08), 'mustard', ID_CLOTH)
    c = rr_lathe(rr_outline(0.14, 0.13, 0.08, 1), pillow(0.1, 0.045, 0.0, 1)[0], cap0=False)
    m.add(standing(c, (0.13, 0.27, 0.52), 0.35), 'cherry', ID_CLOTH)
    m.extras = dict(faces='+Z')
    m.ao.update(dist=0.35)
    m.shadow.update(margin=0.16, gain=1.6, spokes=12)
    return m

def build_low_table():
    """a 50s coffee table: a wooden top on splayed dark legs, two magazines."""
    m = Model('low_table')
    m.add(soft_box((0, 0, 0.215), 0.4, 0.25, 0.065, 0.028, rc=0.1, k=2, n=1), 'wood', ID_CLAY)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(rod([(sx * 0.33, sy * 0.19, 0.0), (sx * 0.27, sy * 0.14, 0.22)], 0.03, 6, ends=0.0, tip=0.008), 'wood_dk', ID_CLAY)
    for (x, y, yaw, col) in ((-0.12, 0.02, 0.15, 'mint_dk'), (-0.06, -0.02, -0.2, 'cream_lt')):
        z = 0.28 + (0.012 if col == 'cream_lt' else 0.0)
        m.add(mv(turned(box_faces(-0.1, 0.1, -0.13, 0.13, 0.0, 0.012, ('top', 'front', 'left', 'right', 'back')), yaw), (x, y, z)), col, ID_CLAY)
    m.extras = dict(top=0.28)
    m.ao.update(dist=0.25)
    m.shadow.update(margin=0.14, gain=1.7)
    return m

def build_tv_console():
    """the office's television on four splayed legs (its screen to +Z)."""
    m = Model('tv_console')
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(rod([(sx * 0.4, sy * 0.24, 0.0), (sx * 0.34, sy * 0.19, 0.16)], 0.03, 6, ends=0.0, tip=0.008), 'wood_dk', ID_CLAY)
    tv_set(m, (0, 0, 0.14), 0.94, 0.58, 0.4)
    m.extras = dict(faces='+Z screen')
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.14, gain=1.6)
    return m

# ----------------------------------------------------------------------------------------------
# the staff room
# ----------------------------------------------------------------------------------------------
LOCKER = dict(hw=0.235, hd=0.2, h=1.35)

def build_locker(tier):
    """a mint enamel locker: an ink kick, the door (cream from level 3) with three vents, a chrome handle; level 3 a
    name card and a brass number plate."""
    m = Model('locker_3' if tier == 3 else 'locker')
    hw, hd, H = LOCKER['hw'], LOCKER['hd'], LOCKER['h']
    m.add(soft_box((0, 0.0, 0), hw - 0.03, hd - 0.03, 0.07, 0.02, rc=0.03, k=1, n=1), 'ink', ID_CLAY)
    m.add(mv(rr_lathe(rr_outline(hw, hd, 0.04, 1), slab_prof(H - 0.05, 0.02, 0.05, 1)), (0, 0, 0.05)), 'mint', ID_GLOSS)
    door = 'cream_lt' if tier == 3 else 'mint'
    zc = 0.06 + (H - 0.09) / 2
    y = panel(m, 0, -hd, zc, 2 * hw - 0.06, H - 0.15, door, ID_GLOSS, t=0.016, re=0.007, rc=0.035)
    for i in range(3):
        m.add(plate((0, y + 0.002, H - 0.2 - i * 0.055), 0.24, 0.028, rc=0.014, k=1, bump=0.004),
              'chrome' if tier == 3 else 'mint_dk', ID_CHROME if tier == 3 else ID_GLOSS)
    bar(m, (0.15, y - 0.018, 0.6), (0.15, y - 0.018, 0.76), 0.018)
    if tier == 3:
        m.add(plate((0, y + 0.001, 0.98), 0.17, 0.075, rc=0.015, k=1, bump=0.004), 'milk', ID_CLAY)
        m.add(plate((-0.03, y - 0.002, 0.98), 0.08, 0.016, rc=0.008, k=1, bump=0.003), 'cherry', ID_CLAY)
        m.add(plate((0, y + 0.001, 0.25), 0.1, 0.06, rc=0.02, k=1, bump=0.005), 'mustard', ID_GLOSS)
    m.extras = dict(tier=tier, faces='+Z', slot=0.52)
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.12, gain=1.6, spokes=8)
    return m

def build_locker_1():
    return build_locker(1)

def build_locker_3():
    return build_locker(3)

SEAT = 0.27          # scene facts: seat tops (sim: H.seat)

def build_chair_bistro(tier):
    """the terrace's chair (and the staff room's): a chunky mint enamel chair (it has to read at the game's zoom next to
    the toy furniture, on a wooden floor): four splayed tube legs, a thick round seat pan, a wide bent back band on two
    uprights; tier 2 a leaf cushion on the seat, tier 3 a cream one on the back too.  Seat top at 0.27 m (the cushion's,
    where there is one); the sitter faces +Z.  Lighter than the dining chairs: up to eighteen stand on the terrace."""
    m = Model('chair_bistro' + ('' if tier == 1 else f'_{tier}'))
    zs = SEAT - (0.045 if tier > 1 else 0.0)        # the seat pan's top
    for sx in (-1, 1):
        m.add(rod([(sx * 0.2, -0.19, 0.0), (sx * 0.15, -0.14, zs - 0.06)], 0.034, 5, ends=0.0, tip=0.012, cap1=False), 'mint', ID_GLOSS)
        m.add(rod(fillet([(sx * 0.2, 0.19, 0.0), (sx * 0.15, 0.14, zs - 0.06), (sx * 0.17, 0.21, 0.62)], 0.07, 1), 0.034, 5,
                  ends=0.0, tip=0.012), 'mint', ID_GLOSS)
    seat = [(0.08, zs - 0.075), (0.22, zs - 0.075), (0.245, zs - 0.05), (0.245, zs - 0.022), (0.222, zs), (0.0, zs)]
    m.add(lathe(seat, 10, cap0=False, cap1=False), None,
          fcol=lambda f, src: ('mint_dk', ID_GLOSS) if band_of(f, src) == 0 else ('mint', ID_GLOSS))
    back = soft_box((0, 0, 0), 0.23, 0.09, 0.055, 0.022, rc=0.07, k=1, n=1)
    for v in back.verts:      # (bent round the sitter)
        v.co.z += 0.8 * v.co.x * v.co.x
    m.add(standing(back, (0, 0.255, 0.53), 0.12), 'mint', ID_GLOSS)
    if tier > 1:
        m.add(rr_lathe(rr_outline(0.2, 0.19, 0.16, 1), pillow(0.05, 0.022, SEAT - 0.056, 1, dome=0.006)[0], cap0=False),
              'leaf', ID_CLOTH)
    if tier > 2:
        c = soft_box((0, 0, 0), 0.19, 0.075, 0.045, 0.02, rc=0.06, k=1, n=1, dome=0.006)
        for v in c.verts:
            v.co.z += 0.8 * v.co.x * v.co.x
        m.add(standing(c, (0, 0.2, 0.53), 0.12), 'cream_lt', ID_CLOTH)
    m.extras = dict(seat_top=SEAT, seat=[0.0, SEAT, 0.0], faces='+Z', tier=tier)
    m.ao.update(dist=0.35)
    m.shadow.update(margin=0.14, dist=0.5, gain=2.0, gamma=0.8, contact=2.0, spokes=8)
    return m

def build_chair_bistro_1():
    return build_chair_bistro(1)

def build_chair_bistro_2():
    return build_chair_bistro(2)

def build_chair_bistro_3():
    return build_chair_bistro(3)

def build_table_wood(enamel=False):
    """a round wooden table (the staff room's, the terrace's; its parasol stands in the middle): a dark rounded rim
    round the top, four splayed legs; `enamel` (the terrace's from level 4): a milk enamel top in a mint rim."""
    m = Model('table_wood_4' if enamel else 'table_wood')
    zt = TABLE_TOP
    top = [(0.06, zt - 0.06), (0.41, zt - 0.06), (0.438, zt - 0.048), (0.445, zt - 0.028), (0.436, zt - 0.01), (0.415, zt),
           (0.0, zt)]
    face, rim = (('milk', ID_GLOSS), ('mint', ID_GLOSS)) if enamel else (('wood', ID_CLAY), ('wood_dk', ID_CLAY))
    m.add(lathe(top, 16, cap0=False, cap1=False), None, fcol=lambda f, src: face if band_of(f, src) >= 5 else rim)
    for k in range(4):
        a = PI / 4 + PI / 2 * k
        c, s = math.cos(a), math.sin(a)
        m.add(rod([(0.33 * c, 0.33 * s, 0.0), (0.24 * c, 0.24 * s, zt - 0.05)], 0.035, 6, ends=0.03, tip=0.01), 'wood_dk', ID_CLAY)
    m.extras = dict(top=zt, radius=0.445)
    m.ao.update(dist=0.5)
    m.shadow.update(gain=2.0, gamma=0.75)
    return m

def build_table_wood_1():
    return build_table_wood(False)

def build_table_wood_4():
    return build_table_wood(True)

def build_mug():
    m = Model('mug', mount='table')
    mug(m, (-0.0205, 0, 0), 'cream_lt', 'mint')     # (the handle on +x: the whole centred)
    m.extras = dict(on='table top')
    m.ao.update(dist=0.08)
    m.shadow.update(margin=0.04, dist=0.25, gain=1.7, near=0.03, spokes=6)
    m.centre = False
    return m

def build_coffee_machine():
    """a retro espresso machine on the coffee counter: a mint body on a chrome drip tray, a chrome dome with a brass
    finial, the group head and its ink handle to the room (+Z), two cups."""
    m = Model('coffee_machine', mount='table')
    m.add(soft_box((0, -0.06, 0), 0.2, 0.17, 0.04, 0.015, rc=0.04, k=1, n=1), 'chrome', ID_CHROME)
    m.add(soft_box((0, 0.07, 0), 0.2, 0.15, 0.34, 0.04, rc=0.07, k=2, n=1), 'mint', ID_GLOSS)
    m.add(mv(lathe([(0.135, 0.0), (0.1, 0.07), (0.04, 0.1), (0.0, 0.105)], 8, cap0=False, cap1=False), (0, 0.07, 0.34)),
          'chrome', ID_CHROME)
    m.add(nub((0, 0.07, 0.465), 0.035), 'mustard', ID_GLOSS, crease=None)
    m.add(mv(lathe([(0.05, 0.0), (0.055, 0.03), (0.045, 0.06)], 8, cap0=True, cap1=False), (0, -0.1, 0.17)), 'chrome', ID_CHROME)
    m.add(rod([(0, -0.1, 0.185), (0, -0.24, 0.17)], 0.02, 5, ends=0.0, cap0=False), 'ink', ID_CLAY)
    for x in (-0.11, 0.11):
        m.add(mv(lathe([(0.03, 0.0), (0.04, 0.01), (0.042, 0.05), (0.0, 0.045)], 6, cap0=False, cap1=False), (x, -0.1, 0.04)),
              'milk', ID_GLOSS)
    m.extras = dict(on='counter', faces='+Z')
    m.ao.update(dist=0.2)
    m.shadow.update(margin=0.08, dist=0.45, gain=1.7, near=0.04, spokes=8)
    m.centre = False
    return m

def build_coat_rack(kind):
    """the staff room's uniform rack (a cream jacket, a mint apron, a cream cap) and the bay's (two helmets and a
    courier's jacket)."""
    m = Model(f'coat_rack_{kind}')
    tips = coat_rack(m, 1.78 if kind == 'helmets' else 1.88)
    # (unturned, the fourth peg points at the camera (+x +z in the game), the second away from it; the game turns the
    # helmet rack half round)
    if kind == 'uniforms':
        garment(m, *tips[3], 'cream_lt', 'mint')
        garment(m, *tips[1], 'mint', None, h=0.7, w=0.3)
        a, tip = tips[0]
        m.add(mv(lathe([(0.1, 0.0), (0.105, 0.02), (0.08, 0.09), (0.0, 0.1)], 8, cap0=False, cap1=False),
                 tip + V((math.cos(a) * 0.05, math.sin(a) * 0.05, -0.02))), 'cream_lt', ID_CLOTH)
    else:
        garment(m, *tips[0], 'mint_dk', 'mint')
        for (a, tip), col in ((tips[1], 'cherry'), (tips[2], 'mint')):
            out = V((math.cos(a), math.sin(a), 0))
            c = tip + out * 0.1 + V((0, 0, -0.15))
            m.add(mv(lathe([(0.13, 0.0), (0.135, 0.03), (0.115, 0.11), (0.06, 0.16), (0.0, 0.17)], 8, cap0=False, cap1=False), c),
                  col, ID_GLOSS)
            m.add(mv(turned(plate((0, 0, 0), 0.17, 0.07, rc=0.03, k=1, bump=0.01), a + PI / 2), c + out * 0.12 + V((0, 0, 0.08))),
                  'ink_lt', ID_GLOSS)
    m.extras = dict(kind=kind)
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.14, gain=1.7, spokes=10)
    return m

def build_coat_rack_uniforms():
    return build_coat_rack('uniforms')

def build_coat_rack_helmets():
    return build_coat_rack('helmets')

def build_rug_staff():
    """the staff room's rug by the sofa, 1.8 x 2.7 m: a cream field, a mint border, a wood line, a mint line inside."""
    m = Model('rug_staff', card=False)
    spec = [('mint', 0.13), ('wood_lt', 0.04), ('cream', 0.18), ('mint', 0.04), ('cream', None)]
    m.add(flat_rings(rr_outline(0.9, 1.35, 0.18, 2), rug_bands(spec), spec[-1][0]), None, fcol=by_col)
    m.extras = dict(flat=True, top=RUG_T)
    m.ao.update(dist=0.05)
    return m

def build_tv_cabinet():
    """the staff room's television on a low wooden sideboard with mint doors (the set faces +Z)."""
    m = Model('tv_cabinet')
    m.add(soft_box((0, 0.0, 0), 0.43, 0.24, 0.07, 0.02, rc=0.04, k=1, n=1), 'ink', ID_CLAY)
    m.add(soft_box((0, 0, 0.05), 0.47, 0.27, 0.5, 0.03, rc=0.06, k=2, n=1), 'wood', ID_CLAY)
    for sx in (-1, 1):
        y = panel(m, sx * 0.225, -0.27, 0.29, 0.42, 0.36, 'mint', ID_GLOSS, t=0.018, re=0.008, rc=0.04)
        m.add(nub((sx * 0.06, y - 0.01, 0.36), 0.024), 'chrome', ID_CHROME, crease=None)
    tv_set(m, (0, 0.01, 0.55), 0.9, 0.56, 0.4)
    m.extras = dict(faces='+Z screen')
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.14, gain=1.6)
    return m

# ----------------------------------------------------------------------------------------------
# the terrace
# ----------------------------------------------------------------------------------------------
PARASOL_R = 0.95     # today's parasol: 1.9 m across, its rim 2.25 m and its top 2.65 m over the floor
PARASOL_TOP = 2.1    # (over the table top it stands on, at 0.55)

def build_parasol(tier):
    """a terrace parasol standing in its table (origin on the table top): a wooden pole, ten gores of leaf and cream
    cloth, a closed underside; level 3 a scalloped valance and a brass finial."""
    m = Model('parasol_3' if tier == 3 else 'parasol', mount='table', card=False)
    r, zt = PARASOL_R, PARASOL_TOP
    zr = zt - 0.43
    m.add(rod([(0, 0, -0.01), (0, 0, zt - 0.02)], 0.026, 6, ends=0.0, cap0=False, cap1=False), 'wood', ID_CLAY)
    gore = lambda k, inv=False: ('leaf' if (k % 2 == 0) != inv else 'cream_lt', ID_CLOTH)
    prof = [(r - 0.05, zr - 0.035), (r, zr - 0.012), (r + 0.008, zr + 0.012), (r * 0.74, zr + 0.17), (r * 0.42, zr + 0.31),
            (r * 0.12, zr + 0.41), (0.0, zt)]
    m.add(lathe(prof, 10, phase=0.0, cap0=False, cap1=False), None, fcol=lambda f, src: gore(seg_of(f, src)))
    m.add(lathe([(0.0, zr + 0.16), (r - 0.05, zr - 0.035)], 10, phase=0.0, cap0=False, cap1=False), 'cream', ID_CLOTH)
    m.add(nub((0, 0, zt - 0.012), 0.045), 'mustard' if tier == 3 else 'wood', ID_GLOSS if tier == 3 else ID_CLAY,
          crease=None)
    if tier == 3:
        # a scalloped valance under the rim, its panels the other way round
        bm = bmesh.new()
        sl = bm.faces.layers.int.new('seg')
        n = 10
        for k in range(n):
            a0, a1 = 2 * PI * k / n, 2 * PI * (k + 1) / n
            am = (a0 + a1) / 2
            pts = lambda a, rr, z: bm.verts.new(V((rr * math.cos(a), rr * math.sin(a), z)))
            ra = r + 0.012
            us = (0.0, 0.25, 0.5, 0.75, 1.0)
            rr = lambda u: ra * math.cos(PI / n) / math.cos(abs(u - 0.5) * 2 * PI / n)   # (on the straight edge of the gore)
            top = [pts(a0 + (a1 - a0) * u, rr(u), zr - 0.005) for u in us]
            bot = [pts(a0 + (a1 - a0) * u, rr(u), zr - dz) for u, dz in zip(us, (0.08, 0.125, 0.14, 0.125, 0.08))]
            for j in range(4):
                bm.faces.new((bot[j], bot[j + 1], top[j + 1], top[j]))[sl] = k
        m.add(bm, None, fcol=lambda f, src: gore(seg_of(f, src), True), crease=None)
    m.extras = dict(on='table top', radius=r, top=zt, tier=tier)
    m.ao.update(dist=0.3)
    m.centre = False
    return m

def build_parasol_1():
    return build_parasol(1)

def build_parasol_3():
    return build_parasol(3)

def build_hedge(flowers=False):
    """a wooden planter box along the terrace's edge (1.6 x 0.42 m, 0.42 m tall, a dark rim and foot) with a clipped
    hedge in it, a soft pill of leaves (its top at 0.74 m); level 3 in bloom."""
    m = Model('hedge_flowers' if flowers else 'hedge')
    hw, hd, h = 0.8, 0.21, 0.42
    box = [(-0.03, 0.0), (-0.012, 0.02), (-0.012, h - 0.07), (0.0, h - 0.055), (0.0, h - 0.012), (-0.014, h), (-0.045, h)]
    m.add(rr_lathe(rr_outline(hw, hd, 0.06, 1), box, cap0=False, cap1=False), None,
          fcol=lambda f, src: ('wood' if band_of(f, src) in (1,) else 'wood_dk', ID_CLAY))
    prof = [(-0.05, h - 0.06), (-0.012, h + 0.06), (-0.016, h + 0.2), (-0.07, h + 0.3), (-0.14, h + 0.33)]
    m.add(rr_lathe(rr_outline(hw - 0.06, hd - 0.02, hd - 0.02, 2), prof), 'leaf', ID_FOLIAGE, crease=None)
    if flowers:
        rnd = random.Random(9)
        cols = ['cream_lt', 'mustard', 'cherry_lt']
        for i in range(6):
            x = -0.55 + i * 0.22 + rnd.uniform(-0.03, 0.03)
            y = (-0.06, 0.03, -0.01)[i % 3] + rnd.uniform(-0.02, 0.02)
            z = h + 0.318 - 0.9 * max(0.0, abs(y) - 0.04) - (0.06 if abs(x) > 0.56 else 0.0)
            m.add(mv(lathe([(0.04, -0.012), (0.05, 0.012), (0.0, 0.034)], 5, cap0=False, cap1=False), (x, y, z)),
                  cols[i % 3], ID_GLOSS if cols[i % 3] != 'cream_lt' else ID_CLAY)
    m.extras = dict(top=round(h + 0.32, 3), flowers=flowers)
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.16, gain=1.5, spokes=8)
    return m

def build_hedge_plain():
    return build_hedge(False)

def build_hedge_flowers():
    return build_hedge(True)

POST_H = 2.62        # the string lights' hooks (today's poles are 2.7 m)

def build_light_post():
    """the post the string lights hang from: a stone foot, a square wooden post, a chrome cap with a hook ring."""
    m = Model('light_post')
    m.add(soft_box((0, 0, 0), 0.11, 0.11, 0.1, 0.03, rc=0.05, k=1, n=1), 'stone', ID_CLAY)
    m.add(soft_box((0, 0, 0.06), 0.05, 0.05, POST_H - 0.02, 0.02, rc=0.03, k=1, n=1), 'wood', ID_CLAY)
    m.add(mv(lathe([(0.07, 0.0), (0.075, 0.03), (0.05, 0.06), (0.0, 0.08)], 8, cap0=True, cap1=False), (0, 0, POST_H + 0.03)),
          'chrome', ID_CHROME)
    m.extras = dict(hook=POST_H)
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.12, gain=1.6, spokes=8)
    return m

STRING_SPAN = 16.0   # between the two posts (today's poles at x 11.6 and 27.6)
STRING_SAG = 0.42
BULBS = [12.0 + 0.9 * i - 19.6 for i in range(18)]    # today's bulbs: from x 12 every 0.9 m (the span's middle at 19.6)

def build_string_lights():
    """the terrace's festoon: a thin wood_dk cable sagging between the posts' hooks (its ends at y = 0, the origin between
    them; on the deck's own colour, it doesn't cut across it), eighteen big round bulbs of lamp glass (20 cm), warm white
    and mustard by turns, on ink_lt sockets, and between them small pennants of cloth, mint and cream by turns (their face
    to the camera): it reads as a festoon by day at the full view's zoom (bulbs alone read as a dotted line), lit at
    night (the game keeps it out of the shadow pass)."""
    m = Model('string_lights', mount='ceiling', card=False)
    L = STRING_SPAN / 2 - 0.05
    sag = lambda x: -0.02 - STRING_SAG * (1.0 - (x / L) ** 2)     # (the cable's top at y = 0 where it is hooked)
    xs = [-L + 2 * L * i / 18 for i in range(19)]
    m.add(rod([(x, 0, sag(x) + 0.004) for x in xs], 0.016, 4, ends=0.0), 'wood_dk', ID_CLAY)
    for k, x in enumerate(BULBS):
        z = sag(x)
        m.add(mv(lathe([(0.03, -0.075), (0.032, -0.03), (0.016, 0.0)], 4, cap0=False, cap1=False), (x, 0, z)), 'ink_lt', ID_CLAY)
        m.add(mv(lathe([(0.0, -0.29), (0.077, -0.268), (0.102, -0.196), (0.08, -0.12), (0.033, -0.072)], 5, cap0=False, cap1=False), (x, 0, z)),
              ('cream_lt', 'mustard')[k % 2], ID_LAMP)
    for k, (a, b) in enumerate(zip(BULBS[:-1], BULBS[1:])):       # the pennants, hanging from the cable between the bulbs
        a, b = a + 0.17, b - 0.17
        c = (a + b) / 2
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(V(p)) for p in ((a, -0.012, sag(a) - 0.01), (c, -0.012, sag(c) - 0.25), (b, -0.012, sag(b) - 0.01))])
        m.add(bm, ('mint', 'cream_lt')[k % 2], ID_CLOTH)
    m.extras = dict(span=STRING_SPAN, sag=STRING_SAG, bulbs=len(BULBS), hook=-0.02,
                    bulbs_at=[gl(V((x, 0, sag(x) - 0.196))) for x in BULBS])     # (each globe's centre: the game's glow at night)
    m.ao.update(dist=0.1)
    m.centre = False
    return m

# ----------------------------------------------------------------------------------------------
# the courier bay
# ----------------------------------------------------------------------------------------------
# DELIVERY in strokes: (x0, y0, x1, y1) in a letter's box, w wide, 1 tall (scaled to the sign's letter height)
LETTERS = {
    'D': [(0, 0, 0, 1), (0, 1, 0.6, 1), (0.6, 1, 1, 0.78), (1, 0.78, 1, 0.22), (1, 0.22, 0.6, 0), (0.6, 0, 0, 0)],
    'E': [(0, 0, 0, 1), (0, 1, 1, 1), (0, 0.5, 0.8, 0.5), (0, 0, 1, 0)],
    'L': [(0, 0, 0, 1), (0, 0, 1, 0)],
    'I': [(0.5, 0, 0.5, 1)],
    'V': [(0, 1, 0.5, 0), (0.5, 0, 1, 1)],
    'R': [(0, 0, 0, 1), (0, 1, 0.65, 1), (0.65, 1, 1, 0.8), (1, 0.8, 0.65, 0.52), (0.65, 0.52, 0, 0.52), (0.4, 0.52, 1, 0)],
    'Y': [(0, 1, 0.5, 0.5), (1, 1, 0.5, 0.5), (0.5, 0.5, 0.5, 0)],
}
SIGN_W, SIGN_H = 2.4, 0.6    # today's sign

def build_delivery_sign():
    """the bay's sign on the back wall: a cherry board, a cream line round it, DELIVERY in chunky raised cream
    letters (each made of rounded strokes)."""
    m = Model('delivery_sign', mount='wall', card=False)
    hw, hh = SIGN_W / 2, SIGN_H / 2
    lay = lambda bm: standing(bm, (0, 0, 0))
    m.add(lay(rr_lathe(rr_outline(hw, hh, 0.12, 2), [(-0.006, 0.0), (0.0, 0.014), (0.0, 0.034), (-0.016, 0.05)], cap0=False)),
          'cherry', ID_GLOSS)
    ring = flat_rings(rr_outline(hw - 0.045, hh - 0.045, 0.08, 2), [(0.0, 0.051, 'cream_lt'), (0.025, 0.051, 'cream_lt')])
    ring.faces.ensure_lookup_table()
    bmesh.ops.delete(ring, geom=[ring.faces[-1]], context='FACES_ONLY')       # (a line, not a plate)
    m.add(lay(ring), 'cream_lt', ID_GLOSS)
    word, lh, t = 'DELIVERY', 0.3, 0.062
    widths = {c: (0.1 if c == 'I' else 0.2) for c in word}
    gap = 0.075
    total = sum(widths[c] for c in word) + gap * (len(word) - 1)
    x = -total / 2
    for c in word:
        w = widths[c]
        for x0, y0, x1, y1 in LETTERS[c]:
            a = (x + t / 2 + x0 * (w - t), -lh / 2 + t / 2 + y0 * (lh - t))
            b = (x + t / 2 + x1 * (w - t), -lh / 2 + t / 2 + y1 * (lh - t))
            m.add(lay(mv(stroke(a, b, t, 0.018), (0, 0, 0.05))), 'cream_lt', ID_GLOSS)
        x += w + gap
    m.extras = dict(on='wall', size=[SIGN_W, SIGN_H], bottom=centre_wall(m, -hh))
    m.ao.update(dist=0.06)
    m.centre = False
    return m

def build_app_stand():
    """the delivery app's kiosk: an ink foot, a mint column, a cream top at 0.72 m, a tablet on a chrome arm tilted
    back, its screen of mint lamp glass with a cherry map pin (it faces +Z)."""
    m = Model('app_stand')
    m.add(lathe([(0.2, 0.0), (0.21, 0.02), (0.17, 0.05), (0.07, 0.07), (0.0, 0.075)], 10, cap0=False, cap1=False), 'ink', ID_GLOSS)
    m.add(soft_box((0, 0, 0.06), 0.085, 0.085, 0.6, 0.03, rc=0.06, k=2, n=1), 'mint', ID_GLOSS)
    m.add(soft_box((0, 0.0, 0.64), 0.25, 0.21, 0.08, 0.03, rc=0.08, k=2, n=1), 'cream', ID_GLOSS)
    m.add(rod([(0, 0.08, 0.72), (0, 0.1, 0.86)], 0.022, 5, ends=0.0, cap0=False), 'chrome', ID_CHROME)
    tilt, c = 0.55, (0, 0.13, 0.98)
    m.add(standing(soft_box((0, 0, 0), 0.2, 0.15, 0.03, 0.012, rc=0.035, k=1, n=1), c, tilt), 'ink_lt', ID_GLOSS)
    m.add(standing(mv(rr_lathe(rr_outline(0.17, 0.12, 0.02, 1), [(0.0, 0.0), (-0.006, 0.004)], cap0=False), (0, 0, 0.03)), c, tilt),
          'mint_lt', ID_LAMP)
    pin = rr_lathe(rr_outline(0.03, 0.04, (0.005, 0.03, 0.03, 0.005), 1), [(0.0, 0.0), (-0.006, 0.006)], cap0=False)
    m.add(standing(mv(pin, (0.03, 0.01, 0.034)), c, tilt), 'cherry', ID_GLOSS)
    m.extras = dict(top=0.72, faces='+Z screen')
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.14, gain=1.7, spokes=10)
    return m

def build_tyres():
    """three motor tyres stacked (the top one shows its hole), ink rubber, a lighter sidewall.  Plain: they stand behind
    the bay's front wall from the camera."""
    m = Model('tyres')
    for i in range(3):
        z = i * 0.185
        if i == 2:
            prof = [(0.27, 0.0), (0.32, 0.05), (0.32, 0.13), (0.27, 0.18), (0.2, 0.178), (0.16, 0.12), (0.16, 0.06)]
        else:
            prof = [(0.27, 0.0), (0.32, 0.05), (0.32, 0.13), (0.27, 0.18), (0.2, 0.182)]
        side = (3, 4) if i == 2 else (3,)       # (the sidewall's top: lighter)
        m.add(mv(lathe(prof, 10, cap0=False, cap1=False), (0, 0, z)), None,
              fcol=lambda f, src, side=side: ('ink_lt' if band_of(f, src) in side else 'ink', ID_CLAY))
    m.extras = dict(count=3)
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.16, gain=1.6)
    return m

def build_tool_chest():
    """a cherry tool chest on casters against the back wall: three rows of drawers with chrome bars, a wooden top,
    a small ink toolbox on it."""
    m = Model('tool_chest')
    hw, hd = 0.55, 0.27
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.add(nub((sx * (hw - 0.07), sy * (hd - 0.06), 0.035), 0.035), 'ink', ID_CLAY, crease=None)
    m.add(soft_box((0, 0, 0.05), hw - 0.01, hd - 0.01, 0.45, 0.03, rc=0.05, k=1, n=1), 'cherry', ID_GLOSS)
    for z, xs, w in ((0.39, (-0.255, 0.255), 0.48), (0.27, (-0.255, 0.255), 0.48), (0.13, (0.0,), 0.99)):
        for x in xs:
            y = panel(m, x, -hd + 0.01, z, w, 0.1 if z > 0.2 else 0.15, 'cherry_lt', ID_GLOSS, t=0.016, re=0.007, rc=0.025)
            bar(m, (x - 0.1, y - 0.018, z), (x + 0.1, y - 0.018, z), 0.017)
    m.add(soft_box((0, 0, 0.5), hw, hd, 0.05, 0.02, rc=0.05, k=1, n=1), 'wood', ID_CLAY)
    m.add(soft_box((0.25, 0.04, 0.55), 0.16, 0.08, 0.1, 0.025, rc=0.03, k=1, n=1), 'ink_lt', ID_GLOSS)
    m.add(rod(fillet([(0.17, 0.04, 0.64), (0.17, 0.04, 0.69), (0.33, 0.04, 0.69), (0.33, 0.04, 0.64)], 0.03, 1), 0.016, 5,
              ends=0.0, cap0=False, cap1=False), 'chrome', ID_CHROME)
    m.extras = dict(top=0.55, faces='+Z')
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.15, gain=1.6, spokes=12)
    return m

def build_hazard_stripe():
    """the hazard stripe at the garage door, 0.4 x 2.4 m, flat: mustard bars slanting across an ink strip."""
    m = Model('hazard_stripe', card=False)
    t = RUG_T
    m.add(flat_rings(rr_outline(0.2, 1.2, 0.04, 1), [(0.0, 0.0, 'ink'), (0.0, t * 0.6, 'ink'), (0.006, t, 'ink')]), None, fcol=by_col)
    bm = bmesh.new()
    w, s, n = 0.14, 0.32, 7
    span = (n - 1) * s + 0.11 + w
    for i in range(n):
        y0 = -span / 2 + i * s
        q = [bm.verts.new(V(p)) for p in ((-0.15, y0, t + 0.0012), (0.15, y0 + 0.11, t + 0.0012), (0.15, y0 + 0.11 + w, t + 0.0012),
                                           (-0.15, y0 + w, t + 0.0012))]
        bm.faces.new(q)
    m.add(bm, 'mustard', ID_GLOSS)
    m.extras = dict(flat=True, top=t)
    m.ao.update(dist=0.05)
    return m

# ----------------------------------------------------------------------------------------------
# build + export
# ----------------------------------------------------------------------------------------------
BUILDERS = dict(
    desk_sheet=build_desk_sheet, office_desk=build_office_desk, desk_chair=build_desk_chair,
    bookcase=build_bookcase_plain, bookcase_full=build_bookcase_full, portrait_frame=build_portrait_frame,
    safe=build_safe, floor_lamp=build_floor_lamp, **{f'rug_oval_{lv}': (lambda lv=lv: build_rug_oval(lv)) for lv in RUGS},
    armchair=build_armchair, low_table=build_low_table, tv_console=build_tv_console,
    locker=build_locker_1, locker_3=build_locker_3, table_wood=build_table_wood_1, table_wood_4=build_table_wood_4,
    chair_bistro=build_chair_bistro_1,
    chair_bistro_2=build_chair_bistro_2, chair_bistro_3=build_chair_bistro_3, mug=build_mug,
    coffee_machine=build_coffee_machine, coat_rack_uniforms=build_coat_rack_uniforms, rug_staff=build_rug_staff,
    tv_cabinet=build_tv_cabinet,
    parasol=build_parasol_1, parasol_3=build_parasol_3, hedge=build_hedge_plain, hedge_flowers=build_hedge_flowers,
    light_post=build_light_post, string_lights=build_string_lights,
    delivery_sign=build_delivery_sign, app_stand=build_app_stand, tyres=build_tyres, tool_chest=build_tool_chest,
    coat_rack_helmets=build_coat_rack_helmets, hazard_stripe=build_hazard_stripe,
)
BUDGET = dict(**{f'rug_oval_{lv}': 330 for lv in RUGS}, desk_sheet=540, office_desk=1250, desk_chair=710,
              bookcase=1000, bookcase_full=1420, portrait_frame=420, safe=350, floor_lamp=260, armchair=660,
              low_table=250, tv_console=270, locker=240, locker_3=310, table_wood=380, table_wood_4=380,
              chair_bistro=360, chair_bistro_2=440, chair_bistro_3=520, mug=140, coffee_machine=330,
              coat_rack_uniforms=410, rug_staff=140, tv_cabinet=420, parasol=170, parasol_3=250, hedge=210,
              hedge_flowers=300, light_post=170, string_lights=1100, delivery_sign=590, app_stand=400, tyres=300,
              tool_chest=620, coat_rack_helmets=470, hazard_stripe=60)

if __name__ == '__main__':
    export_kit(BUILDERS, BUDGET, OUT, 'tools/blender/rooms.py', ONLY, BLEND, REPORT)
