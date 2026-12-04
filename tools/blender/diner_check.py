"""Validate a kit of the toy look (assets/models/diner.glb, kitchen.glb) against the kit contract
(design/ferdis-toy-look.md) and the scene facts.

    blender -b --factory-startup -P tools/blender/diner_check.py -- [--glb assets/models/diner.glb] [--kit diner|kitchen|front|rooms|outside|garage|meals]

The kit is named by --kit, else by the file's name.

Exits non-zero, listing every problem, when a rule is broken.
  GLB JSON: every model is a top-level node with its exact name, no transform, no children, one mesh; materials are
    exactly `toy` and `toy_shadow`; the model primitive has POSITION, NORMAL, TEXCOORD_0 and COLOR_0, COLOR_0 is
    RGBA (VEC4); Draco; floor and table models carry a `toy_shadow` card primitive, wall and ceiling ones none.
  re-import (glTF axes in the messages: +Y up, front +Z):
    * triangles within budget; material ids (floor(uv.x * 16)) in the table, one per face;
    * every vertex colour of the model in the locked palette; occlusion (alpha) within 0.35..1 and not all ones;
    * origin: on the floor at the footprint centre (the middle of what touches the floor), table_setting on the
      table top, pendant_lamp hanging from y = 0, pictures with their back on the wall (z = 0), centred;
    * sizes against the scene facts: table top 0.55 m and 0.92 m across, chair seat tops 0.27 m (and the back
      behind the sitter, who faces +Z), the setting fitting between the two plates (|x| <= 0.07), the waiters'
      station's counter at 0.7 m, plausible heights for the rest;
    * the kitchen: the back row (fridges, counters) within its 1.26 m module and 0.63 m of the wall, the counters' cherry
      top at 0.63 m, the fridges 1.575 m tall, the wall pieces' backs on the wall, the prep table 1.89 x 1.26 m, the
      crates within 0.68 m, each station within 1.33 x 1.29 m (clear of its neighbours, 1.55 m apart, and of the pass),
      its extras `top` and `post` given and the post's line clear of the model;
    * the front of the house: the benches 1.5 x 0.84 m with their seats at 0.27 m and their backs behind the sitters,
      the host stand's top at 0.85 m, the rug 2.6 x 3.6 m and flat (no card), the plants within 0.5 m (the spot by the
      back bench), the cash counter's modules filling their 1.35 m slot (0.9 m deep, the milk top at 0.62 m, origin at
      the slot's middle, their cards open only at the module's ends), the level-3 module's things clear of the
      registers' places, the register and the condiments within today's footprints, the cake case's `plate` extra on
      its stand, the cakes inside the dome, the dome glass only and without a card, the posts within 0.26 m;
    * the back rooms: today's footprints and heights of the office's, the staff room's, the terrace's and the bay's
      pieces (the desk's top at 0.87 m, the owner's seat at 0.47 m, the lockers within their 0.52 m slots and 1.35 m tall,
      the wooden table's top at 0.55 m, the parasols' canopies over the guests' heads and within 0.95 m, the hedges'
      1.6 x 0.42 m boxes, the string lights' 16 m span, the rugs' and the sign's sizes, the kiosk's and the chest's tops);
    * the surroundings: the neighbours (`block` mount) on today's footprints (the foot within w x d, the parapet's top
      at today's roof, h + 0.3; nothing reaching over the building's back or left wall), their windows' light classes
      (uv.v) present; the curb's and the low wall's modules (`strip`) filling their run, their strips open only at the
      run's ends; the trees and the lamp at today's heights, the lamp's `head`; the dumpster, the dash, the planks, the
      crate and the boxes (scaled by the game), the heap, the weeds and the tape at today's sizes;
    * the garage (garage.glb): the parts that turn (TEXCOORD_0.v: one part a face, each part's pivot in the extras `parts`,
      every vertex of a wheel within its radius of its axle), Victor's colours (the rival palette) on his truck only and
      the people's skin and hair on the tour van's guests only; the motors no wider than the bay's 1.45 m slots allow and
      as long as today's, their `seat`, and the courier posed in `drive` (people.glb, as people.js seats him) on each:
      his bottom on the cushion, his soles at the back of the leg shield, his mittens round the grips, nothing of him
      inside the motor (the box clears his helmet); the truck and the van at today's lengths (5.6 and 4.6 m), the
      mailbox's flag pivot and height, the tip's, the puff's and the scaffolding's sizes.
    * the food (meals.glb): the food's colours (food.py FOOD) allowed in this kit; every dish within 0.31 x 0.31 m and
      0.23 m tall, its `carry`; the bag within 0.26 x 0.18 x 0.2 m (the motors' boxes are 0.4 m and more inside); each
      station's food (`station` mount: the station's origin) within its station, resting on it (every part within 1.2 cm
      of the station or of the food under it, nothing sunk into it) and clear of the sign's post and disc; the sign's
      extras, its foot on the top, its disc clear of every station; carried (people.glb posed in `holding-both`: a waiter,
      a cook, a courier, the owner, every head) each dish and the bag at the hold point + `carry` with nothing of it inside
      the carrier and between the mittens; on a table in front of a seated guest (`sit`), nothing of it inside the guest.
    * card: flat at y = 0.012 above its surface, rgb white, alpha <= 0.5, 0 along its rim, covering the footprint.
"""
import bpy, os, sys, json, struct, math
from collections import Counter
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
GLB = os.path.abspath(argv[argv.index('--glb') + 1] if '--glb' in argv else os.path.join(ROOT, 'assets', 'models', 'diner.glb'))
KIT = argv[argv.index('--kit') + 1] if '--kit' in argv else os.path.splitext(os.path.basename(GLB))[0]

# name: (mount, triangle budget)
DINER = {
    'table_round': ('floor', 700), 'chair_diner_1': ('floor', 900), 'chair_diner_2': ('floor', 900),
    'chair_diner_3': ('floor', 900), 'chair_diner_4': ('floor', 900), 'table_setting': ('table', 400),
    'plant_pot': ('floor', 600), 'plant_pot_flowers': ('floor', 600), 'pendant_lamp': ('ceiling', 400),
    'picture_large': ('wall', 400), 'picture_medium': ('wall', 400), 'picture_small': ('wall', 400),
    'waiter_station': ('floor', 1200),
}
KITCHEN = {
    'fridge_1': ('floor', 600), 'fridge_2': ('floor', 700), 'fridge_3': ('floor', 1000), 'counter': ('floor', 600),
    'counter_sink': ('floor', 800), 'counter_sink_splash': ('floor', 900), 'counter_rack': ('floor', 1000),
    'counter_pot': ('floor', 900), 'counter_mixer': ('floor', 1100), 'counter_board': ('floor', 1000),
    'wall_cabinet': ('wall', 400), 'shelf': ('wall', 500), 'shelf_deco': ('wall', 800), 'prep_table': ('floor', 600),
    'prep_table_deco': ('floor', 1100), 'crate_tomatoes': ('floor', 550), 'crate_lettuce': ('floor', 550),
    'crate_onions': ('floor', 600), 'crate_potatoes': ('floor', 550), 'station_burger': ('floor', 900),
    'station_hotdog': ('floor', 1000), 'station_doner': ('floor', 1000), 'station_pizza': ('floor', 1100),
    'station_noodle': ('floor', 1100), 'station_fish': ('floor', 900), 'station_sushi': ('floor', 900),
    'station_icecream': ('floor', 1100),
}
# (front: 'run' = a module of the cash counter's run, 'rug' = lies flat, no card, 'glass' = the cake dome, no card)
FRONT = {
    'bench': ('floor', 900), 'bench_cushions': ('floor', 1100), 'host_stand': ('floor', 600), 'host_stand_3': ('floor', 900),
    'rug': ('rug', 300), 'rug_stripes': ('rug', 400), 'menu_stand': ('floor', 500), 'menu_board': ('wall', 400),
    **{f'plant_flowers_{c}': ('floor', 600) for c in ('pink', 'yellow', 'white', 'red', 'blue')},
    'cash_counter': ('run', 250), 'cash_counter_3': ('run', 450), 'cash_counter_end': ('run', 400), 'register': ('table', 300),
    'condiments': ('table', 200), 'cake_case': ('floor', 350), 'cake': ('table', 250), 'cake_birthday': ('table', 350),
    'cake_dome': ('glass', 250), 'queue_post': ('floor', 150), 'queue_post_3': ('floor', 200),
}
# (rooms: 'over' = stands on a table top without a card (the parasols), 'ceiling' = hangs from its origin (the string
# lights), 'rug' = lies flat, no card)
ROOMS = {
    'desk_sheet': ('floor', 540), 'office_desk': ('floor', 1250), 'desk_chair': ('floor', 710), 'bookcase': ('floor', 1000),
    'bookcase_full': ('floor', 1420), 'portrait_frame': ('wall', 420), 'safe': ('floor', 350), 'floor_lamp': ('floor', 260),
    **{f'rug_oval_{lv}': ('rug', 330) for lv in (2, 3, 4, 5)}, 'armchair': ('floor', 660), 'low_table': ('floor', 250),
    'tv_console': ('floor', 270), 'locker': ('floor', 240), 'locker_3': ('floor', 310), 'table_wood': ('floor', 380),
    'table_wood_4': ('floor', 380), 'chair_bistro': ('floor', 360), 'chair_bistro_2': ('floor', 440),
    'chair_bistro_3': ('floor', 520),
    'mug': ('table', 140), 'coffee_machine': ('table', 330), 'coat_rack_uniforms': ('floor', 410), 'rug_staff': ('rug', 140),
    'tv_cabinet': ('floor', 420), 'parasol': ('over', 170), 'parasol_3': ('over', 250), 'hedge': ('floor', 210),
    'hedge_flowers': ('floor', 300), 'light_post': ('floor', 170), 'string_lights': ('ceiling', 1100),
    'delivery_sign': ('wall', 590), 'app_stand': ('floor', 400), 'tyres': ('floor', 300), 'tool_chest': ('floor', 620),
    'coat_rack_helmets': ('floor', 470), 'hazard_stripe': ('rug', 60),
}
# (outside: 'block' = a neighbour (contact strips where its foot is seen, or none), 'strip' = a module of a run (the curb,
# the low wall: its strips open at the run's ends), 'loose' = lies on the floor without a card (a plank, the weeds),
# 'free' = no surface (the tape across a door: origin at its middle), 'rug' = flat on the asphalt)
OUTSIDE = {
    **{f'block_{k}': ('block', 2600 if k in (3, 5, 7) else 1400) for k in range(1, 8)},
    'tree': ('floor', 900), 'tree_round': ('floor', 900), 'tree_slim': ('floor', 900), 'street_lamp': ('floor', 400), 'curb': ('strip', 40),
    'lane_dash': ('rug', 40), 'manhole': ('rug', 120), 'hydrant': ('floor', 260), 'bench_street': ('floor', 460),
    'bin_street': ('floor', 200), 'bike_rack': ('floor', 640), 'deli_planter': ('floor', 330), 'garden_wall': ('strip', 260),
    'car': ('floor', 640), 'car_2': ('floor', 640), 'parking_sign': ('floor', 200), 'low_wall': ('strip', 80),
    'low_wall_end': ('strip', 260), 'dumpster': ('floor', 420), 'junk_plank': ('loose', 80), 'junk_plank_2': ('loose', 80),
    'junk_crate': ('floor', 260), 'junk_box': ('floor', 120), 'junk_box_open': ('floor', 260), 'junk_heap': ('floor', 260),
    'junk_weeds': ('loose', 160), 'junk_tape': ('free', 90),
}
# today's neighbours (world.js nb(x, z, w, d, h)) and what they may not reach over: the building's back wall (game z 0.15)
# for those behind it, its left wall (game x -0.15) for those to its left
BLOCKS = {'block_1': (-4.6, -5.0, 9.0, 10.0, 9.5), 'block_2': (5.0, -5.2, 10.0, 10.4, 8.0), 'block_3': (16.0, -5.0, 12.0, 10.0, 10.5),
          'block_4': (27.5, -5.3, 11.0, 10.6, 7.5), 'block_5': (38.0, -5.0, 10.0, 10.0, 9.0), 'block_6': (-5.0, 5.0, 9.6, 10.0, 7.0),
          'block_7': (-5.0, 16.0, 9.6, 12.0, 8.5)}
