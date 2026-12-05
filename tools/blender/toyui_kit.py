"""Ferdi's toy look - the item and dish pictures of the interface, rendered from the kits' own models (Blender 5.3
headless, EEVEE), in the one look of tools/blender/toyui_look.py.

    blender -b --factory-startup -P tools/blender/toyui_kit.py -- --items RAW_ITEMS --dishes RAW_DISHES
            [--food FINE_GLB] [--only bench,burger] [--samples 32] [--cards]
    python3 tools/toyui/pics.py --raw RAW_ITEMS --group items
    python3 tools/toyui/pics.py --raw RAW_DISHES --group dishes

What it makes (design/ferdis-toy-look.md; the 3D scene under ?look=toy is built from the same kits):
  * the items (the room sheets' rows: furniture, equipment, staff), one camera for all (toyui_look `icon`), each staged
    as the game stands it (chairs round their table facing it, the cake on its case's plate, the parasol on a table top)
    and rendered alone on a transparent film:
      from the kits    bench, sign (menu_stand), flowers, table, armchair, register, cake, parasol, terrace, locker,
                       coffee, app, scooter (motor_vespetta), bag (the food kit's),
                       helmet (people.glb hat_helmet in the courier's cherry and milk, subdivided), truck (Victor's
                       food_truck) and van (tour_van): the last two replace nothing (event icons)
      modelled here    tray, pan, sneaker, tub, card, ledger, flyers, whistle, roller, uniform (a chef's jacket under
                       a mint apron on a hanger): where nothing in the scene shows the thing, in the kits' language
                       (rounded, chunky, the palette, the kits' surfaces by toyui_look.mat()); the food on them is the
                       food kit's (dish_burger, dish_dirty) or in its colours
    A picture has to be recognisable at 48 px next to today's painted one, so the copy rendered is made louder where
    the kit model is quiet (the kit files are untouched; repaint(), scale_faces(), cut() work on the copy):
      register   from the cashier's side: big keys on its slope, its amount glowing on both sides, the drawer out with
                 green notes and gold coins (the interface accents)
      coffee     turned to the camera, a cherry cup on a saucer under the spout, coffee running, two wisps of steam
      cake       the case's counter cut away below its stand, the cake big under a clear glass dome (its own material:
                 the kit's is opaque), its jam stripe in cherry, a ring of strawberries on top
      locker     three side by side, the nearest open (its door on its hinge, a cherry hoodie inside)
      app        turned to the camera, its tablet 1.8 times bigger, a burger and a route on the map by the pin
      flowers    the blossoms (cherry_lt, which reads red) in the people's rose, each 1.7 times bigger
      helmet     an ink lining and a chin strap added: off a head the bare shell reads as a cap
  * the dishes (burger, hotdog, doner, pizza, noodle, fish, sushi, icecream), one camera for all (toyui_look `dish`
    40 degrees down), from the food kit built fine (food.py --fine 3: the same code with three times the sides on every
    round part), louder in the same way (DISH): the plates and the saucer smaller under the food and cream instead of
    milk (the food fills the well, the plate does not glare), the burger's stack taller with a darker bun, sesame and a
    glossy patty, the noodles in a darker broth; pics.py's dish recipe gives them a richer saturation.
The kits' models are used as copies; their contact-shadow cards are left out unless --cards (the interface's CSS gives
every picture its shadow, and pics.py would crop round the card and outline it as a smudge). The same script gives the
same pixels (nothing random; the PNGs differ only in their metadata, the webps are byte for byte the same).
About 5 minutes for all 35 pictures on this machine (8 to 9 s a picture; twice that with other renders running).

Inputs: assets/models/{front,diner,rooms,garage,people}.glb; the fine food kit FINE_GLB (built here with food.py when the
file does not exist; default RAW_ITEMS/fine.glb).
Outputs: RAW_ITEMS/<name>.png and RAW_DISHES/<name>.png (512 px, transparent, the look's raw render) with each one's
<name>.json ({"kind": "item"|"dish", "replaces": [...], "what": "..."}), for tools/toyui/pics.py, which writes
assets/toyui/items/*.webp, assets/toyui/dishes/*.webp (192 px, cropped, outlined) and assets/toyui/{items,dishes}.json.
"""
import bpy, bmesh, math, os, sys, json, re, ast, subprocess, time
from mathutils import Vector, Matrix, Euler
from mathutils.geometry import intersect_ray_tri

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import toyui_look as TL  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
RAW_ITEMS = _arg('--items')
RAW_DISHES = _arg('--dishes')
FOOD_GLB = os.path.abspath(_arg('--food') or os.path.join(RAW_ITEMS or RAW_DISHES or '/tmp', 'fine.glb'))
ONLY = [s for s in (_arg('--only', '') or '').split(',') if s]
SAMPLES = int(_arg('--samples', str(TL.SAMPLES)))
CARDS = '--cards' in argv
RES = (512, 512)
# the dishes' camera: toyui_look's `dish` (30 degrees round, 40 down), the same for all; --dish-el tries another
DISH_EL = float(_arg('--dish-el', str(TL.KINDS['dish']['el'])))
V = Vector
PI = math.pi
DISHES = ['burger', 'hotdog', 'doner', 'pizza', 'noodle', 'fish', 'sushi', 'icecream']
FOOD_ONLY = ','.join([f'dish_{d}' for d in DISHES] + ['dish_dirty', 'bag'])


# ---------------------------------------------------------------- the food's palette (food.py FOOD, read, not run)
def _food_palette():
    src = open(os.path.join(HERE, 'food.py')).read()
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', '') == 'FOOD' for t in node.targets):
            return ast.literal_eval(node.value)
    raise RuntimeError('food.py has no FOOD palette')
FOOD = _food_palette()
_FMAT = {}

def food_mat(name, surf=TL.CLAY):
    """a food colour (food.py FOOD, the palette the food kit may use) on one of the kits' surfaces, as TL.mat() makes a
    palette colour's (toyui_look.lin() knows only the locked, the people's and Victor's palettes)"""
    if name not in FOOD:
        return TL.mat(name, surf)
    key = (name, surf)
    m = _FMAT.get(key)
    if m is not None and m.name in bpy.data.materials:
        return m
    m = bpy.data.materials.new(f'toyui_food_{name}_{surf}')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = TL.hexlin(FOOD[name])
    b.inputs['Roughness'].default_value = {TL.GLOSS: 0.35}.get(surf, 0.85)
    b.inputs['Specular IOR Level'].default_value = 0.4
    _FMAT[key] = m
    return m


# ---------------------------------------------------------------- the kits
_KITS = {}

def kit(name):
    """a kit's top-level models by name (imported once; Blender's .001 suffixes taken off)"""
    if name not in _KITS:
        path = FOOD_GLB if name == 'food' else TL.kit_path(name)
        objs = TL.import_glb(path)
        _KITS[name] = {re.sub(r'\.\d{3}$', '', k): v for k, v in objs.items()}
    return _KITS[name]


STAGED = []      # what the current picture shows (removed after its render)

def put(o):
    bpy.context.scene.collection.objects.link(o)
    o.hide_render = False
    STAGED.append(o)
    return o


def inst(kitname, model, loc=(0, 0, 0), rz=0.0, card=None):
    """a copy of a kit model, placed and turned about the vertical (degrees), its contact-shadow card left out unless
    asked for (--cards)"""
    src = kit(kitname)[model]
    o = src.copy()
    o.data = src.data.copy()
    o.location = loc
    o.rotation_mode = 'XYZ'
    o.rotation_euler = (0, 0, math.radians(rz))
    keep = CARDS if card is None else card
    if not keep:
        sh = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name.startswith('toyui_shadow')]
        if sh:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in sh], context='FACES')
            bm.to_mesh(o.data)
            bm.free()
    return put(o)


def extra(model, key, default=0.0):
    """a kit model's extra (custom property), searched in every kit imported so far"""
    for objs in _KITS.values():
        if model in objs:
            return objs[model].get(key, default)
    return default


