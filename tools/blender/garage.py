"""Ferdi's toy diner - the garage kit: the couriers' motors, Victor's food truck, the tour van, the mailbox by the door
and a few small things the game used to make from primitives (Blender 5.3, headless, fully procedural).

    blender -b --factory-startup -P tools/blender/garage.py -- [--out assets/models/garage.glb]
            [--only motor_vespetta,mailbox] [--blend /tmp/garage.blend] [--nodraco] [--report stats.json]

Builds what drives, parks and stands about in the "toy diner" look of Ferdi's (idle4.html?look=toy,
design/ferdis-toy-look.md) and exports ONE Draco GLB, at the sizes and places of today's pieces (world.js vehicle,
syncBikes, the mailbox, the scaffolding, the tips), so nothing in the game moves.
Shares the modelling, occlusion, card and export code of tools/blender/diner.py and the small helpers of kitchen.py,
front.py and rooms.py (imported, not copied): the kit contract is the same (design doc, "Kit models"; COLOR_0 rgb
palette + a occlusion, the surface id in uv.x, a `toy_shadow` card as the second primitive, glTF front +Z).
One thing more: what turns (a wheel, an axle's pair of wheels, the mailbox's flag) is a PART.  Every face carries its
part in TEXCOORD_0.v as (part + 0.5) / 16 in glTF's v (0 the body, 1.. the parts; Blender's v is 1 - that); the extras
`parts` give each part's pivot, [x, y, z] in glTF axes, and every part turns about the x axis.  The game makes one
skinned mesh of a model (a bone per part: one draw call, the wheels turning) - js/idle4/garage.js.
The motors (`motor_rustbucket`, `motor_zippy`, `motor_vespetta`, `motor_volt`, `motor_viper`: the game's five upgrade
tiers): toy scooters at the game's scale, front +Z, origin on the ground midway between the axles (parts 1 the front
wheel, 2 the rear).  Each is built round the courier as people.py poses him in `drive` (the hips 0.29 m down, the legs
straight out, the hands forward to the bars): extras `seat` is where his origin goes, so that his bottom rests on the
cushion, his soles on the back of the leg shield and his mittens round the grips; the delivery box behind him clears his
helmet.  From a tired, mismatched moped with a taped cardboard box to a glossy sports scooter with chrome, twin lamps and
a windscreen: a dull body, then mint, cherry, white, ink; more gloss, chrome and lamps each tier.
Victor's truck (`food_truck`): a chunky food truck in his own colours (a small rival palette, below, kept to his things),
its serving hatch and awning on +x (the side the camera sees when it drives up and parks across the street), GRISTLE
BURGER over the hatch in lamp-glass letters (lit at night), a burger mascot sign on the roof; parts 1 and 2 its axles.
The tour van (`tour_van`): a friendly two-tone minibus, guests in its windows, luggage on the roof; parts 1 and 2 its
axles.  The mailbox (`mailbox`): a cherry mailbox on a wooden post, its flag (part 1) modelled up (the game turns it down
by -90 degrees about x when there is no mail).  The small things: `tip` (three coins and a folded note), `puff` (a dust
cloud), the scaffolding's `scaffold_post` and `scaffold_tube` (a 1 m module, stretched by the game).
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from props import lathe, mv, xf, rotx, rotz, roty, band_of  # noqa: E402
import diner as _dn  # noqa: E402
from diner import (Model, soft_box, standing, rr_outline, rr_lathe, pillow, rod, blob, fillet, export_kit,  # noqa: E402
                   ID_CLAY, ID_GLOSS, ID_GLASS, ID_LAMP, ID_CHROME, ID_CLOTH)
from rooms import nub, stroke, box_faces  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
OUT = os.path.abspath(_arg('--out', os.path.join(ROOT, 'assets', 'models', 'garage.glb')))
ONLY = [s for s in (_arg('--only', '') or '').split(',') if s]
BLEND = _arg('--blend')
REPORT = _arg('--report')

V = Vector
PI = math.pi

# Victor's colours (Gristle Burger, the rival): a deep plum and a sour lime, the villain's pair, apart from Ferdi's
# cherry, cream and mint and still a soft toy's colours; three values each, as the locked palette.  On his truck only
# (the kit check refuses them anywhere else).
RIVAL = {'rival_plum_lt': '#8a5aa3', 'rival_plum': '#663a80', 'rival_plum_dk': '#43264f',
         'rival_lime_lt': '#dbe36c', 'rival_lime': '#b9c63a', 'rival_lime_dk': '#7f8c22'}
_dn.PAL.update(RIVAL)
# the people's skin and hair colours (people.py PPL), for the tour van's guests in its windows
_saved, sys.argv = sys.argv, [sys.argv[0]]
from people import PPL  # noqa: E402
sys.argv = _saved
_dn.PAL.update({k: v for k, v in PPL.items() if k.startswith(('skin_', 'hair_'))})

def P(x, f, z):
    """a point from (side, forward, up): Blender's front is -Y."""
    return V((x, -f, z))

# ----------------------------------------------------------------------------------------------
# shapes (Blender axes: front -Y, up +Z)
# ----------------------------------------------------------------------------------------------
def soft_outline(pts, r, k=2):
    """a closed polygon [(u, v)] (counter-clockwise) with its corners rounded (radius r, or one per corner; k steps a
    corner), as rr_lathe's outline: [(point, outward normal)] in XY.  Concave corners are rounded the other way."""
    pts = [V((p[0], p[1], 0)) for p in pts]
    rs = list(r) if hasattr(r, '__len__') else [r] * len(pts)
    if sum(a.x * b.y - b.x * a.y for a, b in zip(pts, pts[1:] + pts[:1])) < 0:     # (clockwise: turned round)
        pts, rs = pts[::-1], rs[::-1]
    n = len(pts)
    out = []
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        d0, d1 = (b - a), (c - b)
        L0, L1 = d0.length, d1.length
        d0.normalize()
        d1.normalize()
        n0, n1 = V((d0.y, -d0.x, 0)), V((d1.y, -d1.x, 0))
        th = math.atan2(d0.x * d1.y - d0.y * d1.x, d0.dot(d1))
        if abs(th) < 1e-3 or rs[i] <= 0:
            out.append((b, (n0 + n1).normalized()))
            continue
        t = min(rs[i] * math.tan(abs(th) / 2), 0.45 * L0, 0.45 * L1)
        rr = t / math.tan(abs(th) / 2)
        p0 = b - d0 * t
        cen = p0 - n0 * rr if th > 0 else p0 + n0 * rr
        for j in range(k + 1):
            ang = th * j / k
            ca, sa = math.cos(ang), math.sin(ang)
            nn = V((n0.x * ca - n0.y * sa, n0.x * sa + n0.y * ca, 0))
            out.append((cen + nn * rr if th > 0 else cen - nn * rr, nn))
    return out

