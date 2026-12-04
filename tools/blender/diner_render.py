"""Render cells for a toy-look kit's contact sheet (Blender 5.3 headless, EEVEE), seen from the game's camera.

    blender -b --factory-startup -P tools/blender/diner_render.py -- --glb assets/models/diner.glb --out DIR
            [--kit diner|kitchen|front] [--only table_round,chair_diner_1] [--sets] [--res 420] [--samples 16]

The camera is Ferdi's: orthographic, from the +x +z corner (glTF), 0.76 rad down.  One warm key light from the upper
left of the screen (the design doc's light rig: key at (-15, 30, 21) glTF from the target, a weak cool fill from
the right, cream sky / lilac ground ambient) over the dining hall's 1 m ink-and-cream checker.  Shading follows the
runtime contract: base colour = COLOR_0.rgb, the occlusion in COLOR_0.a tints towards lilac, the material id in
TEXCOORD_0.u picks the surface (gloss, chrome, lamp glass, cloth, foliage); `toy_shadow` cards blend ink-lilac by
their alpha.
  per model:  DIR/cell-<name>.png      enlarged (fitted to the cell)
              DIR/true-<name>.png      at 45 px per metre (a phone's view of the hall)
  --sets:     DIR/set-<tier>.png       a table with its setting and two chairs of each tier, chibi stand-ins seated
              DIR/hall.png             a corner of the hall: tables, chairs, plants, the lamp, the station
  --kit kitchen (assets/models/kitchen.glb): the kitchen's tile floor, the wall pieces on a stub of the back wall;
  --sets renders DIR/hall.png as the kitchen at level 3 with all eight stations, laid out as world.js lays it out.
  --kit front (assets/models/front.glb): the cream terrazzo of the entrance and the cashier; a register on a counter
  module, the cakes and the dome on the cake case, the menu board on a wall stub; --sets renders DIR/hall.png as the
  cashier and the entrance at their top levels, laid out as world.js lays them out.
  --kit rooms (assets/models/rooms.glb): the back rooms' pieces; the mug and the parasol on the wooden table, the coffee
  machine on a counter, the string lights between two posts, the frame and the sign on wall stubs; --sets (which also
  imports the dining, kitchen and front kits, whose pieces these rooms reuse) renders DIR/hall.png (the office),
  DIR/hall2.png (the staff room and the courier bay) and DIR/hall3.png (the terrace) at their top levels, laid out as
  world.js lays them out.
  --kit garage (assets/models/garage.glb): the vehicles turned as the game drives and parks them (the motors' fronts to
  +x as in the bay, the truck and the van to -x as in the street), the rest as they stand, on the pavement's cream.
  --kit meals (assets/models/meals.glb): the dishes, the dirty plate and the bag on a table top, each station's food on its
  station (the kitchen kit's), the sign on the grill's post; --sets renders DIR/hall.png (two tables of plates and the
  pass) and DIR/hall2.png (the eight stations with their food and signs).  --pictures DIR renders the dish pictures raw
  (DIR/pic-<name>.png, 768 px, transparent, one camera for all: 45 degrees round from the front right, 36 degrees down,
  framed on each dish's own bounding sphere so they share a scale; tools/blender/food_post.py makes the sign pictures
  and the icons of them).
  --kit outside (assets/models/outside.glb): the surroundings' pieces on the pavement's cream; --sets renders DIR/hall.png
  (the pavement and the street in front of the terrace), DIR/hall2.png (the seven neighbours round a stub of the
  building) and DIR/hall3.png (the courier bay at level 0 with its junk, as world.js ruins() lays it out).
"""
import bpy, math, os, sys
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
GLB = os.path.abspath(_arg('--glb', os.path.join(ROOT, 'assets', 'models', 'diner.glb')))
OUTD = os.path.abspath(_arg('--out', '/tmp/fds-diner'))
ONLY = [s for s in (_arg('--only', '') or '').split(',') if s]
RES = int(_arg('--res', '420'))
SAMPLES = int(_arg('--samples', '16'))
SETS = '--sets' in argv
PICS = _arg('--pictures')     # (meals: the dish pictures, raw, into this folder)
KITNAME = _arg('--kit', 'diner')
AO = '--ao' in argv        # debug: show the baked occlusion (COLOR_0.a) alone, unlit
TRUE_PXM = 45.0
os.makedirs(OUTD, exist_ok=True)

V = Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
if KITNAME == 'rooms' and SETS:     # (the pieces of the other kits these rooms reuse)
    for kit in ('diner', 'kitchen', 'front'):
        bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'assets', 'models', f'{kit}.glb'))
OWN = {o.name for o in bpy.data.objects if o.parent is None and o.type == 'MESH'}     # (the kit's own models)
if KITNAME == 'meals':    # (the food stands on the dining kit's tables and the kitchen kit's stations)
    for kit in ('diner', 'kitchen', 'rooms'):
        bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'assets', 'models', f'{kit}.glb'))
roots = {o.name: o for o in bpy.data.objects if o.parent is None and o.type == 'MESH'}
for o in roots.values():
    o.rotation_mode = 'XYZ'      # (the importer leaves quaternions; the staging below turns by euler angles)

def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c) + (1.0,)

