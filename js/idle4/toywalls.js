// Ferdi's "toy diner" look (design/ferdis-toy-look.md, rules 2 and 4): the walls of the building, built here when
// world.js buildWalls hands over (TOY on). Wall bodies in bands (cherry base strip, mint wainscot, chrome trim, cream
// above; on the street side cherry below, cream above; a ruin's side bare plaster on stone) under a thick rounded cream
// cap; a chunky cherry post wherever a wall ends; the pass as a diner counter; the terrace windows, the street door and
// the shop window. Occlusion is baked: in the vertex alpha (towards the floor, under the cap, into inside corners) and
// as soft strips on the floor along every wall base. All that is opaque is one mesh in the kit material (colour and
// occlusion in COLOR_0, the kind of surface in uv.x); then the terrace glass, the shop glass and the floor strips.
// Junctions come out of a height field over the plan, on the grid that the walls' own edges make: walls of a height
// merge, a lower wall stops at a taller one's face, a taller wall that ends above a lower one ends in a corner post.
// The camera never turns (it looks from +x +z), so faces looking -x are left out: they face the key light (upper left
// of the screen), and a shadow map only draws the faces turned away from its light.
import * as THREE from 'three';
import * as P from './plan.js';
import { toyMat, toyKit, toyShadow } from './toy.js';

// the palette (rule 1); vertex colours are stored linear
const COL = Object.fromEntries(Object.entries({
  cherry: '#c8312f', cherryD: '#8f1f24', creamL: '#fbf3e2', cream: '#f3e6cf', creamD: '#d9c6a5', mint: '#5fb7a6',
  chrome: '#b9c0c8', stone: '#a39c94',
}).map(([k, v]) => [k, new THREE.Color(v)]));
const CLAY = 0, GLOSS = 1, GLASS = 2, CHROME = 5; // surface ids (uv.x = (id + 0.5) / 16)

// sizes, m
const CAP = { over: 0.06, down: 0.03, up: 0.13, r: 0.06, R: 0.08 }; // overhang, below / above the wall top, edge radius, plan corner radius
const POST = { len: 0.22, out: 0.04, R: 0.05 }; // a door post: along the wall, proud of each face, corner radius
const BIG = 0.25, KNOB = 0.28; // a corner post's half size, its cap's
const FRAME = { h: 2.2, half: 0.25 }; // the street door's frame posts
const PASS = { body: 0.21, top: 0.31, y: 0.66, post: 0.24, postZ: 0.35 }; // half depths, the top's underside, the end post (the top: where world.js puts the plates)
const STRIP = { y: 0.014, w: [0, 0.1, 0.25, 0.42, 0.6, 0.8], a: [0.5, 0.42, 0.28, 0.14, 0.04, 0] }; // the floor strips: rows out from the wall, strength
const AO = { floor: 0.36, cap: 0.3, corner: 0.34, reach: 0.42 }; // vertex occlusion: depth at the floor, under the cap, in an inside corner; corner reach

const E = 1e-4, r4 = (v) => Math.round(v * 1e4) / 1e4;
const sstep = (t) => (t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t));
const rect = (x0, x1, z0, z1) => ({ x0: r4(Math.min(x0, x1)), x1: r4(Math.max(x0, x1)), z0: r4(Math.min(z0, z1)), z1: r4(Math.max(z0, z1)) });
const inR = (r, x, z) => x > r.x0 && x < r.x1 && z > r.z0 && z < r.z1;