# ---------------------------------------------------------------- modelling helpers (Blender axes: front -y, up +z)
def mesh_obj(name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    me.materials.append(mat)
    return put(o)


def soft(o, r, sub=2, segs=2):
    """the toy rounding: a bevel of r on every edge, then a subdivision (soft vinyl, no hard edge anywhere)"""
    if r > 0:
        b = o.modifiers.new('bevel', 'BEVEL')
        b.width = r
        b.segments = segs
        b.limit_method = 'ANGLE'
        b.angle_limit = math.radians(30)
    if sub:
        s = o.modifiers.new('sub', 'SUBSURF')
        s.levels = s.render_levels = sub
    return o


def rbox(name, c, size, r, mat, rot=(0, 0, 0), sub=2, taper=None):
    """a rounded box: centre c, size (x, y, z), every edge rounded by about r; taper (tx, ty) scales the top face"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        x, y, z = v.co
        if taper and z > 0:
            x, y = x * taper[0], y * taper[1]
        v.co = V((x * size[0], y * size[1], z * size[2]))
    o = mesh_obj(name, bm, mat)
    o.location = c
    o.rotation_euler = [math.radians(a) for a in rot]
    return soft(o, r, sub)


def rcyl(name, c, rad, h, r, mat, rot=(0, 0, 0), segs=32, sub=2, scale=(1, 1)):
    """a rounded cylinder (axis z before rot): radius rad, height h, its rims rounded by about r"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=rad, radius2=rad, depth=h)
    for v in bm.verts:
        v.co.x *= scale[0]
        v.co.y *= scale[1]
    o = mesh_obj(name, bm, mat)
    o.location = c
    o.rotation_euler = [math.radians(a) for a in rot]
    return soft(o, r, sub)


def lathe(name, prof, mat, c=(0, 0, 0), segs=96, rot=(0, 0, 0), scale=(1, 1)):
    """a body of revolution about z from a profile [(radius, z), ...] (a radius of 0 closes it on the axis)"""
    bm = bmesh.new()
    rings = []
    for (rr, z) in prof:
        if rr < 1e-6:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((rr * math.cos(2 * PI * k / segs) * scale[0],
                                        rr * math.sin(2 * PI * k / segs) * scale[1], z)) for k in range(segs)])
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        for k in range(segs):
            k2 = (k + 1) % segs
            if len(a) == 1:
                bm.faces.new((a[0], b[k], b[k2]))
            elif len(b) == 1:
                bm.faces.new((a[k], b[0], a[k2]))
            else:
                bm.faces.new((a[k], b[k], b[k2], a[k2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, mat)
    o.location = c
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def arc(cx, cz, rad, a0, a1, n=8):
    """profile points on a circle of radius rad round (cx, cz), from angle a0 to a1 (degrees; 0 = +r, 90 = +z)"""
    return [(cx + rad * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cz + rad * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def tube(name, pts, rad, mat, closed=False, res=12):
    """a round tube along points (a poly curve smoothed as a NURBS, its ends capped round)"""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = rad
    cu.bevel_resolution = 6
    cu.use_fill_caps = True
    cu.resolution_u = res
    sp = cu.splines.new('NURBS')
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0], q[1], q[2], 1.0)
    sp.order_u = 3 if len(pts) >= 3 else 2
    sp.use_endpoint_u = not closed
    sp.use_cyclic_u = closed
    sp.use_smooth = True
    cu.materials.append(mat)
    o = bpy.data.objects.new(name, cu)
    return put(o)


def blob(name, c, rad, mat, scale=(1, 1, 1), rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1.0)
    for v in bm.verts:
        v.co = V((v.co.x * rad * scale[0], v.co.y * rad * scale[1], v.co.z * rad * scale[2]))
    o = mesh_obj(name, bm, mat)
    o.location = c
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def group(objs, loc=(0, 0, 0), rot=(0, 0, 0)):
    """parent pieces to an empty (to turn or tilt a set of them as one)"""
    e = bpy.data.objects.new('grp', None)
    e.location = loc
    e.rotation_euler = [math.radians(a) for a in rot]
    put(e)
    for o in objs:
        o.parent = e
    return e


def pillow(name, c, size, mat, deform=None, cuts=2, sub=3, rot=(0, 0, 0)):
    """a soft pillow shape: a box cage (cuts more rows a side) bent by deform(x, y, z) in the unit cube (-0.5..0.5),
    then subdivided smooth: no edge anywhere, the radius about a third of a cage row"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    if cuts:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        x, y, z = v.co
        if deform:
            x, y, z = deform(x, y, z)
        v.co = V((x * size[0], y * size[1], z * size[2]))
    o = mesh_obj(name, bm, mat)
    o.location = c
    o.rotation_euler = [math.radians(a) for a in rot]
    return soft(o, 0, sub)


def ring(name, c, R, r, mat, rot=(0, 0, 0), segs=48):
    """a torus: radius R round the z axis (before rot), tube radius r"""
    bm = bmesh.new()
    n2 = 16
    rows = []
    for i in range(segs):
        a = 2 * PI * i / segs
        rows.append([bm.verts.new(((R + r * math.cos(2 * PI * j / n2)) * math.cos(a),
                                   (R + r * math.cos(2 * PI * j / n2)) * math.sin(a), r * math.sin(2 * PI * j / n2)))
                     for j in range(n2)])
    for i in range(segs):
        a, b = rows[i], rows[(i + 1) % segs]
        for j in range(n2):
            bm.faces.new((a[j], b[j], b[(j + 1) % n2], a[(j + 1) % n2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm, mat)
    o.location = c
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def glass_mat():
    """the cake dome's glass: see-through in the middle, a cool sheen and a lit rim at its edges (the kit draws it with a
    see-through material of its own; the kit material is opaque)"""
    m = bpy.data.materials.get('toyui_kit_glass')
    if m:
        return m
    m = bpy.data.materials.new('toyui_kit_glass')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    out = N['Material Output']
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = TL.lin('chrome_lt')
    b.inputs['Roughness'].default_value = 0.12
    b.inputs['Specular IOR Level'].default_value = 0.6
    tr = N.new('ShaderNodeBsdfTransparent')
    lw = N.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    mp = N.new('ShaderNodeMapRange')
    mp.inputs['To Min'].default_value = 0.0
    mp.inputs['To Max'].default_value = 0.6
    L.new(lw.outputs['Facing'], mp.inputs['Value'])
    mx = N.new('ShaderNodeMixShader')
    L.new(mp.outputs['Result'], mx.inputs['Fac'])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(b.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs['Surface'])
    try:
        m.surface_render_method = 'BLENDED'
        m.use_transparency_overlap = True
    except Exception:
        pass
    return m


# ---------------------------------------------------------------- louder copies: repaint, squash, cut (the copy only)
_NAMED = {**TL.COLS, **FOOD}
_NLIN = {n: TL.hexlin(h)[:3] for n, h in _NAMED.items()}

def lin_any(name):
    """a palette name, the food's included, -> linear rgba"""
    return TL.hexlin(FOOD[name]) if name in FOOD else TL.lin(name)


def _faces(o):
    """(polygon, its colour's palette name, its surface id) for each face of a kit copy that is not its card"""
    me = o.data
    col = me.color_attributes[0]
    uv = me.uv_layers[0].data
    corner = col.domain == 'CORNER'
    for p in me.polygons:
        m = o.material_slots[p.material_index].material if o.material_slots else None
        if m and m.name.startswith('toyui_shadow'):
            continue
        li = p.loop_indices[0]
        c = col.data[li if corner else me.loops[li].vertex_index].color
        n = min(_NLIN, key=lambda k: sum((a - b) ** 2 for a, b in zip(_NLIN[k], c[:3])))
        yield p, n, int(uv[li].uv[0] * 16)


def _match(o, p, name, sid, box):
    me = o.data
    if box:
        (x0, y0, z0), (x1, y1, z1) = box
        for v in p.vertices:
            q = me.vertices[v].co
            if not (x0 <= q.x <= x1 and y0 <= q.y <= y1 and z0 <= q.z <= z1):
                return False
    return True


def repaint(o, rules):
    """rules: (name, sid, box, new_name, new_sid): every face of colour `name` (None: any) on surface `sid` (None: any)
    inside box ((x0, y0, z0), (x1, y1, z1), None: anywhere) takes the new colour (its occlusion kept) and/or surface"""
    me = o.data
    col = me.color_attributes[0]
    uv = me.uv_layers[0].data
    corner = col.domain == 'CORNER'
    done = 0
    for p, n, sid in list(_faces(o)):
        for (rn, rs, box, nn, ns) in rules:
            if (rn is None or rn == n) and (rs is None or rs == sid) and _match(o, p, rn, rs, box):
                for li in p.loop_indices:
                    if nn:
                        rgb = lin_any(nn)
                        i = li if corner else me.loops[li].vertex_index
                        a = col.data[i].color[3]
                        col.data[i].color = (rgb[0], rgb[1], rgb[2], a)
                    if ns is not None:
                        uv[li].uv = ((ns + 0.5) / 16.0, uv[li].uv[1])
                done += 1
                break
    return done


def scale_faces(o, pred, s, pivot=(0, 0, 0), islands=False):
    """scale the vertices of the faces for which pred(vertex positions, colour name) holds about pivot by s (x, y, z)
    (islands: each connected piece about its own middle instead, e.g. every blossom of a plant): a plate made smaller
    under its food, a burger's stack made taller, a screen made bigger"""
    me = o.data
    sel = [p for p, n, sid in _faces(o) if pred([me.vertices[v].co for v in p.vertices], n)]
    groups = []
    if islands:
        parent = {}
        def find(a):
            while parent.setdefault(a, a) != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for p in sel:
            vs = list(p.vertices)
            for v in vs[1:]:
                ra, rb = find(vs[0]), find(v)
                if ra != rb:
                    parent[rb] = ra
        by = {}
        for p in sel:
            for v in p.vertices:
                by.setdefault(find(v), set()).add(v)
        for vs in by.values():
            groups.append((sum((me.vertices[i].co for i in vs), V()) / len(vs), vs))
    else:
        vs = set(v for p in sel for v in p.vertices)
        groups.append((V(pivot), vs))
    for P, vs in groups:
        for i in vs:
            q = me.vertices[i].co - P
            me.vertices[i].co = P + V((q.x * s[0], q.y * s[1], q.z * s[2]))
    return sum(len(vs) for _, vs in groups)


def inside(box):
    """a predicate: every vertex inside box ((x0, y0, z0), (x1, y1, z1))"""
    (x0, y0, z0), (x1, y1, z1) = box
    return lambda vs: all(x0 <= q.x <= x1 and y0 <= q.y <= y1 and z0 <= q.z <= z1 for q in vs)


def squash(o, name, box, s, pivot=(0, 0, 0)):
    """scale the faces of colour `name` (None: any) inside box about pivot by s (x, y, z)"""
    ins = inside(box)
    return scale_faces(o, lambda vs, n: (name is None or n == name) and ins(vs), s, pivot)


def cut(o, keep):
    """delete the faces of a copy for which keep(polygon's vertex positions, colour name) is false"""
    me = o.data
    drop = set()
    for p, n, sid in _faces(o):
        if not keep([me.vertices[v].co for v in p.vertices], n):
            drop.add(p.index)
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in drop], context='FACES')
    bm.to_mesh(me)
    bm.free()
    return len(drop)


