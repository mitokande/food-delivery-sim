"""Compose a toy-look kit's contact sheet from diner_render.py's cells (plain python3 + Pillow).

    python3 tools/blender/diner_sheet.py --raw DIR [--out DIR/diner-sheet.png] [--kit diner|kitchen|front]

Each model enlarged from the game's camera, with an inset of the same render at a phone's 45 px per metre; then a
table of each comfort tier with seated chibi stand-ins, and a corner of the hall (enlarged and at 45 px per metre).
Labels: triangles of the model + of its contact-shadow card, size in glTF axes (x, y up, z).
The kitchen kit (--kit kitchen): its models in the order the build lists them, then the kitchen at level 3; the
front kit (--kit front) the same, then the cashier and the entrance at their top levels.
"""
import os, sys, json
from PIL import Image, ImageDraw, ImageFont

argv = sys.argv[1:]
def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
RAW = _arg('--raw', '/tmp/fds-diner')
KIT = _arg('--kit', 'diner')
CELLS = os.path.join(RAW, 'cells')
OUT = _arg('--out', os.path.join(RAW, f'{KIT}-sheet.png'))
ORDER = ['table_round', 'chair_diner_1', 'chair_diner_2', 'chair_diner_3', 'chair_diner_4', 'table_setting',
         'plant_pot', 'plant_pot_flowers', 'pendant_lamp', 'picture_large', 'picture_medium', 'picture_small',
         'waiter_station']
COLS, CW, CH, HEAD, PAD = 5, 300, 300, 64, 6
BG, INK = (238, 232, 222), (43, 42, 51)

def font(sz, bold=True):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
              '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

def label(d, x, y, text, sz=13, bold=True):
    f = font(sz, bold)
    w = d.textlength(text, font=f)
    d.rectangle((x, y, x + w + 10, y + sz + 8), fill=(255, 255, 255))
    d.text((x + 5, y + 3), text, font=f, fill=INK)

def inset(sheet, d, path, x, y, tag='45 px/m'):
    if not os.path.exists(path):
        return
    im = Image.open(path).convert('RGB')
    sheet.paste(im, (x - im.width, y - im.height))
    d.rectangle((x - im.width - 1, y - im.height - 1, x, y), outline=INK)
    f = font(10, False)
    d.rectangle((x - im.width, y - im.height - 15, x - im.width + d.textlength(tag, font=f) + 6, y - im.height - 1), fill=(255, 255, 255))
    d.text((x - im.width + 3, y - im.height - 14), tag, font=f, fill=INK)

stats = json.load(open(os.path.join(RAW, 'stats.json'))) if os.path.exists(os.path.join(RAW, 'stats.json')) else {}
if KIT in ('kitchen', 'front', 'rooms', 'outside', 'garage', 'meals'):
    ORDER = list(stats.keys())
