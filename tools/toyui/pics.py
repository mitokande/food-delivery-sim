"""Ferdi's toy look - the interface pictures from their raw renders (plain python3 + numpy + scipy + Pillow).

    python3 tools/toyui/pics.py --raw DIR --group icons|items|dishes|faces [--only a,b]

DIR holds a Blender script's raw renders (tools/blender/toyui_*.py: DIR/<name>.png, transparent, oversized, the look of
tools/blender/toyui_look.py) and each one's DIR/<name>.json: {"kind": "icon"|"item"|"dish"|"face", "replaces":
["assets/ui4/sun.webp", ...]} (the interface pictures it stands in for under ?look=toy; optional "size", "margin",
"outline", "sat"). Writes assets/toyui/<group>/<name>.webp and the group's part of the manifest,
assets/toyui/<group>.json; tools/toyui/manifest.py puts the groups and the skin together into assets/toyui/ui.json,
the one file the game reads.

One recipe per kind (RECIPE): its output size, margin, outline and saturation. Icons, items and dishes are cropped to
their silhouette and centred with the same margin; faces keep their render's framing (one box for every bust in
toyui_faces.py, so every head is the same size) and are cut by the frame at the bottom. The outline follows the edge's
own colour, darkened and pulled towards the palette's lilac ink (food_post.py's ink, a little darker: these sit on cream
enamel and over the scene); no shadow is baked (the interface's CSS gives every picture one, in lilac ink). Colours
are bled into the clear pixels (no dark fringe when the browser scales them). The same renders give the same bytes.
"""
import os, sys, json, glob, argparse
import numpy as np
from scipy import ndimage
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'blender'))
from icons_post import srgb_to_lin, lin_to_srgb, nearest_fill, resize_premul, saturate  # noqa: E402

OUT = os.path.join(ROOT, 'assets', 'toyui')
LILAC_INK = np.array([0x3b, 0x35, 0x60]) / 255.0
RECIPE = {
    'icon': dict(size=192, margin=8, outline=5.0, sat=1.25, framing='auto'),
    'item': dict(size=192, margin=8, outline=6.0, sat=1.2, framing='auto'),
    'dish': dict(size=192, margin=4, outline=6.0, sat=1.4, framing='auto'),     # (food reads rich in 24-48 px bubbles)
    'face': dict(size=256, margin=0, outline=6.0, sat=1.15, framing='fixed'),
}


def ink(rgb):
    """the outline's colour from the edge's: its hue, darkened, pulled towards the lilac ink (sRGB in and out)"""
    mx = rgb.max(-1, keepdims=True)
    hue = np.where(mx > 1e-4, rgb / np.maximum(mx, 1e-4), 1.0)
    return hue * 0.3 * 0.36 + LILAC_INK * 0.64 * 0.8


def post(raw, kind, **over):
    r = dict(RECIPE[kind]); r.update({k: v for k, v in over.items() if v is not None})
    size, margin, outline = int(r['size']), r['margin'], r['outline']
    im = np.asarray(Image.open(raw).convert('RGBA'), dtype=np.float32) / 255.0
    rgb, a = saturate(im[..., :3], r['sat']), im[..., 3]
    if r['framing'] == 'auto':
        ys, xs = np.nonzero(a > 0.02)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        s = (size - 2 * margin - 2 * outline) / max(y1 - y0, x1 - x0)
        half = size / s / 2
        cy, cx = (y0 + y1) / 2, (x0 + x1) / 2
        pad = int(np.ceil(half)) + 4
        rgb, a = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0))), np.pad(a, ((pad, pad), (pad, pad)))
        Y0, X0, n = int(round(cy - half)) + pad, int(round(cx - half)) + pad, int(round(2 * half))
        rgb, a = rgb[Y0:Y0 + n, X0:X0 + n], a[Y0:Y0 + n, X0:X0 + n]
    else:
        s = size / a.shape[1]
    col = nearest_fill(rgb, a > 0.5)
    dist = ndimage.distance_transform_edt(a < 0.5)
    oa = np.maximum(np.clip(outline / s + 0.5 - dist, 0, 1), a) if outline > 0 else a
    pa = a + oa * (1 - a)
    prem = srgb_to_lin(rgb) * a[..., None] + srgb_to_lin(ink(col)) * (oa * (1 - a))[..., None]
    lin = np.where(pa[..., None] > 1e-6, prem / np.maximum(pa, 1e-6)[..., None], 0)
    lin, alpha = resize_premul(lin, pa, size)
    srgb = lin_to_srgb(lin)
    if (alpha > 0).any():
        srgb = np.where(alpha[..., None] > 0, srgb, nearest_fill(srgb, alpha > 0))
    out = np.concatenate([srgb, alpha[..., None]], -1)
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--raw', required=True)
    ap.add_argument('--group', required=True)
    ap.add_argument('--only', default='')
    args = ap.parse_args()
    only = [s for s in args.only.split(',') if s]
    od = os.path.join(OUT, args.group)
    os.makedirs(od, exist_ok=True)
    mpath = os.path.join(OUT, f'{args.group}.json')
    man = json.load(open(mpath)) if os.path.exists(mpath) else {}
    for js in sorted(glob.glob(os.path.join(args.raw, '*.json'))):
        name = os.path.splitext(os.path.basename(js))[0]
        if only and name not in only:
            continue
        meta = json.load(open(js))
        img = post(os.path.join(args.raw, name + '.png'), meta['kind'], size=meta.get('size'), margin=meta.get('margin'),
                   outline=meta.get('outline'), sat=meta.get('sat'))
        f = os.path.join(od, name + '.webp')
        img.save(f, quality=88, alpha_quality=90, method=6, exact=True)
        man[name] = {'file': f'assets/toyui/{args.group}/{name}.webp', 'size': list(img.size), 'kind': meta['kind'],
                     'replaces': meta.get('replaces', []), **({'what': meta['what']} if meta.get('what') else {})}
        print('wrote', f, os.path.getsize(f))
    with open(mpath, 'w') as fh:
        json.dump(dict(sorted(man.items())), fh, indent=1)
        fh.write('\n')


if __name__ == '__main__':
    main()