def cast(o, origin, direction):
    """where a ray first meets a copy's own mesh (object space; None if it misses): (point, face normal). Plain python
    over its triangles, not Object.ray_cast: the same hit on every run"""
    me = o.data
    org, d = V(origin), V(direction).normalized()
    best = None
    for p in me.polygons:
        m = o.material_slots[p.material_index].material if o.material_slots else None
        if m and m.name.startswith('toyui_shadow'):
            continue
        vs = [me.vertices[i].co for i in p.vertices]
        for k in range(1, len(vs) - 1):
            hit = intersect_ray_tri(vs[0], vs[k], vs[k + 1], d, org, True)
            if hit is not None:
                t = (hit - org).dot(d)
                if t > 0 and (best is None or t < best[0]):
                    best = (t, V(hit), V(p.normal))
    return (best[1], best[2]) if best else None


def along(n):
    """the Euler rotation that turns +z onto n"""
    return V(n).to_track_quat('Z', 'Y').to_euler()


M = TL.mat
CL, GL, CH, CLO, LMP = TL.CLAY, TL.GLOSS, TL.CHROME, TL.CLOTH, TL.LAMP


# ---------------------------------------------------------------- the items from the kits
# (the icon camera looks from 30 degrees round from the front right: an unturned model shows its front and its +x side;
# rz turns a model about the vertical, in degrees)
def it_bench():
    inst('front', 'bench')

def it_sign():
    inst('front', 'menu_stand', rz=-10)

def table_set(table, chair, parasol=None, turn=-35):
    """a table as the game sets it: chairs 0.72 m either side facing it (world.js), turned as one so the set is compact"""
    made = [inst('diner' if table == 'table_round' else 'rooms', table)]
    top = extra(table, 'top', 0.55)
    if table == 'table_round':
        made.append(inst('diner', 'table_setting', (0, 0, top)))
    if parasol:
        made.append(inst('rooms', parasol, (0, 0, top)))
    k = 'diner' if chair.startswith('chair_diner') else 'rooms'
    made.append(inst(k, chair, (-0.72, 0, 0), 90))
    made.append(inst(k, chair, (0.72, 0, 0), -90))
    group(made, rot=(0, 0, turn))

def it_table():
    table_set('table_round', 'chair_diner_2')

def it_armchair():
    inst('diner', 'chair_diner_4', rz=15)

def it_flowers():
    # the pink plant: its blossoms (cherry_lt in the kit, which reads red) in the people's rose
    o = inst('front', 'plant_flowers_pink')
    repaint(o, [('cherry_lt', None, None, 'rose', None)])
    scale_faces(o, lambda vs, n: n == 'rose', (1.7, 1.7, 1.7), islands=True)      # (each blossom bigger)

def it_register():
    """the register from the cashier's side, louder: big keys on its slope, its lit amount glowing, the drawer pulled
    out with banknotes and coins"""
    o = inst('front', 'register')
    repaint(o, [('mustard', None, None, 'mustard', TL.GLOW)])
    parts = [o]
    # the keys: three rows of four on the slope behind the crest (the cashier's side, +y), cream with a cherry, a
    # mustard and a green one
    cols = [['cream_lt', 'cream_lt', 'cream_lt', 'cherry'], ['cream_lt', 'cream_lt', 'cream_lt', 'mustard'],
            ['cream_lt', 'cream_lt', 'cream_lt', 'ui_green']]
    for i in range(3):
        for j in range(4):
            x, y = -0.105 + 0.07 * j, -0.035 + 0.06 * i
            h = cast(o, (x, y, 1.0), (0, 0, -1))
            if not h:
                continue
            p, n = h
            k = rcyl(f'key{i}{j}', p + n * 0.012, 0.024, 0.03, 0.009, M(cols[i][j], GL), segs=24)
            k.rotation_euler = along(n)
            parts.append(k)
    # a second lit amount on the crest's back (the cashier reads it too)
    h = cast(o, (0, 0.5, 0.33), (0, -1, 0))
    if h:
        p, n = h
        a = rbox('amount2', p + n * 0.004, (0.13, 0.05, 0.01), 0.004, M('mustard', TL.GLOW), sub=1)
        a.rotation_euler = along(n)
        parts.append(a)
    # the drawer, pulled out to the cashier: a cream_lt tray with a chrome knob, notes and coins in it
    W, D, H, y0 = 0.32, 0.2, 0.075, 0.13
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = V((v.co.x * W, v.co.y * D, (v.co.z + 0.5) * H))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > 0.9], context='FACES')
    dr = mesh_obj('drawer', bm, M('cream_lt', GL))
    sol = dr.modifiers.new('solid', 'SOLIDIFY')
    sol.thickness = 0.014
    sol.offset = -1
    soft(dr, 0.006, sub=2)
    dr.location = (0, y0 + D / 2, 0.004)
    parts.append(dr)
    parts.append(rbox('drawer_face', (0, y0 + D + 0.008, 0.045), (W + 0.03, 0.026, 0.085), 0.01, M('cream_lt', GL)))
    parts.append(blob('knob', (0, y0 + D + 0.03, 0.045), 0.018, M('chrome', CH)))
    for k, (x, tilt) in enumerate(((-0.105, -14), (-0.06, -8), (-0.015, -2))):
        note = rbox(f'note{k}', (x, y0 + D * 0.42, 0.075), (0.04, 0.12, 0.11), 0.008, M('ui_green', GL), rot=(0, tilt, 0))
        parts.append(note)
        parts.append(rbox(f'band{k}', (x, y0 + D * 0.42, 0.075), (0.042, 0.03, 0.111), 0.004, M('ui_green_lt', GL),
                          rot=(0, tilt, 0), sub=1))
    for k, (x, y, n) in enumerate(((0.06, y0 + 0.06, 3), (0.115, y0 + 0.06, 2), (0.06, y0 + 0.14, 2), (0.115, y0 + 0.14, 4))):
        for j in range(n):
            parts.append(rcyl(f'coin{k}{j}', (x, y, 0.024 + 0.016 * j), 0.024, 0.014, 0.004, M('ui_gold', GL), segs=32,
                              sub=1))
    group(parts, rot=(0, 0, 180 + 28))

