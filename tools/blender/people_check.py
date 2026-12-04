"""Validate the people kit of the toy look (assets/models/people.glb) against its contract (design/ferdis-toy-look.md,
"People") and the scene facts.

    blender -b --factory-startup -P tools/blender/people_check.py -- [--glb assets/models/people.glb] [--json out.json]

Exits non-zero, listing every problem, when a rule is broken.
  GLB JSON: every part of people.py's PARTS is a top-level node with its exact name, no transform, no children, one mesh
    of one primitive in material `toy`, with POSITION, NORMAL, TEXCOORD_0, TEXCOORD_1 and an RGBA COLOR_0, Draco.
  the rig: the node `rig` with root > leg-left, leg-right, torso > arm-left, arm-right, head (Kenney's names and
    hierarchy), rest rotations identity, the joints at people.py's places; its extras (palette, slots, bones, hold, seat).
  the clips: idle, walk, sit, drive, holding-both, interact-right, attack-melee-right, each as long as Kenney's (the
    timing the views are made for), targeting the rig's bones only, unit quaternions; sit and drive drop the hips by
    SIT_DROP with the legs straight out.
  re-import (glTF axes):
    * triangles within each part's budget; material ids (floor(uv.x * 16)) in {0, 1, 5, 9}, uv.y 0.5;
    * TEXCOORD_1: a known colour slot and a bone per vertex, one per face; every vertex of a part on a bone that can
      carry it (heads, hats, glasses on `head`; legs on the legs; sleeves on the arms; bodies on the torso, or on the
      head for what hangs under the chin);
    * fixed-slot colours in the palette (the locked one and the people's); occlusion within 0.35..1 and not all ones;
    * the figure: a guest (head_short, torso_tee, arms_short, legs_long) stands on the floor (its lowest point at 0),
      is 1.3 m tall, fits a 0.5 m door's half width (|x| < 0.4 with its arms down), within its triangle budget;
      sitting (`sit` at the game's seat: y = 0.27 + SIT.y) its bottom rests on the seat top (within 3 cm) and nothing
      within the seat's footprint dips more than 2 cm into it; on the owner's desk chair (seat 0.47, y = 0.53) the same;
      in `holding-both` the hold point lies between the mittens; every hat's crown clears the tallest hair it is worn
      over, and no hat comes down over the eyes.
"""
import bpy, os, sys, json, struct, math
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
GLB = os.path.abspath(argv[argv.index('--glb') + 1] if '--glb' in argv else os.path.join(ROOT, 'assets', 'models', 'people.glb'))
OUTJ = argv[argv.index('--json') + 1] if '--json' in argv else None
sys.argv = [sys.argv[0]]   # (people.py reads its own arguments at import)
import people as PP  # noqa: E402

V = Vector
problems, notes = [], {}
def fail(msg):
    problems.append(msg)

SEAT, SIT_Y, DESK_SEAT, DESK_Y = 0.27, 0.06, 0.47, 0.27 + 0.2 + 0.06   # (world.js: H.seat, SIT.y; the owner at H.seat + 0.2)
GUEST = ['head_short', 'torso_tee', 'arms_short', 'legs_long']
BUDGET_FIG = 950        # a guest's triangles (today's Kenney figure 723, a cook with today's hat about 1100)
IDS = {0, 1, 5, 9}
BONE_OK = {'head': {'head'}, 'hat': {'head'}, 'face': {'head'}, 'torso': {'torso'}, 'arms': {'arm-left', 'arm-right'},
           'legs': {'leg-left', 'leg-right'}}
ACC_BONE = {'bowtie': {'head'}, 'scarf': {'head'}, 'headset': {'head'}, 'tie': {'torso'}, 'apron': {'torso'},
            'satchel': {'torso'}, 'clipboard': {'arm-left'}, 'hammer': {'arm-right'}}