// ---------------------------------------------------------------- vertex buffers
class Buf {
  constructor() { this.p = []; this.n = []; this.c = []; this.u = []; this.i = []; }
  v(x, y, z, nx, ny, nz, col, a, id) {
    this.p.push(x, y, z); this.n.push(nx, ny, nz); this.c.push(col.r, col.g, col.b, a); this.u.push((id + 0.5) / 16, 0.5);
    return this.p.length / 3 - 1;
  }
  q(a, b, c, d) { this.t(a, b, c); this.t(a, c, d); }
  t(a, b, c) { // (a rounded corner shrunk to a point leaves slivers of no area: dropped)
    const p = this.p, same = (i, j) => Math.abs(p[3 * i] - p[3 * j]) + Math.abs(p[3 * i + 1] - p[3 * j + 1]) + Math.abs(p[3 * i + 2] - p[3 * j + 2]) < 1e-7;
    if (!same(a, b) && !same(b, c) && !same(a, c)) this.i.push(a, b, c);
  }
  geo() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.n, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.c, 4));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.u, 2));
    g.setIndex(this.i);
    return g;
  }
}
// a flat quad (corners in order round its front), one colour
function quad(buf, pts, n, col, a, id) {
  const k = pts.map((p) => buf.v(p[0], p[1], p[2], n[0], n[1], n[2], col, a, id));
  buf.q(k[0], k[1], k[2], k[3]);
}
// ---------------------------------------------------------------- outlines in plan
// The grid that rectangles' edges make, and on it the outline of the union of `add` minus `sub`: closed loops of edges
// { x0, z0, x1, z1, nx, nz (outward), butt }, wound so that a face rising from an edge looks out along n. `butt`: the
// edge lies against something else (a cell of `sub` or `touch`), so a solid built on it has no face there.
function grid(rects) {
  const u = (a) => [...new Set(a.map(r4))].sort((p, q) => p - q);
  const xs = u(rects.flatMap((r) => [r.x0, r.x1])), zs = u(rects.flatMap((r) => [r.z0, r.z1]));
  return { xs, zs, nx: xs.length - 1, nz: zs.length - 1 };
}
function outline(add, sub = [], touch = []) {
  if (!add.length) return [];
  const { xs, zs, nx, nz } = grid([...add, ...sub, ...touch]);
  const cov = new Int8Array(nx * nz);
  for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) {
    const x = (xs[i] + xs[i + 1]) / 2, z = (zs[j] + zs[j + 1]) / 2, hit = (r) => inR(r, x, z);
    cov[i * nz + j] = sub.some(hit) ? 2 : add.some(hit) ? 1 : touch.some(hit) ? 2 : 0;
  }
  const at = (i, j) => (i < 0 || j < 0 || i >= nx || j >= nz ? 0 : cov[i * nz + j]);
  const from = new Map(), edges = [];
  const put = (x0, z0, x1, z1, nx_, nz_, butt) => { const e = { x0, z0, x1, z1, nx: nx_, nz: nz_, butt }, k = x0 + ',' + z0; edges.push(e); if (!from.has(k)) from.set(k, []); from.get(k).push(e); };
  for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) {
    if (at(i, j) !== 1) continue;
    const X0 = xs[i], X1 = xs[i + 1], Z0 = zs[j], Z1 = zs[j + 1];
    if (at(i + 1, j) !== 1) put(X1, Z1, X1, Z0, 1, 0, at(i + 1, j) === 2);
    if (at(i, j - 1) !== 1) put(X1, Z0, X0, Z0, 0, -1, at(i, j - 1) === 2);
    if (at(i - 1, j) !== 1) put(X0, Z0, X0, Z1, -1, 0, at(i - 1, j) === 2);
    if (at(i, j + 1) !== 1) put(X0, Z1, X1, Z1, 0, 1, at(i, j + 1) === 2);
  }
  const used = new Set(), loops = [];
  for (const e0 of edges) {
    if (used.has(e0)) continue;
    const loop = [];
    for (let e = e0; e && !used.has(e);) {
      used.add(e); loop.push(e);
      const nx2 = (from.get(e.x1 + ',' + e.z1) || []).filter((f) => !used.has(f));
      // (cells touching at a corner only: turn round the cell we are on)
      e = nx2.length > 1 ? nx2.find((f) => f.nx * e.nz - f.nz * e.nx > 0) || nx2[0] : nx2[0];
    }
    loops.push(mergeLoop(loop));
  }
  return loops;
}
function mergeLoop(es) {
  const n = es.length, same = (a, b) => a.nx === b.nx && a.nz === b.nz && a.butt === b.butt;
  let s = 0;
  while (s < n && same(es[(s - 1 + n) % n], es[s])) s++;
  const out = [];
  for (let k = 0; k < n; k++) {
    const e = es[(s + k) % n], last = out[out.length - 1];
    if (last && same(last, e)) { last.x1 = e.x1; last.z1 = e.z1; } else out.push({ ...e });
  }
  return out;
}