def it_cake():
    """the cake on its stand under the glass dome, the case's counter cut away below the stand (the cake big)"""
    o = inst('front', 'cake_case')
    cut(o, lambda vs, n: max(v.z for v in vs) > extra('cake_case', 'top', 0.62) + 0.004)
    pl = extra('cake_case', 'plate', 0.71)
    k = inst('front', 'cake', (0, 0, pl))
    repaint(k, [('cherry_lt', None, None, 'cherry', None)])          # (the jam stripe deeper)
    for i in range(7):                                               # (a ring of strawberries on the top)
        a = 2 * PI * (i + 0.5) / 7
        blob(f'berry{i}', (0.078 * math.cos(a), 0.078 * math.sin(a), pl + 0.118), 0.022, M('cherry', GL),
             scale=(1, 1, 1.15))
    d = inst('front', 'cake_dome', (0, 0, pl))
    d.material_slots[0].material = glass_mat()

def it_locker():
    """three lockers side by side, the nearest one's door open on a cherry hoodie"""
    for x in (-0.52, 0.0):
        inst('rooms', 'locker', (x, 0, 0))
    o = inst('rooms', 'locker', (0.52, 0, 0))
    # its door taken off (the vents and the handle that stand proud of it), the opening dark inside
    cut(o, lambda vs, n: not (n in ('mint_dk', 'chrome') and min(v.y for v in vs) < -0.2))
    yf = -0.218
    parts = [rbox('inside', (0.52, yf - 0.002, 0.7), (0.39, 0.01, 1.14), 0.008, M('ink_lt', CL), sub=1)]
    parts.append(tube('hook', [(0.52, yf - 0.004, 1.13), (0.52, yf - 0.05, 1.13), (0.52, yf - 0.06, 1.1)], 0.008,
                      M('chrome', CH)))
    def hood(x, y, z):
        t = z + 0.5
        return x * (0.78 + 0.22 * t if t > 0.75 else 1.0), y, z
    parts.append(pillow('hoodie', (0.52, yf - 0.05, 0.88), (0.3, 0.07, 0.42), M('cherry', CLO), deform=hood))
    parts.append(blob('hood', (0.52, yf - 0.06, 1.08), 0.08, M('cherry_dk', CLO), scale=(1.1, 0.5, 0.8)))
    parts.append(rbox('pocket', (0.52, yf - 0.088, 0.76), (0.18, 0.012, 0.07), 0.01, M('cherry_dk', CLO), sub=1))
    # the door, open on its hinge at the right edge: mint enamel, the vents, the chrome handle on its free edge
    dw, dh = 0.4, 1.16
    door = [rbox('door', (-dw / 2, -0.014, 0), (dw, 0.028, dh), 0.012, M('mint', GL))]
    for k in range(3):
        door.append(rbox(f'vent{k}', (-dw / 2, -0.03, 0.43 - 0.035 * k), (0.2, 0.008, 0.016), 0.004, M('mint_dk', GL),
                         sub=1))
    door.append(rbox('handle', (-dw + 0.04, -0.04, 0.0), (0.03, 0.03, 0.15), 0.01, M('chrome', CH)))
    door.append(rbox('card', (-dw / 2, -0.03, 0.25), (0.12, 0.006, 0.06), 0.003, M('cream_lt', CL), sub=1))
    parts.append(group(door, loc=(0.52 + 0.205, yf, 0.7), rot=(0, 0, 72)))

def it_coffee():
    """the coffee machine turned to the camera, a cherry cup on a milk saucer under its spout, coffee running into it"""
    o = inst('rooms', 'coffee_machine')
    parts = [o]
    c = (0.0, -0.135, 0.04)
    parts.append(lathe('saucer', [(0, 0.0), (0.05, 0.0), (0.075, 0.008), (0.08, 0.013), (0.074, 0.015), (0.05, 0.009),
                                  (0, 0.009)], M('milk', GL), c=c))
    c2 = (0.0, -0.135, 0.049)
    parts.append(lathe('cup', [(0, 0.0), (0.036, 0.0), (0.042, 0.006), (0.054, 0.062), (0.059, 0.072), (0.054, 0.074),
                               (0.048, 0.064), (0, 0.064)], M('cherry', GL), c=c2))
    parts.append(lathe('coffee', [(0, 0.06), (0.05, 0.06), (0.05, 0.065), (0, 0.065)], M('wood_dk', GL), c=c2))
    parts.append(lathe('crema', [(0.032, 0.0655), (0.046, 0.0655), (0.046, 0.0665), (0.032, 0.0665)], M('wood_lt', CL),
                       c=c2))
    parts.append(tube('handle', [(0.05, -0.135, 0.105), (0.083, -0.135, 0.1), (0.086, -0.135, 0.068),
                                 (0.055, -0.135, 0.062)], 0.01, M('cherry', GL)))
    parts.append(tube('stream', [(0, -0.135, 0.152), (0, -0.135, 0.13), (0, -0.135, 0.11)], 0.006, M('wood_dk', GL)))
    for k, (dx, z1) in enumerate(((-0.035, 0.3), (0.03, 0.26))):     # (two wisps of steam rising in front of it)
        pts = [(dx + 0.022 * math.sin(2.2 * j), -0.2 - 0.004 * j, 0.12 + (z1 - 0.12) * j / 5) for j in range(6)]
        parts.append(tube(f'steam{k}', pts, 0.01, M('cream_lt', CL)))
    group(parts, rot=(0, 0, 24))

def it_uniform():
    """the staff uniform on a hanger: a cream chef's jacket (cherry collar, cuffs and buttons) under a mint apron"""
    parts = []
    # the hanger: a wooden bow and a chrome hook
    parts.append(tube('bow', [(-0.2, 0, 0.36), (-0.1, 0, 0.41), (0, 0, 0.425), (0.1, 0, 0.41), (0.2, 0, 0.36)], 0.014,
                      M('wood', CL)))
    parts.append(tube('hook', [(0, 0, 0.42), (0, 0, 0.5), (0.015, 0, 0.545), (0.05, 0, 0.55), (0.065, 0, 0.52)], 0.009,
                      M('chrome', CH)))
    # the jacket: a soft body with sloping shoulders, sleeves hanging, a cherry stand-up collar and cuffs
    def body(x, y, z):
        t = z + 0.5
        if t > 0.8:
            z -= (t - 0.8) * 0.9 * abs(x) * 2
        return x * (0.92 + 0.08 * t), y, z
    parts.append(pillow('jacket', (0, 0, 0.13), (0.4, 0.12, 0.52), M('cream', CLO), deform=body))
    for s in (-1, 1):
        parts.append(pillow(f'sleeve{s}', (s * 0.22, 0.0, 0.16), (0.1, 0.1, 0.38), M('cream', CLO), rot=(0, s * 10, 0)))
        parts.append(rcyl(f'cuff{s}', (s * 0.25, 0.0, -0.025), 0.05, 0.035, 0.012, M('cherry', CLO), rot=(0, s * 10, 0),
                          segs=24))
    parts.append(rbox('collar', (0, -0.01, 0.39), (0.15, 0.1, 0.045), 0.018, M('cherry', CLO)))
    for i in range(3):
        for s in (-1, 1):
            parts.append(blob(f'btn{i}{s}', (s * 0.055, -0.064, 0.3 - 0.07 * i), 0.016, M('cherry', GL),
                              scale=(1, 0.6, 1)))
    # the mint half apron over it, its band and ties
    parts.append(rbox('apron', (0, -0.072, -0.0), (0.34, 0.02, 0.26), 0.012, M('mint', CLO)))
    parts.append(rbox('pocket', (0.06, -0.085, -0.03), (0.1, 0.008, 0.07), 0.006, M('mint_dk', CLO), sub=1))
    parts.append(tube('band', [(-0.2, -0.04, 0.13), (-0.1, -0.074, 0.13), (0.1, -0.074, 0.13), (0.2, -0.04, 0.13)], 0.014,
                      M('mint_dk', CLO)))
    parts.append(tube('tie', [(0.19, -0.05, 0.13), (0.22, -0.06, 0.07), (0.215, -0.06, 0.0)], 0.011, M('mint_dk', CLO)))
    group(parts, rot=(0, 0, 18))