# ---------------------------------------------------------------- GLB JSON
d = open(GLB, 'rb').read()
clen = struct.unpack('<I', d[12:16])[0]
J = json.loads(d[20:20 + clen])
BIN = d[20 + clen + 8:]
scene = J['scenes'][J.get('scene', 0)]
top = {J['nodes'][i]['name']: J['nodes'][i] for i in scene['nodes']}
mats = [m.get('name') for m in J.get('materials', [])]
print(f"CHK {os.path.relpath(GLB, ROOT)}  {len(d) / 1024:.1f} KB  nodes={len(top)}  materials={mats}  "
      f"animations={[a['name'] for a in J.get('animations', [])]}")
if mats != ['toy']:
    fail(f'materials {mats} (want toy)')
for name in PP.PARTS:
    if name not in top:
        fail(f'{name}: node missing')
for name, n in top.items():
    if name == 'rig':
        continue
    if name not in PP.PARTS:
        fail(f'{name}: unexpected node')
        continue
    if n.get('children') or any(k in n for k in ('translation', 'rotation', 'scale', 'matrix')):
        fail(f'{name}: has children or a node transform')
    prims = J['meshes'][n['mesh']]['primitives'] if 'mesh' in n else []
    if len(prims) != 1:
        fail(f'{name}: {len(prims)} primitives (want one)')
        continue
    attrs = prims[0]['attributes']
    for a in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'TEXCOORD_1', 'COLOR_0'):
        if a not in attrs:
            fail(f'{name}: lacks {a}')
    if 'COLOR_0' in attrs and J['accessors'][attrs['COLOR_0']]['type'] != 'VEC4':
        fail(f'{name}: COLOR_0 not RGBA')
    if 'KHR_draco_mesh_compression' not in prims[0].get('extensions', {}):
        fail(f'{name}: not draco')

# ---------------------------------------------------------------- the rig
nodes = J['nodes']
rig = top.get('rig')
REST = {}
if not rig:
    fail('rig: node missing')
else:
    ex = rig.get('extras', {})
    for k in ('palette', 'slots', 'bones', 'hold', 'seat', 'hat_hair'):
        if k not in ex:
            fail(f'rig: extras lack {k}')
    if ex.get('bones') != PP.BONES:
        fail(f"rig: bones {ex.get('bones')}")
    if ex.get('slots') != PP.SLOTS:
        fail(f"rig: slots {ex.get('slots')}")
    def walk(i, parent):
        n = nodes[i]
        if 'rotation' in n or 'scale' in n:
            fail(f"rig: {n['name']} has a rest rotation or scale")
        REST[n['name']] = (parent, V(n.get('translation', (0, 0, 0))))
        for c in n.get('children', []):
            walk(c, n['name'])
    for c in rig.get('children', []):
        walk(c, None)
    for b in PP.BONES:
        if b not in REST:
            fail(f'rig: bone {b} missing')
        elif REST[b][0] != PP.PARENT[b]:
            fail(f'rig: {b} under {REST[b][0]} (want {PP.PARENT[b]})')
        elif (REST[b][1] - V(PP.JOINT[b])).length > 1e-4:
            fail(f'rig: {b} at {tuple(REST[b][1])} (want {PP.JOINT[b]})')

# ---------------------------------------------------------------- the clips
def acc(i):
    a = J['accessors'][i]
    bv = J['bufferViews'][a['bufferView']]
    n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    vals = struct.unpack_from('<%df' % (a['count'] * n), BIN, o)
    return [tuple(vals[k * n:(k + 1) * n]) for k in range(a['count'])]
ken = {k: max(tr['t'][-1] for tr in v) for k, v in PP.kenney_clips().items()}   # (Kenney's clips' lengths)
CLIP = {}
names = [a['name'] for a in J.get('animations', [])]
if names != PP.CLIPS:
    fail(f'clips {names} (want {PP.CLIPS})')
