"""Ferdi's toy look - the one look of the interface pictures (Blender 5.3 headless, EEVEE), shared by the scripts that
render them (toyui_faces.py: the portraits; toyui_icons.py: the icons and the items modelled for the interface;
toyui_kit.py: the items, dishes and vehicles rendered from the kits' own models).

    import toyui_look as TL          (from a script run with: blender -b --factory-startup -P <script> -- ...)

One recipe per kind of picture, written here once:
  * the material: the kits' runtime contract read as the kit sheets read it (diner_render.py's preview): base colour =
    COLOR_0.rgb, the baked occlusion in COLOR_0.a tints towards lilac, the surface id in TEXCOORD_0.u picks clay,
    gloss, glass, lamp glass, chrome, foliage or cloth. Modelled pieces get the same surfaces by palette name
    (`mat(name, surf)`), so a modelled coin and a kit's register are one material.
  * the light: the toy rig placed in the camera's frame, so every picture is lit alike whatever its camera: a warm key
    from the screen's upper left (soft shadows to the lower right), a weak cool fill from the right, cream sky and lilac
    ground in the world (the occlusion and the shade side go lilac, never grey).
  * the cameras (KINDS): orthographic, the key in the same place on screen for all:
      icon  - 30 degrees round from the front right, 24 degrees down (a chunky object, its face and its top)
      dish  - 30 degrees round, 40 degrees down (a plate shows its food and its rim; at 32 a basket's front wall hid the
              fries, and a bowl and a pizza showed less of their tops)
      face  - 22 degrees round, 3 down (a bust turned a little: the face, the hair, the shoulders and the chest), with a
              soft warm light from the front as well, a warmer ground and the baked occlusion's lilac at 30% (a
              portrait's: light skin reads warm, not purple)
    `frame()` fits a picture on its objects' bounds (icons, items, dishes) or on a fixed box (faces share one box, so
    every head is the same size).
  * the render: transparent film, Standard view transform (the palette as authored), RGBA PNG, `SAMPLES` TAA samples.
The outline, the crop and the files are tools/toyui/pics.py's (plain python3).
"""
import bpy, math, os, sys
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
V = Vector

# the locked palette and the people's (diner.py PAL, people.py PPL), Victor's two (garage.py RIVAL), the interface's
# accents (UIX, below): sRGB hex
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
PPL = {
    'skin_1': '#f8dac2', 'skin_2': '#efbf98', 'skin_3': '#d79f70', 'skin_4': '#a9704a', 'skin_5': '#6f4932',
    'blush_1': '#f2a7a0', 'blush_2': '#ec9a86', 'blush_3': '#d9826a', 'blush_4': '#a85c48', 'blush_5': '#7c4536',
    'hair_ink': '#332e37', 'hair_brown': '#5b3b29', 'hair_chestnut': '#8c522f', 'hair_ginger': '#cf6b34',
    'hair_blond': '#e6bd6c', 'hair_grey': '#bcb6b0',
    'denim': '#5677a6', 'navy': '#3e4b6f', 'plum': '#8b68a8', 'sky': '#8dbad9', 'tangerine': '#ea8a3d', 'rose': '#e696a5',
}
RIVAL = {'rival_plum_lt': '#8a5aa3', 'rival_plum': '#663a80', 'rival_plum_dk': '#43264f',
         'rival_lime_lt': '#dbe36c', 'rival_lime': '#b9c63a', 'rival_lime_dk': '#7f8c22'}
# the interface's accents: three colours in three values each that the locked palette lacks and the interface's rewards
# need, used in the interface's pictures only (never in the 3D scene): gold (coins, trophies, stars: mustard reads as a
# yellow, not as metal), a banknote and "good" green (cash, the thumbs up, the upgrade arrow, the happy end of the mood
# scale: leaf is the plants' dull green), a jewel violet for the gems (the premium currency must not read as fruit)
UIX = {'ui_gold_lt': '#ffd95a', 'ui_gold': '#f2a922', 'ui_gold_dk': '#b86f12',
       'ui_green_lt': '#9be86a', 'ui_green': '#5cc23f', 'ui_green_dk': '#358a2a',
       'ui_gem_lt': '#b78cff', 'ui_gem': '#7b4fe0', 'ui_gem_dk': '#4e2fa6'}