def it_app():
    """the delivery app's kiosk turned to the camera, its tablet made bigger, a burger next to the cherry pin on its map"""
    o = inst('rooms', 'app_stand')
    s, P = 1.8, V((0.0, 0.11, 0.86))
    squash(o, None, ((-1, -1, 0.85), (1, 1, 2)), (s, s, s), pivot=P)
    # the screen's plane (glTF +Z faces it, leaning back): its middle and its tilt (the kit's lamp-glass panel)
    C, tilt = V((0.0, 0.104, 0.995)), 58.4
    rel = []
    def disc(name, x, y, rx, ry, h, mat, z=0.0):
        d = rcyl(name, (x, y, z + h / 2), 1.0, h, min(rx, ry) * 0.25, mat, segs=32, sub=2, scale=(rx, ry))
        return d
    # a burger: the bun's dome, the lettuce, the patty, the bottom bun (flat, proud of the screen)
    rel.append(rbox('b_top', (-0.075, 0.03, 0.012), (0.1, 0.045, 0.02), 0.016, food_mat('bun', GL)))
    rel.append(rbox('b_let', (-0.075, 0.003, 0.01), (0.11, 0.014, 0.016), 0.006, food_mat('lettuce', GL)))
    rel.append(rbox('b_pat', (-0.075, -0.014, 0.012), (0.1, 0.022, 0.02), 0.008, food_mat('patty', GL)))
    rel.append(rbox('b_bot', (-0.075, -0.036, 0.01), (0.1, 0.022, 0.016), 0.008, food_mat('bun', GL)))
    # a cream route from the burger to the pin
    rel.append(tube('route', [(-0.02, -0.02, 0.006), (0.0, -0.05, 0.006), (0.03, -0.03, 0.006), (0.03, 0.0, 0.006)],
                    0.006, M('cream_lt', CL)))
    g = group(rel, loc=P + (C - P) * s, rot=(tilt, 0, 0))
    g.scale = (s, s, s)
    group([o, g], rot=(0, 0, 30))


def it_parasol():
    inst('rooms', 'table_wood')
    inst('rooms', 'parasol', (0, 0, extra('table_wood', 'top', 0.55)))

def it_terrace():
    table_set('table_wood', 'chair_bistro', 'parasol')

def it_scooter():
    inst('garage', 'motor_vespetta', rz=90)     # (its front to +x as parked in the bay: its right side and nose show)

def it_bag():
    inst('food', 'bag')

def it_truck():
    inst('garage', 'food_truck', rz=-35)        # (its nose to the left as in the street, its +x side to the camera)

def it_van():
    inst('garage', 'tour_van', rz=-35)

def it_helmet():
    # the courier's helmet: people.glb's hat_helmet, its colour slots in the courier's colours (each loop's slot in
    # uv_layers[1]: hat cherry, hat2 the peak milk; the baked occlusion kept), subdivided smooth; tipped back a little so
    # its peak and its opening show (an ink lining inside, where the head would be)
    src = kit('people')['hat_helmet']
    o = src.copy()
    o.data = src.data.copy()
    me = o.data
    uv1 = me.uv_layers[1].data
    col = me.color_attributes[0]
    want = {8: 'cherry', 9: 'milk'}       # people.py SLOTS: 8 hat, 9 hat2
    corner = col.domain == 'CORNER'
    for poly in me.polygons:
        for li in poly.loop_indices:
            slot = int(uv1[li].uv[0] * 16)
            if slot in want:
                rgb = TL.lin(want[slot])
                i = li if corner else me.loops[li].vertex_index
                a = col.data[i].color[3]
                col.data[i].color = (rgb[0], rgb[1], rgb[2], a)
    for p in me.polygons:
        p.use_smooth = True
    put(o)
    s = o.modifiers.new('sub', 'SUBSURF')
    s.levels = s.render_levels = 2
    s.boundary_smooth = 'PRESERVE_CORNERS'
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ V(c) for c in o.bound_box]
    mid = sum(pts, V()) / 8
    lo = min(p.z for p in pts)
    lr, lz = HELMET['lining']
    lining = blob('lining', (0, 0, lz), lr, M('ink_lt', CL), scale=(1.18, 1.12, 0.62))
    o.location = (-mid.x, -mid.y, -lo)
    # the chin strap (an ink strap from the rim at either ear, a chrome buckle under the chin): what tells a helmet
    # from a cap when it is off the head
    low = [V(v.co) for v in me.vertices if v.co.z < lo + 0.1]
    ears = [max(low, key=lambda q: q.x), min(low, key=lambda q: q.x)]
    ears = [q - V((mid.x, mid.y, lo)) for q in ears]
    yc = (ears[0].y + ears[1].y) / 2 - 0.04
    drop = HELMET['strap']
    strap = tube('strap', [ears[0] + V((-0.02, 0, 0.02)), V((ears[0].x * 0.85, yc, -drop * 0.6)),
                           V((ears[0].x * 0.35, yc, -drop)), V((ears[1].x * 0.35, yc, -drop)),
                           V((ears[1].x * 0.85, yc, -drop * 0.6)), ears[1] + V((0.02, 0, 0.02))], 0.022, M('ink', CLO))
    buckle = rbox('buckle', (ears[0].x * 0.3, yc - 0.01, -drop + 0.01), (0.1, 0.05, 0.07), 0.02, M('chrome', CH))
    group([o, lining, strap, buckle], rot=(HELMET['tilt'], 0, HELMET['turn']))
HELMET = dict(tilt=-15, turn=60, lining=(0.26, 0.1), strap=0.2)


# ---------------------------------------------------------------- the items modelled for the interface
def it_tray():
    """a chrome round serving tray, the food kit's burger on its plate, a cherry soda cup"""
    lathe('tray', [(0, 0.0), (0.25, 0.0), (0.268, 0.01), (0.282, 0.03), (0.29, 0.05), (0.282, 0.062), (0.268, 0.058),
                   (0.262, 0.04), (0.255, 0.028), (0.24, 0.024), (0, 0.024)], M('chrome', CH))
    inst('food', 'dish_burger', (-0.04, 0.02, 0.024))
    # the soda cup: a cherry cup with a milk band, a cream lid, a mint straw
    c = (0.16, 0.12, 0)
    lathe('cup', [(0, 0.024), (0.052, 0.024), (0.058, 0.03), (0.07, 0.17), (0.072, 0.178), (0, 0.178)], M('cherry', GL), c=c)
    lathe('band', [(0.0645, 0.08), (0.067, 0.083), (0.0685, 0.115), (0.066, 0.118)], M('milk', GL), c=c)
    lathe('lid', [(0, 0.17), (0.074, 0.17), (0.08, 0.176), (0.079, 0.186), (0.06, 0.196), (0, 0.198)], M('cream_lt', GL), c=c)
    tube('straw', [(0.17, 0.125, 0.18), (0.175, 0.128, 0.26), (0.19, 0.14, 0.29)], 0.011, M('mint', GL))