for an in J.get('animations', []):
    tracks = {}
    dur = 0.0
    for ch in an['channels']:
        s = an['samplers'][ch['sampler']]
        node = nodes[ch['target']['node']]['name']
        if node not in PP.BONES:
            fail(f"{an['name']}: targets {node}")
        t = [x[0] for x in acc(s['input'])]
        v = acc(s['output'])
        dur = max(dur, t[-1])
        if ch['target']['path'] == 'rotation' and any(abs(math.sqrt(sum(c * c for c in q)) - 1) > 1e-3 for q in v):
            fail(f"{an['name']}: {node} has a quaternion that is not unit")
        tracks[(node, ch['target']['path'])] = (t, v)
    CLIP[an['name']] = tracks
    if abs(dur - ken.get(an['name'], -1)) > 1e-4:
        fail(f"{an['name']}: {dur:.4f} s long (Kenney's {ken.get(an['name'])})")
for c in ('sit', 'drive'):
    tr = CLIP.get(c, {})
    rt = tr.get(('root', 'translation'))
    if not rt or any(abs(v[1] + PP.SIT_DROP) > 1e-4 for v in rt[1]):
        fail(f'{c}: the hips do not drop by {PP.SIT_DROP}')
    for leg in ('leg-left', 'leg-right'):
        lr = tr.get((leg, 'rotation'))
        if not lr or any(abs(2 * math.degrees(math.acos(min(1, abs(q[3])))) - math.degrees(PP.SIT_LEGS)) > 0.5 for q in lr[1]):
            fail(f'{c}: {leg} not straight out')

# ---------------------------------------------------------------- re-import
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
COLS = {k: tuple(PP.s2l(c) for c in PP.hx(v)) for k, v in PP.COLS.items()}
def gl(p):
    return V((p.x, p.z, -p.y))
PARTS = {}
for ob in bpy.data.objects:
    if ob.type != 'MESH' or ob.name not in PP.PARTS:
        continue
    me = ob.data
    me.calc_loop_triangles()
    tris = len(me.loop_triangles)
    uv0 = me.uv_layers[0].data
    uv1 = me.uv_layers[1].data if len(me.uv_layers) > 1 else None
    col = me.color_attributes[0] if len(me.color_attributes) else None
    if uv1 is None or col is None:
        fail(f'{ob.name}: second uv map or colours missing on import')
        continue
    kind = ob.name.split('_')[0]
    bud = PP.BUDGET[kind]
    if tris > bud:
        fail(f'{ob.name}: {tris} triangles > {bud}')
    vb, vs, vslot = {}, {}, {}
    alphas, fixed_bad = [], set()
    for p in me.polygons:
        ids, slots, bones = set(), set(), set()
        for li in p.loop_indices:
            u, v = uv0[li].uv
            ids.add(int(u * 16))
            if abs(v - 0.5) > 1e-3:
                fail(f'{ob.name}: uv.y {v:.3f}')
            su, sv = uv1[li].uv
            slots.add(int(su * 16))
            bones.add(int((1.0 - sv) * 16))   # (Blender's v = 1 - glTF's)
        if len(ids) > 1 or len(slots) > 1 or len(bones) > 1:
            fail(f'{ob.name}: a face mixes ids, slots or bones')
        i, s, b = ids.pop(), slots.pop(), bones.pop()
        if i not in IDS:
            fail(f'{ob.name}: material id {i}')
        if not 0 <= s < len(PP.SLOTS):
            fail(f'{ob.name}: slot {s}')
        if not 0 <= b < len(PP.BONES):
            fail(f'{ob.name}: bone {b}')
            continue
        for vi in p.vertices:
            vb[vi] = b
            vslot[vi] = s
        for li in p.loop_indices:
            c = col.data[li].color
            alphas.append(c[3])
            if s == 0:
                best = min(COLS, key=lambda k: sum((c[j] - COLS[k][j]) ** 2 for j in range(3)))
                if math.sqrt(sum((c[j] - COLS[best][j]) ** 2 for j in range(3))) > 0.01:
                    fixed_bad.add(tuple(round(x, 3) for x in c[:3]))
    if fixed_bad:
        fail(f'{ob.name}: fixed colours outside the palette {sorted(fixed_bad)[:3]}')
    if alphas and (min(alphas) < PP.AO_MIN - 0.01 or max(alphas) > 1.001 or min(alphas) > 0.999):
        fail(f'{ob.name}: occlusion {min(alphas):.3f}..{max(alphas):.3f}')
    ok = ACC_BONE.get(ob.name.split('_', 1)[1]) if kind == 'acc' else BONE_OK[kind]
    used = {PP.BONES[b] for b in vb.values()}
    if not used <= ok:
        fail(f'{ob.name}: on bones {sorted(used)} (want {sorted(ok)})')
    PARTS[ob.name] = dict(tris=tris, pts=[(gl(me.vertices[i].co), PP.BONES[b]) for i, b in vb.items()],
                          co=[gl(v.co) for v in me.vertices], polys=[list(p.vertices) for p in me.polygons],
                          hair=[gl(me.vertices[i].co) for i, s in vslot.items() if PP.SLOTS[s] == 'hair'])

