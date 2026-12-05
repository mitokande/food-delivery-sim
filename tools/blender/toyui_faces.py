"""Ferdi's toy look - the interface's portraits, rendered from the people kit (Blender 5.3 headless, EEVEE).

    blender -b --factory-startup -P tools/blender/toyui_faces.py -- --raw DIR [--only you,marco] [--samples 32]
    python3 tools/toyui/pics.py --raw DIR --group faces

Every face in assets/ui4/faces (the owner, Rita, the managers, the guests of note, Victor and his people, the letter
writers, the eight regulars who write the reviews) as a bust of our own toy people: the same parts and colours as the
figure that walks in the scene (people.js: its CAST, GUEST_LOOKS, ROLE uniforms), put together from assets/models/
people.glb as people.js puts them together (a hat swaps the hair style the kit's hat_hair says). Those with no figure in
the scene yet (Rita, Victor and Gristle Burger's people, the letter writers) are made of the same parts here (LOOKS
marks them `new`); Gristle Burger's people wear Victor's two colours (garage.py RIVAL), as his truck does.

Each look: its parts copied out of the kit, coloured by slot (the occlusion baked in the kit's vertex alpha kept),
posed as the idle pose's first frame hangs the arms (people.POSE), smoothed and subdivided twice (the kit's 16-sided
heads read as facets at this size; the shapes stay the same), then rendered with toyui_look.py's `face` camera on one
fixed box round the head (every head the same size, a tall hat cut by the frame's top) to DIR/<name>.png (512 px,
transparent) with DIR/<name>.json (what it replaces). tools/toyui/pics.py makes assets/toyui/faces/<name>.webp
(256 px; Rita 384 px: her talk box shows her large).
"""
import bpy, bmesh, os, sys, json, math, time
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
sys.argv = [sys.argv[0]]       # (people.py reads its own arguments at import)
import toyui_look as TL  # noqa: E402
import toyui_face as TF  # noqa: E402
import people as PP  # noqa: E402

def _arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
RAW = os.path.abspath(_arg('--raw', '/tmp/toyui-faces'))
ONLY = [s for s in (_arg('--only', '') or '').split(',') if s]
SAMPLES = int(_arg('--samples', '32'))
FIGS = _arg('--figures')      # (also each look's whole figure from the game's camera, unsmoothed, into this folder)
os.makedirs(RAW, exist_ok=True)

# a look: head style, torso cut, sleeves, hat or None, extras, and the colour of each slot (palette names; skin and blush
# by tone number). (people.js: CAST, GUEST_LOOKS, UNIFORM + FACES; `new`: no figure in the scene yet)
def look(head, torso, arms, hat, extras, skin, hair, top, top2='milk', bottom='denim', accent='cherry', hat1=None, hat2=None, new=False, src=''):
    c = dict(skin=f'skin_{skin}', blush=f'blush_{skin}', hair=f'hair_{hair}', top=top, top2=top2, bottom=bottom, shoes='ink', accent=accent)
    if hat1:
        c['hat'] = hat1
    if hat2:
        c['hat2'] = hat2
    return dict(head=head, torso=torso, arms=arms, hat=hat, extras=extras, c=c, new=new, src=src)