def cheese(name, c, half, z_of_r, rot_z, mat):
    """a slice of cheese laid over something round: its top at z_of_r(r) (r from its middle), so it lies flat on top
    and its corners hang over the edge"""
    bm = bmesh.new()
    n = 16
    vs = [[bm.verts.new((half * (2 * i / n - 1), half * (2 * j / n - 1), 0)) for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    for v in bm.verts:
        v.co.z = z_of_r(math.hypot(v.co.x, v.co.y))
    o = mesh_obj(name, bm, mat)
    sol = o.modifiers.new('solid', 'SOLIDIFY')
    sol.thickness = 0.009
    sol.offset = -1
    soft(o, 0, sub=2)
    o.location = (c[0], c[1], 0)
    o.rotation_euler = (0, 0, math.radians(rot_z))
    return o


def it_pan():
    """an ink skillet with a wooden handle, a juicy patty frying in it under a melting slice of cheese; tipped to the
    camera"""
    parts = []
    prof = [(0, 0.0), (0.16, 0.0)] + arc(0.16, 0.03, 0.03, -90, 0, 6)[1:] + [(0.205, 0.075)] + \
        arc(0.193, 0.078, 0.012, 0, 180, 8)[1:] + [(0.178, 0.04)] + arc(0.15, 0.035, 0.022, 0, -90, 5)[1:] + [(0, 0.013)]
    parts.append(lathe('pan', prof, M('ink_lt', GL)))
    parts.append(tube('neck', [(0.18, 0.0, 0.055), (0.24, 0.0, 0.075), (0.28, 0.0, 0.085)], 0.022, M('ink_lt', GL)))
    parts.append(rcyl('grip', (0.37, 0.0, 0.1), 0.036, 0.2, 0.017, M('wood', CL), rot=(0, 90 - 9, 0), segs=24))
    pr, pz, pe = 0.118, 0.038, 0.025          # the patty: radius to its rounded edge, the edge's centre height, radius
    parts.append(lathe('patty', [(0, 0.013)] + arc(pr, pz, pe, -90, 90, 10) + [(0, pz + pe)],
                       food_mat('patty', GL), c=(-0.005, 0.0, 0.0)))
    def over(r):         # (the patty's top + the cheese's thickness and a hair; past its edge the corners hang down)
        if r <= pr:
            return pz + pe + 0.011
        if r <= pr + pe:
            return pz + math.sqrt(max(0.0, pe * pe - (r - pr) ** 2)) + 0.011
        return pz + 0.011 - (r - pr - pe) * 1.6
    parts.append(cheese('cheese', (-0.005, 0.0), 0.09, over, 18, M('mustard', GL)))
    group(parts, rot=(30, 0, 30))


def it_sneaker():
    """a chunky toy shoe like the people's round clogs: a cherry upper on a milk sole band, a cream_lt toe cap, collar,
    tongue and laces, two raised cream_lt speed strokes on its side; the toe to the right"""
    parts = []
    # the upper: a pillow, tall at the heel, low and round at the toe
    def up(x, y, z):
        t = x + 0.5                                      # 0 heel .. 1 toe
        top = 1.0 - 0.42 * max(0.0, t - 0.35) / 0.65     # the top falls from the instep to the toe
        z = -0.5 + (z + 0.5) * top
        y = y * (1.0 - 0.18 * max(0.0, t - 0.75) / 0.25)
        return x, y, z
    parts.append(pillow('upper', (0.0, 0.0, 0.13), (0.34, 0.15, 0.2), M('cherry', GL), deform=up))
    # the sole band: milk, a little wider, the toe turned up
    def so(x, y, z):
        return x, y, z + 0.6 * max(0.0, x - 0.3)
    parts.append(pillow('sole', (0.0, 0.0, 0.035), (0.37, 0.165, 0.06), M('milk', GL), deform=so))
    parts.append(blob('toecap', (0.15, 0.0, 0.06), 0.06, M('cream_lt', GL), scale=(0.9, 1.15, 0.7)))
    # the opening: ink inside a cream_lt collar, a cream_lt tongue in front of it
    parts.append(blob('open', (-0.075, 0.0, 0.225), 0.06, M('ink', CL), scale=(1.15, 0.9, 0.18)))
    parts.append(tube('collar', [(-0.075 + 0.072 * math.cos(2 * PI * k / 16), 0.057 * math.sin(2 * PI * k / 16),
                                  0.227 + 0.012 * math.cos(2 * PI * k / 16)) for k in range(16)], 0.016,
                      M('cream_lt', GL), closed=True))
    parts.append(rbox('tongue', (0.005, 0.0, 0.225), (0.05, 0.075, 0.05), 0.02, M('cream_lt', GL), rot=(0, -28, 0)))
    # three laces across the instep
    for k, x in enumerate((0.03, 0.065, 0.1)):
        zt = 0.2 - 0.62 * (x - 0.0)
        parts.append(tube(f'lace{k}', [(x - 0.004, -0.058, zt - 0.03), (x, -0.03, zt + 0.004), (x, 0.03, zt + 0.004),
                                       (x - 0.004, 0.058, zt - 0.03)], 0.011, M('cream_lt', GL)))
    # two speed strokes on the side the camera sees (-y)
    for k, (z, x0, x1) in enumerate(((0.15, -0.13, -0.03), (0.105, -0.15, -0.05))):
        parts.append(tube(f'speed{k}', [(x0, -0.068, z - 0.01), ((x0 + x1) / 2, -0.076, z), (x1, -0.072, z + 0.012)],
                          0.011, M('cream_lt', GL)))
    group(parts, rot=(0, 0, SNEAKER_TURN))
SNEAKER_TURN = 35


def it_tub():
    """a stone bus tub of dishes: plates stacked inside under the food kit's dirty plate, the rooms kit's mug; tipped a
    little to the camera so what is in it shows"""
    parts = []
    W, D, H, T = 0.5, 0.36, 0.15, 0.024
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        x, y, z = v.co
        k = 1.0 if z > 0 else 0.86
        v.co = V((x * W * k, y * D * k, (z + 0.5) * H))
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > 0.9], context='FACES')
    o = mesh_obj('tub', bm, M('stone', GL))
    sol = o.modifiers.new('solid', 'SOLIDIFY')
    sol.thickness = T
    sol.offset = -1
    soft(o, 0.01, sub=2)
    parts.append(o)
    # the rolled lip
    w, d, rc = W / 2 + 0.004, D / 2 + 0.004, 0.05
    pts = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(4):
            a = math.radians(90 * k + 30 * j)
            pts.append((sx * (w - rc) + rc * math.cos(a), sy * (d - rc) + rc * math.sin(a), H - 0.004))
    parts.append(tube('lip', pts, 0.017, M('stone', GL), closed=True))
    # two plain plates and the dirty one on them; the mug at the front
    for k in range(2):
        parts.append(lathe(f'plate{k}', [(0, 0.0), (0.09, 0.0), (0.1, 0.008), (0.135, 0.022), (0.145, 0.028),
                                         (0.14, 0.034), (0.1, 0.016), (0, 0.014)], M('milk', GL),
                           c=(-0.07, 0.03, T + 0.004 + 0.02 * k)))
    parts.append(inst('food', 'dish_dirty', (-0.07, 0.03, T + 0.044), 20))
    parts.append(inst('rooms', 'mug', (0.15, -0.06, T), 40))
    group(parts, rot=(14, 0, 8))


def it_card():
    """a mint card terminal: an ink screen, cream keys, a cream_lt card in its slot"""
    rbox('body', (0, 0, 0.12), (0.2, 0.09, 0.3), 0.03, M('mint', GL), rot=(-12, 0, 0), taper=(0.95, 0.95))
    R = Matrix.Rotation(math.radians(-12), 4, 'X')
    at = lambda x, z, y=-0.047: (R @ V((x, y, z - 0.12))) + V((0, 0, 0.12))
    # the screen and the keys sit on the front face (-y)
    rbox('screen', at(0, 0.2), (0.15, 0.012, 0.085), 0.008, M('ink', GL), rot=(-12, 0, 0), sub=1)
    rbox('amount', at(0.02, 0.205, -0.054), (0.08, 0.004, 0.02), 0.003, M('mint_lt', LMP), rot=(-12, 0, 0), sub=1)
    cols = ['cream_lt'] * 6 + ['cherry', 'mustard', 'mint_lt']
    for i in range(3):
        for j in range(3):
            rbox(f'key{i}{j}', at(-0.045 + 0.045 * j, 0.115 - 0.038 * i, -0.05), (0.034, 0.014, 0.026), 0.007,
                 M(cols[i * 3 + j], GL), rot=(-12, 0, 0), sub=1)
    # the card, standing in the slot on top
    rbox('slot', at(0, 0.27, 0.0), (0.16, 0.03, 0.02), 0.006, M('mint_dk', GL), rot=(-12, 0, 0), sub=1)
    rbox('card', at(0, 0.32, 0.0), (0.14, 0.01, 0.1), 0.006, M('cream_lt', GL), rot=(-12, 0, 0), sub=1)
    rbox('stripe', at(0, 0.335, -0.0065), (0.14, 0.004, 0.022), 0.002, M('cherry', GL), rot=(-12, 0, 0), sub=1)
    rbox('chip', at(-0.035, 0.31, -0.0065), (0.026, 0.004, 0.02), 0.003, M('mustard', GL), rot=(-12, 0, 0), sub=1)