# ---------------------------------------------------------------- runtime-like materials
def kit_preview():
    m = bpy.data.materials.new('toy_preview')
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    at = N.new('ShaderNodeAttribute')
    at.attribute_name = 'Color'
    # occlusion: rgb * mix(lilac, 1, a)
    mixc = N.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
    mixc.inputs['A'].default_value = (0.55, 0.5, 0.72, 1.0)
    mixc.inputs['B'].default_value = (1, 1, 1, 1)
    L.new(at.outputs['Alpha'], mixc.inputs['Factor'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    L.new(at.outputs['Color'], mul.inputs['A'])
    L.new(mixc.outputs['Result'], mul.inputs['B'])
    L.new(mul.outputs['Result'], b.inputs['Base Color'])
    # material id from uv.x
    uv = N.new('ShaderNodeUVMap')
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(uv.outputs['UV'], sep.inputs[0])
    m16 = N.new('ShaderNodeMath'); m16.operation = 'MULTIPLY'; m16.inputs[1].default_value = 16.0
    L.new(sep.outputs['X'], m16.inputs[0])
    fl = N.new('ShaderNodeMath'); fl.operation = 'FLOOR'
    L.new(m16.outputs[0], fl.inputs[0])
    def is_id(k):
        c = N.new('ShaderNodeMath'); c.operation = 'COMPARE'
        c.inputs[1].default_value = float(k); c.inputs[2].default_value = 0.1
        L.new(fl.outputs[0], c.inputs[0])
        return c.outputs[0]
    def comb(base, terms):
        node = N.new('ShaderNodeValue'); node.outputs[0].default_value = base
        out = node.outputs[0]
        for sock, k in terms:
            mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY_ADD'
            L.new(sock, mm.inputs[0]); mm.inputs[1].default_value = k; L.new(out, mm.inputs[2])
            out = mm.outputs[0]
        return out
    gloss, glass, lamp, chrome, leaf, cloth = is_id(1), is_id(2), is_id(3), is_id(5), is_id(7), is_id(9)
    L.new(comb(0.85, [(gloss, -0.5), (glass, -0.7), (lamp, -0.5), (chrome, -0.55), (cloth, 0.1)]), b.inputs['Roughness'])
    L.new(comb(0.0, [(chrome, 0.55)]), b.inputs['Metallic'])
    L.new(comb(0.0, [(cloth, 0.8)]), b.inputs['Sheen Weight'])
    L.new(mul.outputs['Result'], b.inputs['Emission Color'])
    L.new(comb(0.0, [(lamp, 0.6)]), b.inputs['Emission Strength'])
    b.inputs['Specular IOR Level'].default_value = 0.4
    return m

def shadow_preview():
    m = bpy.data.materials.new('toy_shadow_preview')
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL':
            N.remove(n)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Color'
    tr = N.new('ShaderNodeBsdfTransparent')
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = lin('#3b3560'); em.inputs['Strength'].default_value = 1.0
    mx = N.new('ShaderNodeMixShader')
    L.new(at.outputs['Alpha'], mx.inputs['Fac'])
    L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N['Material Output'].inputs['Surface'])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    return m

def ao_preview():
    m = bpy.data.materials.new('ao_preview')
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Color'
    em = N.new('ShaderNodeEmission')
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2   # shown as is on screen
    L.new(at.outputs['Alpha'], pw.inputs[0])
    L.new(pw.outputs[0], em.inputs['Color'])
    L.new(em.outputs[0], N['Material Output'].inputs['Surface'])
    return m

KIT, SHADOW = (ao_preview() if AO else kit_preview()), shadow_preview()
for o in roots.values():
    slots = [s.material.name if s.material else '' for s in o.material_slots]
    for i, n in enumerate(slots):
        o.material_slots[i].material = SHADOW if n.startswith('toy_shadow') else KIT

def mk_mat(name, hexcol, rough=0.85):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(hexcol)
    b.inputs['Roughness'].default_value = rough
    return m

# ---------------------------------------------------------------- look: light rig, floor, camera
sc.render.engine = 'BLENDER_EEVEE'
try:
    sc.eevee.taa_render_samples = SAMPLES
except Exception:
    pass
for attr, val in (('use_shadows', True), ('shadow_ray_count', 2), ('shadow_step_count', 8), ('use_raytracing', False)):
    try:
        setattr(sc.eevee, attr, val)
    except Exception:
        pass
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
world = bpy.data.worlds.new('w')
sc.world = world
world.use_nodes = True
wn, wl = world.node_tree.nodes, world.node_tree.links
tc = wn.new('ShaderNodeTexCoord')
sep = wn.new('ShaderNodeSeparateXYZ')
wl.new(tc.outputs['Generated'], sep.inputs[0])
ramp = wn.new('ShaderNodeValToRGB')
wl.new(sep.outputs['Z'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].position = 0.35
ramp.color_ramp.elements[0].color = lin('#b9b0e2')     # lilac ground
ramp.color_ramp.elements[1].position = 0.65
ramp.color_ramp.elements[1].color = lin('#fff4e2')     # cream sky
wl.new(ramp.outputs['Color'], wn['Background'].inputs['Color'])
wn['Background'].inputs['Strength'].default_value = 1.1

def sun(name, col, energy, frm, angle=8.0):
    d = bpy.data.lights.new(name, 'SUN')
    d.energy = energy
    d.color = lin(col)[:3]
    d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d)
    sc.collection.objects.link(o)
    o.rotation_euler = V(frm).normalized().to_track_quat('Z', 'Y').to_euler()
    return o
gltf = lambda x, y, z: (x, -z, y)
key = sun('key', '#ffdfae', 3.2, gltf(-15, 30, 21), 10.0)
# the fill comes from the camera's right: glTF (+x, -z) side, low
fill = sun('fill', '#cfd6ff', 0.6, gltf(20, 12, -20), 30.0)
fill.data.use_shadow = False

# the dining hall floor: 1 m checker of ink and cream (the terrazzo's two colours); the kitchen's: 0.5 m tiles, milk on
# cream (its baked tiles' white and grout, softened); the front rooms': 1 m slabs of cream terrazzo, light on base
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
floor = bpy.context.active_object
fm = bpy.data.materials.new('checker')
fm.use_nodes = True
fn, fl_ = fm.node_tree.nodes, fm.node_tree.links
ck = fn.new('ShaderNodeTexChecker')
ck.inputs['Scale'].default_value = 80.0 if KITNAME == 'kitchen' else 40.0
ck.inputs['Color1'].default_value = lin('#f3e6cf')
ck.inputs['Color2'].default_value = lin({'kitchen': '#fbf6ea', 'front': '#fbf3e2', 'rooms': '#fbf3e2', 'outside': '#f3e6cf', 'garage': '#f3e6cf'}.get(KITNAME, '#4a4856'))
tco = fn.new('ShaderNodeTexCoord')
fl_.new(tco.outputs['UV'], ck.inputs['Vector'])
fl_.new(ck.outputs['Color'], fn['Principled BSDF'].inputs['Base Color'])
fn['Principled BSDF'].inputs['Roughness'].default_value = 0.8
if AO:     # unlit cream floor: only the cards darken it
    for n in list(fn):
        if n.type != 'OUTPUT_MATERIAL':
            fn.remove(n)
    e = fn.new('ShaderNodeEmission'); e.inputs['Color'].default_value = lin('#f3e6cf')
    fl_.new(e.outputs[0], fn['Material Output'].inputs['Surface'])
floor.data.materials.append(fm)
floor.location = (0.5, 0.5, 0)        # tile corners off the origin so a model sits across tiles
if KITNAME == 'front' and SETS:
    floor.location = (0.0, -12.0, 0)   # (under the cashier and the entrance: game z 8 to 23)
if KITNAME == 'rooms' and SETS:
    floor.location = (14.0, -12.0, 0)
if KITNAME == 'outside':
    floor.scale = (3.0, 3.0, 1.0)
    floor.location = (14.0, -12.0, -0.03) if SETS else (0.5, 0.5, 0)

# chibi stand-in (1.6 m, big head), seated or standing
def chibi(x, y, rz, seated=True):
    """(rz: the way it faces; 0 = -y, Blender's front)"""
    m = mk_mat('chibi', '#a7a3c9', 0.6)
    z0 = 0.33 if seated else 0.0
    R = Matrix.Rotation(rz, 4, 'Z')
    at = lambda px, py, pz: V((x, y, 0)) + (R @ V((px, py, pz)))
    parts = []
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.36, location=at(0, 0, z0 + (0.72 if seated else 1.22)))
    parts.append(bpy.context.active_object)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.2, depth=0.42, location=at(0, 0.02, z0 + (0.24 if seated else 0.66)))
    parts.append(bpy.context.active_object)
    if seated:
        bpy.ops.mesh.primitive_cube_add(size=1, location=at(0, -0.14, z0 + 0.04))
        th = bpy.context.active_object
        th.scale = (0.32, 0.3, 0.12)
        th.rotation_euler = (0, 0, rz)
        parts.append(th)
    else:
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.16, depth=0.45, location=at(0, 0, 0.225))
        parts.append(bpy.context.active_object)
    for p in parts:
        p.data.materials.append(m)
        for pg in p.data.polygons:
            pg.use_smooth = True
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    return bpy.context.active_object