// ---------------------------------------------------------------- solids from outlines
// A solid from outline loops and a cross-section: `prof` [{ col, id, p: [[d, y]…] }] from the bottom outwards up to the
// top inwards (d: inset from the outline, y: height); rounded in plan (radius R) at outside corners between two edges
// that are not butt, in `arc` segments. `top` / `bottom` close it at the last / first level; `ao(x, y, z)` → the vertex
// occlusion.
function extrude(buf, loops, prof, o = {}) {
  const { R = 0, arc: ARC = 3, top = false, bottom = false, ao = () => 1 } = o;
  const lv = []; // the levels: { d, y, no, nu (the profile's normal, out and up), g (its group), first (of its group) }
  prof.forEach((gr, gi) => {
    const p = gr.p, sn = [];
    for (let i = 0; i < p.length - 1; i++) { const dd = p[i + 1][0] - p[i][0], dy = p[i + 1][1] - p[i][1], l = Math.hypot(dd, dy) || 1; sn.push([dy / l, dd / l]); }
    p.forEach(([d, y], i) => { const a = sn[i - 1], b = sn[i], v = a && b ? [a[0] + b[0], a[1] + b[1]] : a || b, l = Math.hypot(v[0], v[1]) || 1; lv.push({ d, y, no: v[0] / l, nu: v[1] / l, g: gi, first: i === 0 }); });
  });
  const tops = [], bots = [];
  for (const loop of loops) {
    const n = loop.length;
    const cs = loop.map((e2, k) => {
      const e1 = loop[(k - 1 + n) % n], conv = e2.nx * e1.nz - e2.nz * e1.nx > 0, coll = e1.nx === e2.nx && e1.nz === e2.nz;
      const l1 = Math.hypot(e1.x1 - e1.x0, e1.z1 - e1.z0), l2 = Math.hypot(e2.x1 - e2.x0, e2.z1 - e2.z0);
      return { e1, e2, conv, coll, r: conv && !e1.butt && !e2.butt ? Math.min(R, l1 / 2, l2 / 2) : 0, x: e2.x0, z: e2.z0 };
    });
    // the outline inset by d: per segment [ax, az, bx, bz, nax, naz, nbx, nbz, skip]
    const ring = (d) => {
      const pts = cs.map((c) => {
        const d1 = c.e1.butt ? 0 : d, d2 = c.e2.butt ? 0 : d;
        if (c.coll) return [[c.x - d1 * c.e1.nx, c.z - d1 * c.e1.nz, c.e1.nx, c.e1.nz], [c.x - d2 * c.e2.nx, c.z - d2 * c.e2.nz, c.e2.nx, c.e2.nz]];
        if (c.r > 0) {
          const out = [];
          for (let k = 0; k <= ARC; k++) {
            const t = (k / ARC) * Math.PI / 2, nx = Math.cos(t) * c.e1.nx + Math.sin(t) * c.e2.nx, nz = Math.cos(t) * c.e1.nz + Math.sin(t) * c.e2.nz;
            const cx = c.x - c.r * (c.e1.nx + c.e2.nx), cz = c.z - c.r * (c.e1.nz + c.e2.nz);
            out.push(d < c.r ? [cx + (c.r - d) * nx, cz + (c.r - d) * nz, nx, nz] : [c.x - d * (c.e1.nx + c.e2.nx), c.z - d * (c.e1.nz + c.e2.nz), nx, nz]);
          }
          return out;
        }
        return [[c.x - d1 * c.e1.nx - d2 * c.e2.nx, c.z - d1 * c.e1.nz - d2 * c.e2.nz, 0, 0]];
      });
      const segs = [];
      cs.forEach((c, k) => {
        const run = pts[k];
        for (let i = 0; i < run.length - 1; i++) {
          const a = run[i], b = run[i + 1];
          if (c.coll) { const s = (c.e1.butt ? 0 : 1) - (c.e2.butt ? 0 : 1), dx = c.e1.nz, dz = -c.e1.nx; segs.push([a[0], a[1], b[0], b[1], -s * dx, -s * dz, -s * dx, -s * dz, false]); } // (a step where a butt edge meets a rounded one in line)
          else segs.push([a[0], a[1], b[0], b[1], a[2], a[3], b[2], b[3], false]);
        }
        const a = run[run.length - 1], b = pts[(k + 1) % n][0], e = loop[k];
        segs.push([a[0], a[1], b[0], b[1], e.nx, e.nz, e.nx, e.nz, e.butt]);
      });
      return { segs, poly: pts.flat().map((p) => [p[0], p[1]]) };
    };
    const rings = lv.map((l) => ring(l.d));
    const S = rings[0].segs.length;
    for (let s = 0; s < S; s++) {
      const s0 = rings[0].segs[s], west = s0[4] < -0.99 && s0[6] < -0.99;
      if (s0[8] || (west && lv.every((l) => Math.abs(l.nu) < 0.01))) continue;
      let prev = null;
      lv.forEach((l, i) => {
        const sg = rings[i].segs[s], gr = prof[l.g];
        const mk = (x, z, nx, nz) => { const vx = nx * l.no, vy = l.nu, vz = nz * l.no, k = Math.hypot(vx, vy, vz) || 1; return buf.v(x, l.y, z, vx / k, vy / k, vz / k, gr.col, ao(x, l.y, z), gr.id); };
        const cur = { a: mk(sg[0], sg[1], sg[4], sg[5]), b: mk(sg[2], sg[3], sg[6], sg[7]) };
        // (faces looking -x: never seen, and on the light's side, so not in its shadow map either)
        if (prev && !l.first && !(west && Math.abs(l.nu) < 0.01 && Math.abs(lv[i - 1].nu) < 0.01)) buf.q(prev.a, prev.b, cur.b, cur.a);
        prev = cur;
      });
    }
    if (top) tops.push(rings[rings.length - 1].poly);
    if (bottom) bots.push(rings[0].poly);
  }
  const lt = lv[lv.length - 1], lb = lv[0];
  if (top) flat(buf, tops, lt.y, 1, prof[lt.g].col, prof[lt.g].id, ao);
  if (bottom) flat(buf, bots, lb.y, -1, prof[lb.g].col, prof[lb.g].id, ao);
}
// a flat face from outline rings (outer loops and their holes) at height y, facing up (dir 1) or down (-1)
function flat(buf, rings, y, dir, col, id, ao) {
  const clean = rings.map((r) => r.filter((p, i) => { const q = r[(i + 1) % r.length]; return Math.hypot(p[0] - q[0], p[1] - q[1]) > 1e-6; })).filter((r) => r.length > 2);
  const area = (r) => r.reduce((a, p, i) => { const q = r[(i + 1) % r.length]; return a + p[0] * q[1] - q[0] * p[1]; }, 0);
  const inside = (p, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) if ((r[i][1] > p[1]) !== (r[j][1] > p[1]) && p[0] < ((r[j][0] - r[i][0]) * (p[1] - r[i][1])) / (r[j][1] - r[i][1]) + r[i][0]) c = !c; return c; };
  const outers = clean.filter((r) => area(r) < -1e-8), holes = clean.filter((r) => area(r) > 1e-8);
  for (const o of outers) {
    const hs = holes.filter((h) => inside(h[0], o)), all = [o, ...hs].flat();
    const v2 = (r) => r.map((p) => new THREE.Vector2(p[0], p[1]));
    const tris = THREE.ShapeUtils.triangulateShape(v2(o), hs.map(v2));
    const ix = all.map((p) => buf.v(p[0], y, p[1], 0, dir, 0, col, ao(p[0], y, p[1]), id));
    for (const [a, b, c] of tris) {
      const A = all[a], B = all[b], Cc = all[c], cr = (B[1] - A[1]) * (Cc[0] - A[0]) - (B[0] - A[0]) * (Cc[1] - A[1]);
      if (cr * dir > 0) buf.t(ix[a], ix[b], ix[c]); else buf.t(ix[a], ix[c], ix[b]);
    }
  }
}
// a rounded box (arc 1: a chamfered one, for the small bits)
function rbox(buf, x0, x1, y0, y1, z0, z1, r, col, id, ao, arc = 2) {
  r = Math.min(r, (x1 - x0) / 2 - E, (y1 - y0) / 2 - E, (z1 - z0) / 2 - E);
  const p = [];
  for (let k = 0; k <= arc; k++) { const t = (k / arc) * Math.PI / 2; p.push([r - r * Math.sin(t), y0 + r - r * Math.cos(t)]); }
  for (let k = 0; k <= arc; k++) { const t = (k / arc) * Math.PI / 2; p.push([r - r * Math.cos(t), y1 - r + r * Math.sin(t)]); }
  extrude(buf, outline([rect(x0, x1, z0, z1)]), [{ col, id, p }], { R: r, arc, top: true, bottom: true, ao });
}