def it_ledger():
    """a fat cherry ledger: mustard corners and bands, a cream page block, a cream_lt label, a mint bookmark"""
    th, w, d = 0.13, 0.3, 0.38      # (lying, turned to the camera a little; the spine at -x)
    parts = []
    parts.append(rbox('pages', (0.012, 0, th / 2), (w - 0.02, d - 0.03, th - 0.03), 0.01, M('cream', CL)))
    parts.append(rbox('cover_b', (0, 0, 0.012), (w, d, 0.024), 0.01, M('cherry', CLO)))
    parts.append(rbox('cover_t', (0, 0, th - 0.012), (w, d, 0.024), 0.01, M('cherry', CLO)))
    parts.append(rbox('spine', (-w / 2 + 0.012, 0, th / 2), (0.04, d, th), 0.018, M('cherry', CLO)))
    for k, z in enumerate((0.03, th - 0.03)):
        parts.append(rbox(f'band{k}', (-w / 2, 0, z), (0.05, d + 0.004, 0.018), 0.007, M('mustard', GL)))
    for sy in (-1, 1):
        for z in (0.012, th - 0.012):
            parts.append(rbox(f'corner{sy}{z}', (w / 2 - 0.03, sy * (d / 2 - 0.03), z), (0.07, 0.07, 0.034), 0.012,
                              M('mustard', GL), rot=(0, 0, 45)))
    parts.append(rbox('label', (0.02, 0, th + 0.002), (0.15, 0.1, 0.008), 0.004, M('cream_lt', CL), sub=1))
    parts.append(rbox('label_l', (0.02, 0, th + 0.007), (0.1, 0.014, 0.004), 0.002, M('cherry', CL), sub=1))
    for k in range(3):
        parts.append(rbox(f'line{k}', (w / 2 - 0.006, 0, 0.042 + 0.024 * k), (0.004, d - 0.05, 0.004), 0.0015,
                          M('cream_dk', CL), sub=1))
    parts.append(tube('ribbon', [(0.0, -d / 2 + 0.03, th - 0.02), (0.02, -d / 2 - 0.02, th - 0.04),
                                 (0.035, -d / 2 - 0.03, 0.03)], 0.011, M('mint', CLO)))
    group(parts, rot=(0, 0, 18))


def it_flyers():
    """a fanned stack of three cream_lt flyers, each with a cherry header band, a mustard burger dot and cream_dk lines"""
    parts = []
    for k, (ang, dx, dy) in enumerate(((-16, -0.05, 0.03), (0, 0.0, 0.0), (16, 0.05, -0.03))):
        z0 = 0.012 * k
        sub = [rbox(f'sheet{k}', (0, 0, z0 + 0.005), (0.22, 0.3, 0.01), 0.004, M('cream_lt', CL), sub=1),
               rbox(f'head{k}', (0, 0.105, z0 + 0.011), (0.2, 0.07, 0.004), 0.002, M('cherry', CL), sub=1),
               rcyl(f'dot{k}', (0, 0.005, z0 + 0.012), 0.045, 0.006, 0.002, M('mustard', GL), segs=32, sub=1),
               rcyl(f'pat{k}', (0, 0.005, z0 + 0.0165), 0.03, 0.004, 0.0015, M('wood', CL), segs=32, sub=1)]
        for j in range(2):
            sub.append(rbox(f'ln{k}{j}', (0, -0.075 - 0.03 * j, z0 + 0.0105), (0.15 - 0.04 * j, 0.012, 0.003), 0.0015,
                            M('cream_dk', CL), sub=1))
        parts.append(group(sub, loc=(dx, dy, 0), rot=(0, 0, ang)))
    group(parts, rot=(52, 0, 10))


def it_whistle():
    """a chunky chrome whistle (a drum with its round face to the camera, the mouthpiece to the left, the air slot on
    top) on a cherry lanyard hanging in a loop from its ring"""
    parts = []
    parts.append(rcyl('drum', (0, 0, 0), 0.085, 0.1, 0.026, M('chrome', CH), rot=(90, 0, 0), segs=48))
    parts.append(rbox('mouth', (-0.11, 0, 0.052), (0.17, 0.085, 0.066), 0.024, M('chrome', CH)))
    parts.append(rbox('slot', (-0.018, 0, 0.088), (0.045, 0.066, 0.014), 0.006, M('ink', GL), sub=1))
    parts.append(rcyl('pea', (0, -0.052, 0), 0.04, 0.012, 0.005, M('chrome_dk', CH), rot=(90, 0, 0), segs=32))
    parts.append(ring('loop', (0.098, 0, 0.035), 0.026, 0.009, M('chrome', CH), rot=(90, 0, 0)))
    pts = [(0.118, 0, 0.04), (0.2, 0.0, 0.02), (0.25, 0.0, -0.07), (0.23, 0.0, -0.19), (0.15, 0.0, -0.24),
           (0.08, 0.0, -0.19), (0.075, 0.0, -0.09), (0.1, 0.0, 0.02)]
    parts.append(tube('lanyard', pts, 0.016, M('cherry', CLO), closed=True))
    parts.append(rbox('clip', (0.112, 0, 0.0), (0.035, 0.04, 0.05), 0.012, M('cherry_dk', GL)))
    group(parts, rot=(8, 0, 28))


def it_roller():
    """a paint roller: a mint roller, a chrome frame, a wooden handle"""
    parts = []
    parts.append(rcyl('nap', (0, 0, 0), 0.07, 0.26, 0.03, M('mint', CLO), rot=(0, 90, 0), segs=48))
    parts.append(rcyl('capL', (-0.135, 0, 0), 0.04, 0.02, 0.006, M('chrome', CH), rot=(0, 90, 0), segs=24))
    parts.append(rcyl('capR', (0.135, 0, 0), 0.04, 0.02, 0.006, M('chrome', CH), rot=(0, 90, 0), segs=24))
    parts.append(tube('frame', [(0.14, 0, 0), (0.18, 0, 0), (0.19, 0, -0.06), (0.16, 0, -0.12), (0.06, 0, -0.16),
                               (0.02, 0, -0.2)], 0.013, M('chrome', CH)))
    parts.append(rcyl('ferrule', (0.015, 0, -0.215), 0.024, 0.04, 0.008, M('chrome', CH), segs=24))
    parts.append(rcyl('handle', (0.0, 0, -0.33), 0.035, 0.2, 0.02, M('wood', CL), segs=32))
    parts.append(blob('knob', (0.0, 0, -0.43), 0.036, M('wood', CL)))
    group(parts, rot=(0, -35, 15))


