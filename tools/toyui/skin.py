"""Ferdi's toy look - the interface's skin: panels, plates, buttons, bars, badges, bubbles, tags and frames as pictures
of enamel, vinyl and chrome (plain python3 + numpy + scipy + Pillow).

    python3 tools/toyui/skin.py [--only plate,btn-cherry] [--sheet PNG]

Each part is modelled as a few raised layers (rounded rectangles and discs: a body, a band, a chrome trim, a lip) on a
height field, lit as the toy scene is lit (one key from the upper left, so bevels facing it catch light and the others go
to the colour's dark value shifted lilac; gloss on enamel; chrome as a painted sky-and-floor reflection; occlusion in
the creases in lilac), outlined in ink where it sits over the scene, with a soft lilac-ink drop shadow, rendered at 12
pixels per CSS pixel and brought down to 3 (crisp on a 3x phone at any size the CSS gives it: the parts are nine-slice
pictures, their corners kept, their edges and middles stretched).

Writes assets/toyui/skin/<part>.webp (colour at quality 92, alpha exact) and css/idle4-toy-skin.css: for each part a custom property holding its
whole `border-image` (the picture, its slices, their widths in CSS pixels, how far it reaches out of the element's box
for its shadow and outline), at three scales (`--tk-<part>`, `-s` three quarters, `-xs` half), for css/idle4-toy.css
to use. Colours: the locked palette only (design/ferdis-toy-look.md), plus the people's plum for the gems' pill.
The same input gives the same bytes.
"""
import os, sys, json, argparse
import numpy as np
from scipy import ndimage
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'toyui', 'skin')
CSS = os.path.join(ROOT, 'css', 'idle4-toy-skin.css')
OUT_X = 3          # output pixels per CSS pixel
SS = 4             # supersampling
K = OUT_X * SS     # internal pixels per CSS pixel

HEX = {
    'cherry_lt': '#e0524a', 'cherry': '#c8312f', 'cherry_dk': '#8f1f24',
    'cream_lt': '#fbf3e2', 'cream': '#f3e6cf', 'cream_dk': '#d9c6a5',
    'mint_lt': '#8fd3c3', 'mint': '#5fb7a6', 'mint_dk': '#3d8a7c',
    'wood_lt': '#d18a52', 'wood': '#b5693a', 'wood_dk': '#7d4526',
    'chrome_lt': '#e3e8ee', 'chrome': '#b9c0c8', 'chrome_dk': '#7c8490',
    'ink_lt': '#4a4856', 'ink': '#2b2a33', 'milk': '#fbf6ea', 'stone': '#a39c94',
    'mustard': '#f0b93a', 'leaf': '#5d9f4a', 'plum': '#8b68a8',
    'lilac': '#8d86c9', 'lilac_ink': '#3b3560',
}
# each colour as it is lit: (light, base, dark) - the palette's three values; the accents get theirs from mixes
def _h(n):
    h = HEX[n].lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])