names = [n for n in ORDER if os.path.exists(os.path.join(CELLS, f'cell-{n}.png'))]
rows = (len(names) + COLS - 1) // COLS
sets = [t for t in (1, 2, 3, 4) if os.path.exists(os.path.join(CELLS, f'set-{t}.png'))]
SW = 2 * CW + PAD
SH = int(SW * 440 / 520)
hall = os.path.join(CELLS, 'hall.png')
HW = COLS * (CW + PAD) - PAD
HH = int(HW * 0.76) if os.path.exists(hall) else 0
halls = [h for h in ('hall2', 'hall3') if os.path.exists(os.path.join(CELLS, f'{h}.png'))]   # (the rooms kit: more rooms)
H = HEAD + rows * (CH + PAD) + 30 + ((len(sets) + 1) // 2) * (SH + PAD) + (HH + 40 if HH else 0) * (1 + len(halls)) + PAD
W = COLS * (CW + PAD) + PAD
sheet = Image.new('RGB', (W, H), BG)
d = ImageDraw.Draw(sheet)
TITLE = {'kitchen': "Ferdi's toy diner - kitchen kit  (assets/models/kitchen.glb, tools/blender/kitchen.py)",
         'front': "Ferdi's toy diner - front-of-house kit  (assets/models/front.glb, tools/blender/front.py)",
         'rooms': "Ferdi's toy diner - back rooms' kit  (assets/models/rooms.glb, tools/blender/rooms.py)",
         'outside': "Ferdi's toy diner - surroundings' kit  (assets/models/outside.glb, tools/blender/outside.py)",
         'garage': "Ferdi's toy diner - garage kit  (assets/models/garage.glb, tools/blender/garage.py)",
         'meals': "Ferdi's toy diner - food kit  (assets/models/meals.glb, tools/blender/food.py)"}
d.text((PAD + 8, 12), TITLE.get(KIT, "Ferdi's toy diner - dining-hall kit  (assets/models/diner.glb, tools/blender/diner.py)"),
       font=font(20), fill=INK)
d.text((PAD + 8, 38), "game camera (ortho, from +x +z, 0.76 rad down), key light from the upper left, runtime-like shading: "
       "COLOR_0 rgb, occlusion (alpha) tinted lilac, ids from uv.x; contact cards blended", font=font(12, False), fill=INK)
for i, n in enumerate(names):
    x, y = PAD + (i % COLS) * (CW + PAD), HEAD + (i // COLS) * (CH + PAD)
    im = Image.open(os.path.join(CELLS, f'cell-{n}.png')).convert('RGB').resize((CW, CH), Image.LANCZOS)
    sheet.paste(im, (x, y))
    st = stats.get(n, {})
    sz = st.get('size_gltf')
    label(d, x + 4, y + 4, n)
    if st:
        label(d, x + 4, y + 26, f"{st['tris']} tris  card {st['card_tris']}", 11, False)
        label(d, x + 4, y + 44, f"{sz[0]:.2f} x {sz[1]:.2f} x {sz[2]:.2f} m", 11, False)
    inset(sheet, d, os.path.join(CELLS, f'true-{n}.png'), x + CW - 4, y + CH - 4)
y0 = HEAD + rows * (CH + PAD) + 8
if sets:
    d.text((PAD + 8, y0), 'the four comfort tiers at a table (chairs 0.72 m from its centre, chibi stand-ins seated as the game seats them)',
           font=font(13), fill=INK)
    y0 += 22
for k, t in enumerate(sets):
    x, y = PAD + (k % 2) * (SW + PAD), y0 + (k // 2) * (SH + PAD)
    im = Image.open(os.path.join(CELLS, f'set-{t}.png')).convert('RGB')
    im = im.resize((SW, int(im.height * SW / im.width)), Image.LANCZOS).crop((0, 0, SW, SH))
    sheet.paste(im, (x, y))
    label(d, x + 4, y + 4, f'chair_diner_{t}')
    inset(sheet, d, os.path.join(CELLS, f'set-true-{t}.png'), x + SW - 4, y + SH - 4)
if HH:
    y = y0 + ((len(sets) + 1) // 2) * (SH + PAD) + 8
    d.text((PAD + 8, y), {'kitchen': 'the kitchen at level 3 with all eight stations, laid out as the game lays it out (chibi '
                                     'stand-ins at four stations)',
                          'front': 'the cashier (level 3, three registers) and the entrance (top level, five benches), laid '
                                   'out as the game lays them out (chibi stand-ins)',
                          'rooms': 'the office at level 5 (the owner a chibi stand-in at his desk), laid out as the game lays it '
                                   'out',
                          'outside': 'the pavement and the street in front of the terrace, laid out as the game lays them out '
                                     '(chibi stand-ins)'}.get(KIT, 'a corner of the hall'),
           font=font(13), fill=INK)
    im = Image.open(hall).convert('RGB').resize((HW, HH), Image.LANCZOS)
    sheet.paste(im, (PAD, y + 22))
    inset(sheet, d, os.path.join(CELLS, 'hall-true.png'), PAD + HW - 4, y + 22 + HH - 4)
    for h in halls:     # (the rooms kit: the staff room and the bay, the terrace)
        y += HH + 40
        d.text((PAD + 8, y), ({'hall2': 'the seven neighbours round a stub of the building (their footprints and heights as '
                                        'today), the alley and the car park beyond it, the deli\'s pavement',
                               'hall3': 'the courier bay at level 0, its junk as the game lays it out (ruins())'} if KIT == 'outside' else
                              {'hall2': 'the staff room and the courier bay at level 5 (twelve lockers, both coffee machines), '
                                        'with the dining, kitchen and front kits\' pieces they reuse',
                               'hall3': 'the terrace at level 4: nine tables with the top chairs and parasols, the hedges in '
                                        'bloom, the string lights'})[h], font=font(13), fill=INK)
        im = Image.open(os.path.join(CELLS, f'{h}.png')).convert('RGB').resize((HW, HH), Image.LANCZOS)
        sheet.paste(im, (PAD, y + 22))
        inset(sheet, d, os.path.join(CELLS, f'{h}-true.png'), PAD + HW - 4, y + 22 + HH - 4)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
sheet.save(OUT, optimize=True)
print('sheet', OUT, sheet.size)