cam_d = bpy.data.cameras.new('cam')
cam_d.type = 'ORTHO'
cam_d.clip_start = 0.05
cam_d.clip_end = 200
cam = bpy.data.objects.new('cam', cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
VIEW = V(gltf(math.sin(math.pi / 4) * math.cos(0.76), math.sin(0.76), math.cos(math.pi / 4) * math.cos(0.76)))
sc.render.film_transparent = False
sc.render.image_settings.file_format = 'PNG'

def aim(tgt, scale):
    cam.location = V(tgt) + VIEW * 30
    cam.rotation_euler = (-VIEW).to_track_quat('-Z', 'Y').to_euler()
    cam_d.ortho_scale = scale
    cam_d.shift_x = cam_d.shift_y = 0.0
    bpy.context.view_layer.update()

def corners(objs):
    return [o.matrix_world @ V(c) for o in objs for c in o.bound_box]

def fit(objs, margin=0.86, res=None):
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    bpy.context.view_layer.update()
    pts = corners(objs)
    tgt = sum(pts, V()) / len(pts)
    aim(tgt, 4.0)
    for _ in range(4):
        co = [world_to_camera_view(sc, cam, p) for p in pts]
        xs, ys = [c.x for c in co], [c.y for c in co]
        ext = max(max(xs) - min(xs), max(ys) - min(ys))
        cam_d.shift_x += ((max(xs) + min(xs)) / 2 - 0.5)
        cam_d.shift_y += ((max(ys) + min(ys)) / 2 - 0.5)
        cam_d.ortho_scale *= ext / margin
        bpy.context.view_layer.update()

def copy(name, x=0.0, y=0.0, z=0.0, rz=0.0):
    o = roots[name].copy()
    o.location = (x, y, z)
    o.rotation_euler = (0, 0, rz)
    sc.collection.objects.link(o)
    o.hide_render = False
    return o

def render(path, res_x, res_y=None):
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y or res_x
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

def staged(name):
    """the model as the game stands it: chairs turned to face +x (the left chair of a table), the lamp hung at
    2.9 m, pictures on a wall stub, the setting on a table."""
    extra = []
    o = roots[name]
    if name.startswith('chair'):
        o.rotation_euler = (0, 0, math.pi / 2)
    if name == 'pendant_lamp':
        o.location = (0, 0, 2.2)
    if name.startswith('picture') or name == 'menu_board':
        o.location = (0, 0, 1.1)
        o.rotation_euler = (0, 0, math.pi / 2)      # on a wall along y, facing +x (like the hall's left wall)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.15, 0, 0.75))
        w = bpy.context.active_object
        w.scale = (0.3, 1.6, 1.5)
        w.data.materials.append(mk_mat('wall', '#f3e6cf'))
        extra.append(w)
    if name == 'table_setting':
        t = copy('table_round')
        o.location = (0, 0, 0.55)
        extra.append(t)
    if KITNAME == 'kitchen' and name.startswith(('wall_', 'shelf')):    # on a stub of the back wall, its bottom at 1.32 m
        o.location = (0, 0, 1.32 - o.get('bottom', o.get('board', 0.0)))
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.15, 1.35))
        w = bpy.context.active_object
        w.scale = (1.8, 0.3, 2.7)
        w.data.materials.append(mk_mat('wall', '#f3e6cf'))
        extra.append(w)
    if KITNAME == 'front':
        if name in ('register', 'condiments'):   # on a counter module, turned as the game turns them (fronts to +x)
            o.location, o.rotation_euler = (0, 0, 0.62), (0, 0, math.pi / 2)
            extra.append(copy('cash_counter', rz=math.pi / 2))
        if name.startswith('cash_counter'):
            o.rotation_euler = (0, 0, math.pi / 2)
        if name.startswith('cake') and name != 'cake_case':    # on the case's cake stand
            o.location = (0, 0, roots['cake_case'].get('plate', 0.71))
            o.rotation_euler = (0, 0, math.pi / 2)
            extra.append(copy('cake_case', rz=math.pi / 2))
            if name == 'cake_dome':
                extra.append(copy('cake_birthday', 0, 0, roots['cake_case'].get('plate', 0.71)))
        if name == 'cake_case':
            o.rotation_euler = (0, 0, math.pi / 2)
    if KITNAME == 'rooms':
        if name in ('portrait_frame', 'delivery_sign'):     # on a stub of a wall along y, facing +x
            o.location = (0, 0, 1.6)
            o.rotation_euler = (0, 0, math.pi / 2)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.15, 0, 1.35))
            w = bpy.context.active_object
            w.scale = (0.3, 3.0 if name == 'delivery_sign' else 1.8, 2.7)
            w.data.materials.append(mk_mat('wall', '#f3e6cf'))
            extra.append(w)
        if name in ('mug', 'parasol', 'parasol_3'):         # on the wooden table
            o.location = (0, 0, 0.55)
            extra.append(copy('table_wood'))
        if name == 'coffee_machine':                         # on a counter (a stand-in for the kitchen kit's)
            o.location = (0, 0, 0.63)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.05, 0.315))
            c = bpy.context.active_object
            c.scale = (1.25, 1.2, 0.63)
            c.data.materials.append(mk_mat('counter', '#f3e6cf'))
            extra.append(c)
        if name == 'string_lights':                          # between two posts
            o.location = (0, 0, roots['light_post'].get('hook', 2.62) - o.get('hook', -0.02))
            extra += [copy('light_post', -8.0), copy('light_post', 8.0)]
        if name.startswith('chair_bistro'):
            o.rotation_euler = (0, 0, math.pi / 2)          # (facing +x, as the left chair of a table)
    if KITNAME == 'garage':      # (as the game turns them: a parked motor's front to +x, the truck and the van to -x)
        if name.startswith('motor'):
            o.rotation_euler = (0, 0, math.pi / 2)
        if name in ('food_truck', 'tour_van'):
            o.rotation_euler = (0, 0, -math.pi / 2)
        if name == 'puff':
            o.location = (0, 0, 0.6)
        if name == 'scaffold_tube':
            o.location = (0, 0, 1.1)
        bpy.context.view_layer.update()     # (the turn in its matrix before the camera is fitted round it)
    if KITNAME == 'meals':       # (a dish on a table top, the bag on a counter, the station's food on its station)
        if name.startswith('prep_'):
            extra.append(copy('station_' + name[5:]))
        elif name == 'dish_sign':
            st = roots['station_burger']
            px, py, pz = st['post']
            o.location = (px, -pz, py)
            extra += [copy('station_burger'), copy('prep_burger')]
        elif name == 'bag':
            o.location = (0, 0, 0.63)
            extra.append(copy('counter', 0, 0.3))
        else:
            o.location = (0, 0, 0.55)
            extra.append(copy('table_round', 0.24))
    if KITNAME == 'outside' and name == 'junk_tape':         # (across a door, as the game hangs it)
        o.location, o.rotation_euler = (0, 0, 0.94), (0.0, -0.15, 0.0)
        if name in ('safe', 'armchair', 'low_table'):
            o.rotation_euler = (0, 0, math.pi / 2)          # (as the game turns them: their fronts to +x)
    return o, extra