GRISTLE = dict(hat1='rival_plum', hat2='rival_lime')     # (Gristle Burger's cap: Victor's two colours)
LOOKS = {
    # the owner (people.js CAST.you: the face on the office button)
    'you': look('curly', 'overalls', 'short', None, [], 2, 'brown', 'milk', bottom='denim', accent='wood', src='you'),
    # Rita, thirty years a waitress at Ferdi's: grey bun, a rose dress, the waiters' milk apron
    'guide': look('bun', 'dress', 'short', None, ['acc_apron'], 1, 'grey', 'rose', top2='milk', new=True),
    # the managers (CAST mgr:<room>)
    'rosa': look('wavy', 'dress', 'long', None, [], 2, 'ink', 'cherry', src='mgr:entrance'),
    'marco': look('slick', 'vest', 'shirt', None, ['face_moustache', 'acc_bowtie'], 3, 'ink', 'ink', top2='milk', bottom='ink', accent='ink', src='mgr:dining'),
    'aiko': look('bob', 'chef', 'long', 'toque', ['acc_scarf'], 1, 'ink', 'milk', bottom='ink_lt', accent='cherry', hat1='milk', hat2='milk', src='mgr:kitchen'),
    'patel': look('horseshoe', 'jacket', 'long', None, ['face_glasses', 'face_moustache'], 3, 'grey', 'wood', top2='cream', bottom='stone', src='mgr:cashier'),
    'lou': dict(look('pony', 'stripes', 'short', None, ['face_sunglasses'], 2, 'chestnut', 'navy', top2='milk', accent='cherry', src='mgr:terrace'), shades_up=True),
    'greta': look('braid', 'tee', 'short', None, ['acc_clipboard'], 1, 'blond', 'leaf', bottom='stone', accent='leaf', src='mgr:staff'),
    'dex': look('short', 'hoodie', 'long', 'cap_back', ['acc_headset'], 2, 'brown', 'tangerine', top2='wood_lt', hat1='cream', hat2='cherry', src='mgr:bay'),
    # the guests of note (CAST vip:<kind>)
    'critic': look('slick', 'jacket', 'long', 'bowler', ['face_monocle', 'face_moustache', 'acc_tie'], 1, 'grey', 'ink', top2='milk', bottom='ink', accent='cherry', hat1='ink', hat2='cherry', src='vip:critic'),
    'inspector': look('short', 'coat', 'long', 'peaked', ['face_moustache', 'acc_clipboard'], 2, 'grey', 'navy', bottom='navy', hat1='navy', hat2='navy', src='vip:inspector'),
    # Victor Gristle and his people (the cook-offs, his letters): Victor's plum and lime
    'victor': look('slick', 'jacket', 'long', None, ['face_moustache', 'acc_tie'], 2, 'ink', 'rival_plum', top2='milk', bottom='rival_plum', accent='rival_lime', new=True),
    'dolores': look('bob', 'jacket', 'long', None, [], 1, 'ink', 'rival_plum', top2='milk', accent='rival_lime', new=True),
    'baron': look('slick', 'chef', 'long', 'toque', ['face_moustache', 'acc_scarf'], 3, 'ink', 'rival_plum_dk', accent='rival_lime', hat1='ink', hat2='rival_lime', new=True),
    'sharp': dict(look('bun', 'jacket', 'long', None, ['face_glasses'], 1, 'grey', 'rival_plum', top2='milk', accent='rival_lime', new=True), frames='cherry'),
    'todd': look('short', 'tee', 'short', 'cap', [], 2, 'brown', 'rival_plum', new=True, **GRISTLE),
    'pip': look('pony', 'tee', 'short', 'cap', [], 1, 'chestnut', 'rival_plum', new=True, **GRISTLE),
    'brick': look('crop', 'tee', 'short', 'cap', [], 3, 'ink', 'rival_plum', new=True, **GRISTLE),
    'kyle': look('side', 'tee', 'short', 'cap', [], 1, 'ginger', 'rival_plum', new=True, **GRISTLE),
    'sly': look('slick', 'tee', 'short', 'cap', ['face_moustache'], 4, 'ink', 'rival_plum', new=True, **GRISTLE),
    # Uncle Ferdi, who left you the place (only ever in pictures: his photo in the office, on his letter, in settings)
    'ferdi': look('horseshoe', 'overalls', 'short', 'cap', ['face_moustache'], 2, 'grey', 'cream', bottom='cherry', accent='mustard', hat1='wood', hat2='wood_dk', new=True),
    # the letter writers: Bruno the grocer, Mrs. Okafor the regular, the Gazette's reporter
    'bruno': look('crop', 'overalls', 'short', 'cap', ['face_beard'], 3, 'grey', 'cream', bottom='leaf', accent='wood', hat1='leaf', hat2='cream', new=True),
    'okafor': look('back', 'dress', 'short', None, [], 5, 'ink', 'tangerine', new=True),
    'reporter': look('bun', 'jacket', 'long', None, ['face_glasses', 'acc_clipboard'], 2, 'chestnut', 'sky', top2='milk', bottom='navy', new=True),
    # the eight regulars who write the reviews: guests of the scene (people.js GUEST_LOOKS[n])
    'c1': look('curly', 'hoodie', 'long', None, [], 4, 'ink', 'mustard', top2='wood_lt', src='g:2'),
    'c2': look('slick', 'jacket', 'long', None, ['acc_tie'], 4, 'ink', 'navy', top2='milk', accent='cherry', src='g:10'),
    'c3': look('crop', 'tee', 'long', None, ['face_beard'], 3, 'brown', 'leaf', src='g:7'),
    'c4': look('horseshoe', 'jacket', 'long', None, ['face_glasses', 'face_moustache'], 2, 'grey', 'wood', top2='cream', src='g:3'),
    'c5': look('wavy', 'dress', 'short', None, [], 3, 'ink', 'rose', src='g:11'),
    'c6': look('horseshoe', 'tee', 'short', None, ['face_beard'], 4, 'grey', 'cherry', src='g:20'),
    'c7': look('long', 'skirt', 'short', None, [], 2, 'chestnut', 'cream', src='g:8'),
    'c8': look('short', 'hoodie', 'long', None, ['face_glasses'], 5, 'brown', 'sky', top2='denim', src='g:12'),
}
# each character's face (toyui_face.py), from today's painted portrait of the same person: eyes, brows, mouth,
# moustache ('style:colour'), extras (blush+, freckles, lashes, earrings, lipstick, thick brows, spot, plaster, bubble,
# pencil, wrap)
FACES = {
    'you': dict(eyes='wide', brows='raised', mouth='grin', extras=('blush+',)),
    'guide': dict(eyes='happy', brows='worried', mouth='laugh', extras=('pencil', 'blush+')),
    'rosa': dict(eyes='open', brows='arch', mouth='grin', extras=('lipstick', 'earrings', 'lashes')),
    'marco': dict(eyes='half', brows='raised', mouth='smile', moustache='twirl:ink'),
    'aiko': dict(eyes='open', brows='arch', mouth='smile', extras=('lashes', 'blush+')),
    'patel': dict(eyes='happy', brows='raised', mouth='laugh', moustache='walrus'),
    'lou': dict(eyes='wink', brows='raised', mouth='grin', extras=('freckles', 'lashes')),
    'greta': dict(eyes='half', brows='one', mouth='smirk', extras=('lashes',)),
    'dex': dict(eyes='wide', brows='raised', mouth='grin', extras=('freckles',)),
    'critic': dict(eyes='half', brows='one', mouth='flat', moustache='twirl:ink'),
    'inspector': dict(eyes='open', brows='flat', mouth='flat', moustache='walrus', extras=('thick',)),
    'victor': dict(eyes='half', brows='one', mouth='smirk', moustache='twirl:ink'),
    'dolores': dict(eyes='half', brows='one', mouth='smirk', extras=('lipstick', 'earrings', 'lashes', 'spot')),
    'baron': dict(eyes='angry', brows='angry', mouth='smirk', moustache='handlebar:ink', extras=('thick',)),
    'sharp': dict(eyes='angry', brows='angry', mouth='frown', extras=('lipstick', 'lashes')),
    'todd': dict(eyes='half', brows='one', mouth='grin'),
    'pip': dict(eyes='sleepy', brows='flat', mouth='o', extras=('bubble', 'freckles', 'lashes')),
    'brick': dict(eyes='angry', brows='angry', mouth='grimace', extras=('thick', 'plaster')),
    'kyle': dict(eyes='half', brows='raised', mouth='smirk', extras=('freckles',)),
    'sly': dict(eyes='sleepy', brows='one', mouth='smirk', moustache='pencil:ink'),
    'ferdi': dict(eyes='wink', brows='raised', mouth='laugh', moustache='walrus', extras=('blush+',)),
    'bruno': dict(eyes='happy', brows='raised', mouth='laugh', extras=('blush+',)),
    'okafor': dict(eyes='happy', brows='arch', mouth='smile', extras=('wrap', 'earrings', 'blush+')),
    'reporter': dict(eyes='wide', brows='raised', mouth='grin', extras=('lashes',)),
    'c1': dict(eyes='happy', brows='raised', mouth='laugh', extras=('earrings',)),
    'c2': dict(eyes='angry', brows='angry', mouth='frown'),
    'c3': dict(eyes='open', brows='raised', mouth='grin'),
    'c4': dict(eyes='happy', brows='arch', mouth='smile', moustache='walrus'),
    'c5': dict(eyes='happy', brows='worried', mouth='laugh', extras=('lipstick', 'earrings')),
    'c6': dict(eyes='angry', brows='angry', mouth='frown', extras=('thick',)),
    'c7': dict(eyes='wink', brows='arch', mouth='smile', extras=('lipstick', 'lashes')),
    'c8': dict(eyes='open', brows='raised', mouth='grin'),
}
SIZE = {'guide': 384}
REPLACES = {'ferdi': 'assets/story/ferdi.webp'}
# the box every bust is framed on (Blender axes, metres): the head (0.60 to 1.36 m), the neck, the shoulders and the
# upper chest with what the clothes say (an apron, a bow tie, a collar); a hat's crown and the hair's top a little cut
BOX = ((-0.52, -0.4, 0.36), (0.52, 0.4, 1.40))