# ---------------------------------------------------------------- the figure, posed
def quat(q):
    return Quaternion((q[3], q[0], q[1], q[2]))
def pose(clip, t=0.0, root_y=0.0):
    """bone -> world matrix (glTF axes) of a clip at its first key (or rest: clip None), the root lifted root_y."""
    tr = CLIP.get(clip, {}) if clip else {}
    M = {}
    for b in PP.BONES:
        T = V(PP.JOINT[b])
        R = Quaternion()
        if (b, 'translation') in tr:
            T = V(tr[(b, 'translation')][1][0])
        if (b, 'rotation') in tr:
            R = quat(tr[(b, 'rotation')][1][0])
        L = Matrix.Translation(T) @ R.to_matrix().to_4x4()
        par = PP.PARENT[b]
        M[b] = (M[par] if par else Matrix.Translation((0, root_y, 0))) @ L
    return M
REST_INV = {b: Matrix.Translation(-PP.joint_abs(b)) for b in PP.BONES}
def posed(parts, clip=None, root_y=0.0):
    M = pose(clip, root_y=root_y)
    return [(M[b] @ REST_INV[b] @ p, b, name) for name in parts if name in PARTS for p, b in PARTS[name]['pts']]

fig = sum(PARTS[n]['tris'] for n in GUEST if n in PARTS)
notes['guest_tris'] = fig
if fig > BUDGET_FIG:
    fail(f'a guest has {fig} triangles > {BUDGET_FIG}')
st = posed(GUEST, 'idle')
lo = min(p.y for p, _, _ in st)
hi = max(p.y for p, _, _ in st)
wid = max(abs(p.x) for p, _, _ in st)
notes['standing'] = dict(lowest=round(lo, 4), height=round(hi, 3), half_width=round(wid, 3))
if abs(lo) > 0.004:
    fail(f'standing: the lowest point at {lo:.4f} (want 0: feet on the floor)')
if not 1.28 < hi < 1.4:
    fail(f'standing: {hi:.3f} m tall (want about 1.3, today\'s figures 1.34)')
if wid > 0.4:
    fail(f'standing: {wid:.3f} m from the middle with the arms down')
for what, seat, y in (('chair', SEAT, SEAT + SIT_Y), ('desk chair', DESK_SEAT, DESK_Y)):
    sp = [(p, b) for p, b, n in posed(['torso_tee', 'legs_long'], 'sit', y)]
    bottom = min(p.y for p, b in sp if b == 'torso')
    dip = min(p.y for p, b in sp if abs(p.x) < 0.25 and -0.26 < p.z < 0.2)
    notes[f'sit_{what}'] = dict(bottom_over_seat=round(bottom - seat, 4), deepest_over_seat=round(dip - seat, 4))
    if not -0.01 < bottom - seat < 0.03:
        fail(f'sitting on the {what}: the bottom {bottom - seat:+.3f} m from the seat (want resting on it)')
    if dip - seat < -0.02:
        fail(f'sitting on the {what}: dips {seat - dip:.3f} m into the seat')