for o in roots.values():
    o.hide_render = True

if PICS:
    # the dish pictures: each dish alone on a transparent film, the same camera and light for all; a dish's frame is
    # its bounding sphere's (one size: the plate's 0.3 m), so the dishes keep their sizes to each other
    os.makedirs(PICS, exist_ok=True)
    floor.hide_render = True
    sc.render.film_transparent = True
    el, yaw = math.radians(36), math.pi / 4
    pv = V(gltf(math.sin(yaw) * math.cos(el), math.sin(el), math.cos(yaw) * math.cos(el)))
    for name in [n for n in sorted(OWN) if n.startswith('dish_') and n not in ('dish_sign', 'dish_dirty') or n == 'bag']:
        if ONLY and name not in ONLY:
            continue
        o = roots[name]
        o.hide_render = False
        pts = corners([o])
        mid = (V((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))) + V((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))) / 2
        cam.location = mid + pv * 30
        cam.rotation_euler = (-pv).to_track_quat('-Z', 'Y').to_euler()
        cam_d.ortho_scale = 0.42
        cam_d.shift_x = cam_d.shift_y = 0.0
        bpy.context.view_layer.update()
        render(os.path.join(PICS, f'pic-{name}.png'), 768)
        o.hide_render = True
        print('PIC', name)
