// Shared library of the toy-diner surface shaders (tools/toylook/bake.mjs). GLSL ES 3.00.
// Positions are metres on the floor: p.x runs along world +x, p.y along world -z (the texture's v; v = 0 is the
// room's front edge). One repeat is uR metres. Everything here is periodic over uR, so a surface built from it tiles
// seamlessly as long as its own sizes divide uR. Hashes are integer (pcg), so a bake is the same on every machine.

// ---------------------------------------------------------------- colour (the palette of the design doc, rule 1)
vec3 lin(vec3 s) { return mix(s / 12.92, pow((s + 0.055) / 1.055, vec3(2.4)), step(0.04045, s)); }
vec3 hex(int c) { return lin(vec3((c >> 16) & 255, (c >> 8) & 255, c & 255) / 255.0); }
vec3 toSrgb(vec3 l) { l = clamp(l, 0.0, 1.0); return mix(l * 12.92, 1.055 * pow(l, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, l)); }
#define CHERRY_L hex(0xe0524a)
#define CHERRY hex(0xc8312f)
#define CHERRY_D hex(0x8f1f24)
#define CREAM_L hex(0xfbf3e2)
#define CREAM hex(0xf3e6cf)
#define CREAM_D hex(0xd9c6a5)
#define MINT_L hex(0x8fd3c3)
#define MINT hex(0x5fb7a6)
#define MINT_D hex(0x3d8a7c)
#define WOOD_L hex(0xd18a52)
#define WOOD hex(0xb5693a)
#define WOOD_D hex(0x7d4526)
#define CHROME_L hex(0xe3e8ee)
#define CHROME hex(0xb9c0c8)
#define CHROME_D hex(0x7c8490)
#define INK_L hex(0x4a4856)
#define INK hex(0x2b2a33)
#define MILK hex(0xfbf6ea)
#define STONE hex(0xa39c94)
#define MUSTARD hex(0xf0b93a)
#define LEAF hex(0x5d9f4a)
float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
vec3 sat(vec3 c, float k) { return max(mix(vec3(luma(c)), c, k), 0.0); }