COLS = {**PAL, **PPL, **RIVAL, **UIX}

def s2l(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hexlin(h):
    """'#rrggbb' -> linear rgba (the light rig's own colours, not the palette's)"""
    h = h.lstrip('#')
    return tuple(s2l(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (1.0,)

def lin(name):
    """a palette name (or '#rrggbb') -> linear rgba; refuses colours outside the palettes."""
    h = name if name.startswith('#') else COLS[name]
    if name.startswith('#') and h.lower() not in {v.lower() for v in COLS.values()}:
        raise ValueError(f'colour {name} is not in the palettes')
    h = h.lstrip('#')
    return tuple(s2l(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (1.0,)

# surface ids (the kits' TEXCOORD_0.u, design doc): the same numbers name the surfaces of modelled pieces
CLAY, GLOSS, GLASS, LAMP, CHROME, LEAF, CLOTH, GLOW = 0, 1, 2, 3, 5, 7, 9, 10
SAMPLES = 32

KINDS = {
    'icon': dict(az=30.0, el=24.0, key=4.4, fill=0.45, rim=1.8, world=0.72, exposure=0.45),     # (a reward: a firm key, a deep shade)
    'dish': dict(az=30.0, el=40.0, key=4.4, fill=0.45, rim=1.8, world=0.72),
    'face': dict(az=22.0, el=3.0, front=1.8, world=1.0, ground='#efd9cc'),     # (a portrait's: warm, never purple)
}


def reset(samples=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MAT.clear()          # (the materials of the scene just emptied are gone)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.render.image_settings.color_depth = '8'
    sc.render.filter_size = 1.2
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.display_settings.display_device = 'sRGB'
    ee = sc.eevee
    for attr, val in (('taa_render_samples', samples or SAMPLES), ('use_shadows', True), ('shadow_ray_count', 2),
                      ('shadow_step_count', 8), ('use_raytracing', False)):
        try:
            setattr(ee, attr, val)
        except Exception:
            pass
    world = bpy.data.worlds.new('toyui')
    sc.world = world
    world.use_nodes = True
    wn, wl = world.node_tree.nodes, world.node_tree.links
    tc = wn.new('ShaderNodeTexCoord')
    sep = wn.new('ShaderNodeSeparateXYZ')
    wl.new(tc.outputs['Generated'], sep.inputs[0])
    ramp = wn.new('ShaderNodeValToRGB')
    wl.new(sep.outputs['Z'], ramp.inputs['Fac'])
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = hexlin('#b9b0e2')     # lilac ground (a kind may warm it: camera())
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = hexlin('#fff4e2')     # cream sky
    wl.new(ramp.outputs['Color'], wn['Background'].inputs['Color'])
    wn['Background'].inputs['Strength'].default_value = 1.1
    return sc


# ---------------------------------------------------------------- the material
_MAT = {}

def kit_mat(ao=1.0):
    """the kits' own models and the people's parts: colour and occlusion from COLOR_0, the surface from TEXCOORD_0.u
    (ao: how much of the baked occlusion's lilac shows; the portraits take less, a face seen full on goes purple)"""
    key = ('kit', ao)
    if key in _MAT and _MAT[key].name in bpy.data.materials:
        return _MAT[key]
    m = bpy.data.materials.new(f'toyui_kit_{ao}')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']
    at = N.new('ShaderNodeAttribute')
    at.attribute_name = 'Color'
    mixc = N.new('ShaderNodeMix'); mixc.data_type = 'RGBA'
    mixc.inputs['A'].default_value = (0.55, 0.5, 0.72, 1.0)     # occlusion: rgb * mix(lilac, 1, a)
    mixc.inputs['B'].default_value = (1, 1, 1, 1)
    aof = N.new('ShaderNodeMapRange')     # (a -> 1 - ao * (1 - a))
    aof.inputs['From Min'].default_value, aof.inputs['From Max'].default_value = 0.0, 1.0
    aof.inputs['To Min'].default_value, aof.inputs['To Max'].default_value = 1.0 - ao, 1.0
    L.new(at.outputs['Alpha'], aof.inputs['Value'])
    L.new(aof.outputs['Result'], mixc.inputs['Factor'])
    mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs['Factor'].default_value = 1.0
    L.new(at.outputs['Color'], mul.inputs['A'])
    L.new(mixc.outputs['Result'], mul.inputs['B'])
    L.new(mul.outputs['Result'], b.inputs['Base Color'])
    uv = N.new('ShaderNodeUVMap')
    sepn = N.new('ShaderNodeSeparateXYZ')
    L.new(uv.outputs['UV'], sepn.inputs[0])
    m16 = N.new('ShaderNodeMath'); m16.operation = 'MULTIPLY'; m16.inputs[1].default_value = 16.0
    L.new(sepn.outputs['X'], m16.inputs[0])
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
    gloss, glass, lamp, chrome, cloth, glow = is_id(GLOSS), is_id(GLASS), is_id(LAMP), is_id(CHROME), is_id(CLOTH), is_id(GLOW)
    L.new(comb(0.85, [(gloss, -0.62), (glass, -0.7), (lamp, -0.5), (chrome, -0.55), (cloth, 0.1)]), b.inputs['Roughness'])     # (gloss 0.23: a toy's clear highlight)
    L.new(comb(0.0, [(chrome, 0.55)]), b.inputs['Metallic'])
    L.new(comb(0.0, [(cloth, 0.8)]), b.inputs['Sheen Weight'])
    L.new(mul.outputs['Result'], b.inputs['Emission Color'])
    L.new(comb(0.0, [(lamp, 0.6), (glow, 1.0)]), b.inputs['Emission Strength'])
    b.inputs['Specular IOR Level'].default_value = 0.4
    _MAT[key] = m
    return m


def mat(name, surf=CLAY):
    """a modelled piece's material: a palette colour on one of the kits' surfaces (the same values kit_mat() gives
    that surface id)"""
    key = (name, surf)
    m = _MAT.get(key)
    if m is not None and m.name in bpy.data.materials:
        return m
    m = bpy.data.materials.new(f'toyui_{name}_{surf}')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(name)
    rough = {GLOSS: 0.23, GLASS: 0.15, LAMP: 0.35, CHROME: 0.3, CLOTH: 0.95}.get(surf, 0.85)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = 0.55 if surf == CHROME else 0.0
    b.inputs['Sheen Weight'].default_value = 0.8 if surf == CLOTH else 0.0
    b.inputs['Specular IOR Level'].default_value = 0.4
    if surf in (LAMP, GLOW):
        b.inputs['Emission Color'].default_value = lin(name)
        b.inputs['Emission Strength'].default_value = 0.6 if surf == LAMP else 1.0
    _MAT[key] = m
    return m


# ---------------------------------------------------------------- the camera and the light
def camera(kind='icon', az=None, el=None):
    """an orthographic camera looking at the origin from the kind's angle (az: degrees round from the front, +z glTF /
    -y Blender, towards the model's right side +x; el: degrees down). Returns the camera object."""
    sc = bpy.context.scene
    k = KINDS[kind]
    az = math.radians(k['az'] if az is None else az)
    el = math.radians(k['el'] if el is None else el)
    d = bpy.data.cameras.new('toyui_cam')
    d.type = 'ORTHO'
    d.clip_start, d.clip_end = 0.01, 200.0
    cam = bpy.data.objects.new('toyui_cam', d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    view = V((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))   # from the target to the camera
    cam.location = view * 40
    cam.rotation_euler = (-view).to_track_quat('-Z', 'Y').to_euler()
    lights(cam, k)
    sc.view_settings.exposure = k.get('exposure', 0.0)     # (the lit side reaching its colour: icons and items)
    w = sc.world.node_tree.nodes       # (the kind's ambient: how strong, how lilac its ground)
    w['Background'].inputs['Strength'].default_value = k.get('world', 1.1)
    next(n for n in w if n.type == 'VALTORGB').color_ramp.elements[0].color = hexlin(k.get('ground', '#b9b0e2'))
    return cam


def lights(cam, k=None):
    """the toy rig in the camera's frame: the key from the screen's upper left and a little in front, a weak cool fill
    from the right, a faint warm rim from behind on the key side (the toy shader's rim sheen), at the kind's strengths
    (k: a KINDS entry); the lights of an earlier camera are taken away first"""
    k = k or {}
    sc = bpy.context.scene
    for o in [o for o in sc.objects if o.type == 'LIGHT' and o.name.split('.')[0] in ('key', 'fill', 'rim', 'front')]:
        bpy.data.objects.remove(o, do_unlink=True)
    R = cam.matrix_world.to_3x3()
    def sun(name, col, energy, d_cam, angle, shadow=True):
        L = bpy.data.lights.new(name, 'SUN')
        L.energy = energy
        L.color = hexlin(col)[:3]
        L.angle = math.radians(angle)
        L.use_shadow = shadow
        o = bpy.data.objects.new(name, L)
        sc.collection.objects.link(o)
        d = (R @ V(d_cam)).normalized()       # the direction the light comes from
        o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        return o
    sun('key', '#ffdfae', k.get('key', 3.2), (-0.62, 0.62, 0.48), 10.0)
    sun('fill', '#cfd6ff', k.get('fill', 0.6), (0.85, 0.05, 0.5), 30.0, shadow=False)
    sun('rim', '#ffdfae', k.get('rim', 0.9), (-0.5, 0.45, -0.75), 20.0, shadow=False)
    if k.get('front'):
        sun('front', '#ffeedc', k['front'], (0.1, 0.25, 1.0), 30.0, shadow=False)


def objects_bounds(objs):
    pts = [o.matrix_world @ V(c) for o in objs for c in o.bound_box]
    return pts


def frame(cam, objs=None, box=None, margin=0.9, res=(512, 512)):
    """fit the orthographic camera on the objects' bounds (or on `box`: two corners, the faces' fixed frame): the
    picture centred, its larger extent `margin` of the frame"""
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    bpy.context.view_layer.update()
    if box is not None:
        (x0, y0, z0), (x1, y1, z1) = box
        pts = [V((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    else:
        pts = objects_bounds(objs)
    tgt = sum(pts, V()) / len(pts)
    d = cam.data
    fwd = cam.matrix_world.to_3x3() @ V((0, 0, -1))
    cam.location = tgt - fwd * 40
    d.ortho_scale = 4.0
    d.shift_x = d.shift_y = 0.0
    bpy.context.view_layer.update()
    for _ in range(5):
        co = [world_to_camera_view(sc, cam, p) for p in pts]
        xs, ys = [c.x for c in co], [c.y for c in co]
        asp = res[0] / res[1]
        ext = max((max(xs) - min(xs)) * (asp if asp > 1 else 1), (max(ys) - min(ys)) / (asp if asp < 1 else 1))
        d.shift_x += ((max(xs) + min(xs)) / 2 - 0.5) * (1 if asp >= 1 else asp)
        d.shift_y += ((max(ys) + min(ys)) / 2 - 0.5) / (asp if asp > 1 else 1)
        d.ortho_scale *= ext / margin
        bpy.context.view_layer.update()
    return d.ortho_scale


def render(path, res=None):
    sc = bpy.context.scene
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- the kits
def import_glb(path, ao=1.0):
    """import a kit; returns its top-level objects by name, every one hidden from the render (show what you stage)"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    out = {}
    for o in bpy.data.objects:
        if o in before:
            continue
        if o.parent is None:
            o.rotation_mode = 'XYZ'
            out[o.name] = o
        for s in o.material_slots:
            if s.material:
                s.material = SHADOW() if s.material.name.startswith('toy_shadow') else kit_mat(ao)
        o.hide_render = True
    return out


def SHADOW():
    """the kits' contact-shadow cards: ink-lilac by their alpha (diner_render.py's preview)"""
    if 'shadow' in _MAT and _MAT['shadow'].name in bpy.data.materials:
        return _MAT['shadow']
    m = bpy.data.materials.new('toyui_shadow')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL':
            N.remove(n)
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Color'
    tr = N.new('ShaderNodeBsdfTransparent')
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = hexlin('#3b3560')
    em.inputs['Strength'].default_value = 1.0
    mx = N.new('ShaderNodeMixShader')
    L.new(at.outputs['Alpha'], mx.inputs['Fac'])
    L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N['Material Output'].inputs['Surface'])
    try:
        m.surface_render_method = 'BLENDED'
    except Exception:
        pass
    _MAT['shadow'] = m
    return m


def kit_path(kit):
    return os.path.join(ROOT, 'assets', 'models', f'{kit}.glb')