# (garage: 'free' = no card, origin at its middle (the puff, a scaffolding tube stretched by the game))
MOTORS = ['motor_rustbucket', 'motor_zippy', 'motor_vespetta', 'motor_volt', 'motor_viper']
GARAGE = {
    'motor_rustbucket': ('floor', 1800), 'motor_zippy': ('floor', 1600), 'motor_vespetta': ('floor', 1700), 'motor_volt': ('floor', 1800),
    'motor_viper': ('floor', 2000), 'food_truck': ('floor', 6000), 'tour_van': ('floor', 4000), 'mailbox': ('floor', 600),
    'tip': ('floor', 240), 'puff': ('free', 200), 'scaffold_post': ('floor', 180), 'scaffold_tube': ('free', 40),
}
# colours a model may carry besides the locked palette: Victor's (garage.py RIVAL) on his truck, the people's skin and
# hair (people.py PPL) on the tour van's guests
RIVAL = ['#8a5aa3', '#663a80', '#43264f', '#dbe36c', '#b9c63a', '#7f8c22']
SKIN_HAIR = ['#f8dac2', '#efbf98', '#d79f70', '#a9704a', '#6f4932', '#332e37', '#5b3b29', '#8c522f', '#cf6b34', '#e6bd6c', '#bcb6b0']
# (meals: 'station' = what stands on a station, at the station's origin, no card; 'sign' = stands on the station's top at
# its `post`, no card)
DISHES = ['burger', 'hotdog', 'doner', 'pizza', 'noodle', 'fish', 'sushi', 'icecream']
MEALS = {**{f'dish_{d}': ('table', 420) for d in DISHES}, 'dish_dirty': ('table', 330), 'bag': ('table', 300),
         **{f'prep_{d}': ('station', 420) for d in DISHES}, 'dish_sign': ('sign', 280)}
# the food's colours (food.py FOOD), allowed in the meals kit only
FOOD_PAL = ['#e0974c', '#f3c98b', '#6b3b29', '#86c447', '#c55a3b', '#f6cd5c', '#e9a94a', '#f2d98f', '#f58a63', '#f39cb4', '#c9985f']
EXTRA_PAL = {'food_truck': RIVAL, 'tour_van': SKIN_HAIR} if KIT == 'garage' else {n: FOOD_PAL for n in MEALS} if KIT == 'meals' else {}
MODELS = {'diner': DINER, 'kitchen': KITCHEN, 'front': FRONT, 'rooms': ROOMS, 'outside': OUTSIDE, 'garage': GARAGE, 'meals': MEALS}[KIT]
IDS = {0, 1, 2, 3, 5, 7, 9, 10}
PALETTE = ['#e0524a', '#c8312f', '#8f1f24', '#fbf3e2', '#f3e6cf', '#d9c6a5', '#8fd3c3', '#5fb7a6', '#3d8a7c',
           '#d18a52', '#b5693a', '#7d4526', '#e3e8ee', '#b9c0c8', '#7c8490', '#4a4856', '#2b2a33', '#fbf6ea',
           '#a39c94', '#f0b93a', '#5d9f4a']
PAL = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in PALETTE]
AO_MIN, CARD_Y, CARD_MAX = 0.35, 0.012, 0.5
problems = []
def fail(msg):
    problems.append(msg)

# ---------------------------------------------------------------- GLB JSON
d = open(GLB, 'rb').read()
clen = struct.unpack('<I', d[12:16])[0]
J = json.loads(d[20:20 + clen])
scene = J['scenes'][J.get('scene', 0)]
top = {J['nodes'][i]['name']: J['nodes'][i] for i in scene['nodes']}
mats = [m.get('name') for m in J.get('materials', [])]
print(f"CHK {os.path.relpath(GLB, ROOT)}  {len(d) / 1024:.1f} KB  nodes={len(top)}  materials={mats}  "
      f"extensions={J.get('extensionsUsed')}")
if sorted(mats) != ['toy', 'toy_shadow']:
    fail(f'materials {mats} (want toy, toy_shadow)')
for name in MODELS:
    if name not in top:
        fail(f'{name}: node missing')
for name, n in top.items():
    if name not in MODELS:
        fail(f'{name}: unexpected node')
        continue
    if n.get('children'):
        fail(f'{name}: has children')
    if any(k in n for k in ('translation', 'rotation', 'scale', 'matrix')):
        fail(f'{name}: has a node transform')
    if 'mesh' not in n:
        fail(f'{name}: no mesh')
        continue
    prims = J['meshes'][n['mesh']]['primitives']
    by = {mats[p['material']] if 'material' in p else None: p for p in prims}
    if 'toy' not in by:
        fail(f'{name}: no `toy` primitive')
        continue
    attrs = by['toy']['attributes']
    for a in ('POSITION', 'NORMAL', 'TEXCOORD_0', 'COLOR_0'):
        if a not in attrs:
            fail(f'{name}: lacks {a}')
    if 'COLOR_0' in attrs and J['accessors'][attrs['COLOR_0']]['type'] != 'VEC4':
        fail(f"{name}: COLOR_0 is {J['accessors'][attrs['COLOR_0']]['type']}, not RGBA")
    if 'KHR_draco_mesh_compression' not in by['toy'].get('extensions', {}):
        fail(f'{name}: not draco')
    want_card = MODELS[name][0] in ('floor', 'table', 'run', 'strip')
    if want_card and 'toy_shadow' not in by:
        fail(f'{name}: contact-shadow card missing')
    if not want_card and 'toy_shadow' in by and MODELS[name][0] != 'block':
        fail(f'{name}: has a card but hangs on a {MODELS[name][0]}')
    if 'toy_shadow' in by:
        ca = by['toy_shadow']['attributes'].get('COLOR_0')
        if ca is None or J['accessors'][ca]['type'] != 'VEC4':
            fail(f'{name}: card COLOR_0 missing or not RGBA')
    if len(prims) > 2:
        fail(f'{name}: {len(prims)} primitives')

# ---------------------------------------------------------------- the kitchen's facts (world.js: today's footprints)
def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

def up_area(mp, P, col, colour, y0, tol=0.006):
    """area of the model's up-facing faces of a palette colour lying at height y0."""
    a = 0.0
    for p in mp:
        vs = [P[i] for i in p.vertices]
        if any(abs(v[1] - y0) > tol for v in vs):
            continue
        if max(abs(round(v * 255) - q) for v, q in zip(col.data[p.loop_start].color_srgb[:3], colour)) > 3:
            continue
        n = [0.0, 0.0, 0.0]
        for k in range(1, len(vs) - 1):
            u = [vs[k][j] - vs[0][j] for j in range(3)]
            w = [vs[k + 1][j] - vs[0][j] for j in range(3)]
            cr = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
            n = [n[j] + cr[j] for j in range(3)]
        if n[1] > 0:
            a += 0.5 * math.sqrt(sum(x * x for x in n))
    return a