def slab(pts, a0, a1, re, rc=0.06, k=2, axis='x', n=1):
    """a soft slab: a silhouette [(u, v)] (counter-clockwise) with its corners rounded (rc) swept from a0 to a1 along
    an axis with every edge rounded (re).  axis 'x': the side silhouette (u forward, v up), thickness across x; 'f':
    the front silhouette (u x, v up), thickness along forward; 'z': the plan (u x, v forward), thickness up."""
    prof, _ = pillow(a1 - a0, re, a0, n)
    bm = rr_lathe(soft_outline(pts, rc, k), prof)
    if axis == 'x':      # local (u, v, w) -> Blender (-w, -u, v): x across, f = u, z = v
        M = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        for v in bm.verts:
            v.co.z = -v.co.z      # (so that a0..a1 runs along +x)
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    elif axis == 'f':    # local (u, v, w) -> Blender (u, -w, v): x = u, f = w, z = v
        M = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    else:                # local (u, v, w) -> Blender (u, -v, w) mirrored: x = u, f = v, z = w
        M = Matrix(((1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    return xf(bm, M)

def decal(pts, x, k=0, r=0.0):
    """a flat sticker on a side face at x (a silhouette [(f, z)] facing +x if x > 0, else -x): one polygon, a few
    triangles (a stripe, a band, a star on a box's side)."""
    out = soft_outline(pts, r, k) if k else [(V((p[0], p[1], 0)), None) for p in pts]
    if sum(a[0].x * b[0].y - b[0].x * a[0].y for a, b in zip(out, out[1:] + out[:1])) < 0:
        out = out[::-1]
    bm = bmesh.new()
    vs = [bm.verts.new(P(x, p.x, p.y)) for p, _ in out]
    f = bm.faces.new(vs if x < 0 else vs[::-1])
    bmesh.ops.triangulate(bm, faces=[f])
    return bm

def arc_pts(c, r0, r1, a0, a1, n):
    """a band of an annulus in a plane (u, v): outer arc from a0 to a1, inner back (counter-clockwise)."""
    o = [(c[0] + r1 * math.cos(a0 + (a1 - a0) * i / n), c[1] + r1 * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    i_ = [(c[0] + r0 * math.cos(a1 - (a1 - a0) * i / n), c[1] + r0 * math.sin(a1 - (a1 - a0) * i / n)) for i in range(n + 1)]
    return o + i_

def about_x(bm, c):
    """a lathe built about +Z turned to run along +x (a wheel, a lamp turned sideways), then moved to c."""
    xf(bm, roty(PI / 2))
    return mv(bm, c)

def facing_f(bm, c):
    """a lathe built about +Z turned to look forward (-Y: a headlamp), then moved to c."""
    xf(bm, rotx(PI / 2))
    return mv(bm, c)

def facing_back(bm, c):
    """a lathe built about +Z turned to look back (+Y: a tail lamp), then moved to c."""
    xf(bm, rotx(-PI / 2))
    return mv(bm, c)

# ----------------------------------------------------------------------------------------------
# a model with turning parts
# ----------------------------------------------------------------------------------------------
class Rig(Model):
    """a kit model with parts that turn: add(..., part=k) puts what it adds on part k (0 the body); `pivots` {k:
    (Blender point)}; every part turns about x.  The part goes into TEXCOORD_0.v (glTF: (k + 0.5) / 16) and the pivots
    into the extras `parts`; a wheel's occlusion is made the same all round its axle (it turns)."""
    def __init__(self, name, mount='floor', card=True):
        super().__init__(name, mount, card)
        self.pl = self.bm.faces.layers.int.new('part')
        self.pivots = {}
        self.round_parts = set()

    def add(self, src, col, mid=ID_CLAY, fcol=None, crease=75.0, part=0):
        self.bm.faces.ensure_lookup_table()
        n0 = len(self.bm.faces)
        super().add(src, col, mid, fcol, crease)
        if part:
            self.bm.faces.ensure_lookup_table()
            for i in range(n0, len(self.bm.faces)):
                self.bm.faces[i][self.pl] = part
        return self

    def bake_ao(self, tree):
        super().bake_ao(tree)
        bm, pl, cl = self.bm, self.pl, self.cl
        for k in self.round_parts:
            c = self.pivots[k]
            groups = {}
            for f in bm.faces:
                if f[pl] != k:
                    continue
                for l in f.loops:
                    p = l.vert.co
                    key = (round(p.x, 3), round(math.hypot(p.y - c.y, p.z - c.z), 3))
                    groups.setdefault(key, []).append(l)
            for ls in groups.values():
                a = sum(l[cl][3] for l in ls) / len(ls)
                for l in ls:
                    q = l[cl]
                    l[cl] = (q[0], q[1], q[2], a)

    def finish(self, col):
        if self.pivots:
            self.extras['parts'] = [[round(p.x, 4), round(p.z, 4), round(-p.y, 4)] for _, p in sorted(self.pivots.items())]
        ob = super().finish(col)
        me = ob.data
        at = me.attributes.get('part')
        uv = me.uv_layers[0].data
        for p in me.polygons:
            k = at.data[p.index].value if at else 0
            for li in p.loop_indices:
                uv[li].uv = (uv[li].uv[0], 1.0 - (k + 0.5) / 16.0)
        if at:
            me.attributes.remove(at)
        return ob

def wheel(m, part, f, R, W, tyre='ink', hub='chrome', hub_id=ID_CHROME, x=0.0, segs=10, rim=0.6, wall=None, z=None, sides=(-1, 1)):
    """a chunky toy wheel on part `part`: a fat round tyre (radius R, W wide) about an axle along x at (x, f, z = R),
    a domed hub cap on each of its `sides` (radius rim * R; a car's wheels have none inside); `wall`: a whitewall ring."""
    z = R if z is None else z
    ri, hw = R * rim, W / 2
    prof = [(ri, -hw + 0.01), (R * 0.86, -hw), (R, -hw * 0.45), (R, hw * 0.45), (R * 0.86, hw), (ri, hw - 0.01)]
    m.add(about_x(lathe(prof, segs, 0.0, cap0=False, cap1=False), P(x, f, z)), None, part=part,   # (a corner at the bottom: on the ground)
          fcol=lambda fc, src: ((wall, ID_GLOSS) if wall and band_of(fc, src) in (0, 4) else (tyre, ID_CLAY)))
    for s in sides:
        cap = [(ri + 0.004, 0.0), (ri * 0.8, 0.026), (0.0, 0.04)]
        bm = lathe(cap, segs, 0.0, cap0=False, cap1=False)
        if s < 0:
            xf(bm, rotx(PI))
        m.add(about_x(mv(bm, (0, 0, s * (hw - 0.012))), P(x, f, z)), hub, hub_id, part=part)
    m.pivots[part] = P(x, f, z)
    m.round_parts.add(part)

# ----------------------------------------------------------------------------------------------
# the couriers' motors
# ----------------------------------------------------------------------------------------------
# The rider (people.py, `drive`, measured from people.glb): his origin at the seat point, his bottom 0.045 m under it
# (the torso's lowest point), his soles 0.32 to 0.34 m in front of it between 0.06 m under and 0.15 m over it, his
# mittens round (+-0.296, +0.167, +0.225), his helmet from 0.31 m up, 0.39 m behind and 0.43 m either side.
AX = 0.56                      # the axles, +-0.56 m from the origin (a 1.12 m wheelbase)
SEAT_F, CUSHION = -0.22, 0.555  # the seat point's forward place; the cushion's top under the rider's bottom
SEAT_Z = CUSHION + 0.045        # the seat point (the rider's origin)
GRIP = (0.296, SEAT_F + 0.225, SEAT_Z + 0.167)   # the mittens' centre (x, f, z)
SHIELD_F = SEAT_F + 0.35        # the back face of the leg shield (the soles at 0.32 to 0.34)

def leg_shield(m, col, inner, mid=ID_GLOSS, top=0.82, hw=0.23, t=0.06, lean=0.0):
    """the leg shield in front of the rider's legs: a tall soft plate across the scooter (front silhouette), its back
    face at SHIELD_F, its inside (the rider's side) in `inner`."""
    pts = [(-hw + 0.04, 0.24), (hw - 0.04, 0.24), (hw, 0.5), (hw - 0.03, top - 0.05), (0.0, top + 0.02), (-hw + 0.03, top - 0.05), (-hw, 0.5)]
    bm = slab(pts, SHIELD_F, SHIELD_F + t, 0.025, rc=[0.04, 0.04, 0.12, 0.1, 0.14, 0.1, 0.12], k=1, axis='f')
    if lean:
        for v in bm.verts:
            v.co.y -= lean * (v.co.z - 0.24)
    m.add(bm, None, fcol=lambda f, src: ((inner, mid) if f.normal.y > 0.5 else (col, mid)))

def cowl(m, col, mid=ID_GLOSS, hw=0.24, tail=-0.9, top=0.52, bottom=0.26, bulge=0.0):
    """the rear body under the seat (a soft egg seen from the side), from the floorboard back to the tail; the rear
    wheel turns inside it, only its lower part showing."""
    pts = [(-0.02, bottom), (-0.02, top - 0.04), (-0.3, top), (tail + 0.2, top - 0.01), (tail, top - 0.12), (tail + 0.04, bottom + 0.06),
           (tail + 0.2, bottom - 0.01), (-AX - 0.26, bottom - 0.02), (-AX + 0.26, bottom - 0.02)]
    bm = slab(pts, -hw, hw, 0.075, rc=[0.03, 0.08, 0.2, 0.16, 0.1, 0.1, 0.06, 0.0, 0.0], k=2, axis='x')
    if bulge:        # (fuller at the bottom: a classic scooter's side panels)
        for v in bm.verts:
            w = max(0.0, min(1.0, (top - v.co.z) / (top - bottom)))
            v.co.x *= 1.0 + bulge * w * (1 - w) * 4
    m.add(bm, col, mid)

def floorboard(m, col='ink_lt', mat='ink'):
    """the step-through floor between the body and the shield, a rubber mat on it."""
    m.add(soft_box(P(0, (SHIELD_F - 0.02) / 2 - 0.03, 0.22), 0.16, (SHIELD_F + 0.06) / 2, 0.08, 0.025, rc=0.04, k=1, n=1), col, ID_GLOSS)
    c = (SHIELD_F - 0.02) / 2 - 0.03
    m.add(box_faces(-0.13, 0.13, -(c + SHIELD_F / 2), -(c - SHIELD_F / 2), 0.3, 0.306, ('top',)), mat, ID_CLAY)

def cushion(m, col, mid=ID_CLOTH, hw=0.16, f0=-0.52, f1=0.0, piping=None):
    """the saddle on the body, its top at CUSHION."""
    h = 0.07
    m.add(slab([(f0, CUSHION - h), (f1, CUSHION - h), (f1, CUSHION - 0.01), (f1 - 0.08, CUSHION), (f0 + 0.06, CUSHION)],
               -hw, hw, 0.03, rc=[0.0, 0.0, 0.05, 0.06, 0.05], k=1, axis='x'), col, mid)
    if piping:
        m.add(rod([P(-hw + 0.01, f0 + 0.04, CUSHION - 0.035), P(-hw + 0.01, f1 - 0.04, CUSHION - 0.035)], 0.012, 4, ends=0.0), piping, ID_GLOSS)
        m.add(rod([P(hw - 0.01, f0 + 0.04, CUSHION - 0.035), P(hw - 0.01, f1 - 0.04, CUSHION - 0.035)], 0.012, 4, ends=0.0), piping, ID_GLOSS)

def front_end(m, R, col, mid=ID_GLOSS, fender_col=None, fork='chrome', fork_id=ID_CHROME, column_top=0.86, dent=0.0):
    """the front wheel's fender (a soft arc over the wheel), the fork down to the axle and the steering column up
    to the headset over the shield."""
    c = (AX, R)
    pts = arc_pts(c, R + 0.025, R + 0.075, math.radians(10), math.radians(150), 4)
    bm = slab(pts, -0.085, 0.085, 0.02, rc=[0.02, 0, 0, 0, 0.02, 0.02, 0, 0, 0, 0.02], k=1, axis='x')
    if dent:
        for v in bm.verts:
            if -v.co.y > AX:
                v.co.z -= dent * (-v.co.y - AX)
    m.add(bm, fender_col or col, mid)
    for x in (-0.07, 0.07):
        m.add(rod([P(x, AX, R), P(x, AX - 0.06, R + 0.2)], 0.022, 5, ends=0.0), fork, fork_id)
    m.add(rod([P(0, AX - 0.07, R + 0.18), P(0, SHIELD_F + 0.11, column_top - 0.06)], 0.045, 6, ends=0.0), col, mid)
    return P(0, SHIELD_F + 0.11, column_top)

def bars(m, head, col='chrome', mid=ID_CHROME, grip='ink', grip_id=ID_CLAY, r=0.022, rise=0.06):
    """the handlebar: from the headset back over the shield to the grips round the rider's mittens."""
    gx, gf, gz = GRIP
    for s in (-1, 1):
        pts = fillet([head + V((s * 0.05, 0, 0.0)), P(s * 0.16, gf + 0.12, gz + rise), P(s * (gx - 0.06), gf, gz)], 0.06, 1)
        m.add(rod(pts, r, 4, ends=0.0, cap0=False, cap1=False), col, mid)
        m.add(rod([P(s * (gx - 0.07), gf, gz), P(s * (gx + 0.07), gf, gz)], 0.03, 5, ends=0.0), grip, grip_id)

def headlamp(m, c, r=0.06, bezel='chrome', bezel_id=ID_CHROME, glass='cream_lt', depth=0.05):
    """a round headlamp looking forward: a bezel ring round a lamp-glass dome (it glows at night)."""
    m.add(facing_f(lathe([(r + 0.012, -depth), (r + 0.018, 0.0), (r, 0.006)], 10, cap0=True, cap1=False), c), bezel, bezel_id)
    m.add(facing_f(lathe([(r, 0.004), (r * 0.7, 0.024), (0.0, 0.03)], 10, cap0=False, cap1=False), c), glass, ID_LAMP)

def tail_lamp(m, c, r=0.04, col='cherry_lt'):
    m.add(facing_back(lathe([(r, -0.01), (r, 0.01), (r * 0.6, 0.022), (0.0, 0.026)], 8, cap0=False, cap1=False), c), col, ID_LAMP)

def box_on_rack(m, f0, f1, z0, h, hw, body, lid, body_id=ID_GLOSS, lid_id=ID_GLOSS, rc=0.05, re=0.035, lid_h=0.06, rack='chrome',
                rack_id=ID_CHROME):
    """the delivery box behind the rider on a rack over the tail: a soft box, its lid a size bigger on top."""
    cf = (f0 + f1) / 2
    hd = (f0 - f1) / 2
    for x in (-hw + 0.05, hw - 0.05):
        m.add(rod([P(x, -0.42, CUSHION - 0.06), P(x, f1 - 0.02, z0 - 0.02)], 0.016, 4, ends=0.0), rack, rack_id)
    m.add(soft_box(P(0, cf, z0 - 0.03), hw + 0.01, hd + 0.01, 0.03, 0.012, rc=0.03, k=1, n=1), rack, rack_id)
    m.add(soft_box(P(0, cf, z0), hw, hd, h - lid_h, re, rc=rc, k=1, n=1), body, body_id)
    m.add(soft_box(P(0, cf, z0 + h - lid_h - 0.004), hw + 0.012, hd + 0.012, lid_h, 0.025, rc=rc + 0.01, k=1, n=1), lid, lid_id)
    return cf, hd

def mirror(m, s, col='chrome', mid=ID_CHROME, head=None):
    gx, gf, gz = GRIP
    a = P(s * (gx - 0.1), gf + 0.04, gz + 0.02)
    b = P(s * (gx - 0.02), gf + 0.09, gz + 0.26)
    m.add(rod([a, b], 0.012, 4, ends=0.0), col, mid)
    m.add(about_x(lathe([(0.0, -0.022), (0.06, -0.012), (0.06, 0.012), (0.0, 0.022)], 7, cap0=False, cap1=False), b + V((0, 0, 0.03))),
          col, mid)

def motor_base(m, R, W, tyre, hub, hub_id, wall=None, segs=10):
    wheel(m, 1, AX, R, W, tyre, hub, hub_id, wall=wall, segs=segs)
    wheel(m, 2, -AX, R, W, tyre, hub, hub_id, wall=wall, segs=segs)

def finish_motor(m):
    m.extras.update(seat=[0.0, round(SEAT_Z, 4), round(SEAT_F, 4)], grip=[round(GRIP[0], 3), round(GRIP[2], 3), round(GRIP[1], 3)],
                    cushion=round(CUSHION, 4), shield=round(SHIELD_F, 4))
    m.centre = False
    m.ao.update(dist=0.3)
    m.shadow.update(margin=0.16, gain=1.5, dist=0.8, spokes=12)
    return m

def build_motor_rustbucket():
    """tier 1: a tired old moped, put together from what was lying about: a faded cream_dk body with rust (wood)
    patches, a mint_dk shield off another bike, a dented fender, a patched saddle, one small dull lamp, thin wheels, a
    cardboard box taped onto a bent rack."""
    m = Rig('motor_rustbucket')
    motor_base(m, 0.19, 0.1, 'ink_lt', 'wood', ID_CLAY)
    floorboard(m, 'stone', 'ink_lt')
    cowl(m, 'cream_dk', ID_CLAY, hw=0.22, tail=-0.84, top=0.5, bottom=0.28)
    for x, f, z, r in ((0.22, -0.45, 0.36, 0.07), (-0.22, -0.7, 0.4, 0.05), (0.22, -0.72, 0.35, 0.045), (-0.22, -0.3, 0.36, 0.06)):
        s = 1 if x > 0 else -1
        m.add(mv(xf(lathe([(r, 0.0), (r * 0.6, 0.008), (0.0, 0.01)], 7, cap0=False, cap1=False), roty(s * PI / 2)), P(x + s * 0.005, f, z)),
              'wood', ID_CLAY)
    cushion(m, 'ink_lt', ID_CLOTH, hw=0.14, f0=-0.5, f1=-0.02)
    for a in (0.5, -0.5):     # a tape cross over a split in the saddle
        m.add(mv(xf(soft_box((0, 0, 0), 0.025, 0.09, 0.01, 0.004, rc=0.01, k=1, n=1), rotz(a)), P(0.0, -0.3, CUSHION - 0.002)), 'cream_dk', ID_CLAY)
    leg_shield(m, 'mint_dk', 'mint_dk', ID_CLAY, top=0.79, hw=0.21)
    head = front_end(m, 0.19, 'cream_dk', ID_CLAY, fender_col='stone', fork='chrome_dk', fork_id=ID_CLAY, dent=0.25)
    m.add(soft_box(head + V((0, 0, -0.07)), 0.075, 0.07, 0.11, 0.03, rc=0.04, k=1, n=1), 'cream_dk', ID_CLAY)
    headlamp(m, head + V((0, -0.08, -0.02)), r=0.045, bezel='chrome_dk', bezel_id=ID_CLAY, glass='cream_dk')
    bars(m, head, 'chrome_dk', ID_CLAY, grip='ink_lt', rise=0.03)
    cf, hd = box_on_rack(m, -0.6, -1.0, 0.58, 0.4, 0.23, 'cream_dk', 'cream_dk', ID_CLAY, ID_CLAY, rc=0.02, re=0.015, lid_h=0.05,
                         rack='chrome_dk', rack_id=ID_CLAY)
    m.add(soft_box(P(0, cf, 0.58 + 0.4 - 0.002), 0.06, hd + 0.02, 0.008, 0.003, rc=0.01, k=1, n=1), 'wood_lt', ID_GLOSS)   # parcel tape
    for s in (-1, 1):
        m.add(soft_box(P(s * 0.232, cf, 0.58), 0.005, 0.06, 0.4, 0.003, rc=0.004, k=1, n=1), 'wood_lt', ID_GLOSS)
        m.add(mv(xf(standing(rr_lathe(rr_outline(0.07, 0.05, 0.01, 1), [(0.0, 0.0), (0.0, 0.004)], cap0=False), (0, 0, 0)), rotz(s * PI / 2)),
                 P(s * 0.234, cf - 0.08, 0.72)), 'milk', ID_CLAY)   # a shipping label
    tail_lamp(m, P(0, -0.86, 0.42), 0.03, 'cherry_dk')
    m.add(rod([P(-0.1, -0.2, 0.2), P(-0.12, -0.6, 0.18), P(-0.12, -0.82, 0.22)], 0.025, 5, ends=0.0), 'wood_dk', ID_CLAY)  # a rusty exhaust
    return finish_motor(m)

def build_motor_zippy():
    """tier 2: a neat little plastic scooter, new: a mint body with a milk stripe, a milk leg shield, a round lamp in
    a small fly screen, a mint_lt plastic box with a mint_dk lid."""
    m = Rig('motor_zippy')
    motor_base(m, 0.2, 0.13, 'ink', 'milk', ID_GLOSS)
    floorboard(m, 'mint_dk', 'ink')
    cowl(m, 'mint', ID_GLOSS, hw=0.24, tail=-0.86, top=0.5, bottom=0.27)
    for s in (-1, 1):   # a milk side stripe
        m.add(decal([(-0.1, 0.35), (-0.1, 0.39), (-0.7, 0.41), (-0.74, 0.37)], s * 0.243, 1, 0.02), 'milk', ID_GLOSS)
    cushion(m, 'ink', ID_CLOTH, hw=0.15, f0=-0.52, f1=-0.02)
    leg_shield(m, 'milk', 'mint_lt', ID_GLOSS, top=0.8, hw=0.22)
    head = front_end(m, 0.2, 'mint', ID_GLOSS, fender_col='milk', fork='chrome', fork_id=ID_CHROME)
    m.add(soft_box(head + V((0, 0, -0.08)), 0.09, 0.08, 0.13, 0.04, rc=0.05, k=2, n=1), 'mint', ID_GLOSS)
    headlamp(m, head + V((0, -0.09, -0.02)), r=0.055, bezel='milk', bezel_id=ID_GLOSS)
    m.add(standing(rr_lathe(rr_outline(0.09, 0.06, 0.04, 2), [(0.0, 0.0), (0.0, 0.012)], cap0=False), head + V((0, -0.06, 0.1)), tilt=0.35),
          'chrome_dk', ID_GLASS)   # the fly screen
    bars(m, head, 'chrome', ID_CHROME, grip='ink')
    box_on_rack(m, -0.6, -1.0, 0.58, 0.42, 0.24, 'mint_lt', 'mint_dk', ID_GLOSS, ID_GLOSS, rc=0.07, re=0.04)
    tail_lamp(m, P(0, -0.88, 0.42), 0.035)
    return finish_motor(m)

def build_motor_vespetta():
    """tier 3: the classic: a glossy cherry body with full side panels, a cream leg shield inside, chrome everywhere a
    classic has it (the horn grille, the shield's edge, the lamp's bezel, the rack, two round mirrors), whitewall
    tyres, a leather saddle with cream piping, a cherry box with a cream band."""
    m = Rig('motor_vespetta')
    motor_base(m, 0.21, 0.13, 'ink', 'chrome', ID_CHROME, wall='milk')
    floorboard(m, 'cream_dk', 'ink')
    cowl(m, 'cherry', ID_GLOSS, hw=0.26, tail=-0.88, top=0.51, bottom=0.25, bulge=0.12)
    cushion(m, 'wood_dk', ID_GLOSS, hw=0.16, f0=-0.52, f1=-0.02, piping='cream_lt')
    leg_shield(m, 'cherry', 'cream', ID_GLOSS, top=0.82, hw=0.235)
    m.add(rod([P(-0.2, SHIELD_F + 0.065, 0.55), P(-0.19, SHIELD_F + 0.068, 0.74), P(0.0, SHIELD_F + 0.068, 0.835),
               P(0.19, SHIELD_F + 0.068, 0.74), P(0.2, SHIELD_F + 0.065, 0.55)], 0.016, 4, ends=0.0), 'chrome', ID_CHROME)   # its chrome edge
    m.add(standing(rr_lathe(rr_outline(0.05, 0.07, 0.03, 2), [(0.0, 0.0), (0.0, 0.012), (-0.008, 0.02)], cap0=False), P(0, SHIELD_F + 0.064, 0.6)),
          'chrome', ID_CHROME)   # the horn grille
    head = front_end(m, 0.21, 'cherry', ID_GLOSS)
    m.add(soft_box(head + V((0, 0, -0.08)), 0.1, 0.09, 0.13, 0.045, rc=0.06, k=2, n=1), 'cherry', ID_GLOSS)
    headlamp(m, head + V((0, -0.1, -0.02)), r=0.06)
    bars(m, head, 'chrome', ID_CHROME, grip='ink')
    for s in (-1, 1):
        mirror(m, s)
    cf, hd = box_on_rack(m, -0.6, -1.02, 0.58, 0.44, 0.25, 'cherry', 'cream_lt', ID_GLOSS, ID_GLOSS, rc=0.06, re=0.04)
    for s in (-1, 1):   # a cream band round the box
        m.add(decal([(-0.63, 0.74), (-0.63, 0.81), (-0.99, 0.81), (-0.99, 0.74)], s * 0.253), 'cream_lt', ID_GLOSS)
    tail_lamp(m, P(0, -0.9, 0.42), 0.04)
    return finish_motor(m)

def build_motor_volt():
    """tier 4: a modern electric scooter, white: a smooth milk body with chrome_lt panels, a mint strip of lamp glass
    round the shield and the box (it glows at night), twin lamps, a clear windscreen, mint disc wheels, an insulated
    milk box with a chrome lid and a mustard bolt."""
    m = Rig('motor_volt')
    motor_base(m, 0.21, 0.15, 'ink', 'mint', ID_GLOSS)
    floorboard(m, 'chrome_lt', 'ink')
    cowl(m, 'milk', ID_GLOSS, hw=0.25, tail=-0.9, top=0.52, bottom=0.26)
    for s in (-1, 1):     # chrome_lt side panels and a mint light strip
        m.add(decal([(-0.08, 0.33), (-0.08, 0.43), (-0.72, 0.44), (-0.78, 0.34)], s * 0.253, 1, 0.04), 'chrome_lt', ID_GLOSS)
        m.add(rod([P(s * 0.255, -0.1, 0.455), P(s * 0.255, -0.75, 0.46)], 0.012, 4, ends=0.0), 'mint_lt', ID_LAMP)
    cushion(m, 'ink_lt', ID_CLOTH, hw=0.16, f0=-0.53, f1=-0.02)
    leg_shield(m, 'milk', 'chrome_lt', ID_GLOSS, top=0.83, hw=0.235)
    m.add(rod([P(-0.21, SHIELD_F + 0.066, 0.3), P(-0.215, SHIELD_F + 0.068, 0.6), P(-0.1, SHIELD_F + 0.068, 0.8), P(0.1, SHIELD_F + 0.068, 0.8),
               P(0.215, SHIELD_F + 0.068, 0.6), P(0.21, SHIELD_F + 0.066, 0.3)], 0.012, 4, ends=0.0), 'mint_lt', ID_LAMP)
    head = front_end(m, 0.21, 'milk', ID_GLOSS, fork='chrome_lt', fork_id=ID_GLOSS)
    m.add(soft_box(head + V((0, 0, -0.08)), 0.12, 0.09, 0.12, 0.05, rc=0.07, k=2, n=1), 'milk', ID_GLOSS)
    for s in (-1, 1):
        headlamp(m, head + V((s * 0.055, -0.1, -0.02)), r=0.04, bezel='chrome_lt', bezel_id=ID_GLOSS)
    m.add(standing(rr_lathe(rr_outline(0.13, 0.11, 0.06, 2), [(0.0, 0.0), (0.0, 0.012)], cap0=False), head + V((0, -0.05, 0.14)), tilt=0.45),
          'chrome_lt', ID_GLASS)   # the windscreen
    bars(m, head, 'chrome', ID_CHROME, grip='ink')
    cf, hd = box_on_rack(m, -0.6, -1.03, 0.58, 0.45, 0.25, 'milk', 'chrome_lt', ID_GLOSS, ID_CHROME, rc=0.08, re=0.05)
    for s in (-1, 1):
        m.add(decal([(-0.75, 0.88), (-0.84, 0.76), (-0.8, 0.76), (-0.86, 0.64), (-0.76, 0.79), (-0.8, 0.79)], s * 0.253), 'mustard', ID_GLOSS)   # a bolt
        m.add(rod([P(s * 0.252, -0.62, 0.6), P(s * 0.252, -1.01, 0.6)], 0.01, 4, ends=0.0), 'mint_lt', ID_LAMP)
    tail_lamp(m, P(0, -0.92, 0.42), 0.04)
    return finish_motor(m)

def build_motor_viper():
    """tier 5, the top: a glossy sports scooter, ink with cherry fairings and mustard pinstripes, wide tyres on chrome
    wheels, twin lamps under a tall smoked windscreen, chrome twin exhausts and a grab rail, a big ink box with a cherry
    lid, a mustard star and chrome rails."""
    m = Rig('motor_viper')
    motor_base(m, 0.22, 0.18, 'ink', 'chrome', ID_CHROME, segs=12)
    floorboard(m, 'ink_lt', 'ink')
    cowl(m, 'ink', ID_GLOSS, hw=0.27, tail=-0.92, top=0.52, bottom=0.24, bulge=0.08)
    for s in (-1, 1):     # cherry fairings and a mustard pinstripe
        m.add(decal([(-0.06, 0.32), (-0.06, 0.43), (-0.4, 0.44), (-0.8, 0.42), (-0.86, 0.33)], s * 0.273, 2, 0.06), 'cherry', ID_GLOSS)
        m.add(decal([(-0.08, 0.435), (-0.4, 0.445), (-0.82, 0.425), (-0.82, 0.44), (-0.4, 0.46), (-0.08, 0.45)], s * 0.2732), 'mustard', ID_GLOSS)
    cushion(m, 'ink_lt', ID_GLOSS, hw=0.17, f0=-0.55, f1=-0.02, piping='cherry')
    m.add(soft_box(P(0, -0.53, CUSHION - 0.02), 0.13, 0.04, 0.12, 0.03, rc=0.04, k=1, n=1), 'cherry', ID_GLOSS)   # the backrest
    leg_shield(m, 'ink', 'cherry', ID_GLOSS, top=0.84, hw=0.245)
    head = front_end(m, 0.22, 'ink', ID_GLOSS, fender_col='cherry')
    m.add(soft_box(head + V((0, 0, -0.09)), 0.14, 0.1, 0.14, 0.05, rc=0.07, k=2, n=1), 'cherry', ID_GLOSS)
    for s in (-1, 1):
        headlamp(m, head + V((s * 0.065, -0.11, -0.025)), r=0.045)
    m.add(standing(rr_lathe(rr_outline(0.15, 0.15, 0.08, 2), [(0.0, 0.0), (0.0, 0.012)], cap0=False), head + V((0, -0.06, 0.19)), tilt=0.5),
          'ink_lt', ID_GLASS)   # the tall smoked windscreen
    bars(m, head, 'chrome', ID_CHROME, grip='ink')
    for s in (-1, 1):
        mirror(m, s)
        m.add(rod([P(s * 0.17, -0.25, 0.2), P(s * 0.19, -0.6, 0.2), P(s * 0.2, -0.95, 0.27)], 0.035, 6, ends=0.0), 'chrome', ID_CHROME)  # exhausts
    m.add(rod(fillet([P(-0.2, -0.56, CUSHION - 0.03), P(-0.2, -0.62, CUSHION + 0.02), P(0.2, -0.62, CUSHION + 0.02), P(0.2, -0.56, CUSHION - 0.03)],
                     0.05, 2), 0.018, 5, ends=0.0), 'chrome', ID_CHROME)   # the grab rail
    cf, hd = box_on_rack(m, -0.63, -1.07, 0.58, 0.47, 0.27, 'ink', 'cherry', ID_GLOSS, ID_GLOSS, rc=0.08, re=0.05)
    for s in (-1, 1):     # a mustard star on each side, chrome rails along the lid
        star = []
        for i in range(10):
            a = PI / 2 + 2 * PI * i / 10
            r = 0.08 if i % 2 == 0 else 0.035
            star.append((cf + r * math.cos(a), 0.79 + r * math.sin(a)))
        m.add(decal(star, s * 0.273), 'mustard', ID_GLOSS)
        m.add(rod([P(s * 0.2, -0.66, 1.06), P(s * 0.2, -1.04, 1.06)], 0.014, 4, ends=0.0), 'chrome', ID_CHROME)
    tail_lamp(m, P(-0.1, -0.94, 0.42), 0.035)
    tail_lamp(m, P(0.1, -0.94, 0.42), 0.035)
    return finish_motor(m)

# ----------------------------------------------------------------------------------------------
# lettering: chunky square strokes on a board (a unit box per letter, strokes (x0, y0, x1, y1))
# ----------------------------------------------------------------------------------------------
GLYPH = {
    'G': [(1, 0.82, 0.72, 1), (0.72, 1, 0.28, 1), (0.28, 1, 0, 0.74), (0, 0.74, 0, 0.26), (0, 0.26, 0.28, 0), (0.28, 0, 0.72, 0),
          (0.72, 0, 1, 0.26), (1, 0.26, 1, 0.48), (1, 0.48, 0.55, 0.48)],
    'R': [(0, 0, 0, 1), (0, 1, 0.68, 1), (0.68, 1, 1, 0.78), (1, 0.78, 0.68, 0.52), (0.68, 0.52, 0, 0.52), (0.45, 0.52, 1, 0)],
    'I': [(0.5, 0, 0.5, 1)],
    'S': [(1, 0.84, 0.74, 1), (0.74, 1, 0.26, 1), (0.26, 1, 0, 0.78), (0, 0.78, 0.26, 0.54), (0.26, 0.54, 0.74, 0.46),
          (0.74, 0.46, 1, 0.22), (1, 0.22, 0.74, 0), (0.74, 0, 0.26, 0), (0.26, 0, 0, 0.16)],
    'T': [(0, 1, 1, 1), (0.5, 1, 0.5, 0)],
    'L': [(0, 1, 0, 0), (0, 0, 1, 0)],
    'E': [(0, 0, 0, 1), (0, 1, 1, 1), (0, 0.52, 0.8, 0.52), (0, 0, 1, 0)],
    'B': [(0, 0, 0, 1), (0, 1, 0.66, 1), (0.66, 1, 0.92, 0.78), (0.92, 0.78, 0.66, 0.53), (0, 0.53, 0.7, 0.53), (0.7, 0.53, 1, 0.27),
          (1, 0.27, 0.7, 0), (0.7, 0, 0, 0)],
    'U': [(0, 1, 0, 0.28), (0, 0.28, 0.28, 0), (0.28, 0, 0.72, 0), (0.72, 0, 1, 0.28), (1, 0.28, 1, 1)],
    'O': [(0.28, 0, 0.72, 0), (0.72, 0, 1, 0.28), (1, 0.28, 1, 0.72), (1, 0.72, 0.72, 1), (0.72, 1, 0.28, 1), (0.28, 1, 0, 0.72),
          (0, 0.72, 0, 0.28), (0, 0.28, 0.28, 0)],
    'F': [(0, 0, 0, 1), (0, 1, 1, 1), (0, 0.52, 0.75, 0.52)],
}

def square_stroke(a, b, t, h):
    """a chunky square stroke from a to b (in XY), t wide, standing h out along +Z (its ends t / 2 past a and b, so
    the strokes of a letter overlap at its corners): ten triangles."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    d = b - a
    L = d.length
    bm = rr_lathe([(V((sx * (L / 2 + t / 2), sy * t / 2, 0)), V((sx, sy, 0)).normalized()) for sx, sy in ((1, -1), (1, 1), (-1, 1), (-1, -1))],
                  [(0.0, 0.0), (-t * 0.15, h)], cap0=False)
    xf(bm, rotz(math.atan2(d.y, d.x)))
    return mv(bm, (a + b) / 2)

def lettering(m, text, x, f0, f1, z0, lh, col, mid, t=None, h=0.025, side=1, gap=0.28):
    """a word in raised square strokes on a side face at x (facing +x if side > 0), centred between f0 and f1 (the
    reading direction: from f1 to f0 on the +x side, so the words read from the front to the back on the -x side and
    from the back to the front on the +x side ... as seen from that side: left to right), letters lh tall."""
    t = t or lh * 0.2
    w = lh * 0.68
    widths = [(w * 0.3 if c == 'I' else w * 0.55 if c == ' ' else w) for c in text]
    total = sum(widths) + gap * w * (len(text) - 1)
    u = -total / 2
    for c, cw in zip(text, widths):
        for x0, y0, x1, y1 in GLYPH.get(c, []):
            sx0 = u + (0.5 * cw if c == 'I' else x0 * cw)
            sx1 = u + (0.5 * cw if c == 'I' else x1 * cw)
            st = square_stroke((sx0, y0 * lh), (sx1, y1 * lh), t, h)
            # the letter's plane (u right, v up, out +Z) -> the side face: u along -f on the +x side (seen from +x,
            # the back of the vehicle is on the right), up z, out +x
            M = Matrix(((0, 0, side, 0), (side, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
            xf(st, M)
            m.add(mv(st, P(x, (f0 + f1) / 2, z0)), col, mid)
        u += cw + gap * w

# ----------------------------------------------------------------------------------------------
# Victor's food truck and the tour van
# ----------------------------------------------------------------------------------------------
def body_side(pts, hw, re=0.1, rc=0.12, k=2):
    """a vehicle's body from its side silhouette [(f, z)], hw either side of the middle, every edge rounded."""
    return slab(pts, -hw, hw, re, rc=rc, k=k, axis='x')

def arch(f, z, r, n=5):
    """the points of a wheel arch cut into a side silhouette's bottom (from the back of the arch to its front)."""
    return [(f + r * math.cos(PI - PI * i / n), z + r * math.sin(PI - PI * i / n)) for i in range(n + 1)]

def axle_pair(m, part, f, R, W, track, tyre, hub, hub_id, segs=12, rim=0.55):
    """an axle's two wheels (one part: they turn together)."""
    for x in (-track, track):
        wheel(m, part, f, R, W, tyre, hub, hub_id, x=x, segs=segs, rim=rim, sides=(1 if x > 0 else -1,))
    m.pivots[part] = P(0, f, R)

TRUCK_AX, TRUCK_R = 1.75, 0.42

def burger_mascot(m, c, s=1.0):
    """the burger on Victor's roof: a big chunky burger sign with a scowl on its bun (both faces)."""
    cx, cy, cz = c
    def at(prof, segs=14, sx=1.0):
        bm = lathe(prof, segs, cap0=False, cap1=False)
        for v in bm.verts:
            v.co.x *= sx
        return mv(bm, (cx, cy, cz))
    sx = 0.72      # (a sign: flatter across the truck than along it)
    m.add(at([(0.0, 0.0), (0.5 * s, 0.02 * s), (0.56 * s, 0.1 * s), (0.54 * s, 0.17 * s)], sx=sx), 'wood_lt', ID_GLOSS)          # bun bottom
    m.add(at([(0.54 * s, 0.17 * s), (0.62 * s, 0.2 * s), (0.62 * s, 0.31 * s), (0.5 * s, 0.33 * s)], sx=sx), 'wood_dk', ID_CLAY)  # the patty
    wav = [(0.5 * s, 0.33 * s), (0.66 * s, 0.34 * s), (0.6 * s, 0.39 * s)]
    bm = lathe(wav, 16, cap0=False, cap1=False)
    for v in bm.verts:
        a = math.atan2(v.co.y, v.co.x)
        v.co.z += 0.03 * s * math.sin(a * 8) * (1 if v.co.z > 0.34 * s else 0)
        v.co.x *= sx
    m.add(mv(bm, (cx, cy, cz)), 'leaf', ID_GLOSS)                                                                              # lettuce
    ch = soft_box((0, 0, 0), 0.42 * s, 0.42 * s, 0.03 * s, 0.01, rc=0.06, k=1, n=1)
    xf(ch, rotz(PI / 4))
    for v in ch.verts:
        r = math.hypot(v.co.x, v.co.y)
        v.co.z -= max(0.0, r - 0.45 * s) * 0.9
        v.co.x *= sx
    m.add(mv(ch, (cx, cy, cz + 0.36 * s)), 'mustard', ID_GLOSS)                                                              # the cheese
    top = [(0.58 * s, 0.38 * s), (0.6 * s, 0.46 * s), (0.54 * s, 0.6 * s), (0.4 * s, 0.72 * s), (0.2 * s, 0.79 * s), (0.0, 0.81 * s)]
    m.add(at(top, 16, sx), 'wood_lt', ID_GLOSS)                                                                             # bun top
    rnd = random.Random(7)
    for i in range(9):
        a = rnd.uniform(0, 2 * PI)
        r = rnd.uniform(0.12, 0.42) * s
        z = cz + (0.81 - 0.6 * (r / s) ** 2) * s
        m.add(nub((cx + r * math.cos(a) * sx, cy + r * math.sin(a), z), 0.035 * s, (0.7, 1.2, 0.5)), 'cream_lt', ID_GLOSS)
    # the scowl on both faces: two eyes under angry brows, a smirk
    for sd in (-1, 1):
        xo = cx + sd * 0.5 * s * sx
        for e in (-1, 1):
            eye = standing(rr_lathe(rr_outline(0.075 * s, 0.09 * s, 0.07 * s, 2), [(0.0, 0.0), (-0.02 * s, 0.03 * s)], cap0=False), (0, 0, 0))
            xf(eye, rotz(sd * PI / 2))
            m.add(mv(eye, (xo - sd * 0.02 * s, cy + e * 0.16 * s, cz + 0.58 * s)), 'milk', ID_GLOSS)
            pup = nub((0, 0, 0), 0.04 * s, (0.6, 1, 1))
            m.add(mv(pup, (xo + sd * 0.012 * s, cy + e * 0.13 * s, cz + 0.56 * s)), 'ink', ID_GLOSS)
            br = square_stroke((-0.11 * s, 0.0), (0.11 * s, 0.0), 0.045 * s, 0.03 * s)
            xf(br, rotz(e * 0.45 * sd))
            xf(br, Matrix(((0, 0, sd, 0), (sd, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
            m.add(mv(br, (xo - sd * 0.01 * s, cy + e * 0.15 * s, cz + 0.71 * s)), 'ink', ID_CLAY)
        sm = square_stroke((-0.14 * s, 0.03 * s), (0.12 * s, -0.01 * s), 0.035 * s, 0.025 * s)
        xf(sm, Matrix(((0, 0, sd, 0), (sd, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        m.add(mv(sm, (xo + sd * 0.0, cy, cz + 0.45 * s)), 'ink', ID_CLAY)

def build_food_truck():
    """Victor's food truck (Gristle Burger): 5.6 m long, its front +Z, in his plum and lime.  A rounded cab with a big
    windscreen and lamps under scowling plum lids, a tall kitchen box behind it: on its +x side (the side the camera
    sees as it drives up from the right and parks across the street) the serving hatch, lit inside, under a striped
    awning, a chrome counter, a menu; on the roof a board with GRISTLE BURGER in lime lamp-glass letters (lit at night)
    and the burger mascot; the back doors with his GB and the tail lamps.  Parts 1 and 2: the front and the rear axle.
    Only its +x side and its back carry the details: this camera never sees its -x side or its front."""
    m = Rig('food_truck')
    hw = 1.0
    A, R = TRUCK_AX, TRUCK_R
    axle_pair(m, 1, A, R, 0.3, 0.83, 'ink', 'rival_lime', ID_GLOSS)
    axle_pair(m, 2, -A, R, 0.3, 0.83, 'ink', 'rival_lime', ID_GLOSS)
    # the kitchen box
    box = [(-2.75, 0.4), (-A - 0.62, 0.4)] + arch(-A, 0.4, 0.56) + [(1.0, 0.4), (1.0, 2.7), (-2.75, 2.7)]
    m.add(body_side(box, hw, re=0.12, rc=[0.1, 0.0] + [0.0] * 6 + [0.0, 0.25, 0.25], k=2), None,
          fcol=lambda f, src: ('rival_plum_dk', ID_GLOSS) if f.calc_center_median().z < 0.62 else ('rival_plum', ID_GLOSS))
    m.add(soft_box(P(0, -0.9, 0.36), hw + 0.02, 1.9, 0.3, 0.06, rc=0.1, k=1, n=1), 'rival_plum_dk', ID_GLOSS)    # the skirt
    for z in (0.95, 2.55):     # lime bands round the box
        m.add(soft_box(P(0, -0.85, z), hw + 0.012, 1.86, 0.07, 0.025, rc=0.1, k=1, n=1), 'rival_lime', ID_GLOSS)
    # the cab
    cab = [(1.0, 0.4), (A - 0.62, 0.4)] + arch(A, 0.4, 0.56) + [(2.85, 0.4), (2.88, 1.0), (2.6, 1.28), (2.05, 1.36), (1.7, 2.15), (1.0, 2.18)]
    m.add(body_side(cab, hw - 0.05, re=0.14, rc=[0.0, 0.0] + [0.0] * 6 + [0.08, 0.22, 0.3, 0.15, 0.2, 0.05], k=2), 'rival_plum', ID_GLOSS)
    m.add(soft_box(P(0, 2.5, 0.36), hw - 0.02, 0.42, 0.3, 0.06, rc=0.12, k=1, n=1), 'rival_plum_dk', ID_GLOSS)   # its skirt
    # glass: the windscreen (sloped face) and the side windows (only +x carries them; the -x side never shows)
    ws = [(-0.78, 1.42), (0.78, 1.42), (0.7, 2.06), (-0.7, 2.06)]
    bm = bmesh.new()
    vs = []
    for xx, zz in ws:
        t = (zz - 1.36) / (2.15 - 1.36)
        ff = 2.05 + (1.7 - 2.05) * t + 0.03
        vs.append(bm.verts.new(P(xx, ff, zz)))
    bm.faces.new(vs[::-1])
    m.add(bm, 'ink_lt', ID_GLASS)
    m.add(decal([(1.08, 1.4), (1.68, 1.4), (1.68, 1.5), (1.45, 2.02), (1.08, 2.02)], hw - 0.05 + 0.003, 1, 0.06), 'ink_lt', ID_GLASS)
    # the nose: a chrome grille in a frown, lamps under scowling lids, a chrome bumper
    for xx in (-0.3, -0.15, 0.0, 0.15, 0.3):
        m.add(rod([P(xx, 2.88, 0.55), P(xx * 1.1, 2.89, 0.86 - abs(xx) * 0.3)], 0.035, 5, ends=0.0), 'chrome', ID_CHROME)
    for sx in (-1, 1):
        headlamp(m, P(sx * 0.62, 2.86, 0.98), r=0.12, glass='cream_lt')
        lid = soft_box((0, 0, 0), 0.17, 0.05, 0.05, 0.02, rc=0.03, k=1, n=1)
        xf(lid, Matrix.Rotation(-sx * 0.35, 4, 'Y'))
        m.add(mv(lid, P(sx * 0.62, 2.88, 1.1)), 'rival_plum_dk', ID_GLOSS)
    for f in (2.95, -2.82):
        m.add(rod([P(-hw + 0.05, f, 0.42), P(hw - 0.05, f, 0.42)], 0.07, 6, ends=0.0), 'chrome', ID_CHROME)
    # the hatch on +x: a dark kitchen inside, a warm light strip, a chrome counter, the striped awning, a menu
    x = hw + 0.004
    m.add(decal([(-2.25, 1.25), (0.55, 1.25), (0.55, 2.2), (-2.25, 2.2)], x + 0.004, 1, 0.08), 'rival_lime_dk', ID_GLOSS)
    m.add(decal([(-2.17, 1.32), (0.47, 1.32), (0.47, 2.13), (-2.17, 2.13)], x + 0.008, 1, 0.06), 'ink', ID_CLAY)
    m.add(rod([P(x + 0.01, -2.1, 2.06), P(x + 0.01, 0.4, 2.06)], 0.03, 5, ends=0.0), 'cream_lt', ID_LAMP)          # the light inside
    for i, ff in enumerate((-1.75, -1.15, -0.55, 0.05)):   # a griddle's glow, a fryer, bottles in the hatch
        m.add(soft_box(P(x - 0.02, ff, 1.33), 0.04, 0.16, 0.12 + 0.04 * (i % 2), 0.02, rc=0.03, k=1, n=1),
              ('chrome', 'rival_lime', 'cherry', 'mustard')[i], ID_GLOSS)
    m.add(soft_box(P(x + 0.18, -0.85, 1.2), 0.2, 1.45, 0.06, 0.025, rc=0.04, k=1, n=1), 'chrome', ID_CHROME)          # the counter
    for ff in (-1.9, 0.2):
        m.add(rod([P(x + 0.02, ff, 0.95), P(x + 0.34, ff, 1.17)], 0.02, 4, ends=0.0), 'chrome', ID_CHROME)
    for i, ff in enumerate((-1.6, -1.45, 0.0)):      # ketchup, mustard, a napkin box on it
        col = ('cherry', 'mustard', 'milk')[i]
        m.add(mv(lathe([(0.04, 0.0), (0.04, 0.12), (0.02, 0.16), (0.0, 0.17)], 6, cap0=False, cap1=False), P(x + 0.2, ff, 1.26)), col, ID_GLOSS)
    # the awning: a sloping striped canopy over the hatch, a scalloped edge
    n = 8
    for i in range(n):
        f0 = -2.3 + (2.9 / n) * i
        f1 = f0 + 2.9 / n
        bm = bmesh.new()
        q = [bm.verts.new(P(x, f0, 2.32)), bm.verts.new(P(x, f1, 2.32)), bm.verts.new(P(x + 0.62, f1, 2.05)), bm.verts.new(P(x + 0.62, f0, 2.05))]
        bm.faces.new(q[::-1])
        e = [bm.verts.new(P(x + 0.62, f0, 2.05)), bm.verts.new(P(x + 0.62, f1, 2.05)), bm.verts.new(P(x + 0.63, (f0 + f1) / 2, 1.92))]
        bm.faces.new(e[::-1])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        m.add(bm, 'rival_lime_lt' if i % 2 == 0 else 'rival_plum_lt', ID_CLOTH)
    m.add(rod([P(x + 0.62, -2.32, 2.05), P(x + 0.62, 0.62, 2.05)], 0.025, 4, ends=0.0), 'rival_plum_dk', ID_GLOSS)
    for ff in (-2.28, 0.58):
        m.add(rod([P(x, ff, 1.55), P(x + 0.6, ff, 2.03)], 0.02, 4, ends=0.0), 'chrome', ID_CHROME)
    m.add(decal([(0.72, 1.3), (0.98, 1.3), (0.98, 1.95), (0.72, 1.95)], x + 0.004, 1, 0.03), 'ink', ID_GLOSS)       # the menu board
    for zz in (1.8, 1.68, 1.56, 1.44):
        m.add(decal([(0.77, zz), (0.93, zz), (0.93, zz + 0.04), (0.77, zz + 0.04)], x + 0.008), 'rival_lime_lt', ID_GLOSS)
    # the back: two doors, his GB, the tail lamps
    bk = bmesh.new()
    vs = [bk.verts.new(P(xx, -2.75 - 0.004, zz)) for xx, zz in ((-0.012, 0.62), (0.012, 0.62), (0.012, 2.45), (-0.012, 2.45))]
    bk.faces.new(vs[::-1])
    m.add(bk, 'rival_plum_dk', ID_GLOSS)
    lettering_back(m, 'GB', -2.75 - 0.005, 1.55, 0.5, 'rival_lime', ID_GLOSS)
    for sx in (-1, 1):
        tail_lamp(m, P(sx * 0.78, -2.76, 0.75), 0.08)
        m.add(rod([P(sx * 0.12, -2.77, 1.35), P(sx * 0.12, -2.77, 1.6)], 0.03, 5, ends=0.0), 'chrome', ID_CHROME)   # handles
    # the roof: a board with GRISTLE BURGER (lime lamp-glass letters, lit at night), the burger mascot over the cab
    m.add(soft_box(P(0, -0.85, 2.7), 0.06, 1.75, 0.55, 0.025, rc=0.06, k=1, n=1), 'rival_plum_dk', ID_GLOSS)
    for ff in (-2.2, 0.5):
        m.add(rod([P(0, ff, 2.6), P(0, ff, 2.75)], 0.05, 5, ends=0.0), 'chrome', ID_CHROME)
    m.add(soft_box(P(0.062, -0.85, 2.74), 0.004, 1.68, 0.47, 0.002, rc=0.01, k=1, n=1), 'rival_lime_dk', ID_GLOSS)
    lettering(m, 'GRISTLE BURGER', 0.068, -2.5, 0.8, 2.82, 0.3, 'rival_lime_lt', ID_LAMP, h=0.02)
    m.add(rod([P(0, 1.4, 2.15), P(0, 1.4, 2.5)], 0.06, 6, ends=0.0), 'rival_plum_dk', ID_GLOSS)
    burger_mascot(m, P(0, 1.4, 2.48), 1.0)
    m.extras.update(faces='+Z', hatch='+X')
    m.centre = False
    m.ao.update(dist=0.5)
    m.shadow.update(margin=0.35, gain=1.4, dist=1.2, spokes=16)
    return m

def lettering_back(m, text, y_face, zc, lh, col, mid):
    """letters on a back face (looking back, -f) centred at height zc."""
    w = lh * 0.68
    t = lh * 0.2
    total = len(text) * w + (len(text) - 1) * 0.28 * w
    u = -total / 2
    for c in text:
        for x0, y0, x1, y1 in GLYPH[c]:
            st = square_stroke((u + x0 * w, y0 * lh), (u + x1 * w, y1 * lh), t, 0.02)
            xf(st, Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))     # out +Y (back), u to -x (seen from behind)
            m.add(mv(st, V((0, -y_face, zc - lh / 2))), col, mid)
        u += w * 1.28

VAN_AX, VAN_R = 1.45, 0.34

def build_tour_van():
    """the tour van: a friendly toy minibus, 4.6 m long, its front +Z: a mint body under a cream_lt top, a rounded
    roof, a cream V on its nose, round lamps, chrome bumpers; along its +x side (the side the camera sees) windows with
    guests in them; luggage strapped on a roof rack and a TOURS board.  Parts 1 and 2: the front and the rear axle."""
    m = Rig('tour_van')
    hw = 0.95
    A, R = VAN_AX, VAN_R
    axle_pair(m, 1, A, R, 0.26, 0.78, 'ink', 'cream_lt', ID_GLOSS)
    axle_pair(m, 2, -A, R, 0.26, 0.78, 'ink', 'cream_lt', ID_GLOSS)
    low = [(-2.3, 0.32), (-A - 0.5, 0.32)] + arch(-A, 0.32, 0.46) + [(A - 0.5, 0.32)] + arch(A, 0.32, 0.46) + [(2.3, 0.32), (2.32, 1.12), (-2.32, 1.12)]
    m.add(body_side(low, hw, re=0.12, rc=[0.18] + [0.0] * 15 + [0.16, 0.0, 0.0], k=2), 'mint', ID_GLOSS)
    up = [(-2.32, 1.12), (2.32, 1.12), (2.28, 1.9), (2.05, 2.25), (-2.05, 2.25), (-2.3, 1.95)]
    m.add(body_side(up, hw, re=0.12, rc=[0.0, 0.0, 0.25, 0.3, 0.3, 0.25], k=2), 'cream_lt', ID_GLOSS)
    # the nose: a cream V, round lamps, a chrome bumper and a badge
    m.add(standing(rr_lathe(soft_outline([(-0.6, 1.1), (0.6, 1.1), (0.0, 0.5)], 0.08, 1), [(0.0, 0.0), (0.0, 0.01)], cap0=False), P(0, 2.335, 0.0)),
          'cream_lt', ID_GLOSS)
    for sx in (-1, 1):
        headlamp(m, P(sx * 0.62, 2.32, 0.82), r=0.1)
        tail_lamp(m, P(sx * 0.72, -2.33, 0.95), 0.07)
    m.add(nub(P(0, 2.33, 0.86), 0.08, (1, 0.4, 1)), 'chrome', ID_CHROME)
    for f in (2.38, -2.38):
        m.add(rod([P(-hw + 0.05, f, 0.4), P(hw - 0.05, f, 0.4)], 0.06, 6, ends=0.0), 'chrome', ID_CHROME)
    # the windscreen (two panes, round the nose) and the back window
    for sx in (-1, 1):
        m.add(standing(rr_lathe(rr_outline(0.36, 0.25, 0.1, 2), [(0.0, 0.0), (0.0, 0.008)], cap0=False), P(sx * 0.43, 2.305, 1.68)), 'chrome_dk', ID_GLASS)
    bw = standing(rr_lathe(rr_outline(0.6, 0.22, 0.1, 2), [(0.0, 0.0), (0.0, 0.008)], cap0=False), (0, 0, 0))
    xf(bw, rotz(PI))
    m.add(mv(bw, P(0, -2.305, 1.68)), 'chrome_dk', ID_GLASS)
    # the windows along +x and the guests in them (their heads: skin, hair over it)
    guests = [('skin_2', 'hair_brown'), ('skin_4', 'hair_ink'), ('skin_1', 'hair_blond'), ('skin_3', 'hair_ginger')]
    for i, f0 in enumerate((1.25, 0.25, -0.75, -1.75)):
        w0 = f0 + 0.8
        m.add(decal([(f0, 1.3), (w0, 1.3), (w0, 1.98), (f0, 1.98)], hw + 0.003, 2, 0.1), 'chrome_dk', ID_GLASS)
        sk, hr = guests[i]
        cf = f0 + 0.42
        head = [(cf + 0.17 * math.cos(2 * PI * j / 10), 1.52 + 0.19 * math.sin(2 * PI * j / 10)) for j in range(10)]
        m.add(decal(head, hw + 0.006), sk, ID_CLAY)
        hair = [(cf + 0.185 * math.cos(PI * j / 6), 1.56 + 0.2 * math.sin(PI * j / 6)) for j in range(7)]
        m.add(decal(hair, hw + 0.009), hr, ID_CLAY)
    m.add(decal([(2.05, 1.3), (2.22, 1.3), (2.2, 1.9), (2.05, 1.98)], hw + 0.003, 1, 0.05), 'chrome_dk', ID_GLASS)  # the driver's window
    # the roof rack and the luggage on it, a TOURS board
    for x in (-0.72, 0.72):
        m.add(rod([P(x, -1.75, 2.25), P(x, -1.75, 2.38), P(x, 1.55, 2.38), P(x, 1.55, 2.25)], 0.03, 5, ends=0.0), 'chrome', ID_CHROME)
    for f in (-1.2, -0.2, 0.8):
        m.add(rod([P(-0.72, f, 2.38), P(0.72, f, 2.38)], 0.025, 4, ends=0.0), 'chrome', ID_CHROME)
    bags = [(-1.25, -0.3, 0.42, 0.3, 0.26, 'cherry', 0.1), (-1.2, 0.36, 0.38, 0.26, 0.32, 'mustard', -0.08), (-0.35, 0.0, 0.5, 0.36, 0.24, 'wood', 0.05),
            (0.5, -0.32, 0.36, 0.3, 0.3, 'mint_dk', -0.1), (0.48, 0.34, 0.4, 0.28, 0.22, 'cream_dk', 0.12)]
    for f, x, l, w, h, col, yaw in bags:
        bm = soft_box((0, 0, 0), w / 2, l / 2, h, 0.04, rc=0.05, k=1, n=1)
        xf(bm, rotz(yaw))
        m.add(mv(bm, P(x, f, 2.3)), col, ID_GLOSS)
        st = box_faces(-w / 2 - 0.008, w / 2 + 0.008, -0.025, 0.025, 0.0, h + 0.008, ('top', 'front', 'back', 'left', 'right'))
        xf(st, rotz(yaw))
        m.add(mv(st, P(x, f, 2.296)), 'ink_lt', ID_CLAY)
    m.add(soft_box(P(0, 1.55, 2.38), 0.04, 0.5, 0.3, 0.02, rc=0.04, k=1, n=1), 'cream_lt', ID_GLOSS)
    lettering(m, 'TOURS', 0.04, 1.05, 2.05, 2.43, 0.18, 'cherry', ID_GLOSS, h=0.015)
    m.extras.update(faces='+Z')
    m.centre = False
    m.ao.update(dist=0.45)
    m.shadow.update(margin=0.3, gain=1.4, dist=1.1, spokes=16)
    return m

# ----------------------------------------------------------------------------------------------
# the mailbox by the front door
# ----------------------------------------------------------------------------------------------
def build_mailbox():
    """a toy mailbox on a wooden post by the door (today's: 0.36 x 0.5 m, the box 0.75 to 1.2 m up, its door to the
    street, +Z): a cherry box with a round top, a cherry_dk door with a chrome latch, a milk envelope on its +x side,
    and the flag (part 1, mustard) on that side, modelled up; the game turns it down (-90 degrees about x) when there is
    no mail."""
    m = Rig('mailbox')
    m.add(soft_box((0, 0, 0), 0.13, 0.13, 0.08, 0.03, rc=0.05, k=1, n=1), 'stone', ID_CLAY)              # a foot
    m.add(soft_box((0, 0, 0.06), 0.055, 0.055, 0.7, 0.02, rc=0.03, k=1, n=1), 'wood', ID_CLAY)            # the post
    m.add(soft_box((0, 0, 0.72), 0.12, 0.2, 0.05, 0.015, rc=0.03, k=1, n=1), 'wood_dk', ID_CLAY)          # its bracket
    hw, hl, z0, zs = 0.18, 0.25, 0.76, 0.95
    pts = [(-hl, z0), (hl, z0)] + [(hl * 0 + hl, z0), ]
    prof = [(-hl, z0), (hl, z0), (hl, zs)] + [(hl * math.cos(a) * 0 + hl, zs) for a in ()]
    arch = [(-hw, z0), (hw, z0), (hw, zs)] + [(hw * math.cos(PI * i / 6), zs + hw * math.sin(PI * i / 6)) for i in range(1, 6)] + [(-hw, zs)]
    m.add(slab(arch, -hl, hl, 0.03, rc=[0.03, 0.03, 0.0, 0, 0, 0, 0, 0, 0.0], k=2, axis='f'), 'cherry', ID_GLOSS)   # the box
    door = [(-hw + 0.035, z0 + 0.035), (hw - 0.035, z0 + 0.035), (hw - 0.035, zs)] + \
        [((hw - 0.035) * math.cos(PI * i / 6), zs + (hw - 0.035) * math.sin(PI * i / 6)) for i in range(1, 6)] + [(-hw + 0.035, zs)]
    m.add(slab(door, hl - 0.005, hl + 0.025, 0.012, rc=0.02, k=1, axis='f'), 'cherry_dk', ID_GLOSS)   # the door
    m.add(nub(P(0, hl + 0.035, zs + 0.06), 0.028, (1, 0.6, 1)), 'chrome', ID_CHROME)                    # its latch
    env = standing(rr_lathe(rr_outline(0.09, 0.06, 0.012, 1), [(0.0, 0.0), (0.0, 0.006)], cap0=False), (0, 0, 0))
    m.add(mv(xf(env, rotz(PI / 2)), P(hw + 0.002, -0.02, 0.89)), 'milk', ID_GLOSS)
    for a, b in (((-0.085, 0.05), (0.0, -0.01)), ((0.0, -0.01), (0.085, 0.05))):
        st = stroke(a, b, 0.014, 0.004)
        xf(st, rotx(PI / 2))
        m.add(mv(xf(st, rotz(PI / 2)), P(hw + 0.008, -0.02, 0.89)), 'cherry', ID_GLOSS)
    # the flag on its arm: a pivot on the box's +x side, 0.1 m back from the middle
    pv = P(hw + 0.03, -0.12, 0.86)
    m.add(rod([pv + V((0, 0, 0.0)), pv + V((0, 0, 0.36))], 0.016, 5, ends=0.0), 'mustard', ID_GLOSS, part=1)
    m.add(mv(xf(standing(rr_lathe(rr_outline(0.08, 0.055, 0.03, 2), [(0.0, -0.008), (0.0, 0.008)]), (0, 0, 0)), rotz(PI / 2)),
             pv + V((0.0, 0.08, 0.3))), 'mustard', ID_GLOSS, part=1)
    m.add(about_x(lathe([(0.032, -0.012), (0.032, 0.012), (0.0, 0.02)], 8, cap0=True, cap1=False), pv), 'chrome', ID_CHROME)  # its hub
    m.pivots[1] = pv
    m.extras.update(top=round(zs + hw, 3))
    m.ao.update(dist=0.25)
    m.shadow.update(margin=0.14, gain=1.6, spokes=10)
    return m

# ----------------------------------------------------------------------------------------------
# the small things the game used to make from primitives
# ----------------------------------------------------------------------------------------------
def build_tip():
    """a tip left on the floor by a chair (today's: three coins 0.18 m across and a note): three chunky mustard coins,
    stacked a little askew, and a folded leaf-green note with a milk band."""
    m = Rig('tip')
    for k, (x, y) in enumerate(((-0.04, 0.0), (0.0, -0.03), (0.04, 0.0))):
        prof = [(0.085, 0.0), (0.09, 0.008), (0.09, 0.028), (0.08, 0.035), (0.0, 0.037)]
        m.add(mv(lathe(prof, 10, cap0=False, cap1=False), (x, y, k * 0.035)), None,
              fcol=lambda f, src: ('mustard', ID_CHROME) if band_of(f, src) in (0, 1, 2) else ('mustard', ID_GLOSS))
    nt = bmesh.new()
    vs = [nt.verts.new(V(c)) for c in ((0.0, -0.07, 0.0), (0.26, -0.07, 0.0), (0.26, 0.0, 0.03), (0.0, 0.0, 0.03), (0.26, 0.07, 0.0), (0.0, 0.07, 0.0))]
    nt.faces.new((vs[0], vs[1], vs[2], vs[3]))
    nt.faces.new((vs[3], vs[2], vs[4], vs[5]))
    xf(nt, rotz(-0.5))
    m.add(mv(nt, (0.04, 0.1, 0.004)), 'leaf', ID_CLOTH, crease=None)
    band = bmesh.new()
    vb = [band.verts.new(V(c)) for c in ((0.1, -0.072, 0.002), (0.16, -0.072, 0.002), (0.16, 0.0, 0.033), (0.1, 0.0, 0.033), (0.16, 0.072, 0.002), (0.1, 0.072, 0.002))]
    band.faces.new((vb[0], vb[1], vb[2], vb[3]))
    band.faces.new((vb[3], vb[2], vb[4], vb[5]))
    xf(band, rotz(-0.5))
    m.add(mv(band, (0.04, 0.1, 0.004)), 'milk', ID_CLOTH, crease=None)
    m.ao.update(dist=0.08)
    m.shadow.update(margin=0.05, gain=1.6, dist=0.2, spokes=8)
    return m

def build_puff():
    """a puff of dust (a room being worked on, junk flung away): four soft lumps of cream_lt, 0.7 m across at size 1,
    its origin at its middle (the game grows it, lifts it and fades it out)."""
    m = Rig('puff', mount='free', card=False)
    lumps = (((0, 0, 0), 0.3), ((0.2, 0.08, -0.05), 0.2), ((-0.18, -0.1, -0.04), 0.22), ((0.02, -0.06, 0.16), 0.18))
    lo = [min(c[k] - r * (0.85 if k == 2 else 1) for c, r in lumps) for k in range(3)]
    hi = [max(c[k] + r * (0.85 if k == 2 else 1) for c, r in lumps) for k in range(3)]
    mid = V([(a + b) / 2 for a, b in zip(lo, hi)])
    for c, r in lumps:
        m.add(blob(V(c) - mid, r, 1, (1, 1, 0.85)), 'cream_lt', ID_CLAY, crease=None)
    m.ao.update(dist=0.15)
    m.centre = False
    return m

SCAF_H = 2.5         # world.js SCAF.h: the scaffolding's height

def build_scaffold_post():
    """a post of the scaffolding round a room being worked on (world.js scaffold: SCAF.h 2.5 m): a chunky mustard
    tube on a chrome foot plate, chrome couplers where the rail (1.1 m) and the top's tubes meet it."""
    m = Rig('scaffold_post')
    m.add(soft_box((0, 0, 0), 0.11, 0.11, 0.03, 0.01, rc=0.03, k=1, n=1), 'chrome', ID_CHROME)
    m.add(rod([(0, 0, 0.03), (0, 0, SCAF_H + 0.06)], 0.055, 8, ends=0.0, cap0=False), 'mustard', ID_GLOSS)
    for z in (1.1, SCAF_H):
        m.add(lathe([(0.07, z - 0.05), (0.075, z - 0.03), (0.075, z + 0.03), (0.07, z + 0.05)], 8, cap0=False, cap1=False), 'chrome', ID_CHROME)
    m.ao.update(dist=0.2)
    m.shadow.update(margin=0.08, gain=1.6, dist=0.6, spokes=8)
    return m

def build_scaffold_tube():
    """a tube of the scaffolding: 1 m along x (the game stretches it to a rail or a beam), origin at its middle."""
    m = Rig('scaffold_tube', mount='free', card=False)
    m.add(rod([(-0.5, 0, 0), (0.5, 0, 0)], 0.05, 8, ends=0.0), 'mustard', ID_GLOSS)
    m.ao.update(dist=0.05)
    m.centre = False
    return m

# ----------------------------------------------------------------------------------------------
# build + export
# ----------------------------------------------------------------------------------------------
MOTORS = ['rustbucket', 'zippy', 'vespetta', 'volt', 'viper']
BUILDERS = dict(
    motor_rustbucket=build_motor_rustbucket, motor_zippy=build_motor_zippy, motor_vespetta=build_motor_vespetta,
    motor_volt=build_motor_volt, motor_viper=build_motor_viper, food_truck=build_food_truck, tour_van=build_tour_van,
    mailbox=build_mailbox, tip=build_tip, puff=build_puff, scaffold_post=build_scaffold_post, scaffold_tube=build_scaffold_tube,
)
BUDGET = dict(motor_rustbucket=1800, motor_zippy=1600, motor_vespetta=1700, motor_volt=1800, motor_viper=2000, food_truck=6000,
              tour_van=4000, mailbox=600, tip=240, puff=200, scaffold_post=180, scaffold_tube=40)

if __name__ == '__main__':
    export_kit(BUILDERS, BUDGET, OUT, 'tools/blender/garage.py', ONLY, BLEND, REPORT)
