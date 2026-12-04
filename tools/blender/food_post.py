"""Ferdi's toy diner - the dish pictures from the food kit's renders (plain python3 + numpy + scipy + Pillow).

    python3 tools/blender/food_post.py --raw DIR [--sheet DIR/pictures.png]

Takes diner_render.py's raw renders of the food kit (`--kit meals --pictures DIR`: DIR/pic-<name>.png, 768 px,
transparent, one camera and light for all, from the kit built with food.py --fine 3) and writes into assets/toylook/:
  * sign-<dish>.webp (256 px): the dish on the sign's cream enamel (cream_lt), within the disc the game lays it on (the
    picture's inscribed circle), with a soft ink outline so it reads small;
  * icon-<dish>.webp, icon-bag.webp (512 px, transparent): the dish (or the bag) cropped to itself with the same margin
    and outline for every icon, for the interface (not wired yet: food.json lists what they could replace);
  * food.json: the manifest.
The outline follows the edge's own colour, darkened and pulled towards the palette's lilac ink, so every outline is of
one family (icons_post.py's way, imported, with the toy look's ink).  Writes the same bytes for the same renders.
"""
import os, sys, json, argparse
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from icons_post import srgb_to_lin, lin_to_srgb, nearest_fill, resize_premul  # noqa: E402

OUT = os.path.join(ROOT, 'assets', 'toylook')
DISHES = ['burger', 'hotdog', 'doner', 'pizza', 'noodle', 'fish', 'sushi', 'icecream']
ENAMEL = (0xfb, 0xf3, 0xe2)          # cream_lt: the sign's face
LILAC_INK = np.array([0x3b, 0x35, 0x60]) / 255.0
# what each picture could replace in the interface (ui.js DICON: the order and cooking bubbles, the kitchen's station
# items, the new-dish note, the cook-off's dish chips and flying plates; the bay's bags item)
REPLACES = {d: ['assets/story/dish-%s.webp' % d] for d in DISHES}
REPLACES['burger'].append('assets/ui4/cook/burger.webp')
REPLACES['bag'] = ['assets/ui4/items/bag.webp']


def ink(rgb):
    """the outline's colour from the edge's: its hue, darkened, pulled towards the lilac ink (sRGB in and out)."""
    mx = rgb.max(-1, keepdims=True)
    hue = np.where(mx > 1e-4, rgb / np.maximum(mx, 1e-4), 1.0)
    return hue * 0.3 * 0.45 + LILAC_INK * 0.55


def cut(raw, size, margin, outline, fill=None, solid=0.02):
    """the render cropped square to the bounds of its alpha over `solid` (the dish itself, or with its soft shadow),
    fitted into size with margin (px), an outline of `outline` px; over `fill` (an sRGB colour) or transparent."""
    im = np.asarray(Image.open(raw).convert('RGBA'), dtype=np.float32) / 255.0
    rgb, a = im[..., :3], im[..., 3]
    ys, xs = np.nonzero(a > solid)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    s = (size - 2 * margin - 2 * outline) / max(y1 - y0, x1 - x0)
    half = size / s / 2
    cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
    pad = int(np.ceil(half)) + 4
    rgb, a = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0))), np.pad(a, ((pad, pad), (pad, pad)))
    Y0, X0, n = int(round(cy - half)) + pad, int(round(cx - half)) + pad, int(round(2 * half))
    rgb, a = rgb[Y0:Y0 + n, X0:X0 + n], a[Y0:Y0 + n, X0:X0 + n]
    col = nearest_fill(rgb, a > 0.5)
    dist = ndimage.distance_transform_edt(a < 0.5)
    oa = np.maximum(np.clip(outline / s + 0.5 - dist, 0, 1), a)
    pa = a + oa * (1 - a)
    prem = srgb_to_lin(rgb) * a[..., None] + srgb_to_lin(ink(col)) * (oa * (1 - a))[..., None]
    lin = np.where(pa[..., None] > 1e-6, prem / np.maximum(pa, 1e-6)[..., None], 0)
    lin, alpha = resize_premul(lin, pa, size)
    if fill is not None:     # (over the enamel)
        bg = srgb_to_lin(np.array(fill) / 255.0)
        lin = lin * alpha[..., None] + bg * (1 - alpha[..., None])
        alpha = np.ones_like(alpha)
    srgb = lin_to_srgb(lin)
    if fill is None and (alpha > 0).any():     # (colours bled into the clear pixels: no dark fringe when sampled)
        srgb = np.where(alpha[..., None] > 0, srgb, nearest_fill(srgb, alpha > 0))
    out = np.concatenate([srgb, alpha[..., None]], -1)
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


def font(sz):
    p = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    return ImageFont.truetype(p, sz) if os.path.exists(p) else ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', required=True)
    ap.add_argument('--sheet', default='')
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    man = {'source': 'tools/blender/food.py (--fine 3) -> tools/blender/diner_render.py --kit meals --pictures -> tools/blender/food_post.py',
           'camera': 'orthographic, 45 degrees round from the front right, 36 degrees down; the toy light rig', 'signs': {}, 'icons': {}}
    for name in DISHES + ['bag']:
        raw = os.path.join(args.raw, f'pic-{"bag" if name == "bag" else "dish_" + name}.png')
        if name != 'bag':
            # the sign: the dish within the disc's inscribed circle (its bounding square's corners are empty: a dish is round)
            im = cut(raw, 256, 22, 4, ENAMEL, solid=0.9).convert('RGB')
            im.save(os.path.join(OUT, f'sign-{name}.webp'), quality=88, method=6)
            man['signs'][name] = {'file': f'sign-{name}.webp', 'size': [256, 256], 'on': 'the dish sign over its station (world.js mealStation)'}
        ic = cut(raw, 512, 20, 7)
        ic.save(os.path.join(OUT, f'icon-{name}.webp'), quality=90, alpha_quality=100, method=6, exact=True)
        man['icons'][name] = {'file': f'icon-{name}.webp', 'size': [512, 512], 'could_replace': REPLACES[name]}
        print('wrote', name)
    with open(os.path.join(OUT, 'food.json'), 'w') as f:
        json.dump(man, f, indent=1)
        f.write('\n')
    if args.sheet:
        names = DISHES + ['bag']
        W = 160
        sheet = Image.new('RGB', (W * len(names), W * 3 + 30), (60, 60, 66))
        d = ImageDraw.Draw(sheet)
        for i, n in enumerate(names):
            d.text((i * W + 6, 6), n, fill=(240, 240, 240), font=font(13))
            if n != 'bag':
                sg = Image.open(os.path.join(OUT, f'sign-{n}.webp')).convert('RGBA').resize((W - 10, W - 10), Image.Resampling.LANCZOS)
                mask = Image.new('L', sg.size, 0)
                ImageDraw.Draw(mask).ellipse((0, 0, sg.width - 1, sg.height - 1), fill=255)
                sheet.paste(sg, (i * W + 5, 30), mask)
            ic = Image.open(os.path.join(OUT, f'icon-{n}.webp')).convert('RGBA').resize((W - 10, W - 10), Image.Resampling.LANCZOS)
            for row, bg in ((1, (29, 42, 68)), (2, (251, 243, 228))):
                cell = Image.new('RGBA', (W - 10, W - 10), bg + (255,))
                cell.alpha_composite(ic)
                sheet.paste(cell.convert('RGB'), (i * W + 5, 30 + row * W))
        sheet.save(args.sheet)
        print('sheet', args.sheet)


if __name__ == '__main__':
    main()