hp = posed(['arms_short'], 'holding-both')
hands = [p for p, b, n in hp]
hl = max(hands, key=lambda p: p.z)
hold = V(rig['extras']['hold']) if rig else V((0, 0.5, 0.2))
xs = sorted(p.x for p in hands if p.z > hold.z - 0.08)
notes['hold'] = dict(point=list(hold), hands_front=round(hl.z, 3))
if not (min(p.x for p in hands if p.x > 0) > 0.05 and max(p.x for p in hands if p.x < 0) < -0.05):
    fail('holding-both: the hands are not either side of the hold point')
if not (0.42 < hold.y < 0.62 and 0.15 < hold.z < 0.35):
    fail(f'holding-both: the hold point {tuple(hold)} is not in front of the belly')
# hats over the hair they are worn over (people.js swaps the styles that would poke through: the rig's hat_hair)
for hat in [n for n in PP.PARTS if n.startswith('hat_')]:
    heads = sorted({PP.under_hat(h, hat[4:]) for h in PP.HEADS})   # (the styles worn under it: HAT_HAIR)
    hp = [p for p, b in PARTS.get(hat, {}).get('pts', [])]
    if not hp:
        continue
    crown = max(p.y for p in hp)
    for h in heads:
        hair = [p for p, b in PARTS.get('head_' + h, {}).get('pts', [])]
        # (the top of the hair under the crown: what lies within the hat's footprint)
        hc = PP.head_xf(PP.HC)
        top_h = max([p.y for p in hair if abs(p.x) < 0.2 and abs(p.z - hc.z) < 0.18] or [0])
        if top_h > crown - 0.003:
            fail(f'{hat}: the {h} hair ({top_h:.3f}) shows through the crown ({crown:.3f})')
    # nor between its corners: from the head's middle out through every hair vertex the hat covers, the hat's outer
    # shell lies beyond the hair (its flat faces dip inside the round between their corners)
    hc = PP.head_xf(PP.HC)
    tree = BVHTree.FromPolygons(PARTS[hat]['co'], PARTS[hat]['polys'], epsilon=0.0)
    low = min(hp, key=lambda p: p.y).y
    for h in heads:
        poke, where = 0, None
        for q in PARTS.get('head_' + h, {}).get('hair', []):
            if q.y < low + 0.04:
                continue
            dv = q - hc
            dist = dv.length
            dv.normalize()
            hit = tree.ray_cast(hc, dv, dist + 0.5)
            if hit[0] is not None and hit[1].dot(dv) > 0.5 and hit[3] < dist - 0.002:   # (the shell, not the lip under its edge)
                poke += 1
                where = (round(q.x, 3), round(q.y, 3), round(q.z, 3), round(dist - hit[3], 3))
        if poke:
            fail(f'{hat}: {poke} vertices of the {h} hair poke through (one at {where[:3]}, {where[3]} m out)')
    # nothing of the hat in front of the eyes below their top (seen from the camera, 44 degrees down)
    eye = PP.head_xf((0, PP.EYE_Y + PP.EYE_R[1], 0.30))
    eye_top, eye_z = eye.y, eye.z
    low = [p for p in hp if p.z > eye_z - 0.05 and abs(p.x) < 0.2]
    if low:
        cover = min(p.y - (p.z - eye_z) * math.tan(math.radians(44)) for p in low)
        notes.setdefault('hat_eye_margin', {})[hat] = round(cover - eye_top, 3)
        if cover < eye_top - 0.03:
            fail(f'{hat}: its peak hides the eyes from the camera ({cover:.3f} < {eye_top:.3f})')

print('CHK parts', len(PARTS), json.dumps(notes))
for p in problems:
    print('  ' + p)
print('ALL OK' if not problems else f'PROBLEMS: {len(problems)}')
if OUTJ:
    json.dump(dict(problems=problems, notes=notes, parts={k: v['tris'] for k, v in PARTS.items()}), open(OUTJ, 'w'), indent=1)
sys.exit(1 if problems else 0)