def s2l(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def l2s(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)
def mix(a, b, t):
    return a + (b - a) * t
TRIO = {
    'cherry': ('cherry_lt', 'cherry', 'cherry_dk'), 'cream': ('cream_lt', 'cream', 'cream_dk'),
    'cream_lt': ('milk', 'cream_lt', 'cream'), 'mint': ('mint_lt', 'mint', 'mint_dk'), 'wood': ('wood_lt', 'wood', 'wood_dk'),
    'chrome': ('chrome_lt', 'chrome', 'chrome_dk'), 'ink': ('ink_lt', 'ink', 'ink'), 'cream_dk': ('cream', 'cream_dk', 'stone'),
    'mint_dk': ('mint', 'mint_dk', 'ink_lt'), 'sand': ('cream_lt', None, 'cream_dk'), 'cherry_dk': ('cherry', 'cherry_dk', 'ink'), 'stone': ('cream_dk', 'stone', 'chrome_dk'),
}
def trio(name):
    if name == 'sand':       # (between cream and cream_dk: a recess's floor)
        l, b, d = s2l(_h('cream_lt')), mix(s2l(_h('cream')), s2l(_h('cream_dk')), 0.45), s2l(_h('cream_dk'))
    elif name in TRIO:
        l, b, d = (s2l(_h(n)) for n in TRIO[name])
    else:     # mustard, leaf, plum: their light and dark from mixes with milk and ink
        b = s2l(_h(name)); l = mix(b, s2l(_h('milk')), 0.45); d = mix(b, s2l(_h('ink')), 0.4)
    d = mix(d, s2l(_h('lilac')), 0.18)       # (the shade side goes lilac, never grey)
    return l, b, d

LIGHT = np.array([-0.48, -0.58, 0.66]); LIGHT /= np.linalg.norm(LIGHT)   # from the upper left (image y down)
HALF = LIGHT + np.array([0, 0, 1.0]); HALF /= np.linalg.norm(HALF)


# ---------------------------------------------------------------- shapes (signed distance, CSS px; negative inside)
def rrect(X, Y, x0, y0, x1, y1, r):
    """a rounded rectangle; r one radius or (top-left, top-right, bottom-right, bottom-left)"""
    tl, tr, br, bl = (r, r, r, r) if np.isscalar(r) else r
    cx, cy, hw, hh = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    px, py = X - cx, Y - cy
    rr = np.where(px < 0, np.where(py < 0, tl, bl), np.where(py < 0, tr, br))
    qx, qy = np.abs(px) - hw + rr, np.abs(py) - hh + rr
    return np.minimum(np.maximum(qx, qy), 0) + np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - rr

def disc(X, Y, cx, cy, r):
    return np.hypot(X - cx, Y - cy) - r

def cross(X, Y, cx, cy, s, w):
    """an X of two rounded bars (the close button's mark)"""
    u, v = (X - cx + Y - cy) / np.sqrt(2), (X - cx - Y + cy) / np.sqrt(2)
    a = np.hypot(np.maximum(np.abs(u) - s, 0), np.maximum(np.abs(v), 0)) - w
    b = np.hypot(np.maximum(np.abs(v) - s, 0), np.maximum(np.abs(u), 0)) - w
    return np.minimum(a, b)


class Layer:
    """a raised layer: its shape (sdf), its foot (z0), its rounded edge (bevel) up to its height, an optional dome
    (dome_y: a cylinder across, dome_r: a sphere), its look (colour name or 'chrome'), gloss, a gradient down its face"""
    def __init__(self, sdf, z0=0.0, bevel=2.0, height=2.0, col='cream', gloss=0.0, dome_y=0.0, dome_r=0.0, grad=0.0,
                 box=None, center=None, flat=False, ao=True, radial=0.0):
        self.radial = radial
        self.sdf, self.z0, self.bevel, self.height, self.col, self.gloss = sdf, z0, bevel, height, col, gloss
        self.dome_y, self.dome_r, self.grad, self.box, self.center, self.flat, self.ao = dome_y, dome_r, grad, box, center, flat, ao


def render_part(W, H, layers, pad, outline=1.6, shadow=(0.6, 3.0, 3.5, 0.42), cavity=0.45, ink=None):
    """W x H: the element's box (CSS px); pad (t, r, b, l): room round it for the outline and shadow. Returns RGBA
    (premultiplied in linear light) at OUT_X per CSS px and the box's place in it."""
    pt, pr, pb, pl = pad
    TW, TH = W + pl + pr, H + pt + pb
    nx, ny = int(round(TW * K)), int(round(TH * K))
    xs = (np.arange(nx) + 0.5) / K - pl
    ys = (np.arange(ny) + 0.5) / K - pt
    X, Y = np.meshgrid(xs, ys)
    Z = np.full(X.shape, -1e9)
    top = np.full(X.shape, -1, dtype=np.int32)
    tval = np.zeros(X.shape)
    union = np.zeros(X.shape, dtype=bool)
    for i, L in enumerate(layers):
        d = L.sdf(X, Y)
        inside = d < 0
        t = np.clip(-d / max(L.bevel, 1e-3), 0, 1)
        h = L.z0 + L.height * np.sqrt(1 - (1 - t) ** 2)
        if L.dome_y and L.box is not None:
            y0, y1 = L.box[1], L.box[3]
            u = np.clip((Y - (y0 + y1) / 2) / ((y1 - y0) / 2), -1, 1)
            h = h + L.dome_y * (1 - u ** 2) * t
        if L.dome_r and L.center is not None:
            cx, cy, rr = L.center
            u = np.clip(np.hypot(X - cx, Y - cy) / rr, 0, 1)
            h = h + L.dome_r * (1 - u ** 2) * t
        win = inside & (h >= Z)
        Z = np.where(win, h, Z)
        top = np.where(win, i, top)
        if L.box is not None:
            tval = np.where(win, np.clip((Y - L.box[1]) / max(L.box[3] - L.box[1], 1e-3), 0, 1), tval)
        union |= inside
    Zs = np.where(union, Z, 0.0) * K          # (heights in internal pixels, as the slopes are)
    gy, gx = np.gradient(ndimage.gaussian_filter(Zs, 0.6 * SS))
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    ndl = n @ LIGHT
    flat_ndl = LIGHT[2]
    s = np.clip((ndl - flat_ndl) * 2.4, -1, 1)
    col = np.zeros(X.shape + (3,))
    for i, L in enumerate(layers):
        m = top == i
        if not m.any():
            continue
        if L.col == 'chrome':
            R = 2 * n[..., 2:3] * n - np.array([0, 0, 1.0])      # the view's reflection
            t = -R[..., 1] * 1.6 + (tval - 0.5) * 0.9               # (up = sky; the painted horizon moves down the face)
            sky, hor, flo = s2l(_h('milk')), s2l(_h('chrome_dk')), mix(s2l(_h('chrome')), s2l(_h('lilac')), 0.3)
            T = t[..., None]
            c_sky = mix(s2l(_h('chrome_lt')), sky, np.clip((T - 0.05) * 2, 0, 1))
            c_hor = mix(hor, s2l(_h('chrome')), np.clip((T + 0.12) / 0.17, 0, 1))
            c_flo = mix(s2l(_h('chrome')), flo, np.clip(-T - 0.12, 0, 0.6) / 0.6)
            c = np.where(T > 0.05, c_sky, np.where(T > -0.12, c_hor, c_flo))
            c = mix(c, c * 1.12, np.clip(s, 0, 1)[..., None])
        else:
            l, b, dk = trio(L.col)
            ss = s if not L.flat else s * 0.5
            g = (0.5 - tval) * L.grad      # (a face is a touch lighter at its top)
            if L.radial and L.box is not None:      # (or in its middle)
                bx0, by0, bx1, by1 = L.box
                u = np.hypot((X - (bx0 + bx1) / 2) / ((bx1 - bx0) / 2), (Y - (by0 + by1) / 2 - (by1 - by0) * 0.12) / ((by1 - by0) / 2))
                g = g + L.radial * (0.55 - np.clip(u, 0, 1.2))
            ss = np.clip(ss + g, -1, 1)
            c = np.where((ss > 0)[..., None], mix(b, l, ss[..., None]), mix(b, dk, -ss[..., None]))
        if L.gloss:
            spec = np.clip(n @ HALF, 0, 1) ** 60 * 1.3 + np.clip(n @ HALF, 0, 1) ** 8 * 0.18
            c = c + (L.gloss * spec)[..., None] * s2l(_h('milk'))
        col = np.where(m[..., None], c, col)
    # occlusion in the creases (where a layer meets a higher one), lilac
    if cavity:
        blur = ndimage.gaussian_filter(Zs, 1.6 * K)
        occ = np.clip((blur - Zs) / (K * 1.4), 0, 1) * cavity
        aoable = np.zeros(X.shape, dtype=bool)
        for i, L in enumerate(layers):
            if L.ao:
                aoable |= top == i
        occ = occ * aoable
        col = mix(col, col * s2l(_h('lilac')) * 1.05, occ[..., None])
    a = union.astype(np.float64)
    # the ink outline round the whole part (its colour from the edge's, darkened towards the lilac ink)
    if outline:
        dist = ndimage.distance_transform_edt(~union) / K
        oa = np.clip(outline + 0.5 / SS - dist, 0, 1) * (~union)
        edge = col[tuple(ndimage.distance_transform_edt(~union, return_distances=False, return_indices=True))]
        mx = edge.max(-1, keepdims=True)
        hue = np.where(mx > 1e-4, edge / np.maximum(mx, 1e-4), 1.0)
        inkc = s2l(l2s(hue) * 0.3 * 0.32 + _h('lilac_ink') * 0.62) if ink is None else s2l(_h(ink))
        col = np.where(union[..., None], col, inkc)
        a = np.maximum(a, oa)
    prem = col * a[..., None]
    # the drop shadow (lilac ink), under everything
    if shadow:
        dx, dy, blur_px, op = shadow
        sh = ndimage.shift(a, (dy * K, dx * K), order=1, mode='constant')
        sh = ndimage.gaussian_filter(sh, blur_px * K / 2) * op
        sc = s2l(_h('lilac_ink'))
        prem = prem + sc * (sh * (1 - a))[..., None]
        a = a + sh * (1 - a)
    # down to OUT_X per CSS px (box filter of the supersamples, in premultiplied linear light)
    oy, ox = ny // SS, nx // SS
    prem = prem[:oy * SS, :ox * SS].reshape(oy, SS, ox, SS, 3).mean((1, 3))
    a = a[:oy * SS, :ox * SS].reshape(oy, SS, ox, SS).mean((1, 3))
    rgb = np.where(a[..., None] > 1e-6, prem / np.maximum(a, 1e-6)[..., None], 0)
    srgb = l2s(rgb)
    if (a > 0).any():
        _, (iy, ix) = ndimage.distance_transform_edt(a <= 1e-3, return_indices=True)
        srgb = np.where(a[..., None] > 1e-3, srgb, srgb[iy, ix])
    out = np.concatenate([srgb, a[..., None]], -1)
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


# ---------------------------------------------------------------- the parts
PARTS = {}
def part(name, W, H, pad, slices, sizes=None, **kw):
    """register a part: the element's box W x H (CSS px), the room round it (t r b l), the slices measured from the
    box's edges inwards (t r b l, CSS px: what must not stretch; they leave a middle to stretch, or are exactly half of
    a round part, which then lists the `sizes` (px) the CSS draws it at); kw: the layers' maker and render options"""
    def deco(fn):
        PARTS[name] = dict(W=W, H=H, pad=pad, slices=slices, fn=fn, kw=kw, sizes=sizes)
        return fn
    return deco


def enamel(W, H, r, col, rim='chrome', rim_w=1.6, gloss=0.5, lip=0.0, lip_col=None, dome=0.0, grad=0.25, bevel=None):
    """a body of enamel or vinyl in col, a chrome (or coloured) rim round it, an optional lip under it (a button's
    side, seen from above and in front) and a dome across it"""
    out = []
    if lip:
        out.append(Layer(lambda X, Y: rrect(X, Y, 0, lip, W, H, r), 0, 2.0, 2.0, lip_col or col, gloss * 0.6, grad=0, box=(0, lip, W, H)))
    if rim:
        out.append(Layer(lambda X, Y: rrect(X, Y, 0, 0, W, H - lip, r), 0.5, 1.4, 3.0, rim, 0.8, box=(0, 0, W, H - lip)))
    b = rim_w if rim else 0
    out.append(Layer(lambda X, Y: rrect(X, Y, b, b, W - b, H - lip - b, max(1.0, r - b)), 1.0 if rim else 0.5,
                     bevel if bevel is not None else max(1.6, min(4.0, (H - lip) / 5)), 2.6, col, gloss, dome_y=dome,
                     grad=grad, box=(b, b, W - b, H - lip - b)))
    return out


# the windows' frame: a cherry band, a chrome trim, a recessed cream field (the room sheet uses it with no bottom edge)
@part('panel', 96, 96, (3, 5, 10, 5), (30, 30, 30, 30), shadow=(0, 5, 9, 0.5), outline=1.8)
def _(W, H):
    r = 24
    return [Layer(lambda X, Y: np.maximum(rrect(X, Y, 0, 0, W, H, r), -rrect(X, Y, 8.2, 8.2, W - 8.2, H - 8.2, r - 8)), 0, 2.4, 3.2, 'cherry', 0.55, box=(0, 0, W, H), grad=0.2),
            Layer(lambda X, Y: np.maximum(rrect(X, Y, 5.4, 5.4, W - 5.4, H - 5.4, r - 5), -rrect(X, Y, 8.2, 8.2, W - 8.2, H - 8.2, r - 8)),
                  3.0, 1.2, 1.4, 'chrome', 0.9, box=(5.4, 5.4, W - 5.4, H - 5.4)),
            Layer(lambda X, Y: rrect(X, Y, 8.2, 8.2, W - 8.2, H - 8.2, r - 8), 1.2, 1.0, 0.6, 'cream', 0.0, grad=0.0, flat=True)]


# the title plate over a window or the room sheet: cherry enamel, a chrome rim, a chrome rivet at each end
@part('title', 64, 42, (2, 4, 7, 4), (14, 24, 18, 24), shadow=(0, 3.5, 4.5, 0.48), outline=1.8)
def _(W, H):
    r = 15
    L = enamel(W, H, r, 'cherry', rim='chrome', rim_w=2.2, gloss=0.7, dome=3.0, grad=0.3)
    for cx in (11.5, W - 11.5):
        L.append(Layer(lambda X, Y, cx=cx: disc(X, Y, cx, H / 2, 2.6), 3.2, 1.6, 1.8, 'chrome', 1.0, dome_r=0.8, center=(cx, H / 2, 2.6)))
    return L


# the plates over the scene (the top bar, the room labels, the quest bar): cream enamel, chrome rim, an ink edge
@part('plate', 48, 40, (2, 3, 6, 3), (14, 14, 14, 14), shadow=(0, 3, 3.5, 0.5), outline=1.7)
def _(W, H):
    return enamel(W, H, 12, 'cream_lt', rim='chrome', rim_w=1.8, gloss=0.45, dome=1.2, grad=0.35)

# the event banner, flush with the screen's left edge: square on the left, round on the right, in each event's colour
for _c in ('cream_lt', 'cherry', 'mustard', 'mint', 'wood', 'chrome'):
    def _mk(col=_c):
        @part(f'banner-{col.replace("_lt", "")}', 60, 54, (2, 3, 7, 0), (16, 18, 16, 6), shadow=(0, 3, 4, 0.5), outline=1.7)
        def _(W, H):
            r = (0.01, 16, 16, 0.01)
            out = [Layer(lambda X, Y: rrect(X, Y, -8, 0, W, H, r), 0.5, 1.4, 3.0, 'chrome', 0.8, box=(0, 0, W, H))]
            out.append(Layer(lambda X, Y: rrect(X, Y, -8, 2, W - 2, H - 2, (0.01, 14, 14, 0.01)), 1.0, 2.6, 2.6, col if col != 'chrome' else 'stone', 0.5, grad=0.35, box=(0, 2, W - 2, H - 2), dome_y=1.5))
            return out
    _mk()

# toy buttons: a face on a thick lip, the face the element's box and the lip under it (as today's buttons' lip, a shadow
# under the box: text centres on the face, the layout is today's), normal and pressed (the lip 2 px thinner: the CSS
# moves the pressed button down 2 px, so the face sinks and the lip's bottom stays), in four colours and the disabled grey
BTN = {'cherry': 'cherry_dk', 'mustard': None, 'mint': 'mint_dk', 'cream': 'cream_dk', 'grey': None}
for _c, _lip in BTN.items():
    for _pressed in (0, 1):
        def _mk(col=_c, lipc=_lip, pressed=_pressed):
            name = f'btn-{col}' + ('-on' if pressed else '')
            @part(name, 60, 42, (2, 3, 8.5, 3), (15, 15, 15, 15), shadow=(0, 2.2, 2.6, 0.4), outline=1.6)
            def _(W, H):
                lip = 4.0 - 2 * pressed
                body = {'grey': 'cream_dk'}.get(col, 'cream_lt' if col == 'cream' else col)
                lc = lipc or {'mustard': 'wood', 'grey': 'stone'}[col]
                L = [Layer(lambda X, Y: rrect(X, Y, 0, 3, W, H + lip, 13), 0, 2.0, 2.0, lc, 0.3, box=(0, 3, W, H + lip)),
                     Layer(lambda X, Y: rrect(X, Y, 0, 0, W, H, 13), 0.4, 3.2, 3.0, body,
                           0.25 if col == 'grey' else 0.75, dome_y=2.6, grad=0.35, box=(0, 0, W, H))]
                return L
        _mk()

# the close button: a cherry disc on a lip with a cream X
for _pressed in (0, 1):
    def _mk(pressed=_pressed):
        @part('close' + ('-on' if pressed else ''), 44, 44, (2, 3, 4, 3), (22, 22, 22, 22), sizes=(44,), shadow=(0, 2.4, 3, 0.45), outline=1.7)
        def _(W, H):
            cy = W / 2 - 1.6 + (1.6 if pressed else 0)
            L = [Layer(lambda X, Y: disc(X, Y, W / 2, W / 2 + 1.6, W / 2 - 1.6), 0, 2.4, 2.0, 'cherry_dk', 0.3),
                 Layer(lambda X, Y: disc(X, Y, W / 2, cy, W / 2 - 2.2), 0.5, 3.0, 3.0, 'cherry', 0.8, dome_r=3.5, center=(W / 2, cy, W / 2 - 2.2), box=(0, cy - W / 2, W, cy + W / 2), grad=0.3),
                 Layer(lambda X, Y: cross(X, Y, W / 2, cy, 7.0, 2.6), 7.2, 1.6, 1.8, 'cream_lt', 0.6, ao=False)]
            return L
    _mk()

# list rows (raised tiles on a window's cream field): a lighter face on a cream_dk edge; variants with a coloured rim
for _rim in ('plain', 'mint', 'mustard', 'cherry', 'chrome'):
    def _mk(rim=_rim):
        @part('row' + ('' if rim == 'plain' else '-' + rim), 48, 48, (1, 2, 6.5, 2), (15, 15, 15, 15), shadow=(0, 1.6, 2.2, 0.28), outline=1.1)
        def _(W, H):
            L = [Layer(lambda X, Y: rrect(X, Y, 0, 2.6, W, H + 2.6, 14), 0, 1.8, 1.8, 'cream_dk', 0.2, box=(0, 2.6, W, H + 2.6))]
            if rim != 'plain':
                L.append(Layer(lambda X, Y: rrect(X, Y, 0, 0, W, H, 14), 0.4, 1.4, 2.4, {'chrome': 'chrome'}.get(rim, rim), 0.6, box=(0, 0, W, H)))
            b = 2.2 if rim != 'plain' else 0
            L.append(Layer(lambda X, Y: rrect(X, Y, b, b, W - b, H - b, 14 - b), 0.8, 2.0, 2.2, 'cream_lt', 0.3, grad=0.3, box=(b, b, W - b, H - b)))
            return L
    _mk()

# recessed parts: the icon well in a row, an inset field (notes, the chart, the progress box), a bar's track
def recess(W, H, r, rim, floor, inner=(1.8, 2.4, 1.2, 1.2), depth=2.4, wall=2.6):
    t, rr, b, l = inner
    fl = lambda X, Y: rrect(X, Y, l, t, W - rr, H - b, max(0.5, r - 1.4))
    return [Layer(lambda X, Y: np.maximum(rrect(X, Y, 0, 0, W, H, r), -fl(X, Y)), 0, 0.8, depth, rim, 0.3, box=(0, 0, W, H), ao=False),
            Layer(fl, -wall, wall, wall, floor, 0.0, box=(l, t, W - rr, H - b), grad=0.7, flat=True)]

@part('well', 48, 48, (0, 0, 1, 0), (14, 14, 14, 14), shadow=None, outline=0, cavity=0.5)
def _(W, H):
    return recess(W, H, 12, 'cream_lt', 'sand', inner=(2.4, 1.6, 1.4, 2.0))

@part('inset', 48, 48, (0, 0, 1, 0), (14, 14, 14, 14), shadow=None, outline=0, cavity=0.5)
def _(W, H):
    return recess(W, H, 13, 'cream', 'sand', inner=(2.6, 1.4, 1.2, 1.8))

@part('track', 40, 14, (0, 0, 1, 0), (6, 7, 6, 7), shadow=None, outline=0, cavity=0.4)
def _(W, H):
    return recess(W, H, H / 2, 'cream_dk', 'stone', inner=(1.8, 1.0, 0.8, 1.2), depth=2.0, wall=1.8)

# the over-scene track (the quest bar's, the event banner's): ink, recessed
@part('track-ink', 40, 12, (0, 0, 1, 0), (5, 6, 5, 6), shadow=None, outline=0, cavity=0.4)
def _(W, H):
    return recess(W, H, H / 2, 'ink', 'ink', inner=(1.6, 0.8, 0.6, 1.0), depth=2.0, wall=1.6)

# a bar's fill: glossy vinyl
for _c in ('mint', 'mustard', 'cherry', 'chrome', 'plum'):
    def _mk(col=_c):
        @part(f'fill-{col}', 40, 14, (0, 0, 0, 0), (6, 7, 6, 7), shadow=None, outline=0, cavity=0.0)
        def _(W, H):
            return [Layer(lambda X, Y: rrect(X, Y, 0, 0, W, H, H / 2), 0, 2.4, 2.4, col, 0.9, dome_y=2.4, grad=0.4, box=(0, 0, W, H))]
    _mk()

# pills: counts, badges, tags, prices and gifts, toasts; an ink edge (they sit on cream and over the scene)
for _c in ('cherry', 'mint', 'mustard', 'cream', 'chrome', 'plum', 'ink'):
    def _mk(col=_c):
        @part(f'pill-{col}', 40, 20.4, (1, 2, 5.1, 2), (9, 10, 9, 10), shadow=(0, 1.8, 2.2, 0.42), outline=1.4)
        def _(W, H):
            body = {'cream': 'cream_lt', 'chrome': 'chrome', 'ink': 'ink'}.get(col, col)
            L = [Layer(lambda X, Y: rrect(X, Y, 0, 1.6, W, H + 1.6, H / 2), 0, 1.4, 1.6, {'cherry': 'cherry_dk', 'mint': 'mint_dk', 'cream': 'cream_dk', 'chrome': 'chrome', 'ink': 'ink'}.get(col, col), 0.2, box=(0, 1.6, W, H + 1.6)),
                 Layer(lambda X, Y: rrect(X, Y, 0, 0, W, H, H / 2), 0.3, 2.6, 2.6, body if col != 'chrome' else 'chrome', 0.8, dome_y=1.8, grad=0.3, box=(0, 0, W, H))]
            return L
    _mk()

# toasts: a wider, rounder pill with a chrome rim
for _c in ('cream', 'mint', 'cherry', 'mustard'):
    def _mk(col=_c):
        @part(f'toast-{col}', 56, 40, (2, 3, 6, 3), (17, 18, 17, 18), shadow=(0, 3, 4, 0.5), outline=1.7)
        def _(W, H):
            return enamel(W, H, 17, 'cream_lt' if col == 'cream' else col, rim='chrome', rim_w=1.8, gloss=0.6, dome=2.5, grad=0.3)
    _mk()

# discs: the level / room number (cherry; the ruin's mustard), the notification dot
for _c in ('cherry', 'mustard', 'mint'):
    def _mk(col=_c):
        @part(f'disc-{col}', 48, 48, (2, 3, 5, 3), (24, 24, 24, 24), sizes=(30, 32, 46, 56, 64), shadow=(0, 2.4, 3, 0.48), outline=1.8)
        def _(W, H):
            c = W / 2
            return [Layer(lambda X, Y: disc(X, Y, c, c, c), 0, 1.6, 3.0, 'chrome', 0.9, box=(0, 0, W, H)),
                    Layer(lambda X, Y: disc(X, Y, c, c, c - 3.4), 1.6, 3.4, 3.0, col, 0.8, dome_r=4.0, center=(c, c, c - 3.4), box=(3.4, 3.4, W - 3.4, H - 3.4), grad=0.3)]
    _mk()

@part('dot', 16, 16, (1, 1.5, 2.5, 1.5), (8, 8, 8, 8), sizes=(14,), shadow=(0, 1.4, 1.6, 0.4), outline=1.3)
def _(W, H):
    return [Layer(lambda X, Y: disc(X, Y, 8, 8, 8), 0, 3.0, 3.0, 'mustard', 0.9, dome_r=2.0, center=(8, 8, 8), box=(0, 0, W, H), grad=0.3)]

# bubbles over people: a cream disc with a chrome rim (an order, a dish cooking), mint (the bill), cherry (angry)
for _c in ('cream', 'mint', 'cherry'):
    def _mk(col=_c):
        @part('bubble' + ('' if col == 'cream' else '-' + col), 40, 40, (1.5, 2.5, 4.5, 2.5), (20, 20, 20, 20), sizes=(26, 30, 34), shadow=(0, 2.4, 2.8, 0.45), outline=1.6)
        def _(W, H):
            c = W / 2
            return [Layer(lambda X, Y: disc(X, Y, c, c, c), 0, 1.4, 2.6, 'chrome', 0.9, box=(0, 0, W, H)),
                    Layer(lambda X, Y: disc(X, Y, c, c, c - 2.4), 1.2, 3.0, 2.0, 'cream_lt' if col == 'cream' else col, 0.6, dome_r=2.5, center=(c, c, c - 2.4), box=(2.4, 2.4, W - 2.4, H - 2.4), grad=0.25)]
    _mk()

# portrait frames: a field behind the cut-out bust in a chrome ring (square-ish and round), in mint (ours), cherry
# (Gristle Burger's), mustard (Rita's gift, the guests of note)
for _shape in ('sq', 'round'):
    for _c in ('mint', 'cherry', 'mustard', 'cream'):
        def _mk(shape=_shape, col=_c):
            @part(f'ava-{shape}-{col}', 60, 60, (1.5, 2.5, 4.5, 2.5), (20, 20, 20, 20) if shape == 'sq' else (30, 30, 30, 30),
                  sizes=None if shape == 'sq' else (26, 30, 40, 46, 52, 58, 72), shadow=(0, 2.6, 3.2, 0.45), outline=1.7)
            def _(W, H):
                r = 16 if shape == 'sq' else W / 2
                sdf = (lambda X, Y, k=0: rrect(X, Y, k, k, W - k, H - k, max(1, r - k)))
                return [Layer(lambda X, Y: np.maximum(sdf(X, Y), -sdf(X, Y, 3.0)), 0, 1.4, 3.0, 'chrome', 0.9, box=(0, 0, W, H)),
                        Layer(lambda X, Y: sdf(X, Y, 3.0), 0.0, 2.2, 0.8, col, 0.15, box=(3, 3, W - 3, H - 3), grad=0.2, flat=True, radial=1.3)]
        _mk()

# a picture's frame (the story pictures, the room's snapshot, a mini game's stage): a chrome ring, nothing inside
@part('frame', 60, 60, (1.5, 2.5, 4.5, 2.5), (18, 18, 18, 18), shadow=(0, 2.6, 3.2, 0.42), outline=1.7)
def _(W, H):
    return [Layer(lambda X, Y: np.maximum(rrect(X, Y, 0, 0, W, H, 16), -rrect(X, Y, 3.6, 3.6, W - 3.6, H - 3.6, 13)), 0, 1.6, 3.0, 'chrome', 0.9, box=(0, 0, W, H))]

# the mailbox's tabs: on (cherry) and off (cream_dk), round on top
for _c in ('cherry', 'cream'):
    def _mk(col=_c):
        @part(f'tab-{col}', 60, 40, (2, 2, 0, 2), (14, 16, 6, 16), shadow=(0, 0, 2.5, 0.3), outline=1.5)
        def _(W, H):
            r = (13, 13, 0.01, 0.01)
            return [Layer(lambda X, Y: rrect(X, Y, 0, 0, W, H + 4, r), 0, 1.4, 2.4, 'chrome' if col == 'cherry' else 'cream_dk', 0.7, box=(0, 0, W, H)),
                    Layer(lambda X, Y: rrect(X, Y, 1.8, 1.8, W - 1.8, H + 4, (11.4, 11.4, 0.01, 0.01)), 0.6, 2.6, 2.4, col if col == 'cherry' else 'cream', 0.6, dome_y=1.5, grad=0.35, box=(1.8, 1.8, W - 1.8, H))]
    _mk()

# the bar along the bottom: cream enamel, a cherry band along its top under a chrome trim (it runs off the screen's bottom)
@part('navbar', 48, 48, (5, 0, 0, 0), (14, 4, 4, 4), shadow=(0, -2.5, 4, 0.42), outline=1.6)
def _(W, H):
    return [Layer(lambda X, Y: rrect(X, Y, -20, 0, W + 20, 7.0, 0.01), 0, 1.2, 3.0, 'cherry', 0.6, box=(0, 0, W, 6)),
            Layer(lambda X, Y: rrect(X, Y, -20, 5.0, W + 20, 7.4, 0.01), 2.2, 0.8, 1.2, 'chrome', 0.9, box=(0, 5, W, 7.4)),
            Layer(lambda X, Y: rrect(X, Y, -20, 7.0, W + 20, H + 20, 0.01), 0.6, 1.2, 1.4, 'cream_lt', 0.2, box=(0, 7.4, W, H), grad=0.3)]

# a thin chrome rule (section headings)
@part('rule', 24, 4, (0, 0, 1, 0), (1, 2, 1, 2), shadow=None, outline=0, cavity=0.0)
def _(W, H):
    return [Layer(lambda X, Y: rrect(X, Y, 0, 0.6, W, H - 0.4, 1.5), 0, 1.0, 1.4, 'chrome', 0.9, box=(0, 0, W, H))]

# a screen (the ad stand-in): an ink face in a chrome bezel
@part('screen', 60, 60, (1, 2, 4, 2), (18, 18, 18, 18), shadow=(0, 2.4, 3, 0.4), outline=1.6)
def _(W, H):
    return [Layer(lambda X, Y: np.maximum(rrect(X, Y, 0, 0, W, H, 16), -rrect(X, Y, 4, 4, W - 4, H - 4, 12)), 0, 1.6, 3.0, 'chrome', 0.9, box=(0, 0, W, H)),
            Layer(lambda X, Y: rrect(X, Y, 4, 4, W - 4, H - 4, 12), 0.0, 2.4, 0.6, 'ink', 0.4, box=(4, 4, W - 4, H - 4), grad=0.6, flat=True)]


def build(name):
    P = PARTS[name]
    W, H = P['W'], P['H']
    layers = P['fn'](W, H)
    kw = dict(P['kw'])
    return render_part(W, H, layers, P['pad'], **kw)


def css_value(name, scale=1.0, fill=False):
    P = PARTS[name]
    pt, pr, pb, pl = P['pad']
    st, sr, sb, sl = P['slices']
    # slices in image pixels from the picture's edges (the pad plus the part's own), widths in CSS px, the outset the pad
    sl_px = [int(round((pt + st) * OUT_X)), int(round((pr + sr) * OUT_X)), int(round((pb + sb) * OUT_X)), int(round((pl + sl) * OUT_X))]
    wd = [(pt + st) * scale, (pr + sr) * scale, (pb + sb) * scale, (pl + sl) * scale]
    os_ = [pt * scale, pr * scale, pb * scale, pl * scale]
    f = lambda v: ('%.2f' % v).rstrip('0').rstrip('.') + 'px' if v else '0'
    if P['sizes']:   # (a round part: drawn whole, as the middle of a nine-slice with no edges (four quarters meeting in
        # the middle leave hairline seams once the browser rounds them to device pixels), over the box and its outset;
        # `fill`: in a box of any size, its room for the shadow inside the box)
        return f'url("../assets/toyui/skin/{name}.webp") 0 fill / 0 / {"0" if fill else " ".join(f(v) for v in os_)} stretch'
    return (f'url("../assets/toyui/skin/{name}.webp") {" ".join(map(str, sl_px))} fill / {" ".join(f(v) for v in wd)} / '
            f'{" ".join(f(v) for v in os_)} stretch')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--sheet', default='')
    args = ap.parse_args()
    only = [s for s in args.only.split(',') if s]
    os.makedirs(OUT, exist_ok=True)
    made = {}
    for name in PARTS:
        if only and name not in only:
            continue
        im = build(name)
        f = os.path.join(OUT, name + '.webp')
        im.save(f, quality=92, alpha_quality=100, method=6, exact=True)     # (lossy colour, exact alpha: the edges stay put)
        made[name] = os.path.getsize(f)
        print('wrote', name, im.size, made[name])
    lines = ['/* Generated by tools/toyui/skin.py: the toy skin\'s parts as border-images (the picture, its slices, their widths',
             '   in CSS px, how far it reaches out of the box for its outline and shadow), at full, three-quarter and half',
             '   size. Loaded only under ?look=toy (js/idle4/toyui.js), with css/idle4-toy.css, which uses them. */',
             ':root.toyui {']
    for name, P in PARTS.items():
        if P['sizes']:       # (a round part: one for each size it is drawn at, and one that fills any box)
            for z in P['sizes']:
                lines.append(f'  --tk-{name}-{z}: {css_value(name, z / P["W"])};')
            lines.append(f'  --tk-{name}: {css_value(name, 1.0, fill=True)};')
            continue
        st, sr, sb, sl = P['slices']
        assert P['W'] - sl - sr >= 2 and P['H'] - st - sb >= 2, f'{name}: no middle to stretch'
        for suf, sc in (('', 1.0), ('-s', 0.75), ('-xs', 0.5)):
            lines.append(f'  --tk-{name}{suf}: {css_value(name, sc)};')
    lines.append('}')
    with open(CSS, 'w') as fh:
        fh.write('\n'.join(lines) + '\n')
    if args.sheet:
        sheet(args.sheet)


def sheet(path):
    """every part on cream and over a mid-tone, at its size (x1 of the 3x picture shown at 2x)"""
    from PIL import ImageDraw
    names = list(PARTS)
    cols, cw, ch = 6, 210, 170
    rows = (len(names) + cols - 1) // cols
    out = Image.new('RGB', (cols * cw, rows * ch), (90, 96, 104))
    d = ImageDraw.Draw(out)
    for i, n in enumerate(names):
        im = Image.open(os.path.join(OUT, n + '.webp')).convert('RGBA')
        x, y = (i % cols) * cw, (i // cols) * ch
        bg = (251, 243, 226) if (i // cols) % 2 == 0 else (156, 143, 134)
        cell = Image.new('RGBA', (cw - 6, ch - 6), bg + (255,))
        s = min((cw - 20) / im.width, (ch - 34) / im.height, 1.0)
        im2 = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
        cell.alpha_composite(im2, (8, 8))
        out.paste(cell.convert('RGB'), (x + 3, y + 3))
        d.text((x + 8, y + ch - 22), n, fill=(30, 30, 30))
    out.save(path)


if __name__ == '__main__':
    main()