def kitchen_facts(name, mount, me, mp, P, col, lo, hi, size, ex, notes):
    if name.startswith(('fridge', 'counter')):       # the back row: 1.26 m apart, its centres 0.63 m from the wall
        if size[0] > 1.258:
            fail(f'{name}: {size[0]:.3f} wide (the back row stands 1.26 m apart)')
        if lo[2] < -0.63:
            fail(f'{name}: reaches {-lo[2]:.3f} behind its centre (the wall is 0.63 m back)')
        if hi[2] > 0.72:
            fail(f'{name}: sticks {hi[2]:.3f} out into the room')
    if name.startswith('counter'):
        a = up_area(mp, P, col, hexrgb('#c8312f'), 0.63)
        notes.append(f'cherry top {a:.2f} m2')
        if a < 0.6:
            fail(f'{name}: {a:.2f} m2 of cherry top at 0.63 m')
    if name.startswith('fridge'):
        mint = [P[i][1] for p in mp for i in p.vertices
                if max(abs(round(v * 255) - q) for v, q in zip(col.data[p.loop_start].color_srgb[:3], hexrgb('#5fb7a6'))) <= 3]
        notes.append(f'body {max(mint):.3f}')
        if abs(max(mint) - 1.575) > 0.01:
            fail(f'{name}: body {max(mint):.3f} tall (today: 1.575)')
    if mount == 'wall':
        key = 'board' if name.startswith('shelf') else 'bottom'
        if key not in ex:
            fail(f'{name}: no `{key}` extra (where the game hangs it)')
        if size[2] > 0.5:
            fail(f'{name}: stands {size[2]:.3f} out from the wall')
    if name.startswith('prep_table'):
        if abs(size[0] - 1.89) > 0.04 or abs(size[2] - 1.26) > 0.04:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f} (today: 1.89 x 1.26)')
        a = up_area(mp, P, col, hexrgb('#b9c0c8'), 0.63)
        notes.append(f'steel top {a:.2f} m2')
        if a < 0.8:
            fail(f'{name}: {a:.2f} m2 of steel top at 0.63 m')
    if name.startswith('crate') and (size[0] > 0.68 or size[2] > 0.68 or hi[1] > 0.45):
        fail(f'{name}: size {[round(v, 3) for v in size]} (today: 0.68 square, about 0.33 tall)')
    if name.startswith('station'):
        if max(-lo[0], hi[0]) > 0.665 or max(-lo[2], hi[2]) > 0.645:
            fail(f'{name}: reaches x {lo[0]:.3f}..{hi[0]:.3f}, z {lo[2]:.3f}..{hi[2]:.3f} (neighbours 1.55 m apart, the pass 0.69 m in front)')
        top, post = ex.get('top'), ex.get('post')
        if top is None or post is None or len(post) != 3:
            fail(f'{name}: extras `top` and `post` missing')
            return
        post = [float(v) for v in post]
        notes.append(f'top {top:.3f} post {post}')
        if not 0.6 <= top <= 0.9:
            fail(f'{name}: food at {top:.3f} m')
        if abs(post[0]) > 0.6 or abs(post[2]) > 0.62 or post[1] < 0.6:
            fail(f'{name}: post foot {post} off the station')
        # the post (0.025 m round, 1 m tall from its foot) and the picture on it (0.5 m square at 1.2 m) clear of the model
        tree = BVHTree.FromPolygons([me.vertices[i].co.copy() for i in range(len(me.vertices))], [list(p.vertices) for p in mp])
        for dx, dz in ((0, 0), (0.03, 0), (-0.03, 0), (0, 0.03), (0, -0.03)):
            o = Vector((post[0] + dx, -(post[2] + dz), post[1] + 0.02))
            hit = tree.ray_cast(o, Vector((0, 0, 1)), 1.0)
            if hit[0] is not None:
                fail(f'{name}: the dish post runs into the model {hit[3] + 0.02:.3f} m above its foot')
                break

# ---------------------------------------------------------------- the front of the house (world.js: today's footprints)
COUNTER_SLOT, COUNTER_TOP = 0.675, 0.62
DOME = []      # the dome's (radius, height) points, for the cakes under it

def front_facts(name, mount, me, mp, P, col, lo, hi, size, ex, notes):
    P = {i: P[i] for p in mp for i in p.vertices}      # (the model, its card left out)
    def colour_ys(hexc):
        return [P[i][1] for p in mp for i in p.vertices
                if max(abs(round(v * 255) - q) for v, q in zip(col.data[p.loop_start].color_srgb[:3], hexrgb(hexc))) <= 3]
    if name.startswith('bench'):
        seat = [P[i][1] for i in P if 0.16 < abs(P[i][0]) < 0.66 and P[i][2] > -0.19 and P[i][1] < 0.45]   # (in front of the backs)
        st = max(seat) if seat else 0
        notes.append(f'seat {st:.3f}')
        if abs(st - 0.27) > 0.006:
            fail(f'{name}: seat top {st:.3f} (the benches seat at 0.27, as the chairs)')
        if size[0] > 1.52 or size[2] > 0.86:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f} (the benches stand 1.6 m apart, 0.84 m out from the wall)')
        if max(P[i][2] for i in P if P[i][1] > hi[1] - 0.06) > -0.2:
            fail(f'{name}: its back is not behind the sitters (they face +Z)')
        if not 0.85 <= hi[1] <= 1.0:
            fail(f'{name}: {hi[1]:.3f} tall')
    if name.startswith('host_stand'):
        wood = colour_ys('#b5693a')
        notes.append(f'top {max(wood):.3f}')
        if abs(max(wood) - 0.85) > 0.006:
            fail(f'{name}: its top at {max(wood):.3f} (today: 0.85)')
        if size[0] > 0.82 or size[2] > 0.58:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f} (today: 0.8 x 0.56)')
    if mount == 'rug':
        if abs(size[0] - 2.6) > 0.02 or abs(size[2] - 3.6) > 0.02 or hi[1] > 0.011:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f}, {hi[1]:.4f} thick (today: 2.6 x 3.6, flat under the cards at 0.012)')
    if name == 'menu_stand' and (size[0] > 0.52 or size[2] > 0.4 or not 0.7 <= hi[1] <= 1.0):
        fail(f'{name}: size {[round(v, 3) for v in size]} (today: 0.5 x 0.3, 0.8 tall)')
    if name == 'menu_board' and (size[1] > 0.52 or size[0] > 0.76):
        fail(f'{name}: {size[0]:.3f} x {size[1]:.3f} (it hangs in the wall\'s 0.55 m cream band)')
    if name.startswith('plant') and (max(size[0], size[2]) > 0.5 or not 0.6 <= hi[1] <= 1.0):
        fail(f'{name}: size {[round(v, 3) for v in size]} (within 0.5 m: the spot by the back bench)')
    if mount == 'run':
        run = ex.get('run')
        if not run or abs(float(run[0]) + COUNTER_SLOT) > 1e-3 or abs(float(run[1]) - COUNTER_SLOT) > 1e-3:
            fail(f'{name}: extras `run` {run} (the slot: -0.675..0.675)')
        if lo[0] < -COUNTER_SLOT - 0.001 or hi[0] > COUNTER_SLOT + 0.001 or abs(hi[0] - COUNTER_SLOT) > 0.001:
            fail(f'{name}: reaches x {lo[0]:.3f}..{hi[0]:.3f} (its slot -0.675..0.675, flush with the next module at +x)')
        if not name.endswith('_end') and abs(lo[0] + COUNTER_SLOT) > 0.001:
            fail(f'{name}: starts at x {lo[0]:.3f} (flush with the next module at -x)')
        if max(-lo[2], hi[2]) > 0.451:
            fail(f'{name}: {size[2]:.3f} deep (today: 0.9)')
        a = up_area(mp, P, col, hexrgb('#fbf6ea'), COUNTER_TOP)
        notes.append(f'milk top {a:.2f} m2')
        if a < 0.9:
            fail(f'{name}: {a:.2f} m2 of milk top at 0.62 m')
        on = [P[i] for i in P if P[i][1] > COUNTER_TOP + 0.004]
        if on and (min(p[0] for p in on) < -0.44 or max(p[0] for p in on) > 0.6):
            fail(f'{name}: things on the top reach x {min(p[0] for p in on):.3f}..{max(p[0] for p in on):.3f} (the registers stand from -0.465)')
    if name == 'register' and (size[0] > 0.47 or size[2] > 0.42 or hi[1] > 0.45 or abs(lo[2] + hi[2]) > 0.04):
        fail(f'{name}: size {[round(v, 3) for v in size]} (today: 0.42 x 0.4, 0.42 tall)')
    if name == 'condiments' and (size[0] > 0.12 or size[2] > 0.31 or hi[1] > 0.31):
        fail(f'{name}: size {[round(v, 3) for v in size]} (today: ketchup and mustard 0.12 wide, 0.3 tall)')
    if name == 'cake_case':
        plate = float(ex.get('plate', 0))
        milk = colour_ys('#fbf6ea')
        notes.append(f'plate {plate:.3f} top {max(milk):.3f}')
        if abs(max(milk) - plate) > 0.006:
            fail(f'{name}: extras `plate` {plate:.3f}, its stand\'s top at {max(milk):.3f}')
        if size[0] > 0.7 or size[2] > 0.6:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f} (today: 0.7 x 0.6)')
    if mount == 'glass':
        DOME.extend((math.hypot(P[i][0], P[i][2]), P[i][1]) for i in P)
        r = max(math.hypot(P[i][0], P[i][2]) for i in P)
        if not 0.15 < r <= 0.178:
            fail(f'{name}: {r:.3f} round (it stands on the cake stand, 0.176)')
    if name.startswith('cake') and mount == 'table':
        CAKES.append((name, [(math.hypot(P[i][0], P[i][2]), P[i][1]) for i in P]))
    if name.startswith('queue_post') and (max(size[0], size[2]) > 0.26 or not 0.85 <= hi[1] <= 1.0):
        fail(f'{name}: size {[round(v, 3) for v in size]}')
CAKES = []

