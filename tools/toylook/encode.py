#!/usr/bin/env python3
"""Second half of tools/toylook/bake.mjs: raw sRGB renders -> assets/toylook/<name>.webp + surfaces.json.

    python3 tools/toylook/encode.py <job.json>      (bake.mjs writes the job and calls this)

surfaces.json keeps the entries of surfaces not in this job, so one surface can be rebuilt alone. With a `sheet`
path in the job it also draws a contact sheet: each surface tiled 3 x 3 at 160 px a repeat (the pattern and the
seams), and next to it one repeat at full size (the detail)."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw

job = json.load(open(sys.argv[1]))
out = job['out']
os.makedirs(out, exist_ok=True)
man_path = os.path.join(out, 'surfaces.json')
man = json.load(open(man_path)) if os.path.exists(man_path) else {}
ims = {}
for name, s in job['surfaces'].items():
    a = np.frombuffer(open(s['raw'], 'rb').read(), np.uint8).reshape(s['h'], s['w'], 4)[..., :3]
    im = Image.fromarray(a.copy(), 'RGB')
    path = os.path.join(out, name + '.webp')
    im.save(path, 'WEBP', quality=s['q'], method=6)  # (lossy, fixed settings: the same bytes every run)
    man[name] = {'file': name + '.webp', 'metres': s['metres']}
    ims[name] = im
    print(f"  {name}.webp {s['w']}x{s['h']} {os.path.getsize(path) / 1024:.1f} KB")
open(man_path, 'w').write('{\n' + ',\n'.join(f'  "{k}": {json.dumps(v)}' for k, v in sorted(man.items())) + '\n}\n')  # (one line a surface)

if job.get('sheet'):
    P, G = 160, 12  # a repeat on the tiled panel, the gap
    rows = []
    for name, im in ims.items():
        im = Image.open(os.path.join(out, name + '.webp')).convert('RGB')  # (what the game gets, after the encoder)
        small = im.resize((P, P), Image.LANCZOS)
        tiled = Image.new('RGB', (3 * P, 3 * P))
        for y in range(3):
            for x in range(3): tiled.paste(small, (x * P, y * P))
        full = im if im.width >= 3 * P else im.resize((im.width * 2, im.height * 2), Image.NEAREST)
        rows.append((name, tiled, full))
    H = sum(max(3 * P, f.height) + 28 + G for _, _, f in rows)
    sheet = Image.new('RGB', (3 * P + G + max(f.width for _, _, f in rows) + 2 * G, H + G), (40, 38, 46))
    d, y = ImageDraw.Draw(sheet), G
    for name, tiled, full in rows:
        m = man[name]['metres']
        d.text((G, y), f"{name}  {m[0]}x{m[1]} m a repeat, {os.path.getsize(os.path.join(out, name + '.webp')) / 1024:.0f} KB", fill=(240, 235, 225))
        sheet.paste(tiled, (G, y + 20)); sheet.paste(full, (3 * P + 2 * G, y + 20))
        y += max(3 * P, full.height) + 28 + G
    sheet.save(job['sheet'])
    print('  sheet', job['sheet'])