// ---------------------------------------------------------------- occlusion
const aoFloor = (y) => 1 - AO.floor * (1 - sstep(y / 0.5));
const aoCap = (y, h) => 1 - AO.cap * sstep((y - (h - CAP.down - 0.3)) / 0.3);
// the bare plaster's ragged edge over the stone: the same along a wall line whichever face is built
const hash = (n) => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
function ragged(u, c) {
  const k = Math.floor(u * 2), f = u * 2 - k, a = 0.17 + 0.26 * hash(k + c * 7.31), b = 0.17 + 0.26 * hash(k + 1 + c * 7.31);
  return a + (b - a) * f;
}

// ---------------------------------------------------------------- the build
let made = []; // (what the last call created: disposed by the next)
let LEVELS = []; // (the wall heights: rows on every face, so faces side by side share their vertices)
export function buildToyWalls(ctx) {
  for (const g of made) g.dispose();
  made = [];
  const { g: root, SEGS, WALL, H, lvNow, shopMat, winMat } = ctx;
  LEVELS = [WALL.low, WALL.in, WALL.back];
  const t = WALL.t / 2, cw = t + CAP.over;
  const side = (room) => (!room ? 'ext' : lvNow(room) > 0 ? 'paint' : 'ruin');
  const body = new Buf(), glass = new Buf(), shop = new Buf(), strip = new Buf();

  // the walls and their heights (the terrace's street sides have its fence instead), the pass apart
  const walls = [];
  let pass = null;
  for (const s of SEGS) {
    if (s.kind === 'pass') { pass = s; continue; }
    const ext = !s.neg || !s.pos;
    const h = ext ? (s.neg === 'terrace' ? 0 : s.neg ? WALL.low : WALL.back) : WALL.in;
    if (h > 0) walls.push({ s, h, ruin: side(s.neg) === 'ruin' && side(s.pos) === 'ruin' }); // (bare all through: posts and cap too)
  }
  const pt = (w, u) => (w.s.axis === 'z' ? [u, w.s.c] : [w.s.c, u]);
  const holds = (w, x, z) => (w.s.axis === 'z' ? Math.abs(z - w.s.c) < E && x > w.s.u0 - E && x < w.s.u1 + E : Math.abs(x - w.s.c) < E && z > w.s.u0 - E && z < w.s.u1 + E);
  // a rectangle along a wall: [a, b] along it, [-k, k] across
  const along = (w, a, b, k) => (w.s.axis === 'z' ? rect(a, b, w.s.c - k, w.s.c + k) : rect(w.s.c - k, w.s.c + k, a, b));
  const front = P.DOORS.find((d) => d.front);

  // every wall end: a junction (another wall at least as high meets it), a corner post (only lower walls meet it), or
  // free (a door, an open end: a post). → the body's and the cap's reach past the end, the posts, the corner lines
  // posts: { r, h, level (the cap height it stands under), col, id, R }; corners: { x, z, y0, y1 } (vertical inside
  // corners, for the occlusion)
  const posts = [], knobs = [], corners = [];
  const bigAt = new Set();
  for (const w of walls) {
    w.reach = [0, 0]; w.capReach = [0, 0];
    for (const [k, u, dir] of [[0, w.s.u0, -1], [1, w.s.u1, 1]]) {
      const [x, z] = pt(w, u), others = walls.filter((o) => o !== w && holds(o, x, z));
      const top = Math.max(0, ...others.map((o) => o.h));
      if (others.length && top > w.h - E) { w.reach[k] = t; w.capReach[k] = top < w.h + E ? cw : 0; continue; }
      if (others.length) { // a corner post over the lower walls
        w.reach[k] = t; w.capReach[k] = 0;
        const key = x + ',' + z;
        if (!bigAt.has(key)) {
          bigAt.add(key);
          posts.push({ r: rect(x - BIG, x + BIG, z - BIG, z + BIG), h: w.h, level: w.h, col: w.ruin ? COL.creamD : COL.cherry, id: w.ruin ? CLAY : GLOSS, R: 0.04 });
          knobs.push({ r: rect(x - KNOB, x + KNOB, z - KNOB, z + KNOB), level: w.h, ruin: w.ruin });
          for (const o of [w, ...others]) for (const sgn of [-1, 1]) { // (where the walls run into it)
            const ou = o.s.axis === 'z' ? x : z;
            if ((sgn < 0 && o.s.u0 < ou - E) || (sgn > 0 && o.s.u1 > ou + E)) for (const f of [-t, t]) { const [cx, cz] = o.s.axis === 'z' ? [ou + sgn * BIG, o.s.c + f] : [o.s.c + f, ou + sgn * BIG]; corners.push({ x: cx, z: cz, y0: 0, y1: o.h }); }
          }
        }
        continue;
      }
      // free: a post, the street door's frame post on the street door
      const isFront = !!front && w.s.axis === front.axis && Math.abs(w.s.c - front.z) < E && Math.abs(u - front.x) < front.w / 2 + 0.6;
      const pa = u - dir * POST.len;
      w.reach[k] = -0.1; w.capReach[k] = isFront ? 0 : 0.03;
      if (isFront) posts.push({ r: along(w, pa, u, FRAME.half), h: FRAME.h, level: Infinity, col: COL.cherry, id: GLOSS, R: 0.04 });
      else posts.push({ r: along(w, pa, u, t + POST.out), h: w.h, level: w.h, col: w.ruin ? COL.creamD : COL.cherry, id: w.ruin ? CLAY : GLOSS, R: POST.R });
      for (const f of [-t, t]) { const [cx, cz] = w.s.axis === 'z' ? [pa, w.s.c + f] : [w.s.c + f, pa]; corners.push({ x: cx, z: cz, y0: 0, y1: w.h }); }
    }
    w.body = along(w, w.s.u0 - w.reach[0], w.s.u1 + w.reach[1], t);
    w.cap = along(w, w.s.u0 - w.capReach[0], w.s.u1 + w.capReach[1], cw);
  }

  // ---------- the pass: a diner counter from the wall to a post by the kitchen door ----------
  const foot = []; // (more footprints for the floor strips)
  if (pass) {
    const z = pass.c, x0 = pass.u0 + t - 0.02, px1 = pass.u1, px = px1 - PASS.post, ph = H.counter + 0.07;
    const ruin = lvNow(pass.neg) === 0 && lvNow(pass.pos) === 0;
    const bodyR = rect(x0, px + 0.1, z - PASS.body, z + PASS.body), postR = rect(px, px1, z - PASS.postZ, z + PASS.postZ);
    foot.push(bodyR);
    const aoB = (x, y) => aoFloor(y) * (1 - 0.3 * sstep((y - PASS.y + 0.25) / 0.25));
    extrude(body, outline([bodyR]), ruin ? [{ col: COL.stone, id: CLAY, p: [[0, 0], [0, 0.25], [0, PASS.y + 0.02]] }] : [
      { col: COL.chrome, id: CHROME, p: [[0, 0], [0, 0.08]] }, { col: COL.mint, id: CLAY, p: [[0, 0.08], [0, 0.25], [0, 0.44]] },
      { col: COL.chrome, id: CHROME, p: [[0, 0.44], [0, 0.47]] }, { col: COL.cream, id: CLAY, p: [[0, 0.47], [0, PASS.y + 0.02]] }], { R: 0.04, ao: aoB });
    const tr = 0.03, arc = [];
    for (let k = 0; k <= 2; k++) { const a = (k / 2) * Math.PI / 2; arc.push([tr - tr * Math.cos(a), ph - tr + tr * Math.sin(a)]); }
    const wallR = rect(pass.u0 - t, pass.u0 + t, z - 0.5, z + 0.5);
    extrude(body, outline([rect(pass.u0, px + 0.02, z - PASS.top, z + PASS.top)], [wallR, postR]), ruin ? [{ col: COL.creamD, id: CLAY, p: [[0.012, PASS.y], [0, PASS.y + 0.012], ...arc] }] : [
      { col: COL.chrome, id: CHROME, p: [[0.012, PASS.y], [0, PASS.y + 0.012], [0, PASS.y + 0.045]] },
      { col: COL.cherry, id: GLOSS, p: [[0, PASS.y + 0.045], ...arc] }], { R: 0.04, top: true, bottom: true });
    posts.push({ r: postR, h: WALL.in, level: WALL.in, col: ruin ? COL.creamD : COL.cherry, id: ruin ? CLAY : GLOSS, R: 0.04 });
    knobs.push({ r: rect(px - 0.06, px1 + 0.06, z - PASS.postZ - 0.06, z + PASS.postZ + 0.06), level: WALL.in, ruin });
    for (const f of [-PASS.body, PASS.body]) corners.push({ x: pass.u0 + t, z: z + f, y0: 0, y1: ph });
  }

  // ---------- the wall bodies: a height field over the plan ----------
  const hf = grid(walls.map((w) => w.body));
  const { xs, zs } = hf, NX = hf.nx, NZ = hf.nz;
  const cellH = new Float32Array(NX * NZ), cellW = new Array(NX * NZ);
  for (let i = 0; i < NX; i++) for (let j = 0; j < NZ; j++) {
    const x = (xs[i] + xs[i + 1]) / 2, z = (zs[j] + zs[j + 1]) / 2, ws = walls.filter((w) => inR(w.body, x, z));
    cellW[i * NZ + j] = ws; cellH[i * NZ + j] = Math.max(0, ...ws.map((w) => w.h));
  }
  const Hc = (i, j) => (i < 0 || j < 0 || i >= NX || j >= NZ ? 0 : cellH[i * NZ + j]);
  // inside corners: three of the four cells round a grid point stand up to the second lowest of them
  for (let i = 0; i <= NX; i++) for (let j = 0; j <= NZ; j++) {
    const hs = [Hc(i - 1, j - 1), Hc(i, j - 1), Hc(i - 1, j), Hc(i, j)].sort((a, b) => a - b);
    if (hs[1] > hs[0] + E) corners.push({ x: xs[i], z: zs[j], y0: hs[0], y1: hs[1] });
  }
  // faces where a cell stands higher than its neighbour, merged along their lines by look
  const inPost = (x, z) => posts.some((p) => x > p.r.x0 - E && x < p.r.x1 + E && z > p.r.z0 - E && z < p.r.z1 + E);
  const runs = new Map();
  const cellFace = (i, j, di, dj) => {
    const hA = Hc(i, j), hB = Hc(i + di, j + dj);
    if (hA <= hB + E || di < 0) return; // (-x: never seen, see the top)
    const ax = di ? 'x' : 'z', sgn = di || dj, c = di ? xs[i + (di > 0 ? 1 : 0)] : zs[j + (dj > 0 ? 1 : 0)];
    const u0 = di ? zs[j] : xs[i], u1 = di ? zs[j + 1] : xs[i + 1];
    const mx = di ? c : (u0 + u1) / 2, mz = di ? (u0 + u1) / 2 : c;
    if (inPost(mx, mz)) return;
    const ws = cellW[i * NZ + j].filter((w) => w.h >= hA - E), w = ws.find((o) => o.s.axis === ax) || ws[0];
    const room = w.s.axis === ax ? (sgn > 0 ? w.s.pos : w.s.neg) : w.s.pos || w.s.neg;
    const sch = side(room), key = [ax, sgn, c, hB, hA, sch].join('|');
    if (!runs.has(key)) runs.set(key, { ax, sgn, c, y0: hB, y1: hA, sch, h: hA, spans: [] });
    runs.get(key).spans.push([u0, u1]);
  };
  for (let i = 0; i < NX; i++) for (let j = 0; j < NZ; j++) if (cellH[i * NZ + j] > 0) { cellFace(i, j, 1, 0); cellFace(i, j, -1, 0); cellFace(i, j, 0, 1); cellFace(i, j, 0, -1); }
  for (const f of runs.values()) {
    f.spans.sort((a, b) => a[0] - b[0]);
    let cur = null;
    for (const [a, b] of f.spans) { if (cur && Math.abs(cur[1] - a) < E) cur[1] = b; else { if (cur) face(body, f, cur[0], cur[1], corners); cur = [a, b]; } }
    if (cur) face(body, f, cur[0], cur[1], corners);
  }

  // ---------- posts ----------
  for (const p of posts) {
    const ys = [0, 0.25, p.h - CAP.down - 0.3, p.h].filter((y, i, a) => i === 0 || y > a[i - 1] + 0.02);
    extrude(body, outline([p.r]), [{ col: p.col, id: p.id, p: ys.map((y) => [0, y]) }], { R: p.R, arc: 2, ao: (x, y) => aoFloor(y) * aoCap(y, p.h) });
  }

  // ---------- caps: per height, a union of the walls' caps and the corner posts' knobs, stopped against anything taller ----------
  const levels = [...new Set([...walls.map((w) => w.h), ...knobs.map((k) => k.level)])];
  for (const L of levels) {
    const taller = [...walls.filter((w) => w.h > L + E).map((w) => w.body), ...posts.filter((p) => p.level > L + E).map((p) => p.r)];
    const part = (ruin) => [...walls.filter((w) => Math.abs(w.h - L) < E && w.ruin === ruin).map((w) => w.cap), ...knobs.filter((k) => Math.abs(k.level - L) < E && k.ruin === ruin).map((k) => k.r)];
    const cream = part(false), bare = part(true);
    capSolid(body, outline(cream, taller, bare), L, COL.creamL);
    capSolid(body, outline(bare, [...taller, ...cream]), L, COL.creamD);
  }

  // ---------- the terrace windows (as the old ones: from 1.5 m into a wall on the terrace, every 2.6 m) ----------
  for (const w of walls) {
    const s = w.s;
    if (w.h < 1 || !s.neg || !s.pos || (s.neg !== 'terrace' && s.pos !== 'terrace')) continue;
    const sg = s.pos === 'terrace' ? 1 : -1, fc = s.c + sg * t;
    if (sg < 0 && s.axis === 'x') continue; // (a face looking -x)
    for (let u = s.u0 + 1.5; u < s.u1 - 1; u += 2.6) terraceWindow(body, glass, s.axis, fc, sg, u);
  }

  // ---------- the street door: its frame, a lintel with a cap, the open leaf ----------
  if (front) {
    const fz = front.z, a = front.x - front.w / 2, b = front.x + front.w / 2, gapA = Math.floor(a * 2) / 2, gapB = Math.ceil(b * 2) / 2;
    rbox(body, gapA - POST.len - 0.04, gapB + POST.len + 0.04, FRAME.h, FRAME.h + 0.22, fz - FRAME.half - 0.02, fz + FRAME.half + 0.02, 0.05, COL.cherry, GLOSS);
    rbox(body, gapA - POST.len - 0.1, gapB + POST.len + 0.1, FRAME.h + 0.2, FRAME.h + 0.34, fz - FRAME.half - 0.06, fz + FRAME.half + 0.06, 0.06, COL.creamL, CLAY);
    const lx = gapA, lz1 = fz - FRAME.half, lz0 = lz1 - 1.06; // (open into the entrance, hinged on the left post)
    rbox(body, lx, lx + 0.08, 0.03, 2.03, lz0, lz1, 0.035, COL.cherry, GLOSS, (x, y) => aoFloor(y));
    const fx = lx + 0.08; // (a kick plate; the lintel hides the leaf's upper half from this camera, so no porthole)
    quad(body, [[fx + 0.004, 0.07, lz1 - 0.06], [fx + 0.004, 0.07, lz0 + 0.06], [fx + 0.004, 0.27, lz0 + 0.06], [fx + 0.004, 0.27, lz1 - 0.06]], [1, 0, 0], COL.chrome, 1, CHROME);
    foot.push(rect(lx, lx + 0.08, lz0, lz1));

    // ---------- the shop window either side of the street door: glass from the low wall's cap up, mint frames ----------
    const capTop = WALL.low + CAP.up, top = WALL.low + 1.55, endOf = (x, dir) => { // (the first post or wall face from x along the front)
      let best = dir > 0 ? Infinity : -Infinity;
      for (const p of posts) if (p.r.z0 < fz && p.r.z1 > fz) { const e = dir > 0 ? p.r.x0 : p.r.x1; if (dir > 0 ? e > x - E && e < best : e < x + E && e > best) best = e; }
      for (const w of walls) if (w.s.axis === 'x' && w.h > WALL.low && w.s.u1 > fz - E && w.s.u0 < fz + E) { const e = w.s.c - dir * t; if (dir > 0 ? e > x && e < best : e < x && e > best) best = e; }
      return best;
    };
    for (const [x0, x1] of [[endOf(gapA - POST.len, -1), gapA - POST.len], [gapB + POST.len, endOf(gapB + POST.len, 1)]]) {
      if (!isFinite(x0) || !isFinite(x1) || x1 - x0 < 0.3) continue;
      quad(shop, [[x0, capTop - 0.01, fz], [x1, capTop - 0.01, fz], [x1, top, fz], [x0, top, fz]], [0, 0, 1], COL.creamL, 1, GLASS);
      rbox(body, x0 - 0.01, x1 + 0.01, capTop - 0.02, capTop + 0.05, fz - 0.06, fz + 0.06, 0.025, COL.mint, CLAY);
      rbox(body, x0 - 0.01, x1 + 0.01, top - 0.02, top + 0.1, fz - 0.08, fz + 0.08, 0.04, COL.mint, CLAY);
      const n = Math.max(1, Math.round((x1 - x0) / 2.2));
      for (let k = 1; k < n; k++) { const x = x0 + ((x1 - x0) * k) / n; rbox(body, x - 0.045, x + 0.045, capTop + 0.04, top, fz - 0.055, fz + 0.055, 0.025, COL.mint, CLAY); }
      // (an open end above a lower post gets a stile)
      for (const [x, d] of [[x0, 1], [x1, -1]]) if (!posts.some((p) => p.h >= top && p.r.z0 < fz && p.r.z1 > fz && Math.abs((d > 0 ? p.r.x1 : p.r.x0) - x) < 0.02)) rbox(body, Math.min(x, x + d * 0.09), Math.max(x, x + d * 0.09), capTop + 0.04, top, fz - 0.055, fz + 0.055, 0.025, COL.mint, CLAY);
    }
  }

  // ---------- contact shadows on the floor: soft strips along every base, a round fan at every outside corner ----------
  for (const loop of outline([...walls.map((w) => w.body), ...posts.map((p) => p.r), ...foot])) floorStrips(strip, loop);

  // ---------- the meshes ----------
  const mesh = (buf, mat, cast) => {
    if (!buf.i.length) return;
    const g = buf.geo(); made.push(g);
    const m = new THREE.Mesh(g, mat); m.castShadow = cast; m.receiveShadow = true; root.add(m);
    return m;
  };
  mesh(body, toyKit(), true);
  mesh(glass, winMat || toyMat('#9fc3d6', { emissive: '#3c5a6a', emissiveIntensity: 0.25, roughness: 0.3 }), false); // (world.js winMat: the clock lights it at night)
  mesh(shop, shopMat, false);
  const sh = mesh(strip, toyShadow(), false);
  if (sh) { sh.receiveShadow = false; sh.renderOrder = -1; } // (before any other see-through thing: the shop glass would hide what lies behind it)
}