# ---------------------------------------------------------------- the back rooms (world.js: today's footprints)
def rooms_facts(name, mount, me, mp, P, col, lo, hi, size, ex, notes):
    P = {i: P[i] for p in mp for i in p.vertices}      # (the model, its card left out)
    def colour_ys(hexc):
        return [P[i][1] for p in mp for i in p.vertices
                if max(abs(round(v * 255) - q) for v, q in zip(col.data[p.loop_start].color_srgb[:3], hexrgb(hexc))) <= 3]
    def within(w, d, h=None, hmin=0.0):
        if size[0] > w + 1e-3 or size[2] > d + 1e-3 or (h is not None and not hmin <= hi[1] <= h):
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f}, {hi[1]:.3f} tall (today: within {w} x {d}'
                 + (f', {hmin}..{h} tall)' if h is not None else ')'))
    def top_at(hexc, y, tol=0.006, what='top'):
        ys = colour_ys(hexc)
        t = max(ys) if ys else 0.0
        notes.append(f'{what} {t:.3f}')
        if abs(t - y) > tol:
            fail(f'{name}: {what} at {t:.3f} (today: {y})')
    if name == 'desk_sheet':
        within(2.05, 1.1, 1.2, 0.8)
    if name == 'office_desk':
        within(1.7, 0.92)
        top_at('#b5693a', 0.87, what='desk top')
    if name == 'desk_chair':
        within(0.74, 0.7, 1.35, 1.0)
        seat = [P[i][1] for i in P if abs(P[i][0]) < 0.2 and abs(P[i][2]) < 0.15 and P[i][1] < 0.6]
        st = max(seat) if seat else 0
        notes.append(f'seat {st:.3f}')
        if abs(st - 0.47) > 0.006:
            fail(f'{name}: seat top {st:.3f} (the owner sits at H.seat + 0.2: 0.47)')
        if max(P[i][2] for i in P if P[i][1] > hi[1] - 0.05) > -0.08:
            fail(f'{name}: its back is not behind the sitter (the owner faces +Z)')
    if name.startswith('bookcase'):
        within(1.86, 0.64)
        top_at('#b5693a', 1.82, 0.01, 'cornice')
    if name == 'portrait_frame':
        if abs(size[0] - 1.1) > 0.01 or size[2] > 0.25:
            fail(f'{name}: {size[0]:.3f} wide, {size[2]:.3f} out from the wall (today: 1.1)')
        c = float(ex.get('frame', 0))
        inner = min(max(abs(P[i][0]), abs(P[i][1] - c)) for i in P)     # (the opening: a square round the frame's centre)
        notes.append(f'opening {2 * inner:.3f}')
        if not 0.85 < 2 * inner < 0.95:
            fail(f'{name}: opening {2 * inner:.3f} (the portrait is 0.95: its edge must hide under the moulding)')
    if name == 'safe':
        within(0.62, 0.75, 0.85, 0.7)
    if name == 'floor_lamp':
        within(0.56, 0.56, 1.5, 1.2)
    if mount == 'rug':
        w, d = (0.4, 2.4) if name == 'hazard_stripe' else (1.8, 2.7) if name == 'rug_staff' else (3.5, 2.7)
        if abs(size[0] - w) > 0.02 or abs(size[2] - d) > 0.02 or hi[1] > 0.011:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f}, {hi[1]:.4f} thick (today: {w} x {d}, flat under the cards at 0.012)')
    if name == 'armchair':
        within(1.02, 0.9, 0.75, 0.55)
    if name == 'low_table':
        within(0.82, 0.52, 0.32, 0.24)
    if name == 'tv_console':
        within(0.96, 0.64, 0.8, 0.5)
    if name.startswith('locker'):
        within(0.48, 0.46)
        if abs(hi[1] - 1.35) > 0.01:
            fail(f'{name}: {hi[1]:.3f} tall (today: 1.35)')
        if hi[2] > 0.26 or lo[2] < -0.21:
            fail(f'{name}: z {lo[2]:.3f}..{hi[2]:.3f} (its back on the wall 0.2 m behind the centre)')
    if name.startswith('table_wood'):
        within(0.92, 0.92)
        top_at('#fbf6ea' if name.endswith('_4') else '#b5693a', 0.55, what='table top')
    if name.startswith('chair_bistro'):
        within(0.5, 0.5, 0.75, 0.55)
        seat = [P[i][1] for i in P if abs(P[i][0]) < 0.12 and abs(P[i][2]) < 0.1 and P[i][1] < 0.4]     # (inside the legs)
        st = max(seat) if seat else 0
        notes.append(f'seat {st:.3f}')
        if abs(st - 0.27) > 0.006:
            fail(f'{name}: seat top {st:.3f} (scene: 0.27)')
        if max(P[i][2] for i in P if P[i][1] > hi[1] - 0.05) > -0.08:
            fail(f'{name}: its back is not behind the sitter (the sitter faces +Z)')
    if name == 'mug':
        within(0.14, 0.14, 0.12, 0.06)
    if name == 'coffee_machine':
        within(0.58, 0.6, 0.5, 0.35)
    if name.startswith('coat_rack'):
        within(0.72, 0.72, 2.0, 1.7)
    if name == 'tv_cabinet':
        within(0.96, 0.64, 1.2, 0.9)
    if name.startswith('parasol'):
        r = max(math.hypot(P[i][0], P[i][2]) for i in P)
        low = min(P[i][1] for i in P if math.hypot(P[i][0], P[i][2]) > 0.2)
        notes.append(f'radius {r:.3f} rim {low:.3f}')
        if r > 0.975 or abs(hi[1] - 2.1) > 0.06:
            fail(f'{name}: {r:.3f} round, {hi[1]:.3f} over the table (today: 0.95 round, its top 2.1 over the table)')
        if low < 1.5:
            fail(f'{name}: the canopy comes down to {low:.3f} over the table (the guests\' heads)')
    if name.startswith('hedge'):
        if abs(size[0] - 1.6) > 0.02 or abs(size[2] - 0.42) > 0.02 or abs(hi[1] - 0.75) > 0.03:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f}, {hi[1]:.3f} tall (today: 1.6 x 0.42, the hedge to 0.74, blossoms on it)')
    if name == 'light_post':
        within(0.25, 0.25, 2.8, 2.6)
    if name == 'string_lights':
        if abs(size[0] - 15.9) > 0.15 or lo[1] < -0.8 or size[2] > 0.22:     # (its lowest bulb 1.8 m over the deck: over the guests' heads)
            fail(f'{name}: {size[0]:.3f} long, down to {lo[1]:.3f}, {size[2]:.3f} across (the posts 16 m apart)')
    if name == 'delivery_sign':
        if abs(size[0] - 2.4) > 0.01 or abs(size[1] - 0.6) > 0.01 or size[2] > 0.1:
            fail(f'{name}: {size[0]:.3f} x {size[1]:.3f} (today: 2.4 x 0.6)')
    if name == 'app_stand':
        within(0.56, 0.56, 1.3, 1.0)
        top_at('#f3e6cf', 0.72, what='top')
    if name == 'tyres':
        within(0.64, 0.64, 0.58, 0.5)
    if name == 'tool_chest':
        within(1.12, 0.6, 0.75)
        top_at('#b5693a', 0.55, what='top')