elif not SETS:
    names = [n for n in roots if (not ONLY or n in ONLY) and n in OWN]
    for name in names:
        o, extra = staged(name)
        o.hide_render = False
        fit([o], 0.7 if name == 'table_setting' or (KITNAME == 'garage' and o.dimensions.length > 1.5) else 0.86, (RES, RES))   # (a vehicle: clear of the inset)
        render(os.path.join(OUTD, f'cell-{name}.png'), RES)
        # the same at a phone's 45 px per metre, centred on the model
        pts = corners([o])
        aim(sum(pts, V()) / len(pts), 96 / TRUE_PXM)
        render(os.path.join(OUTD, f'true-{name}.png'), 96)
        o.hide_render = True
        for e in extra:
            bpy.data.objects.remove(e, do_unlink=True)
        print('CELL', name)
elif KITNAME == 'kitchen':
    # the kitchen at level 3 with every station, as world.js places it (game x, z -> Blender x, -z): the back row 0.78 m
    # out from the back wall, the wall pieces' bottoms at 1.32 m, the stations along the pass at z = 7, cooks behind them
    at = lambda name, x, z, y=0.0, rz=0.0: copy(name, x, -z, y, rz)
    for name, x in (('fridge_3', 20.15), ('fridge_1', 18.85), ('counter_mixer', 17.55), ('counter_sink_splash', 16.29),
                    ('counter_board', 15.03), ('counter_rack', 13.77), ('counter_pot', 12.51)):
        at(name, x, 0.78)
    at('shelf_deco', 15.6, 0.153, 1.32 - roots['shelf_deco'].get('board', 0.0))
    for x in (12.51, 13.77):
        at('wall_cabinet', x, 0.153, 1.32 - roots['wall_cabinet'].get('bottom', 0.0))
    for k, name in enumerate(('crate_tomatoes', 'crate_lettuce', 'crate_onions', 'crate_potatoes')):
        at(name, 7.75 + (k % 2) * 0.72, 0.55 + (k // 2) * 0.72, 0.0, (0.05, -0.04, -0.03, 0.06)[k])
    at('prep_table_deco', 9.6, 3.15)
    for i, d in enumerate(('burger', 'hotdog', 'doner', 'pizza', 'noodle', 'fish', 'sushi', 'icecream')):
        at(f'station_{d}', 19.0 - i * 1.55, 7.0)
        if i % 2 == 0:
            chibi(19.0 - i * 1.55, -5.95, 0.0, seated=False)
    for loc, dims, col in (((14.0, 0.0, 1.35), (14.3, 0.3, 2.7), '#f3e6cf'), ((6.85, -4.0, 0.75), (0.3, 8.3, 1.5), '#f3e6cf'),
                           ((13.45, -8.0, 0.385), (12.9, 0.62, 0.77), '#c8312f')):     # back wall, left wall, the pass
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        w = bpy.context.active_object
        w.scale = dims
        w.data.materials.append(mk_mat('wall', col))
    aim((14.6, -3.8, 0.5), 16.0)
    render(os.path.join(OUTD, 'hall.png'), 1000, 760)
    render(os.path.join(OUTD, 'hall-true.png'), round(16.0 * TRUE_PXM), round(16.0 * TRUE_PXM * 0.76))
    print('HALL')
elif KITNAME == 'front':
    # the cashier at level 3 (three registers, the birthday cake, the plant) and the entrance at its top level (five
    # benches, the host stand, the striped rug, the menus, five plants), as world.js lays them out (game x, z -> Blender
    # x, -z); walls as stubs
    at = lambda name, x, z, y=0.0, rz=0.0: copy(name, x, -z, y, rz)
    H2 = math.pi / 2
    for k in range(4):
        at('cash_counter_end' if k == 3 else 'cash_counter_3' if k == 1 else 'cash_counter', 1.59, 9.775 + k * 1.35, 0, H2)
    at('condiments', 1.65, 9.28, 0.62, H2)
    for z in (10.0, 11.8, 13.6):
        at('register', 1.55, z, 0.62, H2)
        chibi(0.75, -z, -H2, seated=False)
    pl = roots['cake_case'].get('plate', 0.71)
    at('cake_case', 1.6, 14.9, 0, H2)
    at('cake_birthday', 1.6, 14.9, pl, H2)
    at('cake_dome', 1.6, 14.9, pl, H2)
    for k in range(4):
        at('queue_post_3', 5.1, 11.0 + k * 1.3)
    for z in (11.0, 11.8, 12.6):
        chibi(4.3, -z, math.pi, seated=False)
    at('plant_flowers_pink', 6.4, 9.0)
    for b in range(5):
        along = b < 3
        x, z = (0.6, 18.65 + b * 1.6) if along else (5.6 + (b - 3) * 1.6, 17.6)
        at('bench_cushions', x, z, 0, H2 if along else 0)
    chibi(0.49, -18.25, H2); chibi(5.2, -17.49, 0.0)
    at('host_stand_3', 7.2, 21.4)
    at('rug_stripes', 3.0, 20.4, 0.001)
    at('menu_stand', 4.5, 22.3, 0, -0.5)
    at('menu_board', 10.85, 19.2, 1.2 - 0.25, -H2)
    for k, ((x, z), c) in enumerate(zip([[0.6, 22.5], [10.3, 17.6], [10.3, 22.4], [4.6, 17.6], [8.8, 22.4]],
                                        ['pink', 'yellow', 'white', 'red', 'blue'])):
        at(f'plant_flowers_{c}', x, z)
    for loc, dims, col in (((-0.0, -11.5, 1.35), (0.3, 23.0, 2.7), '#f3e6cf'), ((3.5, -8.0, 0.75), (7.0, 0.3, 1.5), '#f3e6cf'),
                           ((1.42, -17.0, 0.75), (2.85, 0.3, 1.5), '#f3e6cf'), ((6.2, -17.0, 0.75), (4.1, 0.3, 1.5), '#f3e6cf'),
                           ((7.0, -12.9, 0.75), (0.3, 9.8, 1.5), '#f3e6cf'), ((11.0, -20.0, 0.75), (0.3, 6.0, 1.5), '#f3e6cf')):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        w = bpy.context.active_object
        w.scale = dims
        w.data.materials.append(mk_mat('wall', col))
    aim((5.2, -15.6, 0.5), 16.0)
    render(os.path.join(OUTD, 'hall.png'), 1000, 760)
    render(os.path.join(OUTD, 'hall-true.png'), round(16.0 * TRUE_PXM), round(16.0 * TRUE_PXM * 0.76))
    print('HALL')
elif KITNAME == 'rooms':
    # the office (level 5), the staff room and the courier bay (level 5, twelve lockers, two coffee machines), the
    # terrace (level 4, nine tables, the top chairs), as world.js lays them out (game x, z -> Blender x, -z; game ry ->
    # Blender rz); walls as stubs
    H2 = math.pi / 2
    def at(name, x, z, y=0.0, ry=0.0):
        return copy(name, x, -z, y, ry)
    def wall_at(name, x, y, z0, ry, face):       # on a wall: its back on the wall's face (face: the face's game z or x)
        o = at(name, x, z0, y, ry)
        return o
    def stub(loc, dims, col='#f3e6cf'):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        w = bpy.context.active_object
        w.scale = dims
        w.data.materials.append(mk_mat('wall', col))
    def rendered(nm, tgt, scale):
        aim(tgt, scale)
        render(os.path.join(OUTD, f'{nm}.png'), 1000, 760)
        render(os.path.join(OUTD, f'{nm}-true.png'), round(scale * TRUE_PXM), round(scale * TRUE_PXM * 0.76))
        print('HALL', nm)
    made = set(bpy.data.objects)
    # ---- the office
    at('rug_oval_5', 3.2, 3.4, 0.001)
    at('office_desk', 3.2, 3.45)
    at('desk_chair', 3.2, 2.05)
    chibi(3.2, -2.15, math.pi, seated=True).location.z += 0.2
    at('bookcase_full', 5.5, 0.47)
    at('portrait_frame', 2.4, 0.153, 1.85 - roots['portrait_frame'].get('frame', 0.0))
    at('safe', 0.6, 6.8, 0, H2)
    at('floor_lamp', 0.65, 0.75)
    at('plant_pot', 6.3, 7.3)
    at('armchair', 1.0, 4.6, 0, H2)
    at('low_table', 1.05, 3.3, 0, H2)
    at('tv_console', 6.5, 2.6, 0, -H2)
    for loc, dims in (((3.5, 0.0, 1.35), (7.3, 0.3, 2.7)), ((0.0, -4.0, 1.35), (0.3, 8.3, 2.7)), ((7.0, -4.0, 0.75), (0.3, 8.3, 1.5))):
        stub(loc, dims)
    rendered('hall', (3.3, -3.4, 0.4), 9.5)
    for o in set(bpy.data.objects) - made:
        if o.type == 'MESH' and o.name not in roots:
            bpy.data.objects.remove(o, do_unlink=True)
    # ---- the staff room and the bay
    for k in range(9):
        at('locker_3', 21.35, 12.25 + k * 0.52, 0, H2)
    for k in range(3):
        at('locker_3', 23.55 - k * 0.52, 8.35, 0, 0.0)
    at('table_wood', 25.0, 13.4)
    for (dx, dz, ry) in ((-0.75, 0, H2), (0.75, 0, -H2), (0, 0.75, math.pi)):
        at('chair_bistro', 25.0 + dx, 13.4 + dz, 0, ry)
    at('mug', 25.2, 13.3, 0.55)
    at('counter', 26.6, 8.78)
    at('coffee_machine', 26.4, 8.55, 0.63)
    at('coffee_machine', 27.0, 8.55, 0.63)
    at('coat_rack_uniforms', 27.4, 12.0)
    at('bench_cushions', 27.25, 15.4, 0, -H2)
    at('rug_staff', 25.2, 15.4, 0.001)
    at('tv_cabinet', 24.0, 16.5, 0, math.pi)
    at('plant_pot', 27.4, 16.5)
    at('picture_large', 25.55, 8.153, 1.2, 0.0)
    chibi(22.25, -12.77, -H2, seated=False)
    at('counter', 22.7, 0.78)
    at('shelf', 22.7, 0.153, 1.32 - roots['shelf'].get('board', 0.0))
    at('delivery_sign', 25.6, 0.153, 2.1)
    at('app_stand', 21.8, 7.2, 0, H2 - 0.4)
    at('tyres', 27.4, 7.4)
    at('hazard_stripe', 27.7, 4.4, 0.001)
    at('tool_chest', 27.3, 0.44)
    at('coat_rack_helmets', 21.6, 1.0, 0, math.pi)
    chibi(23.4, -3.2, H2, seated=False)
    for loc, dims in (((24.5, 0.0, 1.35), (7.3, 0.3, 2.7)), ((21.0, -4.0, 0.75), (0.3, 8.3, 1.5)), ((24.5, -8.0, 0.75), (7.3, 0.3, 1.5)),
                      ((21.0, -12.5, 0.75), (0.3, 9.0, 1.5)), ((24.5, -17.0, 0.75), (7.3, 0.3, 1.5)), ((28.0, -8.5, 0.28), (0.3, 17.0, 0.55))):
        stub(loc, dims)
    rendered('hall2', (24.5, -8.4, 0.5), 14.0)
    for o in set(bpy.data.objects) - made:
        if o.type == 'MESH' and o.name not in roots:
            bpy.data.objects.remove(o, do_unlink=True)
    # ---- the terrace
    for i, (x, z) in enumerate(((13.4, 19.0), (19.8, 19.0), (13.4, 21.5), (16.6, 21.5), (19.8, 21.5), (23.0, 19.0), (23.0, 21.5),
                                (26.2, 19.0), (26.2, 21.5))):
        at('table_wood_4', x, z)
        at('parasol_3', x, z, 0.55)
        for s in (-1, 1):
            at('chair_bistro_3', x + s * 0.72, z, 0, -s * H2)
        if i % 3 == 0:
            chibi(x - 0.78, -z, H2)
    x = 11.6
    while x < 27.6:
        at('hedge_flowers', x + 0.8, 22.7)
        x += 2.0
    z = 17.6
    while z < 22:
        at('hedge_flowers', 27.7, z + 0.8, 0, H2)
        z += 2.0
    for x in (11.6, 27.6):
        at('light_post', x, 20.25)
    at('string_lights', 19.6, 20.25, roots['light_post'].get('hook', 2.62) - roots['string_lights'].get('hook', -0.02))
    for loc, dims in (((19.5, -17.0, 0.75), (17.0, 0.3, 1.5)), ((11.0, -20.0, 0.75), (0.3, 6.0, 1.5))):
        stub(loc, dims)
    rendered('hall3', (19.6, -20.2, 0.8), 13.0)
elif KITNAME == 'outside':
    # the street, the neighbours and a ruin, as world.js lays them out (game x, z -> Blender x, -z; game ry -> rz)
    H2 = math.pi / 2
    def at(name, x, z, y=0.0, ry=0.0, s=1.0):
        o = copy(name, x, -z, y, ry)
        o.scale = (s, s, s)
        return o
    def stub(loc, dims, col='#f3e6cf'):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        w = bpy.context.active_object
        w.scale = dims
        w.data.materials.append(mk_mat('stub', col))
        return w
    def rendered(nm, tgt, scale, true_at=None):
        aim(tgt, scale)
        render(os.path.join(OUTD, f'{nm}.png'), 1000, 760)
        aim(true_at or tgt, 8.0)       # (a detail at a phone's 45 px per metre: the views are too wide to show whole)
        render(os.path.join(OUTD, f'{nm}-true.png'), round(8.0 * TRUE_PXM), round(8.0 * TRUE_PXM * 0.76))
        print('HALL', nm)
    def clear(made):
        for o in set(bpy.data.objects) - made:
            if o.type == 'MESH' and o.name not in roots and o != floor:
                bpy.data.objects.remove(o, do_unlink=True)
    made = set(bpy.data.objects)
    # ---- the pavement and the street in front of the terrace (buildOutside, toyOutside)
    z1 = 23.0
    stub((14.0, -(z1 + 8.6), -0.025), (70.0, 9.0, 0.01), '#2b2a33')                 # (the asphalt)
    stub((19.5, -20.0, 0.25), (17.0, 6.0, 0.5), '#b5693a')                         # (the terrace, a stub)
    for x, name, k in ((9.0, 'tree', 1), (24.5, 'tree_slim', 2)):
        at(name, x, z1 + 3.4, 0, 0.6 + k * 1.7)
    at('street_lamp', 17.0, z1 + 3.7)
    at('hydrant', 6.0, z1 + 3.55, 0, 0.3)
    at('bench_street', 21.0, z1 + 3.3)
    at('bin_street', 22.45, z1 + 3.5)
    for x in range(-6, 44, 10):
        at('curb', x, z1 + 4.0, -0.02)
    for x in range(0, 32, 4):
        at('lane_dash', x, z1 + 8.6, -0.02)
    at('manhole', 7.5, z1 + 7.0, -0.02)
    at('manhole', 24.5, z1 + 10.4, -0.02, 0.6)
    chibi(14.0, -24.7, H2, seated=False)
    chibi(20.9, -(z1 + 3.42), 0.0, seated=True)
    rendered('hall', (15.0, -(z1 + 5.0), 0.5), 18.0, (19.0, -(z1 + 3.2), 0.8))
    clear(made)
    # ---- the neighbours round a stub of the building, the alley, the deli's pavement
    stub((14.0, -11.5, 1.35), (28.0, 23.0, 2.7))
    for name, x, z in (('block_1', -4.6, -5.0), ('block_2', 5.0, -5.2), ('block_3', 16.0, -5.0), ('block_4', 27.5, -5.3),
                       ('block_5', 38.0, -5.0), ('block_6', -5.0, 5.0), ('block_7', -5.0, 16.0)):
        at(name, x, z)
    for k in range(11):
        at('low_wall_end' if k == 10 else 'low_wall', 32.2, 1.0 + 2 * k, 0, -H2)
    at('dumpster', 30.2, 1.4)
    stub((39.5, -11.2, -0.02), (13.5, 20.4, 0.01), '#beb1a0')                     # (the car park's concrete)
    for x0, x1 in ((33.2, 37.9), (41.6, 46.0)):
        for k in range(6):
            o = at('lane_dash', (x0 + x1) / 2, 6.0 + 2.6 * k, -0.008)
            o.scale = ((x1 - x0) / 2.2, 0.55, 1.0)
    at('car', 35.4, 9.9, 0, -H2)
    at('car_2', 43.9, 15.1, 0, H2)
    at('parking_sign', 38.05, 21.75, 0, -0.5)
    for x in (34.95, 44.95):
        at('garden_wall', x, 22.05)
    at('bike_rack', -3.0, z1 + 3.35, 0, H2)
    for x in (-8.9, -1.4):
        at('deli_planter', x, z1 - 0.5)
    rendered('hall2', (16.0, -2.0, 2.0), 50.0, (-4.0, -21.0, 2.5))
    clear(made)
    # ---- the courier bay at level 0 (7 x 8 m), its junk as ruins() lays it out
    R = dict(x0=21.0, x1=28.0, z0=0.0, z1=8.0)
    w, d = R['x1'] - R['x0'], R['z1'] - R['z0']
    cx, cz = (R['x0'] + R['x1']) / 2, (R['z0'] + R['z1']) / 2
    rnd = lambda i: (math.sin(i * 91.7 + cx * 7.3 + cz * 3.1) + 1) / 2
    stub((cx, -cz, 0.002), (w, d, 0.004), '#b4aa98')
    for i in range(4 + int(w * d // 18)):
        o = at('junk_plank_2' if i % 3 == 2 else 'junk_plank', R['x0'] + 0.8 + rnd(i) * (w - 1.6), R['z0'] + 0.8 + rnd(i + 50) * (d - 1.6), 0.05)
        o.scale = (1.2 + rnd(i + 9), 1, 1)
        o.rotation_mode = 'XYZ'
        o.rotation_euler = (0, (rnd(i + 7) - 0.5) * 0.4, rnd(i + 3) * 3)
    for i in range(2 + int(w * d // 30)):
        s_, x, z = 0.45 + rnd(i + 20) * 0.35, R['x0'] + 0.9 + rnd(i + 30) * (w - 1.8), R['z0'] + 0.9 + rnd(i + 40) * (d - 1.8)
        at(['junk_box', 'junk_box_open', 'junk_crate'][round(x * 3 + z * 7) % 3], x, z, 0, rnd(i + 11), s_)
    for i in range(3):
        at('junk_heap', R['x0'] + 1 + rnd(i + 60) * (w - 2), R['z0'] + 1 + rnd(i + 70) * (d - 2), 0, rnd(i + 65) * 6)
    t = at('junk_tape', 21.0, 4.0, 0.94)
    t.scale = (1.3, 1, 1)
    t.rotation_euler = (0.15, 0, H2)
    for loc, dims in (((24.5, 0.0, 1.35), (7.3, 0.3, 2.7)), ((21.0, -2.0, 0.75), (0.3, 4.0, 1.5)), ((21.0, -6.5, 0.75), (0.3, 3.0, 1.5)),
                      ((24.5, -8.0, 0.75), (7.3, 0.3, 1.5)), ((28.0, -4.0, 0.28), (0.3, 8.3, 0.55))):
        stub(loc, dims, '#d9c6a5')
    rendered('hall3', (24.5, -4.0, 0.3), 11.0, (24.5, -4.0, 0.3))
else:
    # one table per tier: the table at the origin, chairs 0.72 m either side facing it, sitters 0.06 m back
    made = []
    for tier in (1, 2, 3, 4):
        for o in made:
            bpy.data.objects.remove(o, do_unlink=True)
        made = [copy('table_round'), copy('table_setting', z=0.55),
                copy(f'chair_diner_{tier}', -0.72, 0, 0, math.pi / 2), copy(f'chair_diner_{tier}', 0.72, 0, 0, -math.pi / 2)]
        made.append(chibi(-0.78, 0, math.pi / 2))
        made.append(chibi(0.78, 0, -math.pi / 2))
        aim((0, 0, 0.62), 3.0)
        render(os.path.join(OUTD, f'set-{tier}.png'), 520, 440)
        render(os.path.join(OUTD, f'set-true-{tier}.png'), round(3.0 * TRUE_PXM), round(3.0 * TRUE_PXM * 440 / 520))
        print('SET', tier)
    for o in made:
        bpy.data.objects.remove(o, do_unlink=True)
    # a corner of the hall (glTF x to the right, z towards the street = Blender -y)
    for i, (x, z) in enumerate(((0, 0), (2.8, 0), (0, 2.3), (2.8, 2.3))):
        tier = 1 + i
        copy('table_round', x, -z)
        copy('table_setting', x, -z, 0.55)
        copy(f'chair_diner_{tier}', x - 0.72, -z, 0, math.pi / 2)
        copy(f'chair_diner_{tier}', x + 0.72, -z, 0, -math.pi / 2)
        if i % 2 == 0:
            chibi(x - 0.78, -z, math.pi / 2)
    chibi(1.4, -1.2, 0.6, seated=False)
    copy('plant_pot', -1.4, 0.5)
    copy('plant_pot_flowers', 4.2, 0.5)
    copy('waiter_station', 1.4, 0.75)
    copy('pendant_lamp', 1.4, -1.15, 2.9)
    aim((1.4, -1.1, 0.4), 6.4)
    render(os.path.join(OUTD, 'hall.png'), 1000, 760)
    render(os.path.join(OUTD, 'hall-true.png'), round(6.4 * TRUE_PXM), round(6.4 * TRUE_PXM * 0.76))
    print('HALL')