def under_hat(head, hat):
    return PP.under_hat(head, hat) if hat else head


def build(kit, L, smooth=True, name=None):
    head = f'head_{under_hat(L["head"], L["hat"])}'
    parts = [head, f'torso_{L["torso"]}', f'arms_{L["arms"]}'] + \
            ([] if smooth else ['legs_long']) + \
            ([f'hat_{L["hat"]}'] if L['hat'] else []) + [e for e in L['extras'] if not (smooth and e == 'face_moustache')]
    made, by = [], {}
    for p in parts:
        src = kit[p]
        o = src.copy(); o.data = src.data.copy()
        bpy.context.scene.collection.objects.link(o)
        o.hide_render = False
        me = o.data
        uv1, col = me.uv_layers[1].data, me.color_attributes[0]
        vb = {}
        for poly in me.polygons:
            for li in poly.loop_indices:
                su, sv = uv1[li].uv
                slot, bone = PP.SLOTS[int(su * 16)], int((1.0 - sv) * 16)
                vb[me.loops[li].vertex_index] = bone
                if slot != 'fixed' and slot in L['c']:
                    rgb = TL.lin(L['c'][slot])
                    col.data[li].color = (rgb[0], rgb[1], rgb[2], col.data[li].color[3])
            poly.use_smooth = True
        for vi, b in vb.items():
            me.vertices[vi].co = PP.POSE[b] @ me.vertices[vi].co
        if smooth and p == head:     # (the portrait lays its own face: the kit's eyes and smile, and its blush, off)
            bm = bmesh.new(); bm.from_mesh(me)
            sl = list(bm.loops.layers.uv.values())[1]
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if PP.SLOTS[int(f.loops[0][sl].uv.x * 16)] in ('fixed', 'blush')], context='FACES')
            bm.to_mesh(me); bm.free()
        if smooth and p == 'face_glasses' and L.get('frames'):      # (glasses in their owner's colour)
            rgb = TL.lin(L['frames'])
            for poly in me.polygons:
                for li in poly.loop_indices:
                    if PP.SLOTS[int(uv1[li].uv.x * 16)] == 'fixed':
                        col.data[li].color = (rgb[0], rgb[1], rgb[2], col.data[li].color[3])
        if smooth and p == 'face_sunglasses' and L.get('shades_up'):     # (pushed up onto the hair)
            for v in me.vertices:
                v.co = Matrix.Translation((0, 0.02, 0.19)) @ v.co
        if smooth:
            sub = o.modifiers.new('sub', 'SUBSURF')
            sub.levels = sub.render_levels = 2
            sub.boundary_smooth = 'PRESERVE_CORNERS'
        made.append(o)
        by[p] = o
    if smooth and name in FACES:
        bpy.context.view_layer.update()
        F = TF.Face([by[head]] + ([by['face_beard']] if 'face_beard' in by else []), L['c'])
        TF.lay(F, FACES[name], L['c'])
        made += F.made
    return made