# ---------------------------------------------------------------- the surroundings (world.js buildOutside, ruins: today's places and sizes)
def outside_facts(name, mount, me, mp, P, col, uv, lo, hi, size, ex, notes):
    P = {i: P[i] for p in mp for i in p.vertices}      # (the model, its card left out)
    def within(w, d, h=None, h0=0.0):
        if size[0] > w + 1e-3 or size[2] > d + 1e-3 or (h is not None and not h0 <= hi[1] <= h + 1e-3):
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f}, {hi[1]:.3f} tall (today: within {w} x {d}' + (f', {h0} to {h} tall)' if h else ')'))
    if mount == 'block':
        gx, gz, w, d, h = BLOCKS[name]
        foot = [P[i] for i in P if P[i][1] < 0.01]
        if foot and (min(f[0] for f in foot) < -w / 2 - 0.01 or max(f[0] for f in foot) > w / 2 + 0.1 or max(f[2] for f in foot) > d / 2 + 0.4):
            fail(f'{name}: its foot reaches x {min(f[0] for f in foot):.3f}..{max(f[0] for f in foot):.3f}, z to {max(f[2] for f in foot):.3f} (today: {w} x {d})')
        cap = [P[i][1] for p in mp for i in p.vertices
               if max(abs(round(v * 255) - q) for v, q in zip(col.data[p.loop_start].color_srgb[:3], hexrgb('#fbf3e2'))) <= 3 and P[i][1] > h]
        top = max(cap) if cap else 0.0
        notes.append(f'parapet {top:.3f}')
        if abs(top - (h + 0.3)) > 0.01:
            fail(f'{name}: its parapet tops out at {top:.3f} (today\'s roof: {h + 0.3})')
        if gz < 0 and gx + w / 2 > 0 and gx - w / 2 < 28 and gz + hi[2] > 0.16 and min(gx + P[i][0] for i in P if gz + P[i][2] > 0.16) < 28:
            fail(f'{name}: reaches game z {gz + hi[2]:.3f} over the building (its back wall at 0.15)')
        if gx < 0 and gz > 0 and gx + hi[0] > -0.04:
            fail(f'{name}: reaches game x {gx + hi[0]:.3f} over the building (its left wall at -0.15)')
        cls = Counter(int(uv[li].uv[1] * 16) for p in mp for li in p.loop_indices[:1])     # (outside.py SLOTS)
        notes.append(f'light slots {len([k for k in cls if k])}, lit faces {sum(cls[k] for k in cls if k)}')
        if not any(cls[k] for k in range(3, 16)):
            fail(f'{name}: no windows lit by night (uv.v slots {dict(cls)})')
    if name.startswith('tree'):
        within(2.4, 2.4, 4.6, 3.5)
        low = [P[i][1] for p in mp for i in p.vertices if max(abs(round(v * 255) - q) for v, q in zip(col.data[p.loop_start].color_srgb[:3], hexrgb('#5d9f4a'))) <= 3]
        notes.append(f'crown from {min(low):.2f}' if low else 'no crown')
        if not low or min(low) < 0.9:
            fail(f'{name}: its crown comes down to {min(low) if low else 0:.2f} m (people walk under it)')
        rim = [P[i][1] for p in mp for i in p.vertices if math.hypot(P[i][0], P[i][2]) >= 0.75 and P[i][1] > 0.3]
        notes.append(f'0.75 m out from {min(rim):.2f}' if rim else '')
        if rim and min(rim) < 1.85:
            fail(f'{name}: 0.75 m out from the trunk its crown comes down to {min(rim):.2f} m (riders pass 0.8 m off it)')
    if name == 'street_lamp':
        within(0.7, 1.45, 4.0, 3.5)
        if 'head' not in ex:
            fail(f'{name}: no `head` extra (where the game puts its light)')
    if name == 'curb':
        within(10.0, 0.26, 0.115, 0.1)
    if name == 'lane_dash' and (abs(size[0] - 2.2) > 0.01 or abs(size[2] - 0.18) > 0.01 or hi[1] > 0.0115):
        fail(f'{name}: {size[0]:.3f} x {size[2]:.3f} (today: 2.2 x 0.18, flat)')
    if name == 'manhole':
        within(0.8, 0.8, 0.0115)
    if name.startswith('low_wall'):
        within(2.1, 0.5 if name == 'low_wall' else 0.66, 0.92, 0.6)
        run = ex.get('run')
        if not run or abs(run[1] - run[0] - 2.0) > 1e-3 or abs(lo[0] - run[0]) > 0.002 or (name == 'low_wall' and abs(hi[0] - run[1]) > 0.002):
            fail(f'{name}: does not fill its 2 m slot (x {lo[0]:.3f}..{hi[0]:.3f}, run {run})')
    if name == 'dumpster':
        within(1.7, 1.1, 1.2, 1.0)
    if name == 'garden_wall':
        within(5.0, 0.6, 1.12, 0.95)
        run = ex.get('run')
        if not run or abs(run[1] - run[0] - 5.0) > 1e-3 or abs(lo[0] - run[0]) > 0.002 or abs(hi[0] - run[1]) > 0.002:
            fail(f'{name}: does not fill its 5 m slot (x {lo[0]:.3f}..{hi[0]:.3f}, run {run})')
    if name.startswith('car'):
        within(1.85, 4.1, 1.4, 1.1)          # (a parking bay: 2.6 x 5 m)
    if name == 'parking_sign':
        within(0.65, 0.3, 2.3, 2.0)
    if name == 'hydrant':
        within(0.5, 0.4, 0.9, 0.6)
    if name == 'bench_street':
        within(1.65, 0.6, 0.95, 0.8)
    if name == 'bin_street':
        within(0.5, 0.5, 0.95, 0.8)
    if name == 'bike_rack':
        within(0.8, 1.7, 0.95)
    if name == 'deli_planter':
        within(0.9, 0.7, 0.95)
    if name.startswith('junk_plank'):
        if abs(size[0] - 1.0) > 0.01 or size[2] > 0.235 or hi[1] > 0.07:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f} x {hi[1]:.3f} (1 m long, today\'s 0.22 x 0.06)')
    if name == 'junk_crate':
        within(1.25, 1.25, 0.56, 0.45)      # (today's KayKit crate and lid: s wide, s / 2 tall)
    if name == 'junk_box':
        within(0.8, 0.8, 1.02, 0.95)        # (today's Kenney box: 0.76 s wide, s tall)
    if name == 'junk_box_open':
        within(1.3, 1.3, 1.35, 0.95)
    if name == 'junk_heap':
        within(1.25, 0.95, 0.25, 0.12)
    if name == 'junk_weeds':
        within(0.5, 0.45, 0.45, 0.2)
    if name == 'junk_tape':
        if abs(size[0] - 1.0) > 0.01 or abs(size[1] - 0.08) > 0.005 or size[2] > 0.03:
            fail(f'{name}: {size[0]:.3f} x {size[1]:.3f} x {size[2]:.3f} (1 m long, today\'s 0.08 tall and thin)')

# ---------------------------------------------------------------- the garage's facts (world.js, garage.js)
RIDERS = {}         # model -> its rider's points, posed (filled after the loop)
def garage_facts(name, o, mount, me, mp, P, col, uv, lo, hi, size, ex, notes):
    # the parts: one a face, in uv.v (Blender's v = 1 - glTF's); the pivots in the extras
    piv = [Vector(p) for p in (ex.get('parts') or [])]
    by = {}
    for p in mp:
        ks = {int((1.0 - uv[li].uv[1]) * 16) for li in p.loop_indices}
        if len(ks) > 1:
            fail(f'{name}: a face on parts {sorted(ks)}')
        k = ks.pop()
        if k > len(piv):
            fail(f'{name}: part {k} without a pivot')
            continue
        for i in p.vertices:
            by.setdefault(k, set()).add(i)
    notes.append(f'parts {sorted(by)}')
    want = 2 if name.startswith('motor') or name in ('food_truck', 'tour_van') else 1 if name == 'mailbox' else 0
    if len(piv) != want or set(by) != set(range(want + 1)):
        fail(f'{name}: parts {sorted(by)} with {len(piv)} pivots (want the body and {want})')
    for k in range(1, len(piv) + 1):
        c = piv[k - 1]
        if name != 'mailbox':     # (a wheel: round its axle, its radius the axle's height, touching the ground)
            rr = max(math.hypot(P[i][1] - c.y, P[i][2] - c.z) for i in by.get(k, ()))
            if abs(rr - c.y) > 0.012:
                fail(f'{name}: part {k} reaches {rr:.3f} from its axle (its height {c.y:.3f})')
    if name.startswith('motor'):
        if size[0] > 1.0 or not 1.7 <= size[2] <= 2.0 or not 0.9 <= hi[1] <= 1.25:
            fail(f'{name}: {size[0]:.3f} wide, {size[2]:.3f} long, {hi[1]:.3f} tall (the bay\'s slots are 1.45 m apart; today\'s 1.8 m long)')
        if 'seat' not in ex or 'cushion' not in ex or 'grip' not in ex or 'shield' not in ex:
            fail(f'{name}: lacks seat, cushion, grip or shield')
    if name == 'food_truck' and (abs(size[2] - 5.6) > 0.35 or not 2.4 <= hi[1] <= 3.6 or size[0] > 2.7):
        fail(f'{name}: {size[0]:.3f} x {hi[1]:.3f} x {size[2]:.3f} (today\'s: 5.6 m long)')
    if name == 'tour_van' and (abs(size[2] - 4.6) > 0.3 or not 2.0 <= hi[1] <= 2.8 or size[0] > 2.1):
        fail(f'{name}: {size[0]:.3f} x {hi[1]:.3f} x {size[2]:.3f} (today\'s: 4.6 m long)')
    if name == 'mailbox':
        if not 1.0 <= hi[1] <= 1.3 or max(size[0], size[2]) > 0.7:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f}, {hi[1]:.3f} tall (today\'s: 0.36 x 0.5, 1.2 tall; the tests\' screenOf at 1.2 m)')
        if piv and (piv[0].x < 0.15 or not 0.7 <= piv[0].y <= 1.0):
            fail(f'{name}: the flag\'s pivot at {tuple(round(v, 3) for v in piv[0])} (on the +x side of the box)')
    if name == 'tip' and (max(size[0], size[2]) > 0.5 or hi[1] > 0.15):
        fail(f'{name}: {size[0]:.3f} x {size[2]:.3f}, {hi[1]:.3f} tall (today\'s: within 0.45 m, 0.11 tall)')
    if name == 'puff' and not 0.5 <= max(size) <= 0.9:
        fail(f'{name}: {max(size):.3f} across (today\'s: 0.7)')
    if name == 'scaffold_post' and (abs(hi[1] - 2.56) > 0.03 or max(size[0], size[2]) > 0.25):
        fail(f'{name}: {hi[1]:.3f} tall, {max(size[0], size[2]):.3f} across (world.js SCAF.h 2.5)')
    if name == 'scaffold_tube' and (abs(size[0] - 1.0) > 0.005 or max(size[1], size[2]) > 0.12):
        fail(f'{name}: {size} (1 m along x)')

# ---------------------------------------------------------------- the food (world.js: today's places)
MEAL = {}      # name -> (its points, its faces, extras), glTF axes

def meals_facts(name, o, mount, me, mp, P, lo, hi, size, ex, notes):
    pts = {i: Vector(P[i]) for p in mp for i in p.vertices}
    MEAL[name] = (pts, [list(p.vertices) for p in mp], ex)
    if mount == 'table' and name != 'bag':
        if size[0] > 0.312 or size[2] > 0.312:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f} (within 0.31: between the mittens, 0.24 m out on a table, 0.35 m apart on the pass)')
        if hi[1] > 0.23:
            fail(f'{name}: {hi[1]:.3f} tall (carried under the chin: 0.23 at most)')
    if name == 'bag' and (size[0] > 0.26 or size[2] > 0.18 or hi[1] > 0.2):
        fail(f'{name}: {size[0]:.3f} x {size[2]:.3f}, {hi[1]:.3f} tall (within 0.26 x 0.18, 0.2 tall: carried, in a motor\'s box)')
    if (name.startswith('dish_') and name not in ('dish_dirty', 'dish_sign') or name == 'bag') and len(ex.get('carry') or []) != 3:
        fail(f'{name}: extras `carry` missing')
    if mount == 'station':
        if max(-lo[0], hi[0]) > 0.665 or max(-lo[2], hi[2]) > 0.645 or lo[1] < 0.6:
            fail(f'{name}: reaches x {lo[0]:.3f}..{hi[0]:.3f}, z {lo[2]:.3f}..{hi[2]:.3f}, from y {lo[1]:.3f} (off its station)')
    if name == 'dish_sign':
        for k in ('face', 'face_r', 'face_yaw', 'face_tilt'):
            if k not in ex:
                fail(f'{name}: extras `{k}` missing')
        if hi[1] < 1.3 or size[0] > 0.45 or size[2] > 0.45:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f}, {hi[1]:.3f} tall (today\'s picture: 0.5 m at 1.2 m over the top)')

def mesh_tree(pts, faces):
    vs = [pts[i] for i in sorted(pts)]
    idx = {i: k for k, i in enumerate(sorted(pts))}
    return BVHTree.FromPolygons(vs, [[idx[i] for i in f] for f in faces])

AXES = [Vector(d) for d in ((0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))]