ITEMS = {      # name: (staging, the pictures it replaces, what it shows)
    'bench': (it_bench, ['assets/ui4/items/bench.webp'], "the entrance's booth bench (front kit bench): waiting seats"),
    'sign': (it_sign, ['assets/ui4/items/sign.webp'], 'the A-frame menu stand by the door (front kit menu_stand): walk-ins'),
    'flowers': (it_flowers, ['assets/ui4/items/flowers.webp'], 'a pot of pink flowers (front kit plant_flowers_pink, rose blossoms): decor'),
    'table': (it_table, ['assets/ui4/items/table.webp'],
              "a dining table set (table_round, table_setting, two chair_diner_2 facing it): the dining hall's tables"),
    'armchair': (it_armchair, ['assets/ui4/items/armchair.webp'], 'the plush cherry diner chair (chair_diner_4): comfort'),
    'register': (it_register, ['assets/ui4/items/register.webp'], 'the cash register with its drawer out, notes and coins (front kit register)'),
    'cake': (it_cake, ['assets/ui4/items/cake.webp'], 'the cake on its stand under the glass dome (front kit cake_case, cake, cake_dome)'),
    'parasol': (it_parasol, ['assets/ui4/items/parasol.webp'], 'a parasol on a wooden table (rooms kit table_wood, parasol)'),
    'terrace': (it_terrace, ['assets/ui4/items/terrace.webp'],
                'a terrace table set: table_wood, two chair_bistro and the parasol'),
    'locker': (it_locker, ['assets/ui4/items/locker.webp'], 'three staff lockers, one open (rooms kit locker)'),
    'coffee': (it_coffee, ['assets/ui4/items/coffee.webp'], 'the coffee machine with a cup of coffee under its spout (rooms kit coffee_machine)'),
    'uniform': (it_uniform, ['assets/ui4/items/uniform.webp'], "the staff uniform: a chef's jacket under a mint apron on a hanger"),
    'app': (it_app, ['assets/ui4/items/app.webp'], "the delivery app's kiosk, its map with a burger and the pin (rooms kit app_stand)"),
    'scooter': (it_scooter, ['assets/ui4/items/scooter.webp'], 'the cherry scooter (garage kit motor_vespetta)'),
    'bag': (it_bag, ['assets/ui4/items/bag.webp'], "the delivery bag (the food kit's bag)"),
    'helmet': (it_helmet, ['assets/ui4/items/helmet.webp'], "the courier's helmet (people kit hat_helmet, cherry and milk)"),
    'truck': (it_truck, [], "Victor's food truck (garage kit food_truck): an event icon"),
    'van': (it_van, [], 'the tour van with its guests (garage kit tour_van): an event icon'),
    'tray': (it_tray, ['assets/ui4/items/tray.webp'], "a chrome serving tray with a burger and a soda (waiters)"),
    'pan': (it_pan, ['assets/ui4/items/pan.webp'], 'an ink skillet with a wooden handle, a patty in it (cooks)'),
    'sneaker': (it_sneaker, ['assets/ui4/items/sneaker.webp'], 'a chunky cherry toy shoe with speed strokes (waiter speed)'),
    'tub': (it_tub, ['assets/ui4/items/tub.webp'], 'a bus tub with a dirty plate and a mug (clearing tables)'),
    'card': (it_card, ['assets/ui4/items/card.webp'], 'a mint card terminal with a card in it (paying speed)'),
    'ledger': (it_ledger, ['assets/ui4/items/ledger.webp'], 'a fat cherry ledger with mustard corners (all prices)'),
    'flyers': (it_flyers, ['assets/ui4/items/flyers.webp'], 'a fanned stack of three flyers (ads)'),
    'whistle': (it_whistle, ['assets/ui4/items/whistle.webp'], 'a chrome whistle on a cherry lanyard (staff training)'),
    'roller': (it_roller, ['assets/ui4/items/roller.webp'], 'a paint roller (renovation)'),
}


# ---------------------------------------------------------------- the dishes, louder
# (the copy of each kit dish made to read in a 24 to 48 px bubble: its plate a little smaller under the food and in cream
# rather than milk, so the food fills the well and the plate does not glare; the patty and the broth deeper)
LOW = ((-1, -1, -0.01), (1, 1, 0.037))      # (the plates, the saucer: everything milk this low is the vessel)
DISH = {
    'burger': dict(plate=(0.8, 0.8), stack=1.3, sesame=True,
                   paint=[('patty', None, None, None, TL.GLOSS), ('bun', TL.GLOSS, None, 'wood_lt', None)]),
    'hotdog': dict(plate=(0.93, 0.66)),
    'doner': dict(plate=(0.8, 0.8)),
    'pizza': dict(),
    'noodle': dict(paint=[('wood_lt', None, None, 'wood', None), ('noodle', None, None, 'fries', None)]),
    'fish': dict(),
    'sushi': dict(),
    'icecream': dict(plate=(0.72, 0.72), low=0.02),
}

def dish(d):
    o = inst('food', f'dish_{d}')
    look = DISH[d]
    low = look.get('low', LOW[1][2])
    vessel = lambda vs, n: n == 'milk' and all(q.z <= low for q in vs)
    if 'plate' in look:
        sx, sy = look['plate']
        scale_faces(o, vessel, (sx, sy, 1.0))
        repaint(o, [('milk', None, ((-1, -1, -0.01), (1, 1, low)), 'cream', None)])
    if look.get('stack'):           # (the burger's layers taller: they are what tells it at 32 px)
        scale_faces(o, lambda vs, n: not vessel(vs, n), (1.0, 1.0, look['stack']), pivot=(0, 0, 0.02))
    if look.get('paint'):
        repaint(o, look['paint'])
    if look.get('sesame'):          # (seeds on the bun's dome, placed where a ray from above meets it)
        for i in range(11):
            a, r = 2.4 * i, 0.022 * math.sqrt(i + 0.6)
            h = cast(o, (r * math.cos(a), r * math.sin(a), 1.0), (0, 0, -1))
            if h:
                p, n = h
                sd = blob(f'seed{i}', p + n * 0.002, 0.008, M('cream_lt', GL), scale=(1.3, 0.75, 0.5))
                sd.rotation_euler = (n.to_track_quat('Z', 'Y') @ Euler((0, 0, a)).to_quaternion()).to_euler()
    return o


# ---------------------------------------------------------------- the render
def clear_staged():
    for o in reversed(STAGED):
        data = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if data is not None and data.users == 0:
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Curve):
                bpy.data.curves.remove(data)
    STAGED.clear()


def drop_camera():
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)


def shoot(cam, path, meta):
    bpy.context.view_layer.update()
    vis = [o for o in STAGED if o.type in ('MESH', 'CURVE')]
    TL.frame(cam, vis, margin=0.9, res=RES)
    TL.render(path)
    with open(os.path.splitext(path)[0] + '.json', 'w') as fh:
        json.dump(meta, fh, indent=1)
        fh.write('\n')


def ensure_food():
    if os.path.exists(FOOD_GLB):
        return
    os.makedirs(os.path.dirname(FOOD_GLB), exist_ok=True)
    cmd = [bpy.app.binary_path, '-b', '--factory-startup', '--python-exit-code', '1', '-P',
           os.path.join(HERE, 'food.py'), '--', '--fine', '3', '--out', FOOD_GLB, '--only', FOOD_ONLY]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode != 0 or not os.path.exists(FOOD_GLB):
        print(r.stdout[-3000:])
        raise RuntimeError('the fine food build failed')
    print('FOOD', FOOD_GLB, os.path.getsize(FOOD_GLB))


def main():
    t0 = time.time()
    ensure_food()
    TL.reset(SAMPLES)
    if RAW_ITEMS:
        os.makedirs(RAW_ITEMS, exist_ok=True)
        cam = TL.camera('icon')
        for name, (stage, repl, what) in ITEMS.items():
            if ONLY and name not in ONLY:
                continue
            t = time.time()
            stage()
            shoot(cam, os.path.join(RAW_ITEMS, name + '.png'), {'kind': 'item', 'replaces': repl, 'what': what})
            clear_staged()
            print('ITEM', name, round(time.time() - t, 1), flush=True)
        drop_camera()
    if RAW_DISHES:
        os.makedirs(RAW_DISHES, exist_ok=True)
        cam = TL.camera('dish', el=DISH_EL)
        for d in DISHES:
            if ONLY and d not in ONLY:
                continue
            t = time.time()
            dish(d)
            shoot(cam, os.path.join(RAW_DISHES, d + '.png'),
                  {'kind': 'dish', 'replaces': [f'assets/story/dish-{d}.webp'], 'what': f"the food kit's dish_{d}"})
            clear_staged()
            print('DISH', d, round(time.time() - t, 1), flush=True)
        drop_camera()
    print('DONE', round(time.time() - t0, 1))


if __name__ == '__main__':
    main()