// ---------------------------------------------------------------- hashing (cells are wrapped first: always >= 0)
int wrapi(int a, int n) { return a - n * int(floor(float(a) / float(n))); }
ivec2 wrap2(ivec2 a, ivec2 n) { return ivec2(wrapi(a.x, n.x), wrapi(a.y, n.y)); }
uint pcg(uint v) { uint s = v * 747796405u + 2891336453u; uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
uint hash(ivec2 c, int salt) { return pcg(uint(c.x) ^ pcg(uint(c.y) ^ pcg(uint(salt) + 0x9e3779b9u))); }
float rnd(ivec2 c, int salt) { return float(hash(c, salt) >> 8) / 16777216.0; }
vec4 rnd4(ivec2 c, int salt) {
  uint a = hash(c, salt), b = pcg(a), d = pcg(b), e = pcg(d);
  return vec4(float(a >> 8), float(b >> 8), float(d >> 8), float(e >> 8)) / 16777216.0;
}
ivec2 cells(vec2 size) { return max(ivec2(round(uR / size)), ivec2(1)); } // how many `size` cells one repeat holds

// ---------------------------------------------------------------- noise
// periodic gradient noise, about -0.7..0.7; p in lattice cells, the lattice repeats every n cells
float gnoise(vec2 p, ivec2 n, int salt) {
  vec2 i = floor(p), f = p - i; ivec2 c = ivec2(i);
  vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  float a00 = 6.2831853 * rnd(wrap2(c, n), salt), a10 = 6.2831853 * rnd(wrap2(c + ivec2(1, 0), n), salt);
  float a01 = 6.2831853 * rnd(wrap2(c + ivec2(0, 1), n), salt), a11 = 6.2831853 * rnd(wrap2(c + ivec2(1, 1), n), salt);
  float v00 = dot(vec2(cos(a00), sin(a00)), f), v10 = dot(vec2(cos(a10), sin(a10)), f - vec2(1, 0));
  float v01 = dot(vec2(cos(a01), sin(a01)), f - vec2(0, 1)), v11 = dot(vec2(cos(a11), sin(a11)), f - vec2(1, 1));
  return mix(mix(v00, v10, u.x), mix(v01, v11, u.x), u.y);
}
// fractal sum, about -0.5..0.5: p in metres, f the base frequency per metre on each axis (stretched noise for wood
// grain); f * uR is rounded to whole cycles so the sum tiles
float fbm(vec2 p, vec2 f, int oct, int salt) {
  float s = 0.0, a = 1.0, t = 0.0;
  for (int k = 0; k < oct; k++) {
    ivec2 n = max(ivec2(round(f * uR)), ivec2(1)); vec2 fq = vec2(n) / uR;
    s += a * gnoise(p * fq, n, salt + 31 * k); t += a; a *= 0.5; f *= 2.0;
  }
  return s / t;
}
float fbm(vec2 p, float f, int oct, int salt) { return fbm(p, vec2(f), oct, salt); }

// ---------------------------------------------------------------- layouts
// a tile of a grid: id (wrapped), centre (metres), position from the centre, d = signed distance into the tile from
// its rounded edge (> 0 on the tile, < 0 in the joint), size
struct Tile { ivec2 id; vec2 c; vec2 lp; float d; vec2 size; };
float roundBox(vec2 lp, vec2 half_, float r) { vec2 q = abs(lp) - half_ + r; return -(length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r); }
// a regular grid of size tiles, `joint` metres between them, corners rounded by r; rows shifted by `shift` of a tile
// each (a running bond: 0.5)
Tile grid(vec2 p, vec2 size, float joint, float r, float shift) {
  Tile t; t.size = size;
  float row = floor(p.y / size.y);
  vec2 q = vec2(floor((p.x - row * shift * size.x) / size.x), row);
  t.id = wrap2(ivec2(q), cells(size));
  t.c = vec2((q.x + 0.5 + row * shift) * size.x, (q.y + 0.5) * size.y);
  t.lp = p - t.c;
  t.d = roundBox(t.lp, size * 0.5 - joint * 0.5, r);
  return t;
}
Tile grid(vec2 p, vec2 size, float joint, float r) { return grid(p, size, joint, r, 0.0); }
// boards along x in rows `w` wide; each row is cut into a random count of equal boards (from 1 to maxCut, so the
// repeat stays whole) at a random offset. lp.x runs along the board; size.x is its length
Tile boards(vec2 p, float w, int maxCut, float joint, float r, int salt) {
  Tile t;
  float row = floor(p.y / w);
  ivec2 rid = wrap2(ivec2(0, int(row)), cells(vec2(uR.x, w)));
  vec4 h = rnd4(rid, salt);
  float n = 1.0 + floor(h.x * float(maxCut) * 0.999), len = uR.x / n, off = h.y * len;
  float k = floor((p.x - off) / len);
  t.size = vec2(len, w);
  t.id = ivec2(wrapi(int(k), int(n)), rid.y);
  t.c = vec2((k + 0.5) * len + off, (row + 0.5) * w);
  t.lp = p - t.c;
  t.d = roundBox(t.lp, t.size * 0.5 - joint * 0.5, r);
  return t;
}

// ---------------------------------------------------------------- terrazzo chips
// a scatter of chips: one chip per cell (about cs metres, fitted to the repeat) with probability dens, anywhere in its
// cell (the 3 × 3 cells around are searched, so no lattice shows), radius r0..r1 (small ones more likely; r1 at most
// about cs), a soft irregular outline, stretched (by up to `stretch`: 0 round pebbles, 0.5 elongated ones) and turned.
// x: coverage 0..1, y and z: random numbers for its colour and shade (of the chip on top where two overlap)
vec3 chips(vec2 p, float cs, float dens, float r0, float r1, int salt, float stretch) {
  ivec2 n = cells(vec2(cs)); vec2 s = uR / vec2(n);
  vec2 q0 = floor(p / s);
  vec3 best = vec3(0.0);
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 q = q0 + vec2(i, j); ivec2 id = wrap2(ivec2(q), n);
    vec4 h = rnd4(id, salt);
    if (h.x > dens) continue;
    vec4 g = rnd4(id, salt + 7);
    float r = mix(r0, r1, h.y * h.y);
    vec2 c = (q + h.zw) * s;
    float ang = 6.2831853 * g.x, ca = cos(ang), sa = sin(ang);
    vec2 d = mat2(ca, sa, -sa, ca) * (p - c); d.x *= 1.0 - stretch * 0.5 + stretch * g.y; // (an elongated pebble)
    float a = atan(d.y, d.x), irr = min(1.0, stretch * 2.0 + 0.25);
    float rr = r * (1.0 + irr * (0.16 * cos(3.0 * a + 6.28 * g.z) + 0.08 * cos(5.0 * a + 6.28 * g.w)));
    float cov = 1.0 - smoothstep(rr * 0.8, rr, length(d)); // (a soft rim: a polished chip, not a cut-out)
    if (cov > best.x) best = vec3(cov, rnd(id, salt + 13), rnd(id, salt + 17));
  }
  return best;
}
vec3 chips(vec2 p, float cs, float dens, float r0, float r1, int salt) { return chips(p, cs, dens, r0, r1, salt, 0.5); }

// ---------------------------------------------------------------- baked light (design doc rule 3)
// the key light, from the upper left of the screen: world (-15, 30, +21) from its target, here (x, -z, up)
const vec3 KEY = vec3(-0.4116, -0.5763, 0.7060);
// each surface defines height(p) (metres); the normal comes from it by central differences
float height(vec2 p);
vec3 normalAt(vec2 p, float e) {
  float hx = height(p + vec2(e, 0.0)) - height(p - vec2(e, 0.0)), hy = height(p + vec2(0.0, e)) - height(p - vec2(0.0, e));
  return normalize(vec3(-hx, -hy, 2.0 * e));
}
// the key light on a bevel, relative to the flat floor (1 = flat), mixed in by k: the game lights the floor too, so
// only the small slopes the game's flat plane cannot show are baked
float keyShade(vec3 n, float k) { return mix(1.0, max(dot(n, KEY), 0.0) / KEY.z, k); }
// occlusion never greys: it shifts towards lilac (#8d86c9 over cream); ao 1 = open, 0 = fully occluded
vec3 occlude(vec3 c, float ao) { return c * mix(vec3(0.30, 0.30, 0.94), vec3(1.0), clamp(ao, 0.0, 1.0)); }

// ---------------------------------------------------------------- the game's grade, taken out
// js/look.js runs every lit surface through a grade. The toy look's (TOY_GRADE in js/idle4/toy.js) adds no saturation
// and no S-curve, and the toy light is tuned so that a palette colour lit from above lands between its base and light
// values, as on any lit face of the kit. So a floor is baked in the palette's own colours: nothing is taken out. (The
// old grade's saturation boost and tint were taken out here; a floor baked that way comes out washed out.)
vec3 ungrade(vec3 c) { return c; }