def crossings(tree, p, d):
    n, q = 0, p.copy()
    while True:
        h = tree.ray_cast(q, d, 5.0)
        if h[0] is None:
            return n
        n += 1
        q = h[0] + d * 1e-4

def inside(tree, p, axes=1):
    """how deep p is inside a closed shell of tree (0 outside): the nearest face looks away from it and an odd number of
    faces lie over it (a thin open plate is never inside); with axes 6 (the people, whose parts are open at the neck and
    the sleeves) the faces are counted along the six axis directions and at least five must be odd."""
    hit = tree.find_nearest(p)
    if hit[0] is None or (p - hit[0]).dot(hit[1]) >= 0:
        return 0.0
    odd = sum(crossings(tree, p, d) % 2 for d in AXES[:axes])
    return (p - hit[0]).length if odd >= max(1, axes - 1) else 0.0

def people_posed(look, clip):
    """people.glb's parts posed at a clip's first key (people_check's posing), glTF axes: [(point, bone, part)]."""
    sys.argv = [sys.argv[0]]
    sys.path.insert(0, HERE)
    import people as PP
    from mathutils import Matrix, Quaternion
    pg = os.path.join(ROOT, 'assets', 'models', 'people.glb')
    dd = open(pg, 'rb').read()
    cl = struct.unpack('<I', dd[12:16])[0]
    PJ = json.loads(dd[20:20 + cl])
    PB = dd[20 + cl + 8:]
    def acc(i):
        a = PJ['accessors'][i]
        bv = PJ['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
        vals = struct.unpack_from('<%df' % (a['count'] * n), PB, bv.get('byteOffset', 0) + a.get('byteOffset', 0))
        return [tuple(vals[k * n:(k + 1) * n]) for k in range(a['count'])]
    an = next(a for a in PJ['animations'] if a['name'] == clip)
    tr = {(PJ['nodes'][c['target']['node']]['name'], c['target']['path']): acc(an['samplers'][c['sampler']]['output'])[0] for c in an['channels']}
    M = {}
    for b in PP.BONES:
        T = Vector(tr.get((b, 'translation'), PP.JOINT[b]))
        q = tr.get((b, 'rotation'), (0, 0, 0, 1))
        M[b] = (M[PP.PARENT[b]] if PP.PARENT[b] else Matrix()) @ (Matrix.Translation(T) @ Quaternion((q[3], q[0], q[1], q[2])).to_matrix().to_4x4())
    rig = next(n for n in PJ['nodes'] if n.get('name') == 'rig')
    if 'people' not in bpy.data.collections:
        col = bpy.data.collections.new('people')
        bpy.context.scene.collection.children.link(col)
        before = set(bpy.data.objects.keys())
        bpy.ops.import_scene.gltf(filepath=pg)
        for ob in bpy.data.objects:
            if ob.name not in before:
                ob['people'] = True
    out = []
    for ob in bpy.data.objects:
        if not ob.get('people') or ob.name not in look:
            continue
        uv1 = ob.data.uv_layers[1].data
        polys = []
        for p in ob.data.polygons:
            for li, vi in zip(p.loop_indices, p.vertices):
                b = PP.BONES[int((1.0 - uv1[li].uv[1]) * 16)]
                out.append((M[b] @ Matrix.Translation(-PP.joint_abs(b)) @ Vector(G(ob.data.vertices[vi].co)), b, ob.name, vi))
    return out, rig['extras']

def people_tree(posed):
    """a BVH of the posed parts (each part's faces, their vertices where the pose put them)."""
    vs, faces, base = [], [], 0
    for ob in bpy.data.objects:
        if not ob.get('people'):
            continue
        at = {vi: p for p, b, n, vi in posed if n == ob.name}
        if not at:
            continue
        idx = {}
        for vi, p in at.items():
            idx[vi] = len(vs)
            vs.append(p)
        for p in ob.data.polygons:
            if all(v in idx for v in p.vertices):
                faces.append([idx[v] for v in p.vertices])
    return BVHTree.FromPolygons(vs, faces)

def meals_checks():
    # the station's food on its station: resting, not sunk, clear of the sign
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'assets', 'models', 'kitchen.glb'))
    st_objs = {o.name: o for o in bpy.data.objects if o.name not in before and o.parent is None and o.type == 'MESH'}
    sign = MEAL.get('dish_sign')
    for d in DISHES:
        name, so = f'prep_{d}', st_objs.get(f'station_{d}')
        if name not in MEAL or so is None:
            fail(f'{name}: no station_{d} to check against')
            continue
        pts, faces, _ = MEAL[name]
        slot = {i: (s.material.name if s.material else '') for i, s in enumerate(so.material_slots)}
        sp = [p for p in so.data.polygons if not slot.get(p.material_index, '').startswith('toy_shadow')]
        st_pts = {v.index: Vector(G(v.co)) for v in so.data.vertices}
        st_tree = mesh_tree(st_pts, [list(p.vertices) for p in sp])
        post = Vector(so['post'])
        # the parts (faces sharing vertices: a hard edge splits a shape in two); each must lie within 1.2 cm of the station
        # or of another part (on it, against it: a handle on a wok, the top of a block on its sides)
        parent = {i: i for i in pts}
        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for f in faces:
            for v in f[1:]:
                parent[root(v)] = root(f[0])
        parts = {}
        for f in faces:
            parts.setdefault(root(f[0]), []).append(f)
        sunk, floating = 0.0, []
        for k, pf in parts.items():
            own = {v for f in pf for v in f}
            others = [f for kk, ff in parts.items() if kk != k for f in ff]
            trees = [st_tree] + ([mesh_tree({v: pts[v] for f in others for v in f}, others)] if others else [])
            gap = 9.0
            for v in own:
                p = pts[v]
                sunk = max(sunk, inside(st_tree, p))
                for t in trees:
                    h = t.find_nearest(p)
                    if h[0] is not None:
                        gap = min(gap, h[3])
            if gap > 0.012:
                floating.append((round(min(pts[v].x for v in own), 3), round(min(pts[v].y for v in own), 3), round(gap, 3)))
        near_post = [p for p in pts.values() if math.hypot(p.x - post.x, p.z - post.z) < 0.055 and p.y > post.y - 0.01]
        clear = 9.0
        if sign:
            for p in pts.values():
                clear = min(clear, math.hypot(p.x - post.x, p.z - post.z))
        print(f"PREP {name:14s} parts {len(parts):2d}, sunk {sunk:.3f}, floating {len(floating)} {floating[:3]}, nearest to the post {clear:.3f}")
        if sunk > 0.006:
            fail(f'{name}: sunk {sunk:.3f} m into its station')
        if floating:
            fail(f'{name}: {len(floating)} part(s) float over the station (x, lowest y, gap): {floating[:3]}')
        if near_post:
            fail(f'{name}: {len(near_post)} points in the sign\'s post')
        # the sign's disc clear of the station and of its food (its slab: within 0.26 of its middle, 0.04 of its plane)
        if sign:
            sx = sign[2]
            fc = post + Vector(sx['face'])
            yaw, tilt = sx['face_yaw'], sx['face_tilt']
            nrm = Vector((math.sin(yaw) * math.cos(tilt), math.sin(tilt), math.cos(yaw) * math.cos(tilt)))
            hits = [p for p in list(st_pts.values()) + list(pts.values()) if abs((p - fc).dot(nrm)) < 0.06 and ((p - fc) - nrm * (p - fc).dot(nrm)).length < 0.27]
            if hits:
                fail(f'{name}: {len(hits)} points of station_{d} or its food in the sign\'s disc')
    # carried: every dish and the bag at the hold point + its `carry`, against a waiter, a cook, a courier and the owner
    looks = {'waiter': ['torso_vest', 'arms_shirt', 'legs_long', 'acc_bowtie', 'acc_apron'],
             'cook': ['torso_chef', 'arms_long', 'legs_long', 'acc_scarf', 'hat_toque'],
             'courier': ['torso_hoodie', 'arms_long', 'legs_long', 'acc_satchel', 'hat_helmet'],
             'owner': ['torso_overalls', 'arms_short', 'legs_long']}
    people_posed([], 'holding-both')
    heads = [n for n in bpy.data.objects.keys() if n.startswith('head_') and bpy.data.objects[n].get('people')]
    for who, look in looks.items():
        posed, rig = people_posed(look + heads, 'holding-both')
        tree = people_tree(posed)
        hold = Vector(rig['hold'])
        mit = [p for p, b, n, vi in posed if n.startswith('arms') and p.z > hold.z - 0.12]
        gap_l = min(p.x for p in mit if p.x > 0)
        gap_r = -max(p.x for p in mit if p.x < 0)
        for name, (pts, faces, ex) in MEAL.items():
            if not (name.startswith('dish_') and 'carry' in ex or name == 'bag'):
                continue
            at = hold + Vector(ex['carry'])
            deep, worst = max((inside(tree, at + p, 6), tuple(round(v, 3) for v in at + p)) for p in pts.values())
            low = [at + p for p in pts.values() if (at + p).y < at.y + 0.04]
            out = max(max(p.x for p in low) - gap_l, -min(p.x for p in low) - gap_r)
            need = 0.0         # (how much further out it would have to go to clear the carrier)
            while need < 0.2 and max(inside(tree, at + Vector((0, 0, need)) + p, 6) for p in pts.values()) > 0.0:
                need += 0.01
            print(f"CARRY {who:8s} {name:14s} inside the carrier {deep:.3f} {worst if deep else ''}, clear {need:.2f} further out, its rim "
                  f"{'past' if out > 0 else 'inside'} the mittens by {abs(out):.3f}")
            if deep > 0.01:
                fail(f'{name}: carried by the {who}, {deep:.3f} m inside them')
            if out > 0.02:
                fail(f'{name}: carried by the {who}, its rim {out:.3f} m past the mittens')
    # eaten: on the table 0.24 m out from its middle, the guest on the chair 0.72 m out (and SIT.back 0.06), seated
    posed, rig = people_posed(['torso_tee', 'arms_short', 'legs_long'] + heads, 'sit')
    sit_y = 0.27 + 0.06
    guest = people_tree([(p + Vector((0, sit_y, 0)), b, n, vi) for p, b, n, vi in posed])
    for name, (pts, faces, ex) in MEAL.items():
        if not name.startswith('dish_') or name == 'dish_sign':
            continue
        at = Vector((0, 0.55, 0.72 + 0.06 - 0.24))
        deep = max(inside(guest, at + p, 6) for p in pts.values())
        near = min(guest.find_nearest(at + p)[3] for p in pts.values())
        print(f"EAT {name:14s} inside the guest {deep:.3f}, nearest {near:.3f}")
        if deep > 0.005:
            fail(f'{name}: on the table, {deep:.3f} m inside the seated guest')