// ---------------------------------------------------------------- the pieces
// One face of a wall body, a run along a plane: bands by the look of its side, a grid of vertices dense enough for the
// occlusion (rows at the band edges, towards the floor and the cap; columns into inside corners, and every half metre
// for a ruin's ragged plaster edge).
function face(buf, f, u0, u1, corners) {
  const { ax, sgn, c, y0, y1, sch, h } = f;
  const onPlane = corners.filter((k) => Math.abs((ax === 'x' ? k.x : k.z) - c) < E && k.y1 > y0 + E && k.y0 < y1 - E)
    .map((k) => ({ u: ax === 'x' ? k.z : k.x, y0: k.y0, y1: k.y1 })).filter((k) => k.u > u0 - AO.reach && k.u < u1 + AO.reach);
  const cols = [u0, u1];
  for (const k of onPlane) for (const u of [k.u - AO.reach, k.u, k.u + AO.reach]) if (u > u0 + 0.02 && u < u1 - 0.02) cols.push(u);
  if (sch === 'ruin' && y0 < 0.5) for (let u = Math.ceil(u0 * 2) / 2; u < u1; u += 0.5) if (u > u0 + 0.02 && u < u1 - 0.02) cols.push(u);
  cols.sort((a, b) => a - b);
  const U = cols.filter((u, i) => i === 0 || u > cols[i - 1] + 0.01);
  const fixed = [0.25, 0.5, h - CAP.down - 0.3, ...LEVELS, ...onPlane.flatMap((k) => [k.y1, k.y1 + CAP.up + 0.01])];
  const ao = (u, y) => {
    let k = 1;
    for (const q of onPlane) if (y > q.y0 - 0.02 && y < q.y1 + 0.02) k = Math.min(k, 1 - AO.corner * (1 - sstep(Math.abs(u - q.u) / AO.reach)));
    return Math.max(0.35, aoFloor(y) * aoCap(y, h) * k);
  };
  const n = ax === 'x' ? [sgn, 0, 0] : [0, 0, sgn];
  const flip = ax === 'z' ? sgn < 0 : sgn > 0;
  for (const b of bands(sch, h, c)) {
    const lo = U.map((u) => Math.max(y0, b.lo(u))), hi = U.map((u) => Math.min(y1, b.hi(u)));
    if (!lo.some((l, i) => hi[i] > l + E)) continue;
    const mLo = Math.max(...lo), mHi = Math.min(...hi);
    const mid = fixed.filter((y) => y > mLo + 0.02 && y < mHi - 0.02).sort((a, b2) => a - b2).filter((y, i, a) => i === 0 || y > a[i - 1] + 0.02);
    if (!mid.length && b.split) mid.push(null);
    const grid = U.map((u, i) => {
      const ys = [lo[i], ...mid.map((y) => (y == null ? (lo[i] + hi[i]) / 2 : y)), Math.max(lo[i], hi[i])];
      return ys.map((y) => { const [x, z] = ax === 'x' ? [c, u] : [u, c]; return buf.v(x, y, z, n[0], n[1], n[2], b.col, ao(u, y), b.id); });
    });
    for (let i = 0; i < U.length - 1; i++) for (let r = 0; r < grid[i].length - 1; r++) {
      const a = grid[i][r], bb = grid[i + 1][r], cc = grid[i + 1][r + 1], d = grid[i][r + 1];
      if (flip) buf.q(bb, a, d, cc); else buf.q(a, bb, cc, d);
    }
  }
}
// the bands of a wall's face by the look of its side: paint (cherry base strip, mint wainscot, chrome trim, cream), the
// street (cherry below, cream above), a ruin (stone under ragged bare plaster); low walls get the bands squeezed
function bands(sch, h, plane) {
  const k = (v) => () => v;
  if (sch === 'ruin') { const b = (u) => ragged(u, plane); return [{ lo: k(0), hi: b, col: COL.stone, id: CLAY, split: true }, { lo: b, hi: k(h), col: COL.creamD, id: CLAY }]; }
  const tall = h > 1, base = tall ? 0.12 : 0.09, wain = tall ? 0.86 : 0.4, trim = tall ? 0.06 : 0.05, ext = sch === 'ext';
  return [
    { lo: k(0), hi: k(base), col: ext ? COL.cherryD : COL.cherry, id: ext ? CLAY : GLOSS },
    { lo: k(base), hi: k(wain), col: ext ? COL.cherry : COL.mint, id: CLAY },
    { lo: k(wain), hi: k(wain + trim), col: COL.chrome, id: CHROME },
    { lo: k(wain + trim), hi: k(h), col: COL.cream, id: CLAY },
  ];
}
// the rounded cap over a wall top at height L: a rounded underside edge, straight sides, a quarter round into the top
function capSolid(buf, loops, L, col) {
  if (!loops.length) return;
  const yb = L - CAP.down, yt = L + CAP.up, r = CAP.r, p = [[0.025, yb], [0.007, yb + 0.008], [0, yb + 0.03], [0, yt - r]];
  for (let k = 1; k <= 3; k++) { const a = (k / 3) * Math.PI / 2; p.push([r - r * Math.cos(a), yt - r + r * Math.sin(a)]); }
  extrude(buf, loops, [{ col, id: CLAY, p }], { R: CAP.R, arc: 3, top: true, bottom: true, ao: (x, y) => (y < yb + 0.02 ? 0.8 : 1) });
}
// a window onto the terrace in a wall's face (plane fc, looking sgn along the axis across the wall), centred at u:
// a chunky mint frame proud of the face, the glass in it (the clock lights it at night)
function terraceWindow(buf, glass, axis, fc, sgn, u) {
  const w = 0.76, y0 = 0.92, y1 = 1.42, b = 0.06, out = 0.035;
  const box = (a0, a1, b0, b1) => (axis === 'z' ? rbox(buf, a0, a1, b0, b1, Math.min(fc - sgn * 0.01, fc + sgn * out), Math.max(fc - sgn * 0.01, fc + sgn * out), 0.015, COL.mint, CLAY, undefined, 1)
    : rbox(buf, Math.min(fc - sgn * 0.01, fc + sgn * out), Math.max(fc - sgn * 0.01, fc + sgn * out), b0, b1, a0, a1, 0.015, COL.mint, CLAY, undefined, 1));
  box(u - w, u + w, y0, y0 + b); box(u - w, u + w, y1 - b, y1); box(u - w, u - w + b, y0 + b - 0.01, y1 - b + 0.01); box(u + w - b, u + w, y0 + b - 0.01, y1 - b + 0.01);
  const g = fc + sgn * 0.012, ga = u - w + b, gb = u + w - b, ya = y0 + b, yb = y1 - b;
  const pts = axis === 'z' ? [[ga, ya, g], [gb, ya, g], [gb, yb, g], [ga, yb, g]] : [[g, ya, gb], [g, ya, ga], [g, yb, ga], [g, yb, gb]];
  if (sgn < 0) pts.reverse();
  quad(glass, pts, axis === 'z' ? [0, 0, sgn] : [sgn, 0, 0], COL.creamL, 1, GLASS);
}
// the soft contact shadow along one outline loop: a strip out from every edge, a round fan at every outside corner
// (strips of two edges overlap in an inside corner, which darkens it the way a corner is darker)
function floorStrips(buf, loop) {
  const W = STRIP.w, A = STRIP.a, y = STRIP.y, n = loop.length, white = new THREE.Color(1, 1, 1);
  const up = (a, b, c, d) => { // (wound to face up)
    const P = [a, b, c, d], k = P.map((p) => buf.v(p[0], y, p[1], 0, 1, 0, white, p[2], 0));
    const cr = (b[1] - a[1]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[1] - a[1]);
    if (cr > 0) buf.q(k[0], k[1], k[2], k[3]); else buf.q(k[0], k[3], k[2], k[1]);
  };
  loop.forEach((e, k) => {
    for (let i = 0; i < W.length - 1; i++) {
      const a = W[i], b = W[i + 1];
      up([e.x0 + e.nx * a, e.z0 + e.nz * a, A[i]], [e.x1 + e.nx * a, e.z1 + e.nz * a, A[i]], [e.x1 + e.nx * b, e.z1 + e.nz * b, A[i + 1]], [e.x0 + e.nx * b, e.z0 + e.nz * b, A[i + 1]]);
    }
    const f = loop[(k + 1) % n];
    if (f.nx * e.nz - f.nz * e.nx <= 0) return; // (an inside corner)
    for (let s = 0; s < 3; s++) {
      const t0 = (s / 3) * Math.PI / 2, t1 = ((s + 1) / 3) * Math.PI / 2;
      const d0 = [Math.cos(t0) * e.nx + Math.sin(t0) * f.nx, Math.cos(t0) * e.nz + Math.sin(t0) * f.nz], d1 = [Math.cos(t1) * e.nx + Math.sin(t1) * f.nx, Math.cos(t1) * e.nz + Math.sin(t1) * f.nz];
      for (let i = 0; i < W.length - 1; i++) {
        const a = W[i], b = W[i + 1];
        up([e.x1 + d0[0] * a, e.z1 + d0[1] * a, A[i]], [e.x1 + d1[0] * a, e.z1 + d1[1] * a, A[i]], [e.x1 + d1[0] * b, e.z1 + d1[1] * b, A[i + 1]], [e.x1 + d0[0] * b, e.z1 + d0[1] * b, A[i + 1]]);
      }
    }
  });
}