def main():
    TL.reset(SAMPLES)
    kit = TL.import_glb(TL.kit_path('people'), ao=0.3)
    cam = TL.camera('face')
    t0 = time.time()
    for name, L in LOOKS.items():
        if ONLY and name not in ONLY:
            continue
        made = build(kit, L, name=name)
        TL.frame(cam, box=BOX, margin=1.0, res=(512, 512))
        TL.render(os.path.join(RAW, f'{name}.png'))
        for o in made:
            bpy.data.objects.remove(o, do_unlink=True)
        meta = {'kind': 'face', 'replaces': [REPLACES.get(name, f'assets/ui4/faces/{name}.webp')],
                'what': ('new figure from the people kit' if L['new'] else f'the scene figure {L["src"]}')}
        if name in SIZE:
            meta['size'] = SIZE[name]
        with open(os.path.join(RAW, f'{name}.json'), 'w') as f:
            json.dump(meta, f)
        print('FACE', name, flush=True)
    if FIGS:     # the figure as it walks in the scene: the game's camera (45 degrees round, 0.76 rad down), as the kit is
        os.makedirs(FIGS, exist_ok=True)
        for o in [o for o in bpy.data.objects if o.type in ('CAMERA', 'LIGHT')]:
            bpy.data.objects.remove(o, do_unlink=True)
        gc = TL.camera('icon', az=45.0, el=math.degrees(0.76))
        for name, L in LOOKS.items():
            if ONLY and name not in ONLY:
                continue
            made = build(kit, L, smooth=False)
            TL.frame(gc, box=((-0.5, -0.4, 0.0), (0.5, 0.4, 1.45)), margin=1.0, res=(256, 256))
            TL.render(os.path.join(FIGS, f'{name}.png'))
            for o in made:
                bpy.data.objects.remove(o, do_unlink=True)
    print(f'[faces] done in {time.time() - t0:.0f}s', flush=True)


if __name__ == '__main__':
    main()