# ---------------------------------------------------------------- re-import
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
objs = {o.name: o for o in bpy.data.objects if o.parent is None and o.type == 'MESH'}
G = lambda v: (v.x, v.z, -v.y)        # Blender -> glTF axes
print(f"{'name':18s} {'size x,y,z (m)':>20s} {'min y':>6s} {'tris':>5s} {'card':>5s}  {'ids':12s} {'alpha':>11s} "
      f"{'card a':>6s}  notes")
report = {}
for name, (mount, budget) in MODELS.items():
    o = objs.get(name)
    if o is None:
        fail(f'{name}: missing after import')
        continue
    me = o.data
    slot = {i: (s.material.name if s.material else '') for i, s in enumerate(o.material_slots)}
    is_card = lambda p: slot.get(p.material_index, '').startswith('toy_shadow')
    me.calc_loop_triangles()
    tri_m = sum(1 for t in me.loop_triangles if not is_card(me.polygons[t.polygon_index]))
    tri_c = len(me.loop_triangles) - tri_m
    uv = me.uv_layers[0].data if me.uv_layers else None
    col = me.color_attributes[0] if len(me.color_attributes) else None
    if col is None or uv is None:
        fail(f'{name}: no colours or uvs after import')
        continue
    mp = [p for p in me.polygons if not is_card(p)]
    cp = [p for p in me.polygons if is_card(p)]
    vm = {i for p in mp for i in p.vertices}
    vc = {i for p in cp for i in p.vertices}
    P = {i: G(me.vertices[i].co) for i in vm | vc}
    xs, ys, zs = ([P[i][k] for i in vm] for k in range(3))
    lo, hi = (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))
    size = [hi[k] - lo[k] for k in range(3)]
    notes = []
    # material ids, one per face
    ids = Counter()
    for p in mp:
        us = {int(math.floor(uv[li].uv[0] * 16)) for li in p.loop_indices}
        if len(us) > 1:
            fail(f'{name}: a face mixes material ids {sorted(us)}')
        ids.update(us)
    if not set(ids) <= IDS:
        fail(f'{name}: material ids {sorted(set(ids) - IDS)} outside the table')
    if mount == 'glass' and set(ids) != {2}:
        fail(f'{name}: ids {sorted(ids)} (the dome is glass, id 2, all over)')
    if tri_m > budget:
        fail(f'{name}: {tri_m} triangles > budget {budget}')
    # palette + occlusion
    off, alphas = Counter(), []
    for p in mp:
        for li in p.loop_indices:
            c = col.data[li]
            rgb = tuple(round(v * 255) for v in c.color_srgb[:3])
            if min(max(abs(a - b) for a, b in zip(rgb, q)) for q in PAL + [hexrgb(h) for h in EXTRA_PAL.get(name, [])]) > 3:
                off['#%02x%02x%02x' % rgb] += 1
            alphas.append(c.color[3])
    if off:
        fail(f'{name}: colours outside the palette {dict(off.most_common(4))}')
    amin, amax = min(alphas), max(alphas)
    if amin < AO_MIN - 0.01 or amax > 1.001:
        fail(f'{name}: occlusion alpha {amin:.3f}..{amax:.3f} outside {AO_MIN}..1')
    if amin > 0.97 and not (KIT == 'garage' and name == 'scaffold_tube'):     # (a tube in the air: nothing near it)
        fail(f'{name}: occlusion alpha all ones (nothing baked)')
    share_dark = sum(1 for a in alphas if a < 0.8) / len(alphas)
    # origin
    ex = dict(o.items()) if hasattr(o, 'items') else {}
    if mount in ('floor', 'rug'):
        if abs(lo[1]) > 0.003:
            fail(f'{name}: lowest point y = {lo[1]:.3f}, not on the floor')
        foot = [P[i] for i in vm if P[i][1] < 0.006]
        if foot:
            cx = (min(f[0] for f in foot) + max(f[0] for f in foot)) / 2
            cz = (min(f[2] for f in foot) + max(f[2] for f in foot)) / 2
            if math.hypot(cx, cz) > 0.02:
                fail(f'{name}: footprint centre ({cx:.3f}, {cz:.3f}) is off the origin')
        else:
            fail(f'{name}: nothing touches the floor')
    elif mount in ('run', 'strip', 'block', 'loose'):
        if abs(lo[1]) > 0.003:
            fail(f'{name}: lowest point y = {lo[1]:.3f}, not on the floor')
        if mount == 'loose' and (abs((lo[0] + hi[0]) / 2) > 0.03 or abs((lo[2] + hi[2]) / 2) > 0.03):
            fail(f'{name}: not centred on its origin')
    elif mount == 'free':
        if abs((lo[0] + hi[0]) / 2) > 0.01 or abs((lo[1] + hi[1]) / 2) > 0.01 or abs((lo[2] + hi[2]) / 2) > 0.01:
            fail(f'{name}: not centred on its origin')
    elif mount in ('table', 'glass', 'over', 'sign'):
        if abs(lo[1]) > 0.003:
            fail(f'{name}: lowest point y = {lo[1]:.3f}, not on the table top')
        if abs((lo[0] + hi[0]) / 2) > 0.02 or abs((lo[2] + hi[2]) / 2) > 0.02:
            fail(f'{name}: not centred on the table')
    elif mount == 'ceiling':
        if hi[1] > 0.002 or hi[1] < -0.01:
            fail(f'{name}: top y = {hi[1]:.3f}, should hang from y = 0')
        if abs((lo[0] + hi[0]) / 2) > 0.01 or abs((lo[2] + hi[2]) / 2) > 0.01:
            fail(f'{name}: not centred under its hook')
    elif mount == 'wall':
        if abs(lo[2]) > 0.002:
            fail(f'{name}: back at z = {lo[2]:.3f}, not on the wall (z = 0)')
        if abs((lo[0] + hi[0]) / 2) > 0.01 or abs((lo[1] + hi[1]) / 2) > 0.01:
            fail(f'{name}: origin not at the back centre')
    # scene facts and plausible sizes
    if name == 'table_round':
        if abs(hi[1] - 0.55) > 0.005:
            fail(f'{name}: top at {hi[1]:.3f} (scene: 0.55)')
        if abs(size[0] - 0.92) > 0.02 or abs(size[2] - 0.92) > 0.02:
            fail(f'{name}: {size[0]:.3f} x {size[2]:.3f} across (scene: 0.92)')
    if name.startswith('chair_diner'):
        seat = [P[i][1] for i in vm if abs(P[i][0]) < 0.2 and abs(P[i][2]) < 0.15]   # (the back stands behind z = -0.15)
        st = max(seat) if seat else 0
        notes.append(f'seat {st:.3f}')
        if abs(st - 0.27) > 0.006:
            fail(f'{name}: seat top {st:.3f} (scene: 0.27)')
        top_z = max(P[i][2] for i in vm if P[i][1] > hi[1] - 0.05)
        if top_z > -0.08:
            fail(f'{name}: its back is not behind the sitter (the back top at z = {top_z:.3f}; the sitter faces +Z)')
        if not 0.6 <= hi[1] <= 0.95 or size[0] > 0.6 or size[2] > 0.7:
            fail(f'{name}: size {size}')
    if name == 'table_setting':
        if max(abs(lo[0]), abs(hi[0])) > 0.07:
            fail(f'{name}: {max(abs(lo[0]), abs(hi[0])):.3f} out along x; the plates sit from |x| = 0.07')
        if hi[1] > 0.22:
            fail(f'{name}: {hi[1]:.3f} tall')
    if name.startswith('plant') and (not 0.5 <= hi[1] <= 1.2 or max(size[0], size[2]) > 0.75):
        fail(f'{name}: size {size}')
    if name == 'pendant_lamp' and not 0.7 <= size[1] <= 1.3:
        fail(f'{name}: {size[1]:.3f} long')
    if name.startswith('picture') and (size[2] > 0.07 or not 0.3 <= size[0] <= 0.9):
        fail(f'{name}: size {size}')
    if name == 'waiter_station':
        cherry = [P[i][1] for p in mp for i in p.vertices
                  if max(abs(round(v * 255) - q) for v, q in zip(col.data[p.loop_start].color_srgb[:3], (0xc8, 0x31, 0x2f))) <= 3]
        ct = max(cherry) if cherry else 0
        notes.append(f'counter {ct:.3f}')
        if abs(ct - 0.7) > 0.012:
            fail(f'{name}: counter top at {ct:.3f} (scene: 0.7)')
    if KIT == 'kitchen':
        kitchen_facts(name, mount, me, mp, P, col, lo, hi, size, ex, notes)
    if KIT == 'front':
        front_facts(name, mount, me, mp, P, col, lo, hi, size, ex, notes)
    if KIT == 'rooms':
        rooms_facts(name, mount, me, mp, P, col, lo, hi, size, ex, notes)
    if KIT == 'outside':
        outside_facts(name, mount, me, mp, P, col, uv, lo, hi, size, ex, notes)
    if KIT == 'garage':
        garage_facts(name, o, mount, me, mp, P, col, uv, lo, hi, size, ex, notes)
    if KIT == 'meals':
        meals_facts(name, o, mount, me, mp, P, lo, hi, size, ex, notes)
    # card
    camax = None
    if cp:
        cy = [P[i][1] for i in vc]
        if max(abs(y - CARD_Y) for y in cy) > 0.0015:
            fail(f'{name}: card not flat at y = {CARD_Y} ({min(cy):.4f}..{max(cy):.4f})')
        ca = []
        for p in cp:
            for li in p.loop_indices:
                c = col.data[li]
                if min(c.color[:3]) < 0.98:
                    fail(f'{name}: card rgb not white')
                    break
                ca.append(c.color[3])
        camax = max(ca)
        if camax > CARD_MAX + 0.01:
            fail(f'{name}: card alpha {camax:.3f} > {CARD_MAX}')
        if camax < 0.15:
            fail(f'{name}: card nearly empty (alpha <= {camax:.3f})')
        # the rim: vertices on edges used by one card face
        use = Counter()
        for p in cp:
            for e in p.edge_keys:
                use[e] += 1
        rim = {v for e, k in use.items() if k == 1 for v in e}
        if mount == 'run':     # (open where the next module butts on, and under the counter's top: its inner edge)
            xa = lo[0] + 0.45 if name.endswith('_end') else -COUNTER_SLOT
            under = lambda x, z: math.hypot(min(0.0, x - xa), z) < 0.44
            rim = {v for v in rim if abs(abs(P[v][0]) - COUNTER_SLOT) > 0.002 and not under(P[v][0], P[v][2])}
        if mount == 'strip':   # (open where the next module of the run carries on)
            run = ex.get('run') or [lo[0], hi[0]]
            rim = {v for v in rim if min(abs(P[v][0] - run[0]), abs(P[v][0] - run[1])) > 0.002}
        if mount in ('strip', 'block'):    # (a strip's inner row starts under the body: its rim there is hidden)
            body = BVHTree.FromPolygons([me.vertices[i].co.copy() for i in range(len(me.vertices))], [list(p.vertices) for p in mp])
            rim = {v for v in rim if body.ray_cast(me.vertices[v].co + Vector((0, 0, 0.003)), Vector((0, 0, 1)), 3.0)[0] is None}
        ra = {}
        for p in cp:
            for li, vi in zip(p.loop_indices, p.vertices):
                if vi in rim:
                    ra[vi] = max(ra.get(vi, 0), col.data[li].color[3])
        if ra and max(ra.values()) > 0.012:
            fail(f'{name}: card rim not faded out (alpha {max(ra.values()):.3f})')
        foot = [P[i] for i in vm if P[i][1] < 0.006] or [P[i] for i in vm]
        cxs, czs = [P[i][0] for i in vc], [P[i][2] for i in vc]
        if mount not in ('strip', 'block') and (min(cxs) > min(f[0] for f in foot) or max(cxs) < max(f[0] for f in foot) or
                                                min(czs) > min(f[2] for f in foot) or max(czs) < max(f[2] for f in foot)):
            fail(f'{name}: card does not cover the footprint')
    report[name] = dict(size=[round(v, 3) for v in size], min=[round(v, 3) for v in lo], max=[round(v, 3) for v in hi],
                        tris=tri_m, card_tris=tri_c, ids=sorted(ids), alpha=[round(amin, 3), round(amax, 3)],
                        dark_share=round(share_dark, 3), card_max=camax)
    print(f"{name:18s} {size[0]:6.3f},{size[1]:6.3f},{size[2]:6.3f} {lo[1]:6.3f} {tri_m:5d} {tri_c:5d}  "
          f"{','.join(map(str, sorted(ids))):12s} {amin:5.2f}..{amax:4.2f} {(camax if camax is not None else 0):6.3f}  "
          f"{' '.join(notes)} (alpha<0.8 on {share_dark:.0%} of corners)")

def garage_riders():
    """the courier as people.js seats him on a motor: people.glb's parts posed in `drive` (people_check's posing),
    his origin at the motor's `seat`; his bottom on the cushion, his soles at the shield, his mittens round the grips,
    nothing of him inside the motor."""
    sys.argv = [sys.argv[0]]
    sys.path.insert(0, HERE)
    import people as PP
    from mathutils import Matrix, Quaternion
    pg = os.path.join(ROOT, 'assets', 'models', 'people.glb')
    dd = open(pg, 'rb').read()
    cl = struct.unpack('<I', dd[12:16])[0]
    PJ = json.loads(dd[20:20 + cl])
    PB = dd[20 + cl + 8:]
    def acc(i):
        a = PJ['accessors'][i]
        bv = PJ['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
        vals = struct.unpack_from('<%df' % (a['count'] * n), PB, bv.get('byteOffset', 0) + a.get('byteOffset', 0))
        return [tuple(vals[k * n:(k + 1) * n]) for k in range(a['count'])]
    an = next(a for a in PJ['animations'] if a['name'] == 'drive')
    tr = {(PJ['nodes'][c['target']['node']]['name'], c['target']['path']): acc(an['samplers'][c['sampler']]['output'])[0] for c in an['channels']}
    M = {}
    for b in PP.BONES:
        T = Vector(tr.get((b, 'translation'), PP.JOINT[b]))
        q = tr.get((b, 'rotation'), (0, 0, 0, 1))
        L = Matrix.Translation(T) @ Quaternion((q[3], q[0], q[1], q[2])).to_matrix().to_4x4()
        M[b] = (M[PP.PARENT[b]] if PP.PARENT[b] else Matrix()) @ L
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=pg)
    look = ['head_short', 'torso_hoodie', 'arms_long', 'legs_long', 'hat_helmet', 'acc_satchel']     # (a courier, people.js UNIFORM)
    pts = []
    for ob in bpy.data.objects:
        if ob.name in before or ob.name not in look:
            continue
        uv1 = ob.data.uv_layers[1].data
        for p in ob.data.polygons:
            for li, vi in zip(p.loop_indices, p.vertices):
                b = PP.BONES[int((1.0 - uv1[li].uv[1]) * 16)]
                pts.append((M[b] @ Matrix.Translation(-PP.joint_abs(b)) @ Vector(G(ob.data.vertices[vi].co)), b, ob.name))
    return pts

if KIT == 'garage':
    rider = garage_riders()
    for name in MOTORS:
        o = objs.get(name)
        if o is None:
            continue
        ex = dict(o.items())
        seat = Vector(ex['seat'])
        me = o.data
        slot = {i: (s.material.name if s.material else '') for i, s in enumerate(o.material_slots)}
        polys = [p for p in me.polygons if not slot.get(p.material_index, '').startswith('toy_shadow')]
        vs = [Vector(G(v.co)) for v in me.vertices]
        tree = BVHTree.FromPolygons(vs, [list(p.vertices) for p in polys])
        rp = [(p + seat, b, n) for p, b, n in rider]
        bottom = min(p.y for p, b, n in rp if b == 'torso' and n == 'torso_hoodie')
        cushion = ex['cushion']
        gx, gz, gf = ex['grip']
        mit = {s: [p for p, b, n in rp if n == 'arms_long' and b == ('arm-left' if s > 0 else 'arm-right')] for s in (1, -1)}
        far = {}
        for s, ps in mit.items():
            sh = max(ps, key=lambda p: abs(p.x))
            c = sum(sorted(ps, key=lambda p: -abs(p.x))[:len(ps) // 4], Vector()) / (len(ps) // 4)
            far[s] = (c - Vector((s * gx, gz, gf))).length
        toes = max(p.z for p, b, n in rp if n == 'legs_long')
        def ups(p):       # (faces over p: odd when p is inside a closed piece; a thin open plate, a windscreen, is never)
            n, o = 0, p.copy()
            while True:
                hit = tree.ray_cast(o, Vector((0, 1, 0)), 5.0)
                if hit[0] is None:
                    return n
                n += 1
                o = hit[0] + Vector((0, 1e-4, 0))
        deep, worst = 0, None
        for p, b, n in rp:
            hit = tree.find_nearest(p)
            if hit[0] is None:
                continue
            d = (p - hit[0])
            if d.dot(hit[1]) < 0 and d.length > deep and ups(p) % 2 == 1:
                deep, worst = d.length, (n, b, tuple(round(v, 3) for v in p))
        print(f"RIDER {name:18s} bottom {bottom - cushion:+.3f} over the cushion, mittens {far[1]:.3f} / {far[-1]:.3f} from the grips, "
              f"toes {ex['shield'] - toes:+.3f} from the shield, deepest inside {deep:.3f} {worst or ''}")
        report.setdefault(name, {}).update(rider=dict(bottom=round(bottom - cushion, 4), mittens=[round(far[1], 3), round(far[-1], 3)],
                                                      toes=round(ex['shield'] - toes, 4), inside=round(deep, 4)))
        if not -0.01 <= bottom - cushion <= 0.03:
            fail(f'{name}: the rider\'s bottom {bottom - cushion:+.3f} m from the cushion (want resting on it)')
        if max(far.values()) > 0.06:
            fail(f'{name}: the rider\'s mittens {max(far.values()):.3f} m from the grips')
        if not 0.0 <= ex['shield'] - toes <= 0.04:
            fail(f'{name}: the rider\'s toes {ex["shield"] - toes:+.3f} m from the back of the leg shield')
        if deep > 0.03:
            fail(f'{name}: the rider dips {deep:.3f} m into the motor ({worst})')
if KIT == 'meals':
    meals_checks()
if KIT == 'front':     # the cakes under the dome: at each radius, lower than the glass there
    dome_y = lambda r: max([y for rd, y in DOME if rd >= r] or [0.0])
    for name, pts in CAKES:
        bad = [(round(r, 3), round(y, 3)) for r, y in pts if y > dome_y(r + 0.008) - 0.008]
        if not DOME or bad:
            fail(f'{name}: reaches the glass of the dome at (r, y) {bad[:3]}')
print('ALL OK' if not problems else 'PROBLEMS:\n  ' + '\n  '.join(problems))
if '--json' in argv:
    json.dump(report, open(argv[argv.index('--json') + 1], 'w'), indent=1)
sys.exit(1 if problems else 0)
