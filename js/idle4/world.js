// Ferdi's (idle4.html): the building, seen from above at an angle (an orthographic, isometric camera), cut away so every
// room shows: floors and walls per room and level (in ruins at level 0: planks, crates, dust; once cleared out by hand,
// only the dust: the junk flies off when the camera is there to see it), the furniture the room
// has bought, the street in front. Everyone in it follows the rules (sim.js) exactly: customers and staff stand at
// their spots or walk the routes of the floor plan (plan.js) at the times the sim gives. Rooms carry a label with their
// name, level badge and a green arrow when something in them is affordable (a gold one when the renovation is); a tap
// on a room opens it (ui.js). A room being worked on is under scaffolding, with the timer over it. The light
// follows the clock (dusk, night with the lamps and windows lit, dawn); Victor's food truck and the tour van drive up
// for their events; guests of note (a critic, a star, the inspector) dress the part. Couriers ride out of the bay's
// garage door on their motors (the courier game's scooters); tables left dirty carry the plates until cleared; managers
// stand in their rooms.
import * as THREE from 'three';
import { makeChar, loadKit, getNode, hasKit } from '../assets.js';
import { createMarkers } from '../hub.js';
import { makeBike } from '../ride/vehicle.js';
import * as S from './sim.js';
import * as P from './plan.js';
import { TOY, toyMat, toyMaterial, toyKit, toyify, toyShadow, toyBlob, toyRig, toyTick, toyLamps, pic } from './toy.js';
let buildToyWalls = null; // (toywalls.js: loaded only under ?look=toy, with the kits)
let people = null; // (people.js: our own people, loaded only under ?look=toy, with the kits)
let garage = null; // (garage.js: our own vehicles and mailbox, loaded only under ?look=toy, with the kits)

const YAW = Math.PI / 4, ELEV = 0.76; // (looking from the front right, 44° down)
const CH = 2.0; // character scale (Kenney mini characters, 0.8 tall → 1.6 m)
const WALL = { in: 1.5, back: 2.7, low: 0.55, t: 0.3 };
const H = { counter: 0.7, table: 0.55, seat: 0.27 };
// furniture kits → metres here: KayKit's (1 unit = a seat's height, about half a metre for these characters), the
// kitchen's appliances a size up (KST), Kenney's Furniture Kit (small units, its origin in a corner)
const KK = 0.55, KST = 0.63, KN = 2.3;
const SIT = { y: 0.06, back: 0.06 };
const CHARS = ['female-a', 'male-b', 'female-c', 'male-d', 'female-e', 'male-f', 'female-b', 'male-a', 'female-d', 'male-e', 'female-f', 'male-c'];
const YOU_CHAR = 'male-c';
const PLATED = { burger: ['burger', 0.24], hotdog: ['hot-dog', 0.3], doner: ['sandwich', 0.26], pizza: ['pizza', 0.34], noodle: ['bowl-broth', 0.26],
  fish: ['fish', 0.24], sushi: ['maki-salmon', 0.1], icecream: ['sundae', 0.2] };
const ART = (n) => pic(`assets/story/${n}.webp`); // (pic: our own picture under ?look=toy, toy.js)

// ---------------------------------------------------------------- the look of each room per level (0: in ruins)
// floor: a pattern key; wall: [upper, lower, trim] on the room's side of its walls
const RUIN = { floor: 'dust', wall: ['#d8cfbf', '#a59a88', '#857a6a'] };
const STYLE = {
  entrance: [RUIN, { floor: 'tiles:#dcd6c8:#c4bcab', wall: ['#efe4cf', '#a8957a', '#7a6a55'] }, { floor: 'checker:#f4ecdc:#38455c', wall: ['#f6e7cb', '#c4480f', '#7a2a00'] },
    { floor: 'checker:#f4ecdc:#38455c', wall: ['#f6e7cb', '#c4480f', '#ffcf3f'] }, { floor: 'marble:#f2ede4', wall: ['#fbf0dc', '#7a2232', '#d4a640'] }, { floor: 'marble:#f2ede4', wall: ['#fbf0dc', '#5a1828', '#e8bd4f'] }],
  dining: [RUIN, { floor: 'planks:#a3876b:worn', wall: ['#e9dcc3', '#9c7e5c', '#6f5640'] }, { floor: 'checker:#f6ecd8:#c4482f', wall: ['#f6e3c2', '#c4480f', '#7a2a00'] },
    { floor: 'planks:#c08a55', wall: ['#f8e8c8', '#2f6f5b', '#d4a640'] }, { floor: 'checker:#f4ead6:#2f3a4a', wall: ['#fbefd8', '#6a2e1f', '#d4a640'] }, { floor: 'marble:#efe6d6', wall: ['#fdf3e0', '#5a1f2c', '#e8bd4f'] }],
  kitchen: [RUIN, { floor: 'tiles:#b9b6ad:#9d998f', wall: ['#e2ddd2', '#b9b2a5', '#8d867a'] }, { floor: 'tiles:#e9e9e4:#c9cbc8', wall: ['#f7f7f2', '#d8dde0', '#9aa4ab'] },
    { floor: 'tiles:#dfe9ef:#9fb7c6', wall: ['#ffffff', '#cfe0ea', '#3f7fa8'] }, { floor: 'tiles:#f2f2ee:#d14a3a', wall: ['#ffffff', '#e8e8e8', '#c4482f'] }, { floor: 'tiles:#f4f4f0:#2f3a4a', wall: ['#ffffff', '#e8e4dc', '#d4a640'] }],
  cashier: [RUIN, { floor: 'planks:#b58f68', wall: ['#ece0c8', '#8f7a60', '#6a5640'] }, { floor: 'tiles:#d6efe9:#9fd2c6', wall: ['#f2efe2', '#2ec4b6', '#167f75'] },
    { floor: 'tiles:#d6efe9:#9fd2c6', wall: ['#f2efe2', '#167f75', '#ffcf3f'] }, { floor: 'marble:#eef0ea', wall: ['#fbf6e8', '#1f5f59', '#d4a640'] }, { floor: 'marble:#eef0ea', wall: ['#fbf6e8', '#164a46', '#e8bd4f'] }],
  office: [RUIN, { floor: 'carpet:#5f7a52', wall: ['#e6dcc4', '#7d6447', '#5d4733'] }, { floor: 'planks:#9c6b43', wall: ['#efe2c6', '#6e4b2e', '#d4a640'] },
    { floor: 'carpet:#7a2f2f', wall: ['#f3e6c8', '#4e3424', '#d4a640'] }, { floor: 'carpet:#2f3f6a', wall: ['#f6ead0', '#2f2a3a', '#e8bd4f'] }, { floor: 'carpet:#5a1f3a', wall: ['#f8eed6', '#2a1f2a', '#f0c75a'] }],
  terrace: [{ floor: 'rubble', wall: RUIN.wall }, { floor: 'pavers:#cfc6b3', wall: ['#e8dcc4', '#a08a6c', '#7a6a55'] }, { floor: 'deck:#b07f52', wall: ['#f1e2c4', '#b4532d', '#7a2a00'] },
    { floor: 'deck:#b07f52', wall: ['#f1e2c4', '#2f6f5b', '#d4a640'] }, { floor: 'deck:#9a6a42', wall: ['#f6e8cc', '#6a2e1f', '#d4a640'] }, { floor: 'deck:#9a6a42', wall: ['#f8ecd2', '#5a1f2c', '#e8bd4f'] }],
  staff: [RUIN, { floor: 'tiles:#cfd6dc:#b4bcc4', wall: ['#e6e9ec', '#8a96a3', '#5f6b78'] }, { floor: 'planks:#b58f68', wall: ['#eef0f2', '#5f8fb0', '#3f6680'] },
    { floor: 'checker:#eef0f2:#2f9a8c', wall: ['#f4f1e8', '#2f9a8c', '#1f6e64'] }, { floor: 'carpet:#4a5a7a', wall: ['#f6efe2', '#c4482f', '#7a2a00'] }, { floor: 'marble:#eef0ea', wall: ['#fbf6e8', '#3a4e7a', '#d4a640'] }],
  bay: [RUIN, { floor: 'pavers:#bdb8ac', wall: ['#e4e1da', '#8d8a84', '#5f5c57'] }, { floor: 'tiles:#c9ccd1:#aab0b8', wall: ['#eef0f2', '#e2382b', '#8a1f16'] },
    { floor: 'checker:#e9e9e4:#2f3a4a', wall: ['#f2f2ee', '#2f6fd6', '#1f4a8f'] }, { floor: 'tiles:#d6efe9:#9fd2c6', wall: ['#f2efe2', '#f2a541', '#a3600f'] }, { floor: 'marble:#eef0ea', wall: ['#fbf6e8', '#3a4e7a', '#d4a640'] }],
};
const styleOf = (room, lv) => { const s = STYLE[room]; return s[Math.min(lv, s.length - 1)]; };
const FACADE = ['#c98c63', '#a76445', '#6e3b28']; // (brick: the outside of the building)

// ---------------------------------------------------------------- little builders
const mats = new Map();
function M(color, o = {}) {
  if (TOY) return toyMat(color, o);
  const k = color + JSON.stringify(o);
  if (!mats.has(k)) mats.set(k, new THREE.MeshStandardMaterial({ color, roughness: 0.82, ...o }));
  return mats.get(k);
}
// a material made on the spot (its own texture): the toy one under ?look=toy
const SM = (o) => (TOY ? toyMaterial(o) : new THREE.MeshStandardMaterial(o));
const geos = new Map();
const boxGeo = (w, h, d) => { const k = `b${w},${h},${d}`; if (!geos.has(k)) geos.set(k, new THREE.BoxGeometry(w, h, d)); return geos.get(k); };
const cylGeo = (a, b, h, s) => { const k = `c${a},${b},${h},${s}`; if (!geos.has(k)) geos.set(k, new THREE.CylinderGeometry(a, b, h, s)); return geos.get(k); };
function box(w, h, d, mat, x, y, z, parent, cast = true) {
  const m = new THREE.Mesh(boxGeo(w, h, d), mat);
  m.position.set(x, y + h / 2, z); m.castShadow = cast; m.receiveShadow = true; parent.add(m); return m;
}
function cyl(r0, r1, h, mat, x, y, z, parent, seg = 14) {
  const m = new THREE.Mesh(cylGeo(r0, r1, h, seg), mat);
  m.position.set(x, y + h / 2, z); m.castShadow = true; m.receiveShadow = true; parent.add(m); return m;
}
function ball(r, mat, x, y, z, parent, sx = 1, sy = 1, sz = 1) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 12, 9), mat);
  m.position.set(x, y, z); m.scale.set(sx, sy, sz); m.castShadow = true; parent.add(m); return m;
}
function canvasTex(w, h, draw, repeat) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  if (repeat) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat[0], repeat[1]); }
  return t;
}
const imgTex = new Map();
function artTexture(name) {
  if (!imgTex.has(name)) { const t = new THREE.TextureLoader().load(ART(name)); t.colorSpace = THREE.SRGBColorSpace; imgTex.set(name, t); }
  return imgTex.get(name);
}
const foodBox = new Map();
function food(name, size) {
  const src = getNode('food', name);
  if (!src) return new THREE.Group();
  if (!foodBox.has(name)) { const b = new THREE.Box3().setFromObject(src), s = b.getSize(new THREE.Vector3()); foodBox.set(name, Math.max(s.x, s.z) || 1); }
  const n = src.clone(true);
  n.position.set(0, 0, 0); n.rotation.set(0, 0, 0); n.scale.multiplyScalar(size / foodBox.get(name));
  n.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; o.userData.keep = true; } });
  if (TOY) toyify(n);
  const g = new THREE.Group(); g.add(n); return g;
}
// a piece of a furniture kit ('rbits', 'fbits': KayKit; 'furniture': Kenney), centred on its footprint, scaled (a
// number or [x, y, z]) and turned (ry; KayKit pieces face +z)
const pieceMid = new Map();
function piece(kit, name, s, ry = 0) {
  const g = new THREE.Group(), src = getNode(kit, name);
  if (!src) return g;
  if (!pieceMid.has(kit + name)) { src.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(src); pieceMid.set(kit + name, [-(b.min.x + b.max.x) / 2, -(b.min.z + b.max.z) / 2]); }
  const n = src.clone(true);
  if (kit === 'furniture') { const [ox, oz] = pieceMid.get(kit + name); n.position.set(ox, 0, oz); }
  n.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
  if (TOY) toyify(n);
  g.add(n);
  if (Array.isArray(s)) g.scale.set(s[0], s[1], s[2]); else g.scale.setScalar(s);
  g.rotation.y = ry;
  return g;
}
// (toy look) a piece of one of our own kits: 'diner', the dining hall's (assets/models/diner.glb, tools/blender/diner.py),
// 'kitchen', the kitchen's (kitchen.glb, kitchen.py), 'front', the entrance's and the cashier's (front.glb, front.py),
// 'rooms', the office's, the staff room's, the terrace's and the bay's (rooms.glb, rooms.py); if a kit didn't load, its
// rooms keep today's furniture. Made at
// the game's scale, its origin on the floor (nothing to scale or centre), in the kit's materials (toy.js). The body
// casts and takes shadows; the baked contact card under it does neither and goes with the floor's other shadow cards
// (drawn first of what is see-through, so glass in front doesn't hide it)
const diner = (name) => own('diner', name);
function own(kit, name) {
  const src = getNode(kit, name);
  if (!src) return new THREE.Group();
  if (!src.userData.toy) {
    toyify(src);
    src.traverse((o) => { if (!o.isMesh) return; const card = o.material === toyShadow(); o.castShadow = o.receiveShadow = !card; if (card) o.renderOrder = -1; });
    src.userData.toy = true;
  }
  return src.clone(true);
}
// (toy look) the body of one of our own kits' pieces (its card left out): a geometry to draw in a material of its own
const ownGeo = (kit, name) => { let geo = null; getNode(kit, name)?.traverse((o) => { if (!geo && o.isMesh && !/toy_shadow/.test(o.material?.name)) geo = o.geometry; }); return geo; };
function plated(dish) {
  const g = new THREE.Group();
  g.add(food('plate', 0.34));
  const [name, size] = PLATED[dish] || PLATED.burger;
  const f = food(name, size); f.position.y = 0.03; g.add(f);
  if (dish === 'sushi') for (const k of [-1, 1]) { const s = food(name, size); s.position.set(k * 0.09, 0.03, 0.03); g.add(s); }
  return g;
}
function hat(kind, color) {
  const g = new THREE.Group();
  if (kind === 'chef') {
    const w = M('#ffffff', { roughness: 0.95 });
    const c = new THREE.Mesh(cylGeo(0.16, 0.17, 0.13, 16), w); c.position.y = 0.065;
    const p = new THREE.Mesh(new THREE.SphereGeometry(0.2, 16, 10), w); p.scale.set(1, 0.72, 1); p.position.y = 0.19;
    g.add(c, p);
    if (color) { const b = new THREE.Mesh(cylGeo(0.172, 0.176, 0.05, 16), M(color)); b.position.y = 0.03; g.add(b); }
  } else {
    const m = M(color, { roughness: 0.6 });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(0.235, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), m); dome.scale.y = kind === 'hard' ? 0.8 : 0.62;
    const brim = new THREE.Mesh(boxGeo(0.3, 0.025, 0.2), m); brim.position.set(0, 0.01, 0.2);
    g.add(dome, brim);
  }
  g.traverse((o) => { if (o.isMesh) o.castShadow = true; });
  return g;
}

// ---------------------------------------------------------------- floor patterns
const floorCache = new Map();
function floorMat(key, w, d) {
  const [kind, a, b] = key.split(':');
  const ts = { tiles: 1.2, checker: 1.6, planks: 2.4, carpet: 3, marble: 3, deck: 2.4, pavers: 2, dust: 4, rubble: 4 }[kind] || 2;
  const ck = key;
  if (!floorCache.has(ck)) {
    const tex = canvasTex(128, 128, (g, W, Hh) => {
      if (kind === 'tiles') { g.fillStyle = b; g.fillRect(0, 0, W, Hh); g.fillStyle = a; for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) g.fillRect(x * 32 + 2, y * 32 + 2, 28, 28); }
      else if (kind === 'checker') { g.fillStyle = a; g.fillRect(0, 0, W, Hh); g.fillStyle = b; g.fillRect(0, 0, 64, 64); g.fillRect(64, 64, 64, 64); }
      else if (kind === 'planks' || kind === 'deck') {
        const base = new THREE.Color(a);
        for (let i = 0; i < 6; i++) {
          const c = base.clone().offsetHSL(0, 0, ((i * 37) % 7 - 3) * 0.012);
          g.fillStyle = '#' + c.getHexString(); g.fillRect(0, i * 21.33, W, 21.33);
          g.fillStyle = 'rgba(60,35,15,.35)'; g.fillRect(0, i * 21.33 + 20, W, 1.5); g.fillRect((i * 53) % W, i * 21.33, 1.5, 21.33);
        }
        if (b === 'worn') for (let i = 0; i < 7; i++) { g.fillStyle = 'rgba(60,40,25,.18)'; g.beginPath(); g.ellipse((i * 41) % W, (i * 67) % Hh, 14 + i * 2, 8 + i, i, 0, 7); g.fill(); }
        if (kind === 'deck') { g.fillStyle = 'rgba(0,0,0,.25)'; for (let i = 0; i < 6; i++) g.fillRect(0, i * 21.33 + 19, W, 3); }
      } else if (kind === 'carpet') {
        g.fillStyle = a; g.fillRect(0, 0, W, Hh);
        for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(${i % 2 ? '255,255,255' : '0,0,0'},.05)`; g.fillRect((i * 73) % W, (i * 131) % Hh, 2, 2); }
        g.strokeStyle = 'rgba(255,220,140,.25)'; g.lineWidth = 3; g.strokeRect(8, 8, W - 16, Hh - 16);
      } else if (kind === 'marble') {
        g.fillStyle = a; g.fillRect(0, 0, W, Hh);
        g.strokeStyle = 'rgba(120,110,100,.18)'; g.lineWidth = 1.5;
        for (let i = 0; i < 6; i++) { g.beginPath(); g.moveTo((i * 29) % W, 0); g.bezierCurveTo(40 + i * 9, 40, 90 - i * 7, 80, (i * 47) % W, Hh); g.stroke(); }
        g.fillStyle = 'rgba(0,0,0,.08)'; g.fillRect(0, 63, W, 2); g.fillRect(63, 0, 2, Hh);
      } else if (kind === 'pavers') {
        g.fillStyle = '#9e9584'; g.fillRect(0, 0, W, Hh);
        for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const c = new THREE.Color(a).offsetHSL(0, 0, (((x + y * 3) * 17) % 5 - 2) * 0.015); g.fillStyle = '#' + c.getHexString(); g.fillRect(x * 32 + (y % 2) * 16 + 2, y * 32 + 2, 28, 28); }
      } else { // dust / rubble: concrete, cracks, dirt
        g.fillStyle = kind === 'rubble' ? '#a59d8c' : '#b4aa98'; g.fillRect(0, 0, W, Hh);
        for (let i = 0; i < 14; i++) { g.fillStyle = `rgba(80,65,50,${0.06 + (i % 4) * 0.03})`; g.beginPath(); g.ellipse((i * 47) % W, (i * 83) % Hh, 10 + (i % 5) * 5, 6 + (i % 3) * 4, i, 0, 7); g.fill(); }
        g.strokeStyle = 'rgba(60,50,40,.45)'; g.lineWidth = 1.2;
        for (let i = 0; i < 4; i++) { g.beginPath(); let x = (i * 37) % W, y = (i * 59) % Hh; g.moveTo(x, y); for (let k = 0; k < 5; k++) { x += ((k * 13 + i * 7) % 21) - 10; y += 9; g.lineTo(x, y); } g.stroke(); }
        if (kind === 'rubble') for (let i = 0; i < 10; i++) { g.fillStyle = '#5f8a3f'; g.fillRect((i * 29) % W, (i * 71) % Hh, 4, 3); }
      }
    });
    floorCache.set(ck, { tex, ts });
  }
  const { tex, ts: t } = floorCache.get(ck);
  const mk = key + '|' + w + '|' + d;
  if (TOY && toyFloors.has(mk)) return toyFloors.get(mk); // (toy look: a room rebuilt gets its floor back, nothing new made)
  const tx = tex.clone(); tx.needsUpdate = true; tx.repeat.set(w / t, d / t);
  const m = SM({ map: tx, roughness: kind === 'marble' ? 0.45 : 0.8 });
  if (TOY) toyFloors.set(mk, m);
  return m;
}
// (toy look) the baked floors (assets/toylook, built by tools/toylook): name → { tex, metres (the world size of one
// repeat) }, as the manifest lists them. Loaded with the kits; a floor that didn't load keeps today's pattern.
const SURF = {};
async function loadSurfaces() {
  try {
    const man = await (await fetch('assets/toylook/surfaces.json')).json(), ld = new THREE.TextureLoader();
    await Promise.all(Object.entries(man).map(async ([name, s]) => {
      try {
        const t = await ld.loadAsync('assets/toylook/' + s.file);
        t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; // (three clamps it to the device's)
        t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter;
        SURF[name] = { tex: t, metres: s.metres, gloss: s.gloss };
      } catch (e) { console.warn('idle4 toy surface', name, e); }
    }));
  } catch (e) { console.warn('idle4 toy surfaces', e); }
}
// (toy look) the pictures on the kitchen's dish signs: each dish rendered from our own food kit (tools/blender/food.py,
// assets/toylook/sign-<dish>.webp)
const SIGN_TEX = {};
async function loadSigns() {
  const ld = new THREE.TextureLoader();
  await Promise.all(S.DISHES.map(async (d) => {
    try { const t = await ld.loadAsync(`assets/toylook/sign-${d.id}.webp`); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; SIGN_TEX[d.id] = t; } catch (e) { console.warn('idle4 toy sign', d.id, e); }
  }));
}
// which floor each room has once built (in ruins, at level 0, every room has the bare screed)
const TOY_FLOOR = { dining: 'checker', kitchen: 'tile', entrance: 'terrazzo', cashier: 'terrazzo', staff: 'planks', terrace: 'deck', office: 'carpet', bay: 'pavers' };
// a baked floor on a plane over x0..x0 + w, z1 - d..z1 (the plane's own uv: u along +x, v along -z, as the bake's bevel
// light assumes), its pattern starting at (ox, oz): a room's corner, so whole tiles fit; 0, 0 outside, so planes that
// meet carry on each other's paving. Clones of the one texture: one upload per surface. Cached per plane (a room is
// rebuilt at every level, the same floor comes back) → null if that surface didn't load
const toyFloors = new Map();
function toyFloorMat(name, x0, z1, w, d, ox = x0, oz = z1) {
  const s = SURF[name];
  if (!s) return null;
  const k = [name, x0, z1, w, d, ox, oz].join();
  if (!toyFloors.has(k)) {
    const tx = s.tex.clone(); tx.repeat.set(w / s.metres[0], d / s.metres[1]); tx.offset.set((x0 - ox) / s.metres[0], (oz - z1) / s.metres[1]);
    toyFloors.set(k, toyMaterial({ map: tx, gloss: s.gloss }));
  }
  return toyFloors.get(k);
}
const planeGeo = (w, d) => { const k = `p${w},${d}`; if (!geos.has(k)) geos.set(k, new THREE.PlaneGeometry(w, d)); return geos.get(k); };
const wallCache = new Map();
function wallMat(up, low, trim, height) {
  const k = [up, low, trim, height].join();
  if (!wallCache.has(k)) {
    const f = Math.min(0.62, 0.95 / height); // (the lower band is about knee to hip high, whatever the wall's height)
    const tex = canvasTex(8, 128, (g, W, Hh) => {
      g.fillStyle = up; g.fillRect(0, 0, W, Hh);
      g.fillStyle = low; g.fillRect(0, Hh * (1 - f), W, Hh * f);
      g.fillStyle = trim; g.fillRect(0, Hh * (1 - f) - 5, W, 5);
    });
    wallCache.set(k, SM({ map: tex, roughness: 0.9 }));
  }
  return wallCache.get(k);
}

// ---------------------------------------------------------------- walls from the floor plan
// Walk every room edge on a half-metre grid, note the room on each side; doors cut gaps, the pass is a counter.
// → [{ x0, z0, x1, z1, axis, neg, pos, kind: 'wall' | 'pass' }] (neg / pos: the room on the low / high side, null outside)
function roomAt(x, z) { for (const id in P.ROOMS) { if (id === 'street') continue; const r = P.ROOMS[id]; if (x > r.x0 && x < r.x1 && z > r.z0 && z < r.z1) return id; } return null; }
function wallSegments() {
  const segs = [];
  const lines = { z: new Set(), x: new Set() };
  for (const id in P.ROOMS) { if (id === 'street') continue; const r = P.ROOMS[id]; lines.z.add(r.z0); lines.z.add(r.z1); lines.x.add(r.x0); lines.x.add(r.x1); }
  const U = 0.5;
  const doorAt = (axis, c, u) => P.DOORS.some((d) => d.axis === axis && Math.abs((axis === 'z' ? d.z : d.x) - c) < 1e-6 && Math.abs((axis === 'z' ? d.x : d.z) - u) < d.w / 2);
  for (const axis of ['z', 'x']) {
    for (const c of lines[axis]) {
      let run = null;
      const flush = () => { if (run) segs.push(run); run = null; };
      for (let u = -1; u < 45; u += U) {
        const m = u + U / 2;
        const neg = axis === 'z' ? roomAt(m, c - 0.25) : roomAt(c - 0.25, m), pos = axis === 'z' ? roomAt(m, c + 0.25) : roomAt(c + 0.25, m);
        if (neg === pos || doorAt(axis, c, m)) { flush(); continue; }
        const kind = axis === 'z' && c === P.PASS.z && m > P.PASS.x0 && m < P.PASS.x1 ? 'pass' : 'wall';
        if (run && run.neg === neg && run.pos === pos && run.kind === kind) { run.u1 = u + U; continue; }
        flush(); run = { axis, c, u0: u, u1: u + U, neg, pos, kind };
      }
      flush();
    }
  }
  return segs;
}

// ---------------------------------------------------------------- the view
export async function createWorld(game, markerEl) {
  const G = () => game.G;
  await Promise.all([!TOY && loadKit('food'), loadKit('suburban'), loadKit('roads'), loadKit('rbits'), loadKit('fbits'), loadKit('furniture'), !TOY && loadKit('cars'),
    TOY && loadKit('diner'), TOY && loadKit('kitchen'), TOY && loadKit('front'), TOY && loadKit('rooms'), TOY && loadKit('outside'), TOY && loadSurfaces(), TOY && import('./toywalls.js').then((m) => { buildToyWalls = m.buildToyWalls; }),
    TOY && loadKit('people'), TOY && import('./people.js').then((m) => { people = m; }),
    TOY && loadKit('garage'), TOY && import('./garage.js').then((m) => { garage = m; }),
    TOY && loadKit('meals').then(() => hasKit('meals') && loadSigns())]); // (toy look: our own dining-hall, kitchen, front-of-house, back rooms' and surroundings' kits, the baked floors, the walls, the people, the vehicles, the food)
  // (toy look) our own vehicles and mailbox (garage.js): the couriers' motors, Victor's truck, the tour van; the kit
  // didn't load: today's (the car kit fetched only then)
  const toyRides = TOY && !!garage?.garageReady();
  if (TOY && !toyRides) await loadKit('cars');
  // (toy look) the office, the staff room, the terrace and the bay: our own kit and the other kits' pieces they reuse,
  // all of them loaded; else today's furniture there
  const backKit = TOY && ['rooms', 'diner', 'kitchen', 'front'].every(hasKit);
  // (toy look) our own people (people.js): everyone in the scene is put together from the people kit; it didn't load:
  // today's characters
  const toyPpl = TOY && !!people?.peopleReady();
  // (toy look) our own food (the kit `meals`, tools/blender/food.py): every dish plated, carried, on the pass and left on
  // a table, the delivery bag, the food on the stations and their signs; today's food kit is fetched only where today's
  // pieces are still used (the food kit, or a kit whose rooms would fall back on today's food, didn't load)
  const toyMeals = TOY && hasKit('meals');
  if (TOY && !(toyMeals && backKit && toyRides)) await loadKit('food');
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#9cc3d3');
  const camera = new THREE.OrthographicCamera(-10, 10, 10, -10, 1, 300);
  const hemi = new THREE.HemisphereLight('#fff6ea', '#9a8a76', 1.7); scene.add(hemi);
  const sun = new THREE.DirectionalLight('#fff0d8', 2.4);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.03;
  sun.position.set(30, 34, 30); sun.target.position.set(14, 0, 11);
  Object.assign(sun.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 1, far: 100 });
  scene.add(sun, sun.target);
  if (TOY) toyRig(scene, hemi, sun); // (the toy light: key from the upper left, a fill, soft shadows; toy.js)
  const markers = createMarkers(markerEl, camera);
  // night: the lamps' glow (additive: nothing at day), lit windows
  const lampMat = new THREE.MeshBasicMaterial({ color: '#ffe3a0', transparent: true, opacity: 0 });
  const poolMat = new THREE.MeshBasicMaterial({ color: '#ffcf7a', transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
  const roomGlowMat = new THREE.MeshBasicMaterial({ color: '#ffb35a', transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
  const streetLamps = []; // (toy look: where the street lamps stand, for the night's light on the ground: { x, z, r?, k? })
  // (toy look) the surroundings' kit (outside.glb) loaded: the neighbours, the street, the alley and the ruins' junk are ours
  const outKit = TOY && hasKit('outside');
  const outside = new THREE.Group(); scene.add(outside);
  const wallsG = new THREE.Group(); scene.add(wallsG);
  const roomsG = new THREE.Group(); scene.add(roomsG);
  const actors = new THREE.Group(); scene.add(actors);
  const dyn = new THREE.Group(); scene.add(dyn); // (plates)
  // (toy look) the food as instances: a dish, the dirty plate or a bag is an anchor (an empty Object3D put where today's
  // plated() group goes: on a table, on the pass, on the bay's counter, in someone's hands), and every frame the anchors
  // on show are written into one instanced mesh per kind (its body; its card for those resting on something, not for
  // those carried), so all the food in the building is a handful of draws, whatever the number of plates
  const meals = new Map(), anchors = new Set(), mealOn = new Map(); // (kind → its meshes; the anchors; kind → those on show)
  function meal(kind, rest = true) { const a = new THREE.Object3D(); a.userData.meal = kind; a.userData.rest = rest; anchors.add(a); return a; }
  function mealKind(kind) {
    if (!meals.has(kind)) {
      let body = null, card = null;
      getNode('meals', kind)?.traverse((o) => { if (o.isMesh) { if (/toy_shadow/.test(o.material?.name)) card = o.geometry; else body = o.geometry; } });
      meals.set(kind, { geo: [body, card], mesh: [null, null], cap: 0 });
    }
    return meals.get(kind);
  }
  function mealGrow(k, cap) { // (room for cap instances: made again, twice as large, when the hall fills up)
    k.cap = cap;
    k.mesh = k.geo.map((geo, i) => {
      if (k.mesh[i]) { k.mesh[i].removeFromParent(); k.mesh[i].dispose(); }
      if (!geo) return null;
      const m = new THREE.InstancedMesh(geo, i ? toyShadow() : toyKit(), cap);
      m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.count = 0; m.visible = false;
      m.castShadow = m.receiveShadow = !i; if (i) m.renderOrder = -1;
      dyn.add(m);
      return m;
    });
  }
  function mealsTick() {
    for (const list of mealOn.values()) list.length = 0;
    for (const a of anchors) {
      if (!a.parent) { anchors.delete(a); continue; } // (taken off the table, out of the hands)
      let p = a;
      while (p && p.visible && p !== scene) p = p.parent;
      if (p !== scene) continue; // (hidden: a courier out on the motor)
      if (!mealOn.has(a.userData.meal)) mealOn.set(a.userData.meal, []);
      mealOn.get(a.userData.meal).push(a);
    }
    for (const [kind, list] of mealOn) {
      const k = mealKind(kind), n = [0, 0];
      if (list.length > k.cap) mealGrow(k, Math.max(16, 2 ** Math.ceil(Math.log2(list.length))));
      for (const a of list) {
        a.updateWorldMatrix(true, false);
        k.mesh[0]?.setMatrixAt(n[0]++, a.matrixWorld);
        if (k.mesh[1] && a.userData.rest) k.mesh[1].setMatrixAt(n[1]++, a.matrixWorld);
      }
      k.mesh.forEach((m, i) => {
        if (!m || (!n[i] && !m.visible)) return;
        m.count = n[i]; m.visible = n[i] > 0; m.instanceMatrix.needsUpdate = true;
        if (n[i]) m.computeBoundingSphere();
      });
    }
  }
  const floors = []; // pickable floor meshes (userData.room)
  const SEGS = wallSegments();

  // ---------- outside: the street, the pavement, the neighbours ----------
  const plane = (w, d, mat, x, z, y = 0) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, d), mat); m.rotation.x = -Math.PI / 2; m.position.set(x, y, z); m.receiveShadow = true; outside.add(m); return m; };
  function buildOutside() {
    const paved = (name, w, d, x, z) => TOY && toyFloorMat(name, x - w / 2, z + d / 2, w, d, 0, 0); // (toy look: baked, lined up by world position)
    plane(200, 200, (outKit && paved('pavers', 200, 200, 14, 12)) || M('#b9ad96'), 14, 12, -0.03); // (toy look: the town is paved round the block)
    plane(70, 4.0, paved('pavers', 70, 4, 14, P.BUILDING.z1 + 2.0) || floorMat('pavers:#d9d2c3', 70, 4), 14, P.BUILDING.z1 + 2.0, -0.005);
    if (!outKit) box(70, 0.12, 0.25, M('#a39985'), 14, -0.03, P.BUILDING.z1 + 4.0, outside, false); // the curb
    plane(70, 9, paved('asphalt', 70, 9, 14, P.BUILDING.z1 + 8.6) || M('#5a5f68'), 14, P.BUILDING.z1 + 8.6, -0.02);
    if (!outKit) for (let x = -20; x < 50; x += 4) box(2.2, 0.01, 0.18, M('#e8e2d4'), x, -0.015, P.BUILDING.z1 + 8.6, outside, false);
    plane(70, 4, paved('pavers', 70, 4, 14, P.BUILDING.z1 + 15.1) || floorMat('pavers:#d0c8b8', 70, 4), 14, P.BUILDING.z1 + 15.1, -0.005);
    // the side alley on the right
    plane(4, 30, paved('pavers', 4, 30, P.BUILDING.x1 + 2, 9) || floorMat('pavers:#c3baa8', 4, 30), P.BUILDING.x1 + 2, 9, -0.006);
    if (outKit) return toyOutside();
    // neighbours behind and to the left (tall: they never stand between the camera and the rooms)
    const nb = (x, z, w, d, h, col) => {
      box(w, h, d, M(col), x, 0, z, outside, !TOY);
      box(w + 0.3, 0.3, d + 0.3, M('#7d6f63'), x, h, z, outside, !TOY); // (toy look: backdrop, no shadow over the rooms)
      const win = winMat;
      for (let fy = 1.4; fy < h - 1; fy += 2.6) for (let k = -w / 2 + 1.2; k < w / 2 - 0.8; k += 2.2) { if (z < 0) box(1.1, 1.2, 0.05, win, x + k, fy, z + d / 2 + 0.01, outside, false); }
      for (let fy = 1.4; fy < h - 1; fy += 2.6) for (let k = -d / 2 + 1.2; k < d / 2 - 0.8; k += 2.2) { if (x < 0) box(0.05, 1.2, 1.1, win, x + w / 2 + 0.01, fy, z + k, outside, false); }
    };
    nb(-4.6, -5, 9, 10, 9.5, '#d9b99a'); nb(5, -5.2, 10, 10.4, 8.0, '#c7a383'); nb(16, -5, 12, 10, 10.5, '#e2c8a8'); nb(27.5, -5.3, 11, 10.6, 7.5, '#bf9b7c'); nb(38, -5, 10, 10, 9, '#d6b796');
    nb(-5, 5, 9.6, 10, 7, '#cfae8e'); nb(-5, 16, 9.6, 12, 8.5, '#dcc0a2');
    // trees and lamps along the pavement, a low wall and a dumpster in the alley
    const put = (kit, name, x, z, s, ry = 0) => { const src = getNode(kit, name); if (!src) return; const n = src.clone(true); n.position.set(x, 0, z); n.scale.multiplyScalar(s); n.rotation.y = ry; n.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } }); if (TOY) toyify(n); outside.add(n); };
    for (const x of [-6, 9, 24.5, 36]) put('suburban', 'tree-large', x, P.BUILDING.z1 + 3.4, 6.5);
    for (const x of [1.5, 17, 31]) {
      put('roads', 'light-square', x, P.BUILDING.z1 + 3.7, 6, Math.PI);
      // (its light at night: a bulb and a pool of light on the pavement)
      const b = new THREE.Box3().setFromObject(outside.children[outside.children.length - 1]);
      const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.22, 10, 8), lampMat); bulb.position.set((b.min.x + b.max.x) / 2, b.max.y - 0.35, (b.min.z + b.max.z) / 2); outside.add(bulb);
      const pool = new THREE.Mesh(new THREE.CircleGeometry(2.6, 24), poolMat); pool.rotation.x = -Math.PI / 2; pool.position.set(bulb.position.x, 0.02, bulb.position.z); outside.add(pool);
      if (TOY) { streetLamps.push({ x: bulb.position.x, z: bulb.position.z }); pool.visible = false; } // (toy look: the lamps light the ground themselves, toyLampList)
    }
    box(0.4, 0.6, 22, M('#b7a58c'), P.BUILDING.x1 + 4.2, 0, 11, outside);
    box(1.6, 1.2, 1.0, M('#3f6b4a', { roughness: 0.6 }), P.BUILDING.x1 + 2.2, 0, 1.4, outside);
  }
  // (toy look) the night's glow round a lamp (the street lamps, the alley's, the terrace's bulbs): discs facing the
  // camera (it never turns), added on top, faded in by the clock (lightTick) and hidden by day; one mesh per group of
  // lamps, [[x, y, z]] in its parent's space, `r` the disc's radius
  let haloMat = null;
  const halos = new Set();
  function glow(points, r) {
    if (!haloMat) {
      const tex = canvasTex(64, 64, (c, W) => { const gr = c.createRadialGradient(W / 2, W / 2, 0, W / 2, W / 2, W / 2); gr.addColorStop(0, 'rgba(255,240,214,1)'); gr.addColorStop(0.2, 'rgba(255,219,166,0.6)'); gr.addColorStop(0.55, 'rgba(255,200,140,0.18)'); gr.addColorStop(1, 'rgba(255,190,120,0)'); c.fillStyle = gr; c.fillRect(0, 0, W, W); });
      haloMat = new THREE.MeshBasicMaterial({ map: tex, color: '#ffdba6', transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false });
    }
    const Rt = new THREE.Vector3(Math.cos(YAW), 0, -Math.sin(YAW)).multiplyScalar(r), Up = new THREE.Vector3(-Math.sin(ELEV) * Math.sin(YAW), Math.cos(ELEV), -Math.sin(ELEV) * Math.cos(YAW)).multiplyScalar(r);
    const pos = [], uv = [], idx = [], c = new THREE.Vector3();
    points.forEach(([x, y, z], i) => {
      for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { c.set(x, y, z).addScaledVector(Rt, a).addScaledVector(Up, b); pos.push(c.x, c.y, c.z); uv.push((a + 1) / 2, (b + 1) / 2); }
      idx.push(i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3);
    });
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); geo.setIndex(idx);
    const m = new THREE.Mesh(geo, haloMat); m.renderOrder = 5; m.visible = haloMat.opacity > 0.01; m.castShadow = m.receiveShadow = false;
    halos.add(m);
    return m;
  }
  // (toy look) the surroundings from our own kit (outside.glb, tools/blender/outside.py), at today's places and sizes:
  // the seven neighbours (today's boxes: their footprints and heights), the trees and the street lamps along the
  // pavement, the curb and the centre line, a little street furniture where nobody walks (clear of the door, the line on
  // the pavement, the van's stop, the motors' way out of the alley), the alley's low wall and dumpster; at the edges of
  // the picture, the far side of the street (its curb, a garden wall, a bench, a little park of gravel and trees behind
  // the wall) and a car park on the plot beyond the alley (the workshop's: two rows of bays, two parked cars, its sign, a
  // garden wall to the street). The ground, the pavements, the street, the car park and the park stay planes (the baked
  // surfaces). What never moves is merged into one mesh per material: the near side (two draws, in the shadow pass), the
  // car park and the far side (two draws each, out of it: the shadow map ends at the street and the alley; the far side
  // drawn only when the camera reaches across the street, farTick). Each neighbour stays a mesh of its own (culled when
  // off screen), out of the shadow pass as today's, in a material of its own: the kit's with a small emissive map that
  // lights its windows at night (each pane's night-light slot is in its uv.v; nightWindows deals out each night which
  // slots are lit, lightTick sets the strength)
  const NEIGHBOURS = [['block_1', -4.6, -5], ['block_2', 5, -5.2], ['block_3', 16, -5], ['block_4', 27.5, -5.3], ['block_5', 38, -5], ['block_6', -5, 5], ['block_7', -5, 16]];
  const SLOTS = 16; // (outside.py: uv.v = (slot + 0.5) / 16 in Blender's uv, flipped by glTF: slot k is the map's row 15 - k)
  let blockMat = null, blockMap = null, blockNight = null;
  // the night's lights in the neighbours' windows: slot 0 never lit, 1 a shop window (bright), 2 a shop's door (dim),
  // 3..15 the windows' slots, dealt out afresh each night (from the day's number: the same all night, another the next)
  // as about four in ten bright, two dim, one a television's mint, the rest dark
  const LIGHT = { none: [0, 0, 0], bright: [255, 214, 150], dim: [190, 120, 62], tv: [96, 160, 150] };
  function nightWindows() {
    const night = Math.floor((S.DAY.start + G().t / S.DAY.len * 24 - 12) / 24); // (a night runs from one noon to the next)
    if (!blockMap || night === blockNight) return;
    blockNight = night;
    const deal = ['bright', 'bright', 'bright', 'bright', 'bright', 'dim', 'dim', 'dim', 'tv', 'none', 'none', 'none', 'none'];
    let h = (night * 2654435761) >>> 0;
    for (let i = deal.length - 1; i > 0; i--) { h = (Math.imul(h ^ (h >>> 15), 2246822519) + 0x9e3779b9) >>> 0; const j = h % (i + 1); [deal[i], deal[j]] = [deal[j], deal[i]]; }
    const slot = ['none', 'bright', 'dim', ...deal], d = blockMap.image.data;
    slot.forEach((k, i) => d.set([...LIGHT[k], 255], (SLOTS - 1 - i) * 4));
    blockMap.needsUpdate = true;
  }
  function toyOutside() {
    const z1 = P.BUILDING.z1, t = new THREE.Group(), far = new THREE.Group(), plot = new THREE.Group();
    const at = (name, x, z, ry = 0, y = 0, s = 1, g = t) => placed(g, own('outside', name), x, y, z, ry, s);
    // the neighbours' material: the kit's, with the night lights' map (a row per slot)
    blockMap = new THREE.DataTexture(new Uint8Array(SLOTS * 4), 1, SLOTS, THREE.RGBAFormat);
    blockMap.colorSpace = THREE.SRGBColorSpace; blockMap.magFilter = blockMap.minFilter = THREE.NearestFilter;
    nightWindows();
    blockMat = toyMaterial({ vertexColors: true, emissive: '#ffffff', emissiveMap: blockMap, emissiveIntensity: 0, name: 'toy_blocks' });
    blockMat.defines = { TOY_KIT: '' };
    for (const [name, x, z] of NEIGHBOURS) {
      const b = placed(outside, own('outside', name), x, 0, z);
      b.traverse((o) => { if (!o.isMesh) return; o.castShadow = false; if (o.material === toyKit()) o.material = blockMat; });
      const l = b.userData.lamp; if (l) { streetLamps.push({ x: x + l[0], z: z + l[2], r: 2.6, k: 0.7 }); outside.add(glow([[x + l[0], l[1], z + l[2]]], 0.55)); } // (the alley's lamp over the back door)
    }
    // the pavement: trees (three shapes, at today's places), the lamps (their heads glow at night; toyLampList lights the
    // ground under them)
    [['tree_round', -6], ['tree', 9], ['tree_slim', 24.5], ['tree_round', 36]].forEach(([name, x], i) => at(name, x, z1 + 3.4, 0.6 + i * 1.7));
    const heads = [];
    for (const x of [1.5, 17, 31]) { const h = at('street_lamp', x, z1 + 3.7).userData.head || [0, 3.45, 0.85]; streetLamps.push({ x: x + h[0], z: z1 + 3.7 + h[2] }); heads.push([x + h[0], h[1], z1 + 3.7 + h[2]]); }
    outside.add(glow(heads, 0.9));
    at('hydrant', 6.0, z1 + 3.55, 0.3);
    at('bench_street', 21.0, z1 + 3.3);
    at('bin_street', 22.45, z1 + 3.5);
    at('bike_rack', -3.0, z1 + 3.35, Math.PI / 2);
    for (const x of [-8.9, -1.4]) at('deli_planter', x, z1 - 0.5); // (in front of the neighbour's shop, 1 m back from the pavement)
    // the street: the curb, the centre line, two manhole covers
    for (let x = -16; x < 50; x += 10) at('curb', x, z1 + 4.0, 0, -0.02);
    for (let x = -20; x < 50; x += 4) at('lane_dash', x, z1 + 8.6, 0, -0.02);
    at('manhole', 7.5, z1 + 7.0, 0, -0.02); at('manhole', 24.5, z1 + 10.4, 0.6, -0.02);
    // the alley: the low wall (2 m modules along z, the pier at the street end), the dumpster
    for (let z = 1; z < 22; z += 2) at(z > 20 ? 'low_wall_end' : 'low_wall', P.BUILDING.x1 + 4.2, z, -Math.PI / 2);
    at('dumpster', P.BUILDING.x1 + 2.2, 1.4);
    // across the street (the far pavement, z1 + 13.1 .. 17.1): its curb, a garden wall along its back with a hedge on it,
    // a bench and a bin facing the street; beyond the wall a little park of raked gravel, two staggered rows of trees (clear
    // of the truck's stop at x 8 on the far lane, from this camera) and benches under them
    const fz = z1 + 13.1;
    for (let x = -16; x < 50; x += 10) at('curb', x, fz + 0.1, Math.PI, -0.02, 1, far);
    for (let x = -18.5; x < 50; x += 5) at('garden_wall', x, fz + 4.1, 0, 0, 1, far);
    at('bench_street', 28.5, fz + 3.4, Math.PI, 0, 1, far); at('bin_street', 26.9, fz + 3.5, 0, 0, 1, far);
    [['tree_round', -14], ['tree', -3.5], ['tree_slim', 8], ['tree_round', 19], ['tree', 30], ['tree_slim', 41]].forEach(([name, x], i) => at(name, x, fz + 6.0, 0.9 + i * 2.3, 0, 1, far));
    [['tree_slim', -8.5], ['tree_round', 13.5], ['tree', 35.5]].forEach(([name, x], i) => at(name, x, fz + 10.8, 2.0 + i * 1.9, 0, 1, far)); // (a second row, staggered)
    for (const x of [2.3, 24.5, 35.5]) at('bench_street', x, fz + 5.2, 0, 0, 1, far);
    // the car park beyond the alley (x 32.75 .. 46.25, in front of the workshop): two rows of bays 2.6 m wide, an aisle
    // and the way in from the street between them, an apron before the workshop's doors; two parked cars, the sign, a
    // garden wall along the pavement either side of the way in
    plane(13.5, 20.4, toyFloorMat('concrete', 32.75, 21.4, 13.5, 20.4, 0, 0) || M('#beb1a0'), 39.5, 11.2, -0.012);
    for (const [x0, x1] of [[33.2, 37.9], [41.6, 46.0]]) for (let z = 6.0; z < 21; z += 2.6) { const d = at('lane_dash', (x0 + x1) / 2, z, 0, -0.008, 1, plot); d.scale.set((x1 - x0) / 2.2, 1, 0.55); }
    at('car', 35.4, 9.9, -Math.PI / 2, 0, 1, plot); at('car_2', 43.9, 15.1, Math.PI / 2, 0, 1, plot);
    at('parking_sign', 38.05, 21.75, -0.5, 0, 1, plot);
    for (const x of [34.95, 44.95]) at('garden_wall', x, 22.05, 0, 0, 1, plot);
    for (const m of mergeByMaterial(t)) outside.add(m);
    for (const m of mergeByMaterial(plot)) { m.castShadow = false; outside.add(m); } // (beyond the shadow map's reach)
    // the far side: its merged meshes and the park's gravel, drawn only when the camera reaches across the street (farTick)
    farSide = new THREE.Group(); outside.add(farSide);
    for (const m of mergeByMaterial(far)) { m.castShadow = false; farSide.add(m); }
    farSide.add(plane(70, 24, toyFloorMat('gravel', -21, fz + 28.3, 70, 24, 0, 0) || M('#d9c6a5'), 14, fz + 16.3, -0.012));
    FAR_BOXES.push(new THREE.Box3(new THREE.Vector3(-21, -0.05, fz - 0.05), new THREE.Vector3(49, 0.12, fz + 0.3)), // (the curb)
      new THREE.Box3(new THREE.Vector3(-21, -0.05, fz + 3.0), new THREE.Vector3(49, 4.5, fz + 28.3))); // (the rest: the bench, the wall, the park)
  }
  // (toy look) the far side of the street is drawn only when the camera reaches across the street (its long strip's
  // bounding sphere would draw it in every view, the full view among them, where none of it shows): whether any of its
  // boxes is in the picture. The camera is orthographic: the image of a box is the sum of the images of its three edges
  // (a zonotope in the screen's -1..1 square), tested against the screen's square on their five axes
  let farSide = null;
  const FAR_BOXES = [], fp = new THREE.Vector3();
  function boxInView(b) {
    fp.copy(b.min).project(camera);
    const o = [fp.x, fp.y], e = [[b.max.x, b.min.y, b.min.z], [b.min.x, b.max.y, b.min.z], [b.min.x, b.min.y, b.max.z]].map(([x, y, z]) => { fp.set(x, y, z).project(camera); return [fp.x - o[0], fp.y - o[1]]; });
    const c = [o[0] + (e[0][0] + e[1][0] + e[2][0]) / 2, o[1] + (e[0][1] + e[1][1] + e[2][1]) / 2];
    for (const n of [[1, 0], [0, 1], ...e.map(([x, y]) => [-y, x])]) {
      const r = e.reduce((sum, [x, y]) => sum + Math.abs(n[0] * x + n[1] * y), 0) / 2;
      if (Math.abs(n[0] * c[0] + n[1] * c[1]) > r + Math.abs(n[0]) + Math.abs(n[1])) return false;
    }
    return true;
  }
  function farTick() { if (farSide) { camera.updateMatrixWorld(); farSide.visible = FAR_BOXES.some(boxInView); } }

  // ---------- walls ----------
  const lvNow = (room) => (room && G().rooms[room] ? G().rooms[room].lv : 0);
  function sideMat(room, height) {
    if (!room) return wallMat(FACADE[0], FACADE[1], FACADE[2], height);
    const st = styleOf(room, lvNow(room)).wall;
    return wallMat(st[0], st[1], st[2], height);
  }
  function buildWalls() {
    for (const o of [...wallsG.children]) o.removeFromParent();
    if (TOY) return buildToyWalls({ g: wallsG, SEGS, WALL, H, FACADE, styleOf, lvNow, shopMat, winMat }); // (toywalls.js)
    const cap = M('#f4ecdc', { roughness: 0.7 }), passTop = M('#e6dccb', { roughness: 0.5 }), passBody = M('#a87d56');
    for (const s of SEGS) {
      const len = s.u1 - s.u0, mid = (s.u0 + s.u1) / 2;
      const outerFront = (!s.pos && s.neg) || (s.pos === 'terrace' && s.axis === 'z' && false);
      const exterior = !s.neg || !s.pos;
      const terraceSide = s.neg === 'terrace' || s.pos === 'terrace';
      let h = WALL.in;
      if (exterior) h = s.neg ? WALL.low : WALL.back; // (back / left outside walls tall, front / right ones cut low)
      if (exterior && s.neg === 'terrace') h = 0.0; // (the terrace has a fence instead)
      if (h <= 0) continue;
      const g = new THREE.Group(); wallsG.add(g);
      const at = (along, across, y, w, hh, d, mat, cast = true) => (s.axis === 'z' ? box(w, hh, d, mat, along, y, s.c + across, g, cast) : box(d, hh, w, mat, s.c + across, y, along, g, cast));
      if (s.kind === 'pass') { // a counter: the kitchen's side and top, the dining hall's side
        at(mid, 0, 0, len, H.counter, 0.42, passBody);
        at(mid, 0, H.counter, len, 0.07, 0.62, passTop);
        continue;
      }
      const t = WALL.t / 2;
      at(mid, -t / 2, 0, len, h, t, sideMat(s.neg, h));
      at(mid, t / 2, 0, len, h, t, sideMat(s.pos, h));
      at(mid, 0, h, len + 0.02, 0.1, WALL.t + 0.08, cap, false);
      if (terraceSide && !exterior && h > 1) { // windows onto the terrace
        const gl = M('#bfe3f5', { emissive: '#7fb6d6', emissiveIntensity: 0.25, roughness: 0.15, transparent: true, opacity: 0.75 });
        for (let u = s.u0 + 1.5; u < s.u1 - 1; u += 2.6) at(u, 0, 0.75, 1.4, 0.6, WALL.t + 0.04, gl, false);
      }
      void outerFront;
    }
    // door posts on every door (the street door gets a frame and an open door leaf)
    for (const d of P.DOORS) {
      if (d.shut) continue; // (the courier bay's doors: phase 4)
      const post = M('#7a5a40');
      const h = d.front ? 2.2 : WALL.in;
      for (const k of [-1, 1]) {
        if (d.axis === 'z') box(0.16, h, WALL.t + 0.1, post, d.x + k * d.w / 2, 0, d.z, wallsG);
        else box(WALL.t + 0.1, h, 0.16, post, d.x, 0, d.z + k * d.w / 2, wallsG);
      }
      if (d.front) {
        box(d.w + 0.3, 0.18, WALL.t + 0.1, post, d.x, h, d.z, wallsG);
        const leaf = box(0.08, 2.0, d.w * 0.9, M('#c4480f'), d.x - d.w / 2 + 0.05, 0, d.z - d.w * 0.45, wallsG); leaf.rotation.y = 0;
      }
    }
    // the shop window either side of the front door
    const glass = shopMat;
    const fr = M('#5b4636');
    for (const [x0, x1] of [[0.2, 2.1], [3.9, 10.8]]) {
      box(x1 - x0, 1.45, 0.05, glass, (x0 + x1) / 2, WALL.low + 0.1, P.BUILDING.z1, wallsG, false);
      box(x1 - x0, 0.08, 0.12, fr, (x0 + x1) / 2, WALL.low + 1.55, P.BUILDING.z1, wallsG);
      for (let x = x0; x <= x1 + 0.01; x += (x1 - x0) / Math.max(1, Math.round((x1 - x0) / 2.2))) box(0.08, 1.5, 0.1, fr, x, WALL.low, P.BUILDING.z1, wallsG);
    }
  }

  // ---------- rooms: floor + furniture per level and items ----------
  const roomGroups = {}; // room → { g, sig, tags }
  const pops = []; // { o, t }
  function sigOf(room) { const r = G().rooms[room]; return r.lv + '|' + Object.values(r.it).join(',') + '|' + (room === 'kitchen' ? S.menu(G()).length : '') + (cleared(room) ? '|c' : ''); }
  // a ruin cleared out by hand (sim.js FIX) has no junk left in it; while `held`, it keeps it (its game is on, or its
  // card: the junk goes once the camera is on the room, clearOut)
  const held = new Set();
  const cleared = (room) => { const r = G().rooms[room]; return r.lv === 0 && r.fix != null && !held.has(room); };
  function rebuildRoom(room, animate) {
    const R = P.ROOMS[room], old = roomGroups[room];
    const oldTags = old ? old.tags : null;
    if (old) { old.g.removeFromParent(); const i = floors.indexOf(old.floor); if (i >= 0) floors.splice(i, 1); }
    const g = new THREE.Group(); roomsG.add(g);
    const lv = lvNow(room), st = styleOf(room, lv);
    const w = R.x1 - R.x0, d = R.z1 - R.z0;
    const fl = TOY ? new THREE.Mesh(planeGeo(w, d), toyFloorMat(lv > 0 ? TOY_FLOOR[room] : 'screed', R.x0, R.z1, w, d) || floorMat(st.floor, w, d)) // (toy look: baked; a ruin's bare screed)
      : new THREE.Mesh(new THREE.PlaneGeometry(w, d), floorMat(st.floor, w, d));
    fl.rotation.x = -Math.PI / 2; fl.position.set((R.x0 + R.x1) / 2, 0.005, (R.z0 + R.z1) / 2); fl.receiveShadow = true; fl.userData.room = room;
    g.add(fl); floors.push(fl);
    if (!TOY) box(w, 0.14, d, M('#6f6253'), (R.x0 + R.x1) / 2, -0.14, (R.z0 + R.z1) / 2, g, false); // (toy look: left out: under the floor, never seen)
    const tags = new Set();
    const tag = (o, t) => { o.userData.tag = t; tags.add(t); return o; };
    FURNISH[room]?.(g, lv, G().rooms[room].it, tag);
    if (lv === 0) ruins(g, room, cleared(room));
    if (animate && old && lv === 0 && cleared(room)) fling(old.g);
    roomGroups[room] = { g, sig: sigOf(room), tags, floor: fl };
    if (animate) for (const o of g.children) if (o.userData.tag && (!oldTags || !oldTags.has(o.userData.tag))) { o.userData.s = o.scale.clone(); o.scale.setScalar(0.001); pops.push({ o, t: -Math.random() * 0.15 }); }
  }
  // the junk of a ruin just cleared out: one bit after another hops up, spins and shrinks away in a puff of dust
  const flung = [];
  function fling(old) {
    const bits = old.children.filter((o) => o.userData.junk).sort((a, b) => a.position.x + a.position.z - b.position.x - b.position.z);
    bits.forEach((o, i) => { dyn.add(o); flung.push({ o, t: -i * 0.07, s: o.scale.clone(), y: o.position.y, spin: (Math.random() - 0.5) * 9, puffed: false }); });
  }
  function flingTick(dt) {
    for (let i = flung.length - 1; i >= 0; i--) {
      const f = flung[i]; f.t += dt;
      if (f.t < 0) continue;
      if (!f.puffed) { f.puffed = true; const p = f.o.position; puffAt(p.x, p.z); }
      const t = Math.min(1, f.t / 0.55);
      f.o.position.y = f.y + Math.sin(t * Math.PI) * 1.1 + t * 0.6; f.o.rotation.y += f.spin * dt;
      f.o.scale.copy(f.s).multiplyScalar(Math.max(0.001, 1 - t * t));
      if (t >= 1) { f.o.removeFromParent(); flung.splice(i, 1); }
    }
  }
  function popTick(dt) {
    for (let i = pops.length - 1; i >= 0; i--) {
      const p = pops[i]; p.t += dt / 0.45;
      const t = Math.max(0, Math.min(1, p.t)), e = 1 + Math.sin(t * Math.PI) * 0.25 * (1 - t) * 2 - (1 - t) * (1 - t) * 1.0;
      p.o.scale.copy(p.o.userData.s).multiplyScalar(Math.max(0.001, t < 1 ? e : 1));
      if (p.t >= 1) { p.o.scale.copy(p.o.userData.s); pops.splice(i, 1); }
    }
  }

  // furniture pieces
  // a table for two: a small square one at first, round wooden ones, then the diner's round tables (a white cloth
  // on them indoors from level 4, a candle). Toy look, the dining hall: the kit's round diner table at every level,
  // ketchup, mustard and napkins in the middle of it (clear of the plates, 0.24 m either side)
  function table(lv, outdoor) {
    if (TOY && !outdoor && hasKit('diner')) { const g = new THREE.Group(), set = diner('table_setting'); set.position.y = H.table; g.add(diner('table_round'), set); return g; }
    const g = new THREE.Group();
    if (lv <= 1) g.add(piece('fbits', 'table_small', [0.9, KK, 0.9]));
    else if (lv === 2 || (outdoor && lv === 3)) g.add(piece('rbits', 'table_round_B', [0.33, KK, 0.33]));
    else g.add(piece('rbits', 'table_round_A_small', [0.64, KK, 0.64]));
    if (lv >= 4 && !outdoor) {
      cyl(0.5, 0.5, 0.03, M('#ffffff'), 0, H.table - 0.005, 0, g, 22); cyl(0.51, 0.53, 0.15, M('#ffffff', { roughness: 0.95 }), 0, H.table - 0.15, 0, g, 22);
      cyl(0.04, 0.05, 0.16, M('#d4a640', { metalness: 0.6, roughness: 0.3 }), 0, H.table, 0, g, 8); ball(0.07, M('#e2382b'), 0, H.table + 0.2, 0, g);
    }
    if (outdoor) {
      cyl(0.025, 0.025, 2.3, M('#e8e2d4'), 0, 0, 0, g, 6);
      const pm = new THREE.Mesh(new THREE.ConeGeometry(0.95, 0.4, 10, 1, true), SM({ side: THREE.DoubleSide, roughness: 0.8,
        map: canvasTex(128, 16, (gg, W) => { for (let k = 0; k < 10; k++) { gg.fillStyle = k % 2 ? '#fff3d6' : (lv >= 3 ? '#2f6f5b' : '#e2382b'); gg.fillRect(k * W / 10, 0, W / 10 + 1, 16); } }) }));
      pm.position.y = 2.45; pm.castShadow = true; g.add(pm);
      if (TOY) { const b = toyBlob(0.62, 0.4); b.scale.x = 1.9; b.renderOrder = -1; g.add(b); } // (toy look: a contact shadow under the table and its chairs, which have none of their own)
    }
    return g;
  }
  // a chair at a table, facing it (side: -1 left of the table, 1 right); better chairs with the comfort upgrades (toy
  // look, the dining hall: the kit's diner chairs, chair_diner_1..4, by the same steps)
  const CHAIRS = [['fbits', 'chair_A_wood'], ['rbits', 'chair_B'], ['rbits', 'chair_A'], ['fbits', 'chair_C']];
  function chair(lv, side, comfy, outdoor) {
    if (TOY && !outdoor && hasKit('diner')) { const c = diner(`chair_diner_${1 + Math.min(3, Math.floor(comfy / 5))}`); c.rotation.y = -side * Math.PI / 2; return c; }
    const [kit, name] = CHAIRS[Math.min(3, Math.floor(comfy / 5))];
    return piece(kit, name, KK, -side * Math.PI / 2);
  }
  // a potted plant; with flowers, a flowering bush in a pot
  function plant(g, x, z, s = 1, flowers = null) {
    let p;
    if (flowers) {
      p = new THREE.Group();
      cyl(0.2 * s, 0.16 * s, 0.4 * s, M('#c46a3f'), 0, 0, 0, p, 10);
      ball(0.36 * s, M('#3f8a3a'), 0, 0.72 * s, 0, p, 1, 1.25, 1);
      for (let i = 0; i < 5; i++) ball(0.07 * s, M(flowers), Math.cos(i * 1.3) * 0.22 * s, 0.85 * s + (i % 2) * 0.12 * s, Math.sin(i * 1.3) * 0.22 * s, p);
    } else p = piece('furniture', 'pottedPlant', KN * s, x * 0.7);
    p.position.set(x, 0, z); g.add(p);
    return p;
  }
  // a box left lying about: a cardboard box (open or shut) or a crate with its lid
  function crate(g, x, z, s = 0.6, ry = 0, y = 0) {
    const k = Math.round(x * 3 + z * 7) % 3;
    const c = k === 2 ? piece('rbits', 'crate', s / 2, ry) : piece('furniture', k ? 'cardboardBoxOpen' : 'cardboardBoxClosed', s / 0.28, ry);
    if (k === 2) { const lid = piece('rbits', 'crate_lid', 1); lid.position.y = 0.8; c.add(lid); }
    c.position.set(x, y, z); g.add(c);
    return c;
  }
  function plank(g, x, z, len, ry, tilt = 0.1, y = 0.05) { const p = box(len, 0.06, 0.22, M('#9c7a52'), x, y, z, g); p.rotation.set(0, ry, tilt); return p; }
  // (toy look) the ruins' junk from our own kit (outside.glb), each bit a piece of its own (a ruin cleared out flings them
  // one by one), at today's places and sizes: planks (1 m long in the kit, stretched to today's length; weathered ones
  // among them), the crate or the cardboard box today's crate() picks there (scaled by today's size), a heap of rubble for
  // each dust heap, weeds on the terrace, the tape across a door (1 m in the kit, stretched to today's)
  const bit = (name) => own('outside', name);
  function ruins(g, room, clear) {
    const R = P.ROOMS[room], w = R.x1 - R.x0, d = R.z1 - R.z0, cx = (R.x0 + R.x1) / 2, cz = (R.z0 + R.z1) / 2;
    const rnd = (i) => ((Math.sin(i * 91.7 + cx * 7.3 + cz * 3.1) + 1) / 2);
    const n0 = g.children.length;
    if (!clear) (outKit ? toyJunk : junk)();
    for (const o of g.children.slice(n0)) o.userData.junk = true;
    function junk() {
      for (let i = 0; i < 4 + Math.floor(w * d / 18); i++) plank(g, R.x0 + 0.8 + rnd(i) * (w - 1.6), R.z0 + 0.8 + rnd(i + 50) * (d - 1.6), 1.2 + rnd(i + 9), rnd(i + 3) * 3, (rnd(i + 7) - 0.5) * 0.4);
      for (let i = 0; i < 2 + Math.floor(w * d / 30); i++) { const s = 0.45 + rnd(i + 20) * 0.35; crate(g, R.x0 + 0.9 + rnd(i + 30) * (w - 1.8), R.z0 + 0.9 + rnd(i + 40) * (d - 1.8), s, rnd(i + 11)); }
      for (let i = 0; i < 3; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.45, 9, 6, 0, Math.PI * 2, 0, Math.PI / 2), M('#8f8576')); m.scale.set(1.3, 0.35, 1); m.position.set(R.x0 + 1 + rnd(i + 60) * (w - 2), 0, R.z0 + 1 + rnd(i + 70) * (d - 2)); g.add(m); }
      if (R.outdoor) for (let i = 0; i < 8; i++) ball(0.18, M('#6f9a43'), R.x0 + 0.5 + rnd(i + 80) * (w - 1), 0.05, R.z0 + 0.5 + rnd(i + 90) * (d - 1), g, 1.4, 0.6, 1.2);
    }
    function toyJunk() {
      for (let i = 0; i < 4 + Math.floor(w * d / 18); i++) {
        const p = placed(g, bit(i % 3 === 2 ? 'junk_plank_2' : 'junk_plank'), R.x0 + 0.8 + rnd(i) * (w - 1.6), 0.05, R.z0 + 0.8 + rnd(i + 50) * (d - 1.6));
        p.scale.x = 1.2 + rnd(i + 9); p.rotation.set(0, rnd(i + 3) * 3, (rnd(i + 7) - 0.5) * 0.4);
      }
      for (let i = 0; i < 2 + Math.floor(w * d / 30); i++) {
        const s = 0.45 + rnd(i + 20) * 0.35, x = R.x0 + 0.9 + rnd(i + 30) * (w - 1.8), z = R.z0 + 0.9 + rnd(i + 40) * (d - 1.8);
        placed(g, bit(['junk_box', 'junk_box_open', 'junk_crate'][Math.round(x * 3 + z * 7) % 3]), x, 0, z, rnd(i + 11), s); // (crate()'s pick)
      }
      for (let i = 0; i < 3; i++) placed(g, bit('junk_heap'), R.x0 + 1 + rnd(i + 60) * (w - 2), 0, R.z0 + 1 + rnd(i + 70) * (d - 2), rnd(i + 65) * 6);
      if (R.outdoor) for (let i = 0; i < 8; i++) placed(g, bit('junk_weeds'), R.x0 + 0.5 + rnd(i + 80) * (w - 1), 0, R.z0 + 0.5 + rnd(i + 90) * (d - 1), rnd(i + 85) * 6);
    }
    // tape across the way in
    const tape = M('#f2c230', { roughness: 0.5 });
    for (const dr of P.DOORS) if (dr.a === room || dr.b === room) {
      const o = dr.a === room ? dr.b : dr.a; if (o === 'street' || lvNow(o) === 0) continue;
      if (outKit) { const t = placed(g, bit('junk_tape'), dr.x, 0.94, dr.z); t.scale.x = dr.w + 0.1; if (dr.axis === 'z') t.rotation.z = 0.15; else t.rotation.set(0.15, Math.PI / 2, 0); continue; }
      const t = dr.axis === 'z' ? box(dr.w + 0.1, 0.08, 0.03, tape, dr.x, 0.9, dr.z, g, false) : box(0.03, 0.08, dr.w + 0.1, tape, dr.x, 0.9, dr.z, g, false);
      t.rotation[dr.axis === 'z' ? 'z' : 'x'] = 0.15;
    }
  }

  // (toy look) the dining hall's things from the kit, at today's levels: potted plants (by the front wall, the one on
  // the right kept clear of the manager's spot at 20.3, 16.3), flowering ones from level 3; pictures from level 2 on
  // the left wall (the camera never sees the right one's face) inside its cream band, clear of the waiters' station
  // and of the post of the door to the cashier (14.28..14.5); the waiters' station from level 3 at the end of the
  // pass, against the wall (no route, aisle or spot comes within 0.4 m of it); the three pendant lamps from level 4
  // where toyLampList lights them at night
  const PENDANTS = [-3.5, 0, 3.5].map((x) => [14 + x, 12.5]);
  const BAND = { y0: 0.92, y1: WALL.in - 0.03, pad: 0.015 }; // (toywalls.js: a 1.5 m wall's cream band, from the chrome trim to the cap)
  // the box round a kit piece as placed (in its parent's space), its contact card left out
  function bodyBox(o) {
    const b = new THREE.Box3(), card = toyShadow();
    o.updateMatrix(); o.updateMatrixWorld(true);
    const inv = o.parent ? new THREE.Matrix4().copy(o.parent.matrixWorld).invert() : null;
    o.traverse((m) => { if (m.isMesh && m.material !== card) { m.geometry.computeBoundingBox(); const k = m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld); if (inv) k.applyMatrix4(inv); b.union(k); } });
    return b;
  }
  function dinerDecor(g, lv) {
    const R = P.ROOMS.dining, wallX = R.x0 + WALL.t / 2; // (the left wall's face)
    const at = (name, x, y, z, ry = 0) => { const p = diner(name); p.position.set(x, y, z); p.rotation.y = ry; g.add(p); return p; };
    if (lv >= 2) for (const [x, z] of [[7.6, 16.4], [19.55, 16.45]]) at('plant_pot', x, 0, z);
    if (lv >= 3) for (const [x, z] of [[7.6, 12.0], [20.4, 12.6]]) at('plant_pot_flowers', x, 0, z);
    if (lv >= 2) for (const [name, z] of [['picture_large', 10.75], ['picture_medium', 12.35], ['picture_small', 13.55]]) {
      const p = at(name, wallX + 0.003, 0, z, Math.PI / 2);
      p.traverse((o) => { if (o.isMesh) o.castShadow = false; }); // (flat on a wall the key never lights)
      const b = bodyBox(p), h = b.max.y - b.min.y, fit = Math.min(1, (BAND.y1 - BAND.y0 - 2 * BAND.pad) / h);
      p.scale.setScalar(fit); // (a picture taller than the band is shown smaller)
      p.position.y = (BAND.y0 + BAND.y1) / 2 - ((b.min.y + b.max.y) / 2) * fit;
    }
    if (lv >= 3) { const st = at('waiter_station', 0, 0, 9.25, Math.PI / 2); st.position.x = wallX + 0.01 - bodyBox(st).min.x; } // (its back to the wall)
    if (lv >= 4) for (const [x, z] of PENDANTS) at('pendant_lamp', x, 2.9, z);
  }

  // (toy look) the back of the kitchen from our own kit (kitchen.glb), at today's places and levels: the fridges (a
  // second from level 2, decorated from 3, both from 4), the counter run (the sink's splash from level 2, things on the
  // counters), the shelf over the sink, a crate of vegetables more each level, the prep table; from level 3 a fifth
  // counter with the stock pot under two wall cabinets. The wall pieces hang from the back wall's face, their bottom
  // (the shelf: its board) at 1.32 m, over the splash and the things on the counters.
  // None of it moves or pops, so it is merged into one mesh per material (the kit's body and its cards: two draws for
  // the lot instead of two a piece), once per level (the room is rebuilt at every upgrade bought in it)
  const KBACK = 0.15 + KST; // (the back row's centres: 0.63 m out from the back wall's face, as today's pieces)
  const kitchenRows = new Map(); // level → [mesh per material]
  function kitchenBack(g, lv) {
    if (!kitchenRows.has(lv)) { const tmp = new THREE.Group(); kitchenPieces(tmp, lv); kitchenRows.set(lv, mergeByMaterial(tmp)); }
    for (const m of kitchenRows.get(lv)) g.add(m.clone());
  }
  // the meshes under `root` (their transforms baked) → one mesh per material; the kit's geometry is indexed, with the
  // same attributes on every piece
  function mergeByMaterial(root) {
    root.updateMatrixWorld(true);
    const byMat = new Map(), out = [];
    root.traverse((o) => { if (o.isMesh) { if (!byMat.has(o.material)) byMat.set(o.material, []); byMat.get(o.material).push(o.geometry.clone().applyMatrix4(o.matrixWorld)); } });
    for (const [mat, gs] of byMat) {
      const names = Object.keys(gs[0].attributes), nv = gs.reduce((n, q) => n + q.attributes.position.count, 0), idx = [], g = new THREE.BufferGeometry();
      for (const name of names) {
        const s = gs[0].attributes[name].itemSize, arr = new Float32Array(nv * s);
        let v0 = 0;
        const get = ['getX', 'getY', 'getZ', 'getW'].slice(0, s);
        for (const q of gs) { const a = q.attributes[name]; for (let i = 0; i < a.count; i++) get.forEach((f, k) => { arr[(v0 + i) * s + k] = a[f](i); }); v0 += a.count; }
        g.setAttribute(name, new THREE.BufferAttribute(arr, s));
      }
      let v0 = 0;
      for (const q of gs) { for (let i = 0; i < q.index.count; i++) idx.push(q.index.getX(i) + v0); v0 += q.attributes.position.count; q.dispose(); }
      g.setIndex(idx); g.computeBoundingSphere();
      const m = new THREE.Mesh(g, mat), card = mat === toyShadow();
      m.castShadow = m.receiveShadow = !card; if (card) m.renderOrder = -1;
      out.push(m);
    }
    return out;
  }
  function kitchenPieces(g, lv) {
    const at = (name, x, z = KBACK, ry = 0) => { const p = own('kitchen', name); p.position.set(x, 0, z); p.rotation.y = ry; g.add(p); return p; };
    const wall = (name, x) => { const p = own('kitchen', name); p.position.set(x, 1.32 - (p.userData.bottom ?? p.userData.board ?? 0), WALL.t / 2 + 0.003); g.add(p); };
    at(lv >= 3 ? 'fridge_3' : lv >= 2 ? 'fridge_2' : 'fridge_1', 20.15);
    if (lv >= 2) at(lv >= 4 ? 'fridge_3' : 'fridge_1', 18.85);
    at(lv >= 3 ? 'counter_mixer' : 'counter', 17.55);
    at(lv >= 2 ? 'counter_sink_splash' : 'counter_sink', 16.29);
    at(lv >= 2 ? 'counter_board' : 'counter', 15.03);
    if (lv >= 2) at('counter_rack', 13.77);
    wall(lv >= 3 ? 'shelf_deco' : 'shelf', 15.6);
    ['crate_tomatoes', 'crate_lettuce', 'crate_onions', 'crate_potatoes'].slice(0, 1 + lv)
      .forEach((name, k) => at(name, 7.75 + (k % 2) * 0.72, 0.55 + Math.floor(k / 2) * 0.72, [0.05, -0.04, -0.03, 0.06][k]));
    at(lv >= 2 ? 'prep_table_deco' : 'prep_table', 9.6, 3.15);
    if (lv >= 3) { at('counter_pot', 12.51); wall('wall_cabinet', 12.51); wall('wall_cabinet', 13.77); }
  }
  // (toy look) a station from our own kit (station_<dish>: its front, +z, to the pass, unturned; extras `top`, the
  // height the food stands at, and `post`, the foot of the picture's post) with today's food on it:
  // [food, size, x, z, ry, height over `top`]
  const TOY_FOOD = {
    burger: [['meat-patty', 0.26, -0.27, -0.25], ['meat-patty', 0.26, 0.27, 0.25], ['meat-patty', 0.26, 0.27, -0.25]], // (the cloche at -0.27, 0.22)
    hotdog: [['hot-dog', 0.34, 0.1, -0.05, 0.2]],
    doner: [['sandwich', 0.26, 0.45, -0.2, 0.4]],
    pizza: [['pizza', 0.5, 0, 0.37]], // (on the peel in front of the oven's mouth)
    noodle: [['frying-pan', 0.5, 0, -0.05, 0.6], ['chinese', 0.22, 0.4, 0.3, 0, -0.08]],
    fish: [['fries', 0.2, 0.3, -0.05], ['fish', 0.26, 0.45, 0.15, 1.2]],
    sushi: [['cutting-board-japanese', 0.55, -0.2, 0], ...[-0.35, -0.22, -0.09].map((x) => ['maki-salmon', 0.1, x, -0.05, 0, 0.04]), ['sushi-salmon', 0.12, 0.38, -0.05]],
    icecream: [['ice-cream', 0.18, -0.25, -0.44], ['ice-cream-cup', 0.16, 0.25, -0.44]], // (on the shelf behind the tubs)
  };
  function toyStation(dish) {
    if (toyMeals) return mealStation(dish);
    const g = new THREE.Group(), s = own('kitchen', `station_${dish}`), { top, post } = s.userData;
    g.add(s);
    for (const [name, size, x, z, ry = 0, dy = 0] of TOY_FOOD[dish] || []) { const n = food(name, size); n.position.set(x, top + dy, z); n.rotation.y = ry; g.add(n); }
    dishPost(g, dish, post[0], post[1], post[2]);
    return g;
  }

  // (toy look) with our own food (the meals kit): the station, the food cooking on it (`prep_<dish>`, made at the
  // station's origin) and the dish's sign on its post (`dish_sign` at the station's `post`) merged into one mesh per
  // material, once per dish (two draws a station: the body, its card), and the sign's picture on a disc over its cream
  // face (assets/toylook/sign-<dish>.webp: the dish rendered from our own kit; one material a dish)
  const stationRows = new Map(), signFaces = new Map();
  let signGeo = null;
  function mealStation(dish) {
    const g = new THREE.Group();
    if (!stationRows.has(dish)) {
      const tmp = new THREE.Group(), st = own('kitchen', `station_${dish}`), sign = own('meals', 'dish_sign');
      sign.position.fromArray(st.userData.post);
      tmp.add(st, own('meals', `prep_${dish}`), sign);
      stationRows.set(dish, mergeByMaterial(tmp));
    }
    for (const m of stationRows.get(dish)) g.add(m.clone());
    const post = getNode('kitchen', `station_${dish}`).userData.post, ex = getNode('meals', 'dish_sign').userData;
    if (!signGeo) signGeo = new THREE.CircleGeometry(ex.face_r, 24);
    if (!signFaces.has(dish)) signFaces.set(dish, toyMaterial({ map: SIGN_TEX[dish] || null, color: SIGN_TEX[dish] ? '#ffffff' : '#fbf3e2', roughness: 0.4 }));
    const face = new THREE.Mesh(signGeo, signFaces.get(dish));
    face.position.set(post[0] + ex.face[0], post[1] + ex.face[1], post[2] + ex.face[2]); face.rotation.set(-ex.face_tilt, ex.face_yaw, 0, 'YXZ');
    face.receiveShadow = true;
    g.add(face);
    return g;
  }

  // (toy look) the entrance and the cashier from our own kit (front.glb), at today's places, footprints and levels. The
  // entrance: a booth bench for two where each of today's sofas stands (cushioned from level 3), the host's podium
  // (dressed from level 3), the rug (striped from 2), the menu stand by the door, the menu on the wall (in the band of
  // the wall facing the terrace, as today: the camera never sees its face), the plants (flowering in today's five
  // colours from decor 2, the palette's: it has no purple, so blue). The cashier: the counter's four modules (the
  // level-3 one second from the far end, the rounded one at the end the camera sees), the registers on it, ketchup and
  // mustard from level 2, the cake case on its own feet where today's floats at the counter's end (its cakes our own:
  // the food kit's are a thousand triangles each), the queue's posts (no rope: the walks into the line cross between
  // them), the plant.
  // What never moves or pops is merged per room and level, as the kitchen's back row (kitchenBack)
  const FLOWERS = ['pink', 'yellow', 'white', 'red', 'blue'];
  const front = (name) => own('front', name);
  const frontRows = new Map(); // 'room:level' → [mesh per material]
  function frontStatic(g, key, build, cast = true) { // (cast: false keeps it out of the shadow pass)
    if (!frontRows.has(key)) { const tmp = new THREE.Group(); build(tmp); const ms = mergeByMaterial(tmp); if (!cast) for (const m of ms) m.castShadow = false; frontRows.set(key, ms); }
    for (const m of frontRows.get(key)) g.add(m.clone());
  }
  const placed = (g, p, x, y, z, ry = 0, s = 1) => { p.position.set(x, y, z); p.rotation.y = ry; p.scale.setScalar(s); g.add(p); return p; };
  // a potted plant of the front rooms: flowering in one of the five colours, or the dining hall's plain one
  const frontPlant = (k) => (k == null ? diner('plant_pot') : front(`plant_flowers_${FLOWERS[k]}`));
  function frontEntrance(g, lv, it, tag) {
    const nb = lv > 0 ? it.benches : 0;
    for (let b = 0; b < nb; b++) { // (the seats 0.8 m apart, 0.05 m behind the bench's middle: P.BENCH_SEATS)
      const s0 = P.BENCH_SEATS[b * 2], s1 = P.BENCH_SEATS[b * 2 + 1], along = b < 3;
      const bg = tag(new THREE.Group(), `bench:${b}`); bg.position.set((s0.x + s1.x) / 2, 0, (s0.z + s1.z) / 2); g.add(bg);
      placed(bg, front(lv >= 3 ? 'bench_cushions' : 'bench'), along ? 0.05 : 0, 0, along ? 0 : 0.05, along ? Math.PI / 2 : 0);
    }
    if (!lv) return;
    frontStatic(g, 'entrance:' + Math.min(lv, 3), (t) => {
      placed(t, front(lv >= 3 ? 'host_stand_3' : 'host_stand'), 7.2, 0, 21.4);
      placed(t, front(lv >= 2 ? 'rug_stripes' : 'rug'), 3, 0.001, 20.4);
      placed(t, front('menu_stand'), 4.5, 0, 22.3, -0.5);
      placed(t, front('menu_board'), P.ROOMS.entrance.x1 - WALL.t / 2 - 0.003, (BAND.y0 + BAND.y1) / 2, 19.2, -Math.PI / 2);
    });
    const dec = it.decor, spots = [[0.6, 22.5], [10.3, 17.6], [10.3, 22.4], [4.6, 17.6], [8.8, 22.4]];
    spots.slice(0, 1 + Math.min(4, Math.floor(dec / 3))).forEach(([x, z], i) => {
      const pg = tag(new THREE.Group(), `plant:${i}`); pg.position.set(x, 0, z); g.add(pg);
      pg.add(frontPlant(dec >= 2 ? i : null));
    });
  }
  // the glass over the cakes: see-through (the kit's material is opaque), casting no shadow; no vertex colours, so it
  // shares the program of the windows' glass
  let domeMat = null;
  function frontCashier(g, lv, it, tag) {
    if (!lv) return;
    const ctop = 0.62, H2 = Math.PI / 2;
    frontStatic(g, 'cashier:' + Math.min(lv, 3), (t) => {
      for (let k = 0; k < 4; k++) placed(t, front(k === 3 ? 'cash_counter_end' : k === 1 && lv >= 3 ? 'cash_counter_3' : 'cash_counter'), 1.59, 0, 9.775 + k * 1.35, H2);
      if (lv >= 2) placed(t, front('condiments'), 1.65, ctop, 9.28, H2);
      for (let k = 0; k < 4; k++) placed(t, front(lv >= 3 ? 'queue_post_3' : 'queue_post'), 5.1, 0, 11.0 + k * 1.3);
      placed(t, frontPlant(lv >= 2 ? 0 : null), 6.4, 0, 9.0, 0, 0.9);
    });
    for (let r = 0; r < Math.min(it.registers, P.REGISTERS.length); r++) {
      const rg = tag(new THREE.Group(), `reg:${r}`); rg.position.set(1.55, ctop, P.REGISTERS[r]); g.add(rg);
      placed(rg, front('register'), 0, 0, 0, H2);
    }
    if (it.upsell > 0) {
      const cd = tag(new THREE.Group(), 'cakes'); cd.position.set(1.6, 0, 14.9); g.add(cd);
      const cs = placed(cd, front('cake_case'), 0, 0, 0, H2), y = cs.userData.plate ?? ctop;
      placed(cd, front(it.upsell >= 5 ? 'cake_birthday' : 'cake'), 0, y, 0, H2);
      const dome = placed(cd, front('cake_dome'), 0, y, 0, H2);
      domeMat ||= toyMat('#e3e8ee', { transparent: true, opacity: 0.3, roughness: 0.1, depthWrite: false });
      dome.traverse((o) => { if (o.isMesh) { o.material = domeMat; o.castShadow = false; } });
    }
  }

  // (toy look) the office, the staff room, the terrace and the courier bay from our own kit (rooms.glb) and the other kits'
  // pieces they reuse (the dining hall's plant and picture, the kitchen's counter and shelf, the entrance's bench as the
  // staff room's sofa), at today's places, footprints and levels. The office: the dust-sheeted desk at level 0; the desk
  // with the computer, the owner's chair, the bookcase (full from level 2), the gold frame round Uncle Ferdi's portrait
  // (the portrait is today's picture), the safe, the standing lamp, the plant; the oval rug of each level from 2, the
  // armchair and the low table from 3, the television from 4. The staff room: a locker per slot bought (dressed from level
  // 3), the wooden table with three bistro chairs and a mug, the coffee counter (the kitchen's) and its machines, the
  // uniform rack, the plant; the sofa (cushioned from 4), its rug and the picture from 2, the television from 3. The
  // terrace: per table a wooden table (enamel-topped from level 4), two bistro chairs by the parasols bought and a parasol
  // (dressed from level 3); the hedges along the street and the alley (in bloom from 3), the posts and the string lights
  // from 2. The bay: the bag counter and shelf (the kitchen's), the sign, the app's kiosk, the tyres, the hazard stripe;
  // the tool chest from 2, the helmet rack from 3.
  // What never moves or pops is merged per room and level (frontStatic); the terrace's table sets pop in when bought, so
  // they stay one group a table, each the same two merged meshes (body, cards) per kind of set; the lockers, the coffee
  // machines and the uniform rack stay pieces of their own
  const room = (name) => own('rooms', name);
  const H2 = Math.PI / 2;
  const backTo = (p, z) => { p.position.z += z - bodyBox(p).min.z; return p; }; // (its back on a wall's face at z)
  const portrait = {}; // (the portrait's plane and picture, made once)
  function backOffice(g, lv) {
    const face = WALL.t / 2 + 0.003; // (the back wall's face)
    frontStatic(g, 'office:' + Math.min(lv, 5), (t) => {
      if (!lv) { placed(t, room('desk_sheet'), 3.2, 0, 3.2); return; }
      if (lv >= 2) placed(t, room(`rug_oval_${Math.min(lv, 5)}`), 3.2, 0.001, 3.4);
      placed(t, room('office_desk'), 3.2, 0, 3.45);
      placed(t, room('desk_chair'), 3.2, 0, 2.05);
      backTo(placed(t, room(lv >= 2 ? 'bookcase_full' : 'bookcase'), 5.5, 0, 0), face);
      const fr = room('portrait_frame'); placed(t, fr, 2.4, 1.85 - (fr.userData.frame ?? 0), face);
      placed(t, room('safe'), 0.6, 0, 6.8, H2);
      placed(t, room('floor_lamp'), 0.65, 0, 0.75);
      placed(t, diner('plant_pot'), 6.3, 0, 7.3);
      if (lv >= 3) { placed(t, room('armchair'), 1.0, 0, 4.6, H2); placed(t, room('low_table'), 1.05, 0, 3.3, H2); }
      if (lv >= 4) placed(t, room('tv_console'), 6.5, 0, 2.6, -H2);
    });
    if (!lv) return;
    portrait.geo ||= planeGeo(0.95, 0.95); portrait.mat ||= SM({ map: artTexture('ferdi'), roughness: 0.7 });
    const fr = new THREE.Mesh(portrait.geo, portrait.mat); fr.position.set(2.4, 1.85, 0.17); g.add(fr);
  }
  function backStaff(g, lv, it, tag) {
    if (!lv) return;
    for (let k = 0; k < Math.min(it.lockers, P.LOCKER_SLOTS.length); k++) { // (their backs on the wall, 0.2 m behind the slot)
      const L = P.LOCKER_SLOTS[k], lg = tag(new THREE.Group(), `locker:${k}`);
      lg.position.set(L.x - Math.sin(L.ry) * 0.2, 0, L.z - Math.cos(L.ry) * 0.2); lg.rotation.y = L.ry; g.add(lg);
      lg.add(room(lv >= 3 ? 'locker_3' : 'locker'));
    }
    const wallZ = P.ROOMS.staff.z0 + WALL.t / 2 + 0.003; // (the back wall's face)
    frontStatic(g, 'staff:' + Math.min(lv, 4), (t) => {
      placed(t, room('table_wood'), 25.0, 0, 13.4);
      for (const [dx, dz, ry] of [[-0.75, 0, H2], [0.75, 0, -H2], [0, 0.75, Math.PI]]) placed(t, room('chair_bistro'), 25.0 + dx, 0, 13.4 + dz, ry);
      placed(t, room('mug'), 25.2, H.table, 13.3);
      placed(t, own('kitchen', 'counter'), 26.6, 0, P.ROOMS.staff.z0 + KBACK); // (the coffee counter: the kitchen's, flush with the wall)
      placed(t, diner('plant_pot'), 27.4, 0, 16.5, 0, 0.9);
      if (lv >= 2) {
        placed(t, front(lv >= 4 ? 'bench_cushions' : 'bench'), 27.25, 0, 15.4, -H2); // (the sofa: the entrance's booth bench)
        placed(t, room('rug_staff'), 25.2, 0.001, 15.4);
        const p = placed(t, diner('picture_large'), 25.55, 0, wallZ); // (in the wall's cream band, as the dining hall's)
        const b = bodyBox(p); p.position.y = (BAND.y0 + BAND.y1) / 2 - (b.min.y + b.max.y) / 2;
      }
      if (lv >= 3) placed(t, room('tv_cabinet'), 24.0, 0, 16.5, Math.PI);
    });
    if (it.coffee > 0) tag(placed(g, room('coffee_machine'), 26.4, KST, 8.55), 'coffee');
    if (it.coffee >= 5) placed(g, room('coffee_machine'), 27.0, KST, 8.55);
    if (it.uniforms > 0) tag(placed(g, room('coat_rack_uniforms'), 27.4, 0, 12.0), 'rack');
  }
  const terraceSets = new Map(); // 'level:tier' → [mesh per material]: a table, its two chairs, its parasol
  let festoonGlow = null; // (the string lights' glow at night: made once, moved into each rebuilt terrace)
  function backTerrace(g, lv, it, tag) {
    if (!lv) return;
    const tier = Math.min(2, Math.floor(it.parasols * 2 / 5)), key = Math.min(lv, 4) + ':' + tier; // (today's chair steps, the top two as one)
    if (!terraceSets.has(key)) {
      const t = new THREE.Group();
      placed(t, room(lv >= 4 ? 'table_wood_4' : 'table_wood'), 0, 0, 0);
      for (const s of [-1, 1]) placed(t, room(['chair_bistro', 'chair_bistro_2', 'chair_bistro_3'][tier]), s * 0.72, 0, 0, -s * H2);
      placed(t, room(lv >= 3 ? 'parasol_3' : 'parasol'), 0, H.table, 0);
      terraceSets.set(key, mergeByMaterial(t));
    }
    for (let i = 0; i < Math.min(it.tables, P.TABLES.terrace.length); i++) {
      const tb = P.TABLES.terrace[i], tg = tag(new THREE.Group(), `table:${i}`); tg.position.set(tb.x, 0, tb.z); g.add(tg);
      for (const m of terraceSets.get(key)) tg.add(m.clone());
    }
    frontStatic(g, 'terrace:' + Math.min(lv, 3), (t) => { // the hedges along the street and the alley, the string lights' posts
      const hedge = lv >= 3 ? 'hedge_flowers' : 'hedge';
      for (let x = 11.6; x < 27.6; x += 2.0) placed(t, room(hedge), x + 0.8, 0, 22.7);
      for (let z = 17.6; z < 22; z += 2.0) placed(t, room(hedge), 27.7, 0, z + 0.8, H2);
      if (lv >= 2) for (const x of [11.6, 27.6]) placed(t, room('light_post'), x, 0, 20.25);
    });
    if (lv >= 2) { // the string lights, out of the shadow pass (their cable's shadow read as a crack in the deck), their bulbs' glow at night
      const y = (getNode('rooms', 'light_post')?.userData.hook ?? 2.62) - (getNode('rooms', 'string_lights')?.userData.hook ?? 0);
      frontStatic(g, 'festoon', (t) => placed(t, room('string_lights'), 19.6, y, 20.25), false);
      festoonGlow ||= glow((getNode('rooms', 'string_lights')?.userData.bulbs_at || []).map(([x, by, z]) => [19.6 + x, y + by, 20.25 + z]), 0.32);
      g.add(festoonGlow);
    }
  }
  function backBay(g, lv) {
    if (!lv) return;
    const face = WALL.t / 2 + 0.003; // (the back wall's face)
    frontStatic(g, 'bay:' + Math.min(lv, 3), (t) => {
      placed(t, own('kitchen', 'counter'), 22.7, 0, KBACK); // (the bag counter and its shelf: the kitchen's, hung as there)
      const sh = own('kitchen', 'shelf'); placed(t, sh, 22.7, 1.32 - (sh.userData.board ?? 0), face);
      const sg = room('delivery_sign'); placed(t, sg, 25.6, 2.1 - ((sg.userData.bottom ?? -0.3) + 0.3), face);
      placed(t, room('app_stand'), 21.8, 0, 7.2, H2 - 0.4); // (its screen to the room)
      placed(t, room('tyres'), 27.4, 0, 7.4);
      placed(t, room('hazard_stripe'), 27.7, 0.001, 4.4); // (at the garage door)
      if (lv >= 2) backTo(placed(t, room('tool_chest'), 27.3, 0, 0), face);
      if (lv >= 3) placed(t, room('coat_rack_helmets'), 21.6, 0, 1.0, Math.PI);
    });
  }

  const FURNISH = {
    entrance(g, lv, it, tag) {
      if (TOY && hasKit('front')) return frontEntrance(g, lv, it, tag); // (toy look: our own kit; it didn't load: today's things)
      const nb = lv > 0 ? it.benches : 0;
      // benches: seats 0-5 along the left wall (three benches), 6-9 along the back (two)
      for (let b = 0; b < nb; b++) {
        const s0 = P.BENCH_SEATS[b * 2], s1 = P.BENCH_SEATS[b * 2 + 1];
        const bg = tag(new THREE.Group(), `bench:${b}`); g.add(bg);
        const x = (s0.x + s1.x) / 2, z = (s0.z + s1.z) / 2, along = b < 3;
        bg.position.set(x, 0, z);
        // (a sofa for two against the wall: plain, then with cushions)
        const sofa = piece('fbits', lv >= 3 ? 'couch_pillows' : 'couch', [0.9 * KK, KK, KK], along ? Math.PI / 2 : 0);
        sofa.position.set(along ? 0.05 : 0, 0, along ? 0 : 0.05); bg.add(sofa);
      }
      if (!lv) return;
      // the host stand, a rug, plants (flowers with the decor level), a menu board and a menu stand by the door
      box(0.7, 0.8, 0.45, M(lv >= 3 ? '#5a3424' : '#8a6d4f'), 7.2, 0, 21.4, g); box(0.8, 0.05, 0.55, M('#3a2a20'), 7.2, 0.8, 21.4, g);
      const rug = piece('fbits', lv >= 2 ? 'rug_rectangle_stripes_A' : 'rug_rectangle_B', [1.2, 0.3, 1.3], Math.PI / 2); rug.position.set(3, 0.004, 20.4); g.add(rug);
      const stand = piece('rbits', 'menu', KK * 1.8, -0.5); stand.position.set(4.5, 0, 22.3); g.add(stand);
      const dec = it.decor;
      const spots = [[0.6, 22.5], [10.3, 17.6], [10.3, 22.4], [4.6, 17.6], [8.8, 22.4]];
      spots.slice(0, 1 + Math.min(4, Math.floor(dec / 3))).forEach(([x, z], i) => tag(plant(g, x, z, 1, dec >= 2 ? ['#ff6fae', '#ffcf3f', '#ffffff', '#e2382b', '#9b5de5'][i] : null), `plant:${i}`));
      const mb = box(0.08, 1.0, 0.75, M('#2b2a2a'), 10.75, 0.8, 19.2, g); mb.castShadow = false;
    },
    dining(g, lv, it, tag) {
      const n = Math.min(it.tables, P.TABLES.dining.length);
      for (let i = 0; i < n; i++) {
        const t = P.TABLES.dining[i];
        const tg = tag(new THREE.Group(), `table:${i}`); tg.position.set(t.x, 0, t.z); g.add(tg);
        tg.add(table(lv, false));
        for (const s of [-1, 1]) { const c = chair(lv, s, it.comfort); c.position.set(s * 0.72, 0, 0); tg.add(c); }
      }
      if (TOY && hasKit('diner')) return dinerDecor(g, lv); // (the kit didn't load: today's things)
      // plants and pictures by level; the waiters' station by the pass
      if (lv >= 2) for (const [x, z] of [[7.6, 16.4], [20.4, 16.4]]) plant(g, x, z, 1);
      if (lv >= 3) for (const [x, z] of [[7.6, 12.0], [20.4, 12.6]]) plant(g, x, z, 0.8, '#ffcf3f');
      // pictures on the side walls
      if (lv >= 2) for (const [x, z, ry, name] of [[7.16, 10.6, Math.PI / 2, 'pictureframe_large_A'], [7.16, 14.4, Math.PI / 2, 'pictureframe_medium'], [20.84, 14.2, -Math.PI / 2, 'pictureframe_large_A'], [20.84, 15.6, -Math.PI / 2, 'pictureframe_small_A']]) {
        const pic = piece('fbits', name, KK * 1.1, ry); pic.position.set(x, 0.95, z); g.add(pic);
      }
      if (lv >= 4) { const ch = new THREE.Group(); ch.position.set(14, 2.9, 12.5); g.add(ch); for (const x of [-3.5, 0, 3.5]) { cyl(0.01, 0.01, 0.9, M('#333'), x, -0.9, 0, ch, 4); ball(0.22, M('#ffe7a8', { emissive: '#ffcf6b', emissiveIntensity: 0.8 }), x, -0.95, 0, ch, 1, 0.7, 1); } }
    },
    kitchen(g, lv, it, tag) {
      // the stations along the pass (one per dish on the menu), a grey one where the next can go
      const menu = S.menu(G());
      S.DISHES.forEach((d, i) => {
        const L = it[`st:${d.id}`];
        if (!L) {
          if (i === menu.length && S.capOf(G(), 'kitchen', `st:${d.id}`) > 0) {
            const ghost = SM({ color: '#ffffff', transparent: true, opacity: 0.3, depthWrite: false });
            if (TOY && hasKit('kitchen')) { // (toy look: the kit's plain counter, as a ghost, on the floor)
              const gh = new THREE.Mesh(ownGeo('kitchen', 'counter'), ghost); gh.position.set(P.STATION_X(i), 0, P.STATION_Z - 0.07); g.add(gh);
              return;
            }
            const gh = new THREE.Mesh(boxGeo(2 * KST, KST, 2 * KST), ghost);
            gh.position.set(P.STATION_X(i), KST / 2, P.STATION_Z - 0.07); g.add(gh);
          }
          return;
        }
        const s = tag(stationModel(d.id, lv, L), `st:${d.id}`); s.position.set(P.STATION_X(i), 0, P.STATION_Z); g.add(s);
      });
      // the back of the kitchen (against the wall, facing the room): fridges, counters with a sink, a shelf, crates of
      // vegetables, a prep table; a little more of everything with the level
      if (TOY && hasKit('kitchen')) return kitchenBack(g, lv); // (toy look: our own kit; it didn't load: today's things)
      const back =(name, x, ry = 0, z = 0.15 + KST, s = KST) => { const p = piece('rbits', name, s, ry); p.position.set(x, 0, z); g.add(p); return p; };
      back(lv >= 3 ? 'fridge_A_decorated' : lv >= 2 ? 'fridge_A' : 'fridge_B', 20.15);
      if (lv >= 2) back(lv >= 4 ? 'fridge_A_decorated' : 'fridge_B', 18.85);
      back(lv >= 3 ? 'kitchencounter_straight_A_decorated' : 'kitchencounter_straight_A', 17.55);
      back(lv >= 2 ? 'kitchencounter_sink_backsplash' : 'kitchencounter_sink', 16.29);
      back(lv >= 2 ? 'kitchencounter_straight_decorated' : 'kitchencounter_straight_B', 15.03);
      if (lv >= 2) { back('kitchencounter_straight_B', 13.77); back('dishrack_plates', 13.77, 0, 0.75, KST * 0.8).position.y = KST; }
      const shelf = back(lv >= 3 ? 'shelf_papertowel_decorated' : 'shelf_papertowel', 15.6, 0, 0.16); shelf.position.y = 1.75;
      for (const [k, name] of ['crate_tomatoes', 'crate_lettuce', 'crate_onions', 'crate_potatoes'].entries()) {
        if (k >= 1 + lv) break;
        back(name, 7.75 + (k % 2) * 0.72, 0, 0.55 + Math.floor(k / 2) * 0.72, 0.34).position.y = 0;
      }
      back(lv >= 2 ? 'kitchentable_A_large_decorated' : 'kitchentable_A_large', 9.6, 0, 3.15);
      if (lv >= 3) { back('kitchencounter_straight_A', 12.51); back('pot_large', 12.51, 0.3, 0.75, KST * 0.55).position.y = KST; back('kitchencabinet', 12.51, 0, 0.16); back('kitchencabinet', 13.77, 0, 0.16); }
    },
    cashier(g, lv, it, tag) {
      if (TOY && hasKit('front')) return frontCashier(g, lv, it, tag); // (toy look: our own kit; it didn't load: today's things)
      if (!lv) return;
      // the counter: four kitchen counters in a row, facing the cashiers behind it
      const ctop = 1.0 * 0.62;
      for (let k = 0; k < 4; k++) {
        const c = piece('rbits', k === 1 && lv >= 3 ? 'kitchencounter_straight_A' : 'kitchencounter_straight_B', [0.675, 0.62, 0.44], -Math.PI / 2);
        c.position.set(1.6, 0, 9.775 + k * 1.35); g.add(c);
      }
      for (let r = 0; r < Math.min(it.registers, P.REGISTERS.length); r++) {
        const rg = tag(new THREE.Group(), `reg:${r}`); rg.position.set(1.55, ctop, P.REGISTERS[r]); g.add(rg);
        box(0.42, 0.22, 0.4, M('#3a3f4a'), 0, 0, 0, rg); box(0.36, 0.2, 0.06, M('#9fe3a0', { emissive: '#2f8a3a', emissiveIntensity: 0.5 }), 0, 0.22, -0.1, rg).rotation.x = -0.4;
      }
      if (lv >= 2) { const k = piece('rbits', 'ketchup', KK * 0.7); k.position.set(1.75, ctop, 9.25); g.add(k); const m = piece('rbits', 'mustard', KK * 0.7); m.position.set(1.55, ctop, 9.3); g.add(m); }
      if (it.upsell > 0) {
        const cd = tag(new THREE.Group(), 'cakes'); cd.position.set(1.6, ctop, 14.9); g.add(cd);
        box(0.7, 0.45, 0.6, M('#e8f6ff', { transparent: true, opacity: 0.45, roughness: 0.1 }), 0, 0, 0, cd, false);
        const c = food(it.upsell >= 5 ? 'cake-birthday' : 'cake', 0.3); c.position.set(0, 0.02, 0); cd.add(c);
      }
      // the line: posts and a rope
      for (let k = 0; k < 4; k++) cyl(0.05, 0.07, 0.9, M(lv >= 3 ? '#d4a640' : '#555c66', { metalness: 0.5, roughness: 0.4 }), 5.1, 0, 11.0 + k * 1.3, g, 8);
      plant(g, 6.4, 9.0, 0.9, lv >= 2 ? '#ff6fae' : null);
    },
    office(g, lv) {
      if (backKit) return backOffice(g, lv); // (toy look: our own kit; it didn't load: today's things)
      if (!lv) { // a dust sheet over the desk, boxes
        box(1.9, 0.85, 0.95, M('#d8d2c4', { roughness: 1 }), 3.2, 0, 3.2, g);
        return;
      }
      const at = (kit, name, s, x, z, ry = 0, y = 0) => { const p = piece(kit, name, s, ry); p.position.set(x, y, z); g.add(p); return p; };
      if (lv >= 2) g.add(ovalRug(OFFICE_RUG[Math.min(lv, 5)], 3.2, 3.4, 1.75, 1.35));
      // the desk with a computer (you sit behind it, facing the room)
      at('furniture', 'desk', KN, 3.2, 3.45, Math.PI);
      at('furniture', 'computerScreen', KN * 0.8, 2.85, 3.55, Math.PI, 0.87);
      at('furniture', 'computerKeyboard', KN * 0.8, 2.85, 3.2, Math.PI, 0.87);
      const cup = food('cup-coffee', 0.12); cup.position.set(3.85, 0.87, 3.4); g.add(cup);
      at('furniture', 'chairDesk', KN * 0.95, 3.2, 2.05);
      // a bookcase on the back wall, Uncle Ferdi's portrait above the desk, a safe, a plant, a lamp
      at('furniture', 'bookcaseClosedWide', KN, 5.5, 0.47, Math.PI);
      if (lv >= 2) at('furniture', 'books', KN, 5.2, 0.45, Math.PI, 1.83);
      const fr = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 0.95), SM({ map: artTexture('ferdi'), roughness: 0.7 }));
      fr.position.set(2.4, 1.85, 0.17); g.add(fr);
      box(1.1, 1.1, 0.06, M('#d4a640', { metalness: 0.5, roughness: 0.35 }), 2.4, 1.3, 0.13, g, false);
      box(0.7, 0.8, 0.6, M('#3a3f4a', { metalness: 0.4, roughness: 0.4 }), 0.6, 0, 6.8, g);
      plant(g, 6.3, 7.3, 1);
      at('fbits', 'lamp_standing', KK, 0.65, 0.75);
      if (lv >= 3) { at('fbits', 'armchair_pillows', KK, 1.0, 4.6, Math.PI / 2); at('fbits', 'table_low', [KK * 0.6, KK, KK * 0.6], 1.05, 3.3, Math.PI / 2); }
      if (lv >= 4) at('furniture', 'televisionVintage', KN, 6.5, 2.6, -Math.PI / 2);
    },
    terrace(g, lv, it, tag) {
      if (backKit) return backTerrace(g, lv, it, tag); // (toy look: our own kit; it didn't load: today's things)
      if (!lv) return;
      const n = Math.min(it.tables, P.TABLES.terrace.length);
      for (let i = 0; i < n; i++) {
        const t = P.TABLES.terrace[i];
        const tg = tag(new THREE.Group(), `table:${i}`); tg.position.set(t.x, 0, t.z); g.add(tg);
        tg.add(table(lv, true));
        for (const s of [-1, 1]) { const c = chair(lv, s, it.parasols * 2, true); c.position.set(s * 0.72, 0, 0); tg.add(c); }
      }
      // a fence with planters along the street and the alley
      for (let x = 11.6; x < 27.6; x += 2.0) { box(1.6, 0.42, 0.42, M('#8a5a3c'), x + 0.8, 0, 22.7, g); ball(0.32, M('#4f9a3a'), x + 0.8, 0.5, 22.7, g, 2.2, 0.75, 0.9); }
      for (let z = 17.6; z < 22; z += 2.0) { box(0.42, 0.42, 1.6, M('#8a5a3c'), 27.7, 0, z + 0.8, g); ball(0.32, M('#4f9a3a'), 27.7, 0.5, z + 0.8, g, 0.9, 0.75, 2.2); }
      if (lv >= 2) { // string lights
        const bulb = M('#fff2b0', { emissive: '#ffd56b', emissiveIntensity: 1.2 });
        for (let x = 12; x < 27.5; x += 0.9) ball(0.06, bulb, x, 2.6 - Math.sin(((x - 12) / 15.5) * Math.PI * 3) * 0.15, 20.25, g);
        for (const x of [11.6, 27.6]) cyl(0.04, 0.04, 2.7, M('#4a3a2c'), x, 0, 20.25, g, 6);
      }
    },
    // the staff room: a locker for everyone the lockers make room for, a table to sit at, coffee, a sofa from Lv 2
    staff(g, lv, it, tag) {
      if (backKit) return backStaff(g, lv, it, tag); // (toy look: our own kit; it didn't load: today's things)
      if (!lv) return;
      const at = (kit, name, s, x, z, ry = 0, y = 0) => { const p = piece(kit, name, s, ry); p.position.set(x, y, z); g.add(p); return p; };
      for (let k = 0; k < Math.min(it.lockers, P.LOCKER_SLOTS.length); k++) {
        const L = P.LOCKER_SLOTS[k], lg = tag(locker(lv, k), `locker:${k}`);
        lg.position.set(L.x - Math.sin(L.ry) * 0.2, 0, L.z - Math.cos(L.ry) * 0.2); lg.rotation.y = L.ry; g.add(lg);
      }
      at('fbits', 'table_medium', [KK * 0.8, KK, KK * 0.8], 25.0, 13.4);
      for (const [dx, dz, ry] of [[-0.75, 0, Math.PI / 2], [0.75, 0, -Math.PI / 2], [0, 0.75, Math.PI]]) at('fbits', 'chair_A_wood', KK, 25.0 + dx, 13.4 + dz, ry);
      const mug = food('cup-coffee', 0.12); mug.position.set(25.2, H.table + 0.01, 13.3); g.add(mug);
      // the coffee corner on the back wall (the machine with the upgrade), the uniforms on a rack
      at('rbits', 'kitchencounter_straight_A', [KK, KK * 1.2, KK], 26.6, 8.15 + KK);
      if (it.coffee > 0) tag(at('furniture', 'kitchenCoffeeMachine', KN * 1.1, 26.4, 8.55, 0, KK * 1.2), 'coffee');
      if (it.coffee >= 5) at('furniture', 'kitchenCoffeeMachine', KN * 1.1, 27.0, 8.55, 0, KK * 1.2);
      if (it.uniforms > 0) tag(at('furniture', 'coatRackStanding', KN * 1.1, 27.4, 12.0), 'rack');
      if (lv >= 2) { at('fbits', lv >= 4 ? 'couch_pillows' : 'couch', KK, 27.25, 15.4, -Math.PI / 2); at('fbits', 'rug_rectangle_A', [0.9, 0.3, 0.9], 25.2, 15.4, Math.PI / 2); }
      if (lv >= 3) { at('fbits', 'cabinet_small', KK, 24.0, 16.5, Math.PI); at('furniture', 'televisionVintage', KN, 24.0, 16.5, Math.PI, KK); }
      plant(g, 27.4, 16.5, 0.9);
      if (lv >= 2) at('fbits', 'pictureframe_large_A', KK, 25.55, 8.16, 0, 0.95);
    },
    // the courier bay: the shelf for the bags, the app on a stand, a sign; tyres, a tool cabinet with the level (the
    // motors are dynamic: syncBikes)
    bay(g, lv) {
      if (backKit) return backBay(g, lv); // (toy look: our own kit; it didn't load: today's things)
      if (!lv) return;
      const at = (kit, name, sc, x, z, ry = 0, y = 0) => { const p = piece(kit, name, sc, ry); p.position.set(x, y, z); g.add(p); return p; };
      if (TOY && hasKit('kitchen')) { const c = own('kitchen', 'counter'); c.position.set(22.7, 0, KBACK); g.add(c); } // (toy look: the kitchen's counter)
      else at('rbits', 'kitchencounter_straight_B', KST, 22.7, 0.15 + KST);
      if (TOY && hasKit('kitchen')) { const sh = own('kitchen', 'shelf'); sh.position.set(22.7, 1.32 - (sh.userData.board ?? 0), WALL.t / 2 + 0.003); g.add(sh); } // (toy look: the kitchen's shelf, hung as there)
      else at('rbits', 'shelf_papertowel', KST, 22.7, 0.16, 0, 1.75);
      const sign = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 0.6), new THREE.MeshBasicMaterial({ map: canvasTex(256, 64, (c, W, Hh) => { c.fillStyle = '#e2382b'; c.fillRect(0, 0, W, Hh); c.fillStyle = '#fff'; c.font = 'bold 40px sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('DELIVERY', W / 2, Hh / 2 + 2); }) }));
      sign.position.set(25.6, 2.1, 0.17); g.add(sign);
      at('fbits', 'table_small', [KK, KK * 1.3, KK], 21.8, 7.2); at('furniture', 'computerScreen', KN * 0.8, 21.8, 7.25, Math.PI / 2 + 0.4, KK * 1.3);
      for (let k = 0; k < 3; k++) { const t = cyl(0.32, 0.32, 0.18, M('#2b2d33', { roughness: 0.9 }), 27.4, k * 0.19, 7.4, g, 14); t.castShadow = true; }
      if (lv >= 2) at('fbits', 'cabinet_medium', KK, 27.3, 0.15 + KK * 0.5, 0);
      if (lv >= 3) at('furniture', 'coatRackStanding', KN, 21.6, 1.0);
      // the garage door: a hazard stripe on the floor
      const stripe = new THREE.Mesh(new THREE.PlaneGeometry(0.4, 2.4), SM({ map: canvasTex(16, 64, (c) => { for (let i = 0; i < 8; i++) { c.fillStyle = i % 2 ? '#1f2329' : '#f2c230'; c.fillRect(0, i * 8, 16, 8); } }) }));
      stripe.rotation.x = -Math.PI / 2; stripe.position.set(27.7, 0.012, 4.4); g.add(stripe);
    },
  };
  // a smooth oval rug lying flat on the floor (the kit's oval rug, squashed flat, showed its jagged rim): a field, a
  // border, a thin ring; [field, border, ring] colours
  const OFFICE_RUG = [null, null, ['#8e2b2b', '#d4a640', '#f3e2b8'], ['#2f3f6a', '#e9dcc0', '#d4a640'], ['#6a2033', '#d4a640', '#f3e2b8'], ['#1f5a4a', '#e8bd4f', '#fff3d6']];
  const rugTex = new Map();
  function ovalRug([field, border, ring], x, z, rx, rz) {
    const k = field + border + ring;
    if (!rugTex.has(k)) rugTex.set(k, canvasTex(256, 256, (c, w) => {
      const r = w / 2;
      const disc = (rr, col) => { c.fillStyle = col; c.beginPath(); c.arc(r, r, rr, 0, Math.PI * 2); c.fill(); };
      disc(r, border); disc(r * 0.86, ring); disc(r * 0.8, field);
      c.strokeStyle = ring; c.lineWidth = 3; c.globalAlpha = 0.5; c.beginPath(); c.arc(r, r, r * 0.55, 0, Math.PI * 2); c.stroke(); c.globalAlpha = 1;
    }));
    const m = new THREE.Mesh(new THREE.CircleGeometry(1, 48), SM({ map: rugTex.get(k), roughness: 0.95, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
    m.rotation.x = -Math.PI / 2; m.scale.set(rx, rz, 1); m.position.set(x, 0.012, z); m.receiveShadow = true;
    return m;
  }
  // a locker (front: +z); a little nicer every level
  const LOCKER_LOOK = [null, ['#7d8a96', '#5c6772'], ['#5f8fb0', '#466e8a'], ['#2f9a8c', '#227265'], ['#c4482f', '#933221'], ['#3a4e7a', '#2a3a5c']];
  function locker(lv, k) {
    const g = new THREE.Group(), [a, b] = LOCKER_LOOK[Math.min(lv, 5)];
    box(0.48, 1.35, 0.4, M(k % 2 ? b : a, { roughness: 0.55, metalness: 0.25 }), 0, 0, 0, g);
    for (const y of [1.05, 1.12, 1.19]) box(0.26, 0.025, 0.02, M('#1f2329'), 0, y, 0.2, g, false);
    box(0.04, 0.16, 0.03, M('#e8e2d4', { metalness: 0.6, roughness: 0.3 }), 0.16, 0.62, 0.21, g, false);
    return g;
  }
  function soonRoom(g, room) {
    const R = P.ROOMS[room], cx = (R.x0 + R.x1) / 2, cz = (R.z0 + R.z1) / 2;
    // scaffolding: the next phases' rooms
    const pole = M('#8a8f99', { metalness: 0.4, roughness: 0.5 }), board = M('#b08a5a');
    for (const [dx, dz] of [[-1.2, -0.8], [1.2, -0.8], [-1.2, 0.8], [1.2, 0.8]]) cyl(0.05, 0.05, 2.6, pole, cx + dx, 0, cz + dz, g, 6);
    for (const y of [1.2, 2.5]) { box(2.6, 0.06, 0.5, board, cx, y, cz - 0.8, g); box(2.6, 0.06, 0.5, board, cx, y, cz + 0.8, g); }
    for (const [y, sc, ry] of [[0, 0.7, 0.3], [0.7, 0.5, 0.8]]) { const b = piece('furniture', 'cardboardBoxClosed', sc / 0.28, ry); b.position.set(cx + 1.9, y, cz + 1.6); g.add(b); }
  }

  // a station: a stove, an oven, a counter or a prep table (its front to the cook, its back to the pass), the dish's
  // things on it
  const ST_BASE = { burger: 'stove_multi', noodle: 'stove_single', pizza: 'oven', sushi: 'kitchentable_A', doner: 'kitchencounter_straight_A' };
  function stationModel(dish, lv, L) {
    if (TOY && getNode('kitchen', `station_${dish}`)) return toyStation(dish); // (toy look: our own kit)
    const g = new THREE.Group(), base = ST_BASE[dish] || 'kitchencounter_straight_B';
    g.add(piece('rbits', base, KST, Math.PI));
    const top = (base === 'oven' ? 2.02 : base.startsWith('stove') ? 1.2 : 1.0) * KST;
    const steel = M('#c4ccd5', { metalness: 0.45, roughness: 0.38 }), dark = M('#33363d', { roughness: 0.5 });
    const put = (name, size, x, z, y = top, ry = 0) => { const n = food(name, size); n.position.set(x, y, z); n.rotation.y = ry; g.add(n); return n; };
    switch (dish) {
      case 'burger': put('meat-patty', 0.26, -0.27, -0.25, top - 0.02); put('meat-patty', 0.26, 0.27, 0.25, top - 0.02); put('meat-patty', 0.26, 0.27, -0.25, top - 0.02); break;
      case 'hotdog': box(1.1, 0.1, 0.5, steel, 0, top, 0, g); for (let i = 0; i < 6; i++) { const r = cyl(0.035, 0.035, 0.9, M('#b9bec6', { metalness: 0.7, roughness: 0.3 }), 0, 0, 0, g, 8); r.rotation.z = Math.PI / 2; r.position.set(0, top + 0.13, -0.18 + i * 0.07); } put('hot-dog', 0.34, 0.1, -0.05, top + 0.16, 0.2); break;
      case 'doner': box(0.5, 0.9, 0.12, dark, -0.15, top, 0.3, g); cyl(0.02, 0.02, 0.85, steel, 0.1, top, 0.05, g, 6); cyl(0.13, 0.2, 0.6, M('#9b5a2e', { roughness: 0.7 }), 0.1, top + 0.12, 0.05, g, 12); put('sandwich', 0.26, 0.45, -0.2, top, 0.4); break;
      case 'pizza': put('pizza', 0.5, 0, 0, top, 0); break;
      case 'noodle': put('frying-pan', 0.5, 0, -0.05, top - 0.02, 0.6); put('chinese', 0.22, 0.4, 0.3, top - 0.05); break;
      case 'fish': box(0.7, 0.16, 0.6, steel, -0.25, top, 0, g); box(0.6, 0.02, 0.5, M('#e6b43a', { roughness: 0.25, emissive: '#6a4a00', emissiveIntensity: 0.3 }), -0.25, top + 0.16, 0, g); put('fries', 0.2, 0.3, -0.05, top); put('fish', 0.26, 0.45, 0.15, top, 1.2); break;
      case 'sushi': put('cutting-board-japanese', 0.55, -0.2, 0, top); for (let i = 0; i < 3; i++) put('maki-salmon', 0.1, -0.35 + i * 0.13, -0.05, top + 0.04); put('sushi-salmon', 0.12, 0.38, -0.05, top); break;
      case 'icecream': box(1.1, 0.3, 0.9, M('#ffffff', { roughness: 0.5 }), 0, top, 0, g); box(1.0, 0.03, 0.8, M('#bfe3f5', { transparent: true, opacity: 0.55, roughness: 0.1 }), 0, top + 0.3, 0, g); put('ice-cream', 0.18, -0.25, -0.05, top + 0.33); put('ice-cream-cup', 0.16, 0.25, -0.05, top + 0.33); break;
      default: break;
    }
    dishPost(g, dish, 0, top, 0.5);
    void L;
    return g;
  }
  // the dish's picture on a little post at the back of its station, the post's foot at x, y, z (toy look: one plane and
  // one material per dish, shared by the kitchen's rebuilds, which happen at every upgrade bought in it)
  const signMats = new Map();
  function dishPost(g, dish, x, y, z) {
    cyl(0.025, 0.025, 1.0, M('#c4ccd5', { metalness: 0.45, roughness: 0.38 }), x, y, z, g, 6);
    const mat = () => new THREE.MeshBasicMaterial({ map: artTexture('dish-' + dish), transparent: true, alphaTest: 0.1 });
    if (TOY && !signMats.has(dish)) signMats.set(dish, mat());
    const sg = new THREE.Mesh(TOY ? planeGeo(0.5, 0.5) : new THREE.PlaneGeometry(0.5, 0.5), TOY ? signMats.get(dish) : mat());
    sg.position.set(x, y + 1.2, z); g.add(sg);
  }

  // ---------- markers: room labels ----------
  const labels = {}; // room → marker
  function labelPos(room) {
    const R = P.ROOMS[room];
    const k = room === 'kitchen' ? 0.18 : 0.3;
    return [R.x0 + (R.x1 - R.x0) * k + 0.6, 2.2, R.z0 + (R.z1 - R.z0) * 0.22 + 0.4];
  }
  const UP = `<img class="u4" src="${pic('assets/ui4/up.webp')}" alt="" draggable="false">`;
  // the little counters on a label: people seated / seats, waiting / bench seats, in line to pay
  function count(g, room) {
    if (room === 'bay') { const out = g.staff.filter((s) => s.role === 'courier' && s.anim === 'ride' && s.st === 'work').length; return S.nCouriers(g) ? `${g.online.length} order${g.online.length === 1 ? '' : 's'}${out ? ` · ${out} out` : ''}` : ''; }
    if (room === 'dining' || room === 'terrace') { const n = S.nTables(g, room) * 2; if (!n) return ''; let k = 0; for (const s in g.seats) if ((s[0] === 'd') === (room === 'dining')) k++; return `${k}/${n}`; }
    if (room === 'entrance') { const n = S.nBenchSeats(g); return n ? `${Object.keys(g.benches).length}/${n}` : ''; }
    if (room === 'cashier') return S.cashierOpen(g) ? `${g.queue.length}/${S.QMAX}` : '';
    if (room === 'kitchen') return g.tickets.length ? `${g.tickets.length} order${g.tickets.length > 1 ? 's' : ''}` : '';
    return '';
  }
  function syncLabels() {
    const g = G();
    for (const room of S.ROOM_IDS) {
      const R = S.ROOMS[room], lv = g.rooms[room].lv, b = S.building(g, room);
      let m = labels[room];
      if (!m) {
        const [x, y, z] = labelPos(room);
        m = markers.add({ x, y, z, cls: 'mk rlab', html: '', onTap: () => game.openRoom(room) });
        labels[room] = m;
      }
      const ruin = lv === 0, soon = !!R.soon;
      const up = !soon && !b && S.affordable(g, room);
      const block = S.upBlock(g, room);
      const reno = up && !ruin && !block && S.upCost(g, room) <= g.cash; // (the renovation itself is within reach)
      const cnt = count(g, room);
      const key = [lv, ruin, soon, !!b, up, reno, block, ruin ? S.upCost(g, room) : 0, cnt].join('|'); // (block 'fix': a ruin to clear out by hand first)
      if (m.key !== key) {
        m.key = key;
        const name = `<span class="rname">${R.name}</span>`;
        if (soon) m.el.innerHTML = `<span class="rl soon">${name}<small>Coming soon</small></span>`;
        else if (b) m.el.innerHTML = `<span class="rl busy"><span class="rbadge prog"><i class="ring"></i><b>${b.to}</b></span>${name}</span>`;
        else if (ruin) m.el.innerHTML = `<span class="rl ruin">${name}<span class="rfix ${block === 'gate' ? 'locked' : block === 'fix' ? 'can byhand' : up ? 'can' : ''}">${block === 'gate' ? `Restaurant Lv ${R.gate}` : block === 'fix' ? `<img src="${pic('assets/ui4/fix/hammer.webp')}" alt="" draggable="false">Fix it up!` : `Repair ${S.money(S.upCost(g, room))}`}</span></span>`;
        else m.el.innerHTML = `<span class="rl"><span class="rbadge"><b>${lv}</b></span>${name}${cnt ? `<small class="cnt">${cnt}</small>` : ''}${reno ? `<i class="lvup">${UP}<b>Lv ${lv + 1}</b></i>` : up ? UP.replace('u4', 'u4 upa') : ''}</span>`;
      }
      if (b) m.el.style.setProperty('--p', Math.min(1, (g.t - b.t0) / Math.max(0.01, b.dur)).toFixed(3));
    }
  }

  // ---------- people ----------
  const pool = new Map(); // char id → [free chars]
  const eatClips = new Map();
  function addEat(c) {
    const sit = c.actions.sit?.getClip(), eat = c.actions['interact-right']?.getClip();
    if (!sit || !eat) return;
    if (!eatClips.has(c.id)) {
      const arms = new Set(eat.tracks.filter((t) => /arm|hand/i.test(t.name)).map((t) => t.name));
      eatClips.set(c.id, new THREE.AnimationClip('sit-eat', eat.duration, [...sit.tracks.filter((t) => !arms.has(t.name)), ...eat.tracks.filter((t) => arms.has(t.name))]));
    }
    c.actions['sit-eat'] = c.mixer.clipAction(eatClips.get(c.id));
  }
  function getChar(id, cb, reuse = true) {
    const free = reuse && pool.get(id);
    if (free?.length) { const c = free.pop(); c.obj.visible = true; actors.add(c.obj); cb(c); return; }
    if (toyPpl) { // (toy look: one of ours, `id` a look of people.js, made on the spot at the game's scale)
      const c = people.makePerson(id); c.id = id; c.reuse = reuse;
      c.blob = toyBlob(0.3, 0.42); c.blob.renderOrder = -1; c.obj.add(c.blob);
      actors.add(c.obj); cb(c); return;
    }
    makeChar(id).then((c) => {
      if (TOY) toyify(c.obj);
      c.obj.scale.setScalar(CH); c.id = id; c.reuse = reuse;
      c.obj.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = false; } });
      addEat(c);
      if (TOY) { c.blob = toyBlob(0.34 / CH, 0.42); c.blob.renderOrder = -1; c.obj.add(c.blob); } // (toy look: a soft contact shadow, kept on the floor: setPose)
      actors.add(c.obj); cb(c);
    }).catch(() => {});
  }
  function freeChar(c) {
    if (!c) return;
    c.obj.removeFromParent(); c.obj.visible = false;
    if (c.held) { c.held.removeFromParent(); c.held = null; } // (toy look: pooled staff too, so their hands are emptied)
    if (!c.reuse) { c.dispose?.(); return; } // (toy look: its skeleton's bone texture)
    if (!pool.has(c.id)) pool.set(c.id, []);
    c.cur = null;
    pool.get(c.id).push(c);
  }
  function dropMk(m) { if (!m) return; m.el.remove(); const i = markers.list.indexOf(m); if (i >= 0) markers.list.splice(i, 1); }
  const tmp = [0, 0, 0];
  // where someone is now: walking a route (exact, from the sim's clock) or at a spot
  function placeOnRoute(a, b, t0, dur, out) {
    const r = P.route(a, b), f = dur > 0 ? Math.max(0, Math.min(1, (G().t - t0) / dur)) : 1;
    P.along(r, f * r.len, out);
    return f < 1;
  }
  const views = new Map(); // 'c' + id | 's' + id → view
  function view(key, charId, onMake) {
    let v = views.get(key);
    if (!v) {
      v = { key, c: null, x: 0, z: 0, ry: 0, y: 0, anim: 'idle', mk: null, mkKey: null, carry: null, carryKey: null, gone: false, seen: 0, placed: false };
      views.set(key, v);
      getChar(charId, (c) => { if (v.gone) { freeChar(c); return; } v.c = c; onMake?.(v, c); c.obj.position.set(v.x, v.y, v.z); c.obj.rotation.y = v.ry; }, !onMake);
    }
    return v;
  }
  function setPose(v, x, z, ry, anim, y = 0, dt = 0, snap = false) {
    if (!v.placed || snap) { v.x = x; v.z = z; v.ry = ry; v.placed = true; }
    else {
      // (spots that move under someone, the line at the cashier: they walk over)
      const dx = x - v.x, dz = z - v.z, l = Math.hypot(dx, dz);
      if (anim !== 'walk' && anim !== 'walk-hold' && l > 0.05) {
        const s = Math.min(l, 2.0 * dt); v.x += dx / l * s; v.z += dz / l * s; ry = Math.atan2(dx, dz); anim = 'walk';
      } else { v.x = x; v.z = z; }
    }
    v.y = y;
    if (!v.c) return;
    const o = v.c.obj;
    if (v.c.toy && dt > 0 && (anim === 'walk' || anim === 'walk-hold')) { // (toy look: the steps keep pace with the walk: no sliding)
      const sp = Math.hypot(v.x - o.position.x, v.z - o.position.z) / dt;
      if (sp < 9) v.pace = (v.pace ?? 1) + (Math.min(3.5, Math.max(0.6, sp / 1.5)) - (v.pace ?? 1)) * Math.min(1, dt * 8);
    }
    o.position.set(v.x, v.y, v.z);
    if (v.c.blob) { v.c.blob.visible = !v.kitSeat; v.c.blob.position.y = (0.012 - v.y) / (v.c.toy ? 1 : CH); } // (none on a kit chair: it has its own)
    let dh = ry - o.rotation.y; while (dh > Math.PI) dh -= 2 * Math.PI; while (dh < -Math.PI) dh += 2 * Math.PI;
    o.rotation.y += dh * Math.min(1, dt * 12 || 1);
    if (v.c.cur !== anim) { v.c.play(anim, 0.18); v.c.cur = anim; }
    if (v.c.toy && v.pace && v.c.actions[anim]) v.c.actions[anim].timeScale = anim === 'walk' || anim === 'walk-hold' ? v.pace : 1;
    v.c.mixer.update(dt);
  }
  function bubble(v, html, cls, y = 2.1) {
    if (!v.mk) { v.mk = markers.add({ x: v.x, y, z: v.z, cls: 'mk ib ' + cls, html }); v.mk.el.style.pointerEvents = 'none'; v.mkKey = cls + html; }
    else if (v.mkKey !== cls + html) { v.mk.el.className = 'marker mk ib ' + cls; v.mk.el.innerHTML = html; v.mkKey = cls + html; }
    v.mk.pos.set(v.x, y, v.z);
  }
  function unbubble(v) { if (v.mk) { dropMk(v.mk); v.mk = null; v.mkKey = null; } }
  function carry(v, dish) {
    const key = dish || null;
    if (v.carryKey === key) return;
    if (v.carry) { v.carry.removeFromParent(); v.carry = null; }
    v.carryKey = key;
    if (!dish || !v.c) return;
    const kind = dish === 'bag' ? 'bag' : 'dish_' + dish;
    const p = toyMeals ? meal(kind, false) : dish === 'bag' ? food('bag', 0.42) : plated(dish);
    if (v.c.toy) { // (toy look: between the mittens, on the torso: it sways with them; our food a little lower and further out, clear of the belly and the chin: its `carry`)
      v.c.holdIn.add(p); p.position.set(...v.c.holdAt);
      if (toyMeals) { const off = getNode('meals', kind)?.userData.carry; if (off) p.position.x += off[0], p.position.y += off[1], p.position.z += off[2]; }
      v.carry = v.c.held = p; return;
    }
    p.scale.multiplyScalar(1 / CH); p.position.set(0, 0.5, 0.2); v.c.obj.add(p); v.carry = p;
  }
  const DICON = (id) => `<img class="ic" src="${ART('dish-' + id)}" alt="">`;

  function syncCustomers(dt, snap) {
    const g = G(), live = new Set();
    for (const c of g.cust) {
      const key = 'c' + c.id; live.add(key);
      const v = toyPpl ? view(key, c.vip ? 'vip:' + c.vip : 'g:' + (c.ch % people.GUESTS)) // (toy look: ours, their marks part of them)
        : c.vip ? view(key, VIP_LOOK[c.vip][0], VIP_LOOK[c.vip][1]) : view(key, CHARS[c.ch % CHARS.length]);
      let x, z, ry, anim = 'idle', y = 0, spotId = null;
      if (c.st === 'go') {
        placeOnRoute(c.a, c.b, c.t0, c.dur, tmp); [x, z, ry] = tmp; anim = 'walk';
      } else {
        spotId = c.st === 'bench' ? c.bench : c.st === 'queue' ? `q:${Math.max(0, g.queue.indexOf(c.id))}` : c.st === 'pay' ? `reg:${c.reg}` : c.seat || c.at;
        const sp = P.SPOTS[spotId] || P.SPOTS.front;
        x = sp.x; z = sp.z; ry = sp.ry;
        if (sp.sit) { anim = c.st === 'eat' && v.c?.actions['sit-eat'] ? 'sit-eat' : 'sit'; y = (spotId[0] === 'b' ? 0.27 : H.seat) + SIT.y; x -= Math.sin(ry) * SIT.back; z -= Math.cos(ry) * SIT.back; }
        else if (c.st === 'pay' || c.st === 'inspect') anim = 'interact-right';
      }
      v.kitSeat = TOY && y > 0 && (spotId.startsWith('d:') || (spotId.startsWith('b:') && hasKit('front')) || (spotId.startsWith('t:') && backKit)); // (toy look: seated on a dining-hall chair, a waiting bench or a terrace chair, the kits')
      setPose(v, x, z, ry, anim, y, dt, snap);
      // a guest of note wears a name tag over their head
      if (c.vip) {
        if (!v.tag) { v.tag = markers.add({ x: v.x, y: 2.75, z: v.z, cls: 'mk viptag', html: `<span class="vt ${c.vip}">${VIP_LOOK[c.vip][2]}</span>` }); v.tag.el.style.pointerEvents = 'none'; }
        v.tag.pos.set(v.x, 2.75, v.z);
      }
      // the order in a bubble with the patience running out; a coin when they want to pay at the table
      if (c.st === 'wait') {
        const p = Math.min(1, (g.t - c.t0) / S.PATIENCE.food);
        bubble(v, `<span class="ob"><i class="ring"></i>${DICON(c.dish)}</span>`, 'order' + (p > 0.66 ? ' late' : ''), 2.0);
        v.mk.el.style.setProperty('--p', (1 - p).toFixed(3));
      } else if (c.st === 'bill' && !S.cashierOpen(g)) bubble(v, '<span class="ob bill">$</span>', 'billb', 2.0);
      else if (c.st === 'bench' && g.t - c.t0 > S.benchPatience(g) * 0.5) {
        const p = Math.min(1, (g.t - c.t0) / S.benchPatience(g));
        bubble(v, '<span class="ob wait"><i class="ring"></i><b>…</b></span>', 'order' + (p > 0.75 ? ' late' : ''), 2.0);
        v.mk.el.style.setProperty('--p', (1 - p).toFixed(3));
      } else if (c.mood === 'mad' && c.st === 'go') bubble(v, '<span class="ob mad">!</span>', 'madb', 2.3);
      else unbubble(v);
      // their food in front of them while they eat
      const eating = c.st === 'eat' ? c.dish : null;
      if (v.plateKey !== eating) {
        if (v.plate) { v.plate.removeFromParent(); v.plate = null; }
        v.plateKey = eating;
        if (eating) {
          const sp = P.SPOTS[c.seat], t = (c.seat[0] === 'd' ? P.TABLES.dining : P.TABLES.terrace)[+c.seat.split(':')[1]];
          v.plate = toyMeals ? meal('dish_' + eating) : plated(eating); v.plate.position.set(t.x + (sp.x < t.x ? -0.24 : 0.24), H.table + (toyMeals ? 0 : 0.005), t.z); dyn.add(v.plate); // (toy look: ours on the top, its card on it)
        }
      }
    }
    for (const [key, v] of views) if (key[0] === 'c' && !live.has(key)) { views.delete(key); v.gone = true; freeChar(v.c); unbubble(v); if (v.plate) v.plate.removeFromParent(); if (v.tag) dropMk(v.tag); }
  }

  // guests of note: [character, their look, the tag over their head]
  const VIP_LOOK = {
    critic: ['male-f', (v, c) => { const b = new THREE.Group(); const top = new THREE.Mesh(cylGeo(0.2, 0.22, 0.07, 16), M('#1d1d24', { roughness: 0.9 })); top.scale.set(1, 1, 0.92); top.rotation.z = -0.18; b.add(top); const st = new THREE.Mesh(cylGeo(0.02, 0.02, 0.05, 6), M('#1d1d24')); st.position.y = 0.05; b.add(st); b.position.set(0.02, 0.38, 0); c.head?.add(b); }, '★ Critic'],
    star: ['female-e', (v, c) => { const gl = new THREE.Group(); for (const sx of [-1, 1]) { const l = new THREE.Mesh(boxGeo(0.13, 0.08, 0.03), M('#111318', { roughness: 0.2, metalness: 0.5 })); l.position.set(sx * 0.085, 0.2, 0.2); gl.add(l); } const br = new THREE.Mesh(boxGeo(0.06, 0.02, 0.02), M('#d4a640', { metalness: 0.7 })); br.position.set(0, 0.22, 0.2); gl.add(br); c.head?.add(gl); }, '✦ Star'],
    inspector: ['male-b', (v, c) => { const h = hat('cap', '#f2f2ee'); h.position.set(0, 0.36, 0.02); c.head?.add(h); const cb = new THREE.Mesh(boxGeo(0.2, 0.26, 0.02), M('#8a5a3c')); cb.scale.setScalar(1 / CH); cb.position.set(0.09, 0.28, 0.09); cb.rotation.x = -0.5; c.obj.add(cb); }, '✚ Inspector'],
  };
  const ROLE_LOOK = {
    you: (v, c) => { const h = hat('chef', '#e2382b'); h.position.set(0, 0.4, 0.02); c.head?.add(h); v.hat = h; },
    cook: (v, c) => { const h = hat('chef'); h.position.set(0, 0.4, 0.02); c.head?.add(h); },
    waiter: (v, c) => { const b = new THREE.Mesh(boxGeo(0.14, 0.06, 0.04), M('#1d1d24')); b.position.set(0, -0.03, 0.17); c.head?.add(b); },
    cashier: (v, c) => { const h = hat('cap', '#2ec4b6'); h.position.set(0, 0.36, 0.02); c.head?.add(h); },
    builder: (v, c) => { const h = hat('hard', '#ffc53d'); h.position.set(0, 0.36, 0.02); c.head?.add(h); },
  };
  function syncStaff(dt, snap) {
    const g = G(), live = new Set();
    for (const s of g.staff) {
      const key = 's' + s.id; live.add(key);
      const charId = toyPpl ? people.staffLook(s.role, (s.id * 5 + 2) % 12, s.k % P.MOTORS) : s.role === 'you' ? YOU_CHAR : CHARS[(s.id * 5 + 2) % CHARS.length];
      const v = view(key, charId, toyPpl ? null : ROLE_LOOK[s.role]);
      let x, z, ry, anim = 'idle', y = 0;
      if (s.st === 'go') { placeOnRoute(s.a, s.b, s.t0, s.dur, tmp); [x, z, ry] = tmp; anim = s.carry ? 'walk-hold' : 'walk'; }
      else {
        const sp = P.SPOTS[s.at] || P.SPOTS.front;
        x = sp.x; z = sp.z; ry = sp.ry;
        if (s.st === 'work') anim = 'interact-right';
        else if (sp.sit) { anim = 'sit'; y = H.seat + 0.2 + SIT.y; }
        else if (s.carry) anim = 'holding-both';
      }
      if (backKit) v.kitSeat = y > 0 && s.at === 'office'; // (toy look: the owner in the kit's desk chair, which has its own card)
      setPose(v, x, z, ry, anim, y, dt, snap);
      if (v.hat) v.hat.visible = S.youCook(g);
      if (v.c?.toy && s.role === 'you') v.c.dress(S.youCook(g) ? 'you:chef' : 'you'); // (toy look: the chef's hat)
      if (v.c) v.c.obj.visible = !(s.role === 'courier' && s.st === 'work' && s.anim === 'ride'); // (out on the motor: see syncBikes)
      carry(v, s.carry);
      // a ring over a cook at work
      if (s.st === 'work' && s.job?.kind === 'cook' && s.job.steps[s.job.i]?.on === 'cooked') {
        bubble(v, `<span class="cb"><i class="ring"></i>${DICON(s.job.dish)}</span>`, 'cookb', 2.35);
        v.mk.el.style.setProperty('--p', Math.min(1, (g.t - s.t0) / Math.max(0.01, s.dur)).toFixed(3));
      } else unbubble(v);
    }
    // the builder, while a room is being fixed up
    const b = g.build;
    if (b) {
      const R = P.ROOMS[b.room]; live.add('builder');
      const v = toyPpl ? view('builder', 'builder') : view('builder', 'male-e', ROLE_LOOK.builder);
      const t = g.t * 0.25;
      setPose(v, (R.x0 + R.x1) / 2 + Math.sin(t) * 1.2, (R.z0 + R.z1) / 2 + 0.6, Math.PI * 0.25, 'attack-melee-right', 0, dt, !v.placed);
      dust(dt, R);
    }
    for (const [key, v] of views) if (key[0] !== 'c' && key[0] !== 'm' && !live.has(key)) { views.delete(key); v.gone = true; freeChar(v.c); unbubble(v); }
  }
  // dust puffs while a room is worked on
  const puffs = [];
  const puffMat = new THREE.MeshBasicMaterial({ color: '#e9e0cf', transparent: true, opacity: 0.6, depthWrite: false });
  let puffT = 0;
  function dust(dt, R) {
    puffT -= dt;
    if (puffT <= 0 && puffs.length < 14) { puffT = 0.25; puff(R); }
  }
  function puff(R, y = 0.2) { puffAt(R.x0 + 0.8 + Math.random() * (R.x1 - R.x0 - 1.6), R.z0 + 0.8 + Math.random() * (R.z1 - R.z0 - 1.6), y); }
  function puffAt(x, z, y = 0.2) {
    // (toy look: a cloud of soft lumps from our kit, one geometry for every puff, in the toy material)
    const m = toyRides ? new THREE.Mesh(getNode('garage', 'puff').geometry, toyMaterial({ color: '#fbf3e2', transparent: true, opacity: 0.6, depthWrite: false }))
      : new THREE.Mesh(new THREE.SphereGeometry(0.35, 8, 6), puffMat.clone());
    m.position.set(x, y, z); dyn.add(m); puffs.push({ m, t: 0 });
  }

  // ---------- the scaffolding over the room being worked on, the timer over it ----------
  // Orange tubes: posts round the edge, a rail half way up, a grid of beams on top with hazard tape round it. It rises
  // out of the floor when the work starts and drops away when it's done. The timer (a hammer, the time left) floats
  // in the middle of it, under the room's label: a tap lends the builder a hand (sim.js hurry).
  const SCAF = { h: 2.5, step: 2.2, in: 0.35, t: 0.16 };
  const scafMat = M('#f07a22', { roughness: 0.6 }), scafDark = M('#c95a12', { roughness: 0.6 });
  const tapeTex = (len) => canvasTex(64, 16, (c, w, h) => {
    c.fillStyle = '#f2c230'; c.fillRect(0, 0, w, h); c.fillStyle = '#1f2329';
    for (let x = -16; x < w + 16; x += 16) { c.beginPath(); c.moveTo(x, h); c.lineTo(x + 8, h); c.lineTo(x + 16, 0); c.lineTo(x + 8, 0); c.fill(); }
  }, [Math.max(1, Math.round(len / 0.6)), 1]);
  function scaffold(room) {
    if (toyRides) return toyScaffold(room);
    const R = P.ROOMS[room], g = new THREE.Group(), t = SCAF.t, h = SCAF.h;
    const x0 = R.x0 + SCAF.in, x1 = R.x1 - SCAF.in, z0 = R.z0 + SCAF.in, z1 = R.z1 - SCAF.in;
    const nx = Math.max(2, Math.round((x1 - x0) / SCAF.step)), nz = Math.max(2, Math.round((z1 - z0) / SCAF.step));
    const xs = Array.from({ length: nx + 1 }, (_, i) => x0 + (x1 - x0) * i / nx), zs = Array.from({ length: nz + 1 }, (_, i) => z0 + (z1 - z0) * i / nz);
    for (const x of xs) for (const z of [z0, z1]) box(t, h, t, scafMat, x, 0, z, g);
    for (const z of zs.slice(1, -1)) for (const x of [x0, x1]) box(t, h, t, scafMat, x, 0, z, g);
    for (const z of zs) box(x1 - x0 + t, t, t, z === z0 || z === z1 ? scafMat : scafDark, (x0 + x1) / 2, h, z, g);
    for (const x of xs) box(t, t * 0.9, z1 - z0, x === x0 || x === x1 ? scafMat : scafDark, x, h + 0.01, (z0 + z1) / 2, g);
    for (const z of [z0, z1]) box(x1 - x0, t * 0.6, t * 0.6, scafMat, (x0 + x1) / 2, 1.1, z, g, false);
    for (const x of [x0, x1]) box(t * 0.6, t * 0.6, z1 - z0, scafMat, x, 1.1, (z0 + z1) / 2, g, false);
    const own = [];
    const tape = (len, x, z, ry) => {
      const mat = SM({ map: tapeTex(len), side: THREE.DoubleSide, roughness: 0.7 }), geo = new THREE.PlaneGeometry(len, 0.26);
      const m = new THREE.Mesh(geo, mat); m.position.set(x, h - 0.22, z); m.rotation.y = ry; g.add(m); own.push(mat.map, mat, geo);
    };
    for (const z of [z0, z1]) tape(x1 - x0, (x0 + x1) / 2, z + (z === z1 ? 1 : -1) * (t / 2 + 0.01), 0);
    for (const x of [x0, x1]) tape(z1 - z0, x + (x === x1 ? 1 : -1) * (t / 2 + 0.01), (z0 + z1) / 2, Math.PI / 2);
    g.userData.dispose = () => { for (const o of own) o.dispose(); };
    return g;
  }
  // (toy look) the same frame from our kit (garage.glb): mustard posts on chrome feet and mustard tubes (1 m in the kit,
  // stretched) at today's places, the tape round the top the ruins' tape (outside.glb), three times as tall; merged into
  // one mesh per material (two draws for the lot instead of one a tube), made when the work starts, let go when it ends
  function toyScaffold(room) {
    const R = P.ROOMS[room], tmp = new THREE.Group(), h = SCAF.h;
    const x0 = R.x0 + SCAF.in, x1 = R.x1 - SCAF.in, z0 = R.z0 + SCAF.in, z1 = R.z1 - SCAF.in;
    const nx = Math.max(2, Math.round((x1 - x0) / SCAF.step)), nz = Math.max(2, Math.round((z1 - z0) / SCAF.step));
    const xs = Array.from({ length: nx + 1 }, (_, i) => x0 + (x1 - x0) * i / nx), zs = Array.from({ length: nz + 1 }, (_, i) => z0 + (z1 - z0) * i / nz);
    const post = (x, z) => { const p = own('garage', 'scaffold_post'); p.position.set(x, 0, z); tmp.add(p); };
    const tube = (kit, name, len, x, y, z, alongZ, sy = 1) => { const p = own(kit, name); p.position.set(x, y, z); p.scale.set(len, sy, 1); if (alongZ) p.rotation.y = Math.PI / 2; tmp.add(p); };
    for (const x of xs) for (const z of [z0, z1]) post(x, z);
    for (const z of zs.slice(1, -1)) for (const x of [x0, x1]) post(x, z);
    for (const z of zs) tube('garage', 'scaffold_tube', x1 - x0 + 0.1, (x0 + x1) / 2, h, z, false);
    for (const x of xs) tube('garage', 'scaffold_tube', z1 - z0 + 0.1, x, h + 0.1, (z0 + z1) / 2, true);
    for (const z of [z0, z1]) tube('garage', 'scaffold_tube', x1 - x0, (x0 + x1) / 2, 1.1, z, false);
    for (const x of [x0, x1]) tube('garage', 'scaffold_tube', z1 - z0, x, 1.1, (z0 + z1) / 2, true);
    if (getNode('outside', 'junk_tape')) {
      for (const z of [z0, z1]) tube('outside', 'junk_tape', x1 - x0, (x0 + x1) / 2, h - 0.22, z + (z === z1 ? 0.08 : -0.08), false, 3);
      for (const x of [x0, x1]) tube('outside', 'junk_tape', z1 - z0, x + (x === x1 ? 0.08 : -0.08), h - 0.22, (z0 + z1) / 2, true, 3);
    }
    const g = new THREE.Group();
    for (const m of mergeByMaterial(tmp)) g.add(m);
    g.userData.dispose = () => { for (const m of g.children) m.geometry.dispose(); };
    return g;
  }
  let scaf = null; // { room, g, t, out }
  function syncScaffold(dt) {
    const b = G().build;
    if (scaf && !scaf.out && (!b || b.room !== scaf.room)) { scaf.out = true; scaf.t = 0; }
    if (!scaf && b) { scaf = { room: b.room, g: scaffold(b.room), t: 0 }; scaf.g.scale.y = 0.001; dyn.add(scaf.g); }
    if (!scaf) return;
    scaf.t += dt;
    const k = scaf.out ? Math.max(0, 1 - scaf.t / 0.35) : Math.min(1, scaf.t / 0.45);
    scaf.g.scale.y = Math.max(0.001, scaf.out ? k * k : 1 - Math.pow(1 - k, 3) + Math.sin(k * Math.PI) * 0.12);
    if (scaf.out && k <= 0) { scaf.g.removeFromParent(); scaf.g.userData.dispose(); scaf = null; }
  }
  const clock = (s) => { const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), ss = s % 60, p = (n) => String(n).padStart(2, '0'); return h ? `${h}:${p(m)}:${p(ss)}` : `${p(m)}:${p(ss)}`; };
  let bmk = null; // the timer
  function syncTimer() {
    const g = G(), b = g.build;
    if (bmk && (!b || bmk.room !== b.room)) { dropMk(bmk); bmk = null; }
    if (!b) return;
    if (!bmk) {
      const R = P.ROOMS[b.room];
      bmk = markers.add({ x: (R.x0 + R.x1) / 2, y: 0.9, z: (R.z0 + R.z1) / 2 + 0.6, cls: 'mk bmk', html: `<span class="bchip"><i class="bham"><img class="u4" src="${pic('assets/ui4/hammer.webp')}" alt="" draggable="false"></i><b class="bt"></b></span><small class="bhelp">Tap to help!</small>`, onTap: () => game.hurry() });
      bmk.room = b.room;
    }
    const txt = clock(Math.max(0, Math.ceil(b.t0 + b.dur - g.t - 1e-6)));
    if (txt !== bmk.txt) { bmk.txt = txt; bmk.el.querySelector('.bt').textContent = txt; }
    const can = S.canHurry(g);
    if (can !== bmk.can) { bmk.can = can; bmk.el.classList.toggle('maxed', !can); }
  }
  // a tap on the timer: a whack, dust, the seconds it took off
  function hurried(x) {
    if (!bmk) return;
    const R = P.ROOMS[bmk.room];
    const ch = bmk.el.querySelector('.bchip'); ch.classList.remove('whack'); void ch.offsetWidth; ch.classList.add('whack');
    if (x > 0) { pop(bmk.pos.x + 0.8, bmk.pos.z, `<b>-${Math.round(x)}s</b>`, 'hurry', bmk.pos.y + 0.6); for (let i = 0; i < 2 && puffs.length < 18; i++) puff(R, 0.4 + Math.random()); }
  }
  // a picture of a room for the cards: the camera on it for one render, then back where it was (rendered again at once,
  // so no frame of it is ever shown) → a canvas, or null
  const snapV = new THREE.Vector3();
  function snapRoom(room, w = 480, h = 300) {
    const r = game.renderer, R = P.ROOMS[room];
    if (!r || !R) return null;
    const keep = { ...cam }, cv = r.domElement;
    const frame = () => {
      let a = [1, 1, -1, -1];
      for (const x of [R.x0, R.x1]) for (const y of [0, WALL.back]) for (const z of [R.z0, R.z1]) {
        snapV.set(x, y, z).project(camera);
        a = [Math.min(a[0], snapV.x), Math.min(a[1], snapV.y), Math.max(a[2], snapV.x), Math.max(a[3], snapV.y)];
      }
      // (the part of the canvas to cut out, px: the room's box, widened to the picture's shape)
      let bw = (a[2] - a[0]) / 2 * cv.width, bh = (a[3] - a[1]) / 2 * cv.height;
      if (bw / bh < w / h) bw = bh * w / h; else bh = bw * h / w;
      const cx = ((a[0] + a[2]) / 2 + 1) / 2 * cv.width, cy = (1 - (a[1] + a[3]) / 2) / 2 * cv.height;
      return { bw: bw * 1.04, bh: bh * 1.04, cx, cy };
    };
    try {
      cam.x = (R.x0 + R.x1) / 2; cam.z = (R.z0 + R.z1) / 2; cam.shift = 0; cam.vh = 20; applyCam();
      let f = frame();
      cam.vh *= Math.max(f.bw / cv.width, f.bh / cv.height) / 0.96; applyCam();
      f = frame();
      r.render(scene, camera);
      const c = document.createElement('canvas'); c.width = w; c.height = h;
      c.getContext('2d').drawImage(cv, Math.max(0, f.cx - f.bw / 2), Math.max(0, f.cy - f.bh / 2), Math.min(cv.width, f.bw), Math.min(cv.height, f.bh), 0, 0, w, h);
      return c;
    } catch (e) { console.warn('idle4 snapRoom', e); return null; }
    finally { Object.assign(cam, keep); applyCam(); r.render(scene, camera); }
  }
  function puffTick(dt) {
    for (let i = puffs.length - 1; i >= 0; i--) {
      const p = puffs[i]; p.t += dt;
      p.m.position.y += dt * 0.8; p.m.scale.setScalar(1 + p.t * 1.6); p.m.material.opacity = Math.max(0, 0.6 - p.t * 0.5);
      if (p.t > 1.2) { p.m.removeFromParent(); p.m.material.dispose(); puffs.splice(i, 1); }
    }
  }
  // plates waiting on the pass, in front of their station
  const passPlates = new Map(); // plate id → mesh
  function syncPass() {
    const g = G(), live = new Set();
    const n = {};
    for (const p of g.pass) {
      live.add(p.id);
      let m = passPlates.get(p.id);
      if (!m) { m = toyMeals ? meal('dish_' + p.dish) : plated(p.dish); dyn.add(m); passPlates.set(p.id, m); }
      const i = S.DISHES.findIndex((d) => d.id === p.dish), k = n[p.dish] = (n[p.dish] || 0) + 1;
      m.position.set(P.STATION_X(i) - 0.35 + ((k - 1) % 3) * 0.35, H.counter + 0.07, P.PASS.z + (k > 3 ? 0.15 : 0));
    }
    for (const [id, m] of passPlates) if (!live.has(id)) { m.removeFromParent(); passPlates.delete(id); }
  }

  // ---------- the light: day, dusk, night, dawn (from the clock) ----------
  const C = (h) => new THREE.Color(h);
  const SKY = { day: C('#9cc3d3'), dusk: C('#e9a27a'), night: C('#1d2742') };
  const HEMI = { day: C('#fff6ea'), dusk: C('#ffd2a8'), night: C('#a8b0e0') }, SUN = { day: C('#fff0d8'), dusk: C('#ffae6a'), night: C('#a9b8ff') };
  const winMat = M('#9fc3d6', { emissive: '#3c5a6a', emissiveIntensity: 0.25, roughness: 0.3 }), shopMat = M('#cfe8f5', { roughness: 0.1, transparent: true, opacity: 0.35, emissive: '#9fd0ea', emissiveIntensity: 0.15 });
  const roomGlow = new THREE.Group(); scene.add(roomGlow); roomGlow.visible = !TOY; // (toy look: the lamps light the rooms themselves, toyLampList)
  for (const id of S.ROOM_IDS) {
    const R = P.ROOMS[id]; if (R.outdoor) continue;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(R.x1 - R.x0 - 0.4, R.z1 - R.z0 - 0.4), roomGlowMat); m.rotation.x = -Math.PI / 2; m.position.set((R.x0 + R.x1) / 2, 0.03, (R.z0 + R.z1) / 2); m.userData.room = id; m.renderOrder = 1; roomGlow.add(m);
  }
  const tmpC = new THREE.Color();
  // → { day: 0..1 (sun up), dusk: 0..1 (the warm hour either end of the day) }
  function daylight(h) {
    const up = h < 6 || h > 20.5 ? 0 : h < 8 ? (h - 6) / 2 : h > 18.5 ? (20.5 - h) / 2 : 1;
    const dusk = Math.max(0, 1 - Math.abs(h - 7) / 1.4, 1 - Math.abs(h - 19.6) / 1.6);
    return { day: up, dusk: Math.min(1, dusk) };
  }
  // (toy look) the night's lamps as light on the ground (toy.js): the rooms in use, the street lamps, the terrace's
  // string lights, the dining hall's chandeliers
  function toyLampList() {
    const l = [];
    for (const id of S.ROOM_IDS) {
      const R = P.ROOMS[id], lv = lvNow(id);
      if (!lv || (R.outdoor && lv < 2)) continue;
      l.push({ x0: R.x0, z0: R.z0, x1: R.x1, z1: R.z1, k: R.outdoor ? 0.35 : 0.42 });
      if (R.outdoor) continue; // (the ceiling lamps: pools about 4.5 m apart)
      const nx = Math.max(1, Math.round((R.x1 - R.x0) / 4.5)), nz = Math.max(1, Math.round((R.z1 - R.z0) / 4.5));
      for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) l.push({ x: R.x0 + (R.x1 - R.x0) * (i + 0.5) / nx, z: R.z0 + (R.z1 - R.z0) * (j + 0.5) / nz, r: 2.8, k: 0.32 });
    }
    for (const p of streetLamps) l.push({ x: p.x, z: p.z, r: p.r ?? 4.2, k: p.k ?? 1.0 });
    if (lvNow('dining') >= 4) for (const [x, z] of PENDANTS) l.push({ x, z, r: 2.6, k: 0.35 }); // (dinerDecor's pendant lamps)
    if (backKit && lvNow('terrace') >= 2) for (let x = 13.0; x < 27; x += 2.2) l.push({ x, z: 20.25, r: 2.0, k: 0.32 }); // (backTerrace's string lights, over the aisle)
    if (backKit && lvNow('office') >= 1) l.push({ x: 0.65, z: 0.75, r: 1.7, k: 0.4 }); // (backOffice's standing lamp)
    return l;
  }
  let lastH = -1;
  function lightTick() {
    const h = S.hourOf(G());
    if (Math.abs(h - lastH) < 0.02) return; lastH = h;
    const { day, dusk } = daylight(h), night = 1 - day;
    const mix = (o) => tmpC.copy(o.night).lerp(o.day, day).lerp(o.dusk, dusk * 0.7);
    if (TOY) { toyTick(day, dusk); toyLamps(toyLampList()); } // (toy.js: the toy look's own sky, lights and lamps)
    else {
      scene.background.copy(mix(SKY));
      hemi.color.copy(mix(HEMI)); hemi.intensity = 1.25 + 0.45 * day;
      sun.color.copy(mix(SUN)); sun.intensity = 0.6 + 1.8 * day;
    }
    winMat.emissive.set(night > 0.5 ? '#ffcf7a' : '#3c5a6a'); winMat.emissiveIntensity = 0.25 + night * 0.9;
    shopMat.emissive.set(night > 0.5 ? '#ffd28a' : '#9fd0ea'); shopMat.emissiveIntensity = 0.15 + night * 0.7;
    lampMat.opacity = night; poolMat.opacity = night * 0.35;
    roomGlowMat.opacity = night * 0.32;
    if (TOY) poolMat.opacity = roomGlowMat.opacity = 0; // (toy look: the lamps light the ground themselves, toyLampList)
    if (blockMat) { blockMat.emissiveIntensity = Math.min(1.2, night * 1.2 + dusk * 0.2); nightWindows(); } // (toy look: the neighbours' windows, toyOutside)
    if (haloMat) { haloMat.opacity = Math.min(1, night * 1.1); for (const m of halos) m.visible = haloMat.opacity > 0.01; } // (toy look: the lamps' glow, glow())
    for (const m of roomGlow.children) m.visible = lvNow(m.userData.room) > 0;
  }

  // ---------- Victor's food truck (a threat: on its way; failed: parked across the street), the tour van ----------
  // (toy look: ours, garage.js: the truck in Victor's colours with its sign and the burger on its roof modelled, the
  // van with its guests and luggage; their wheels turn as they drive)
  const RIDE_OF = { delivery: 'food_truck', van: 'tour_van' };
  function vehicle(name, len, tint, sign) {
    const r = toyRides && garage.makeRide(RIDE_OF[name]);
    if (r) { r.root.visible = false; r.root.userData.ride = r; scene.add(r.root); return r.root; }
    const src = getNode('cars', name), g = new THREE.Group();
    if (!src) return g;
    const n = src.clone(true), b = new THREE.Box3().setFromObject(src), k = len / (b.max.z - b.min.z);
    n.scale.setScalar(k);
    n.traverse((o) => { if (o.isMesh) { o.castShadow = true; if (tint) { o.material = o.material.clone(); o.material.color.set(tint); } } });
    if (TOY) toyify(n);
    g.add(n); g.visible = false; scene.add(g);
    if (sign) {
      const tex = canvasTex(256, 64, (c, W, Hh) => { c.fillStyle = '#ffcf3f'; c.fillRect(0, 0, W, Hh); c.fillStyle = '#b3201a'; c.font = 'bold 38px sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(sign, W / 2, Hh / 2 + 2); });
      for (const sx of [-1, 1]) { const p = new THREE.Mesh(new THREE.PlaneGeometry(len * 0.62, len * 0.17), new THREE.MeshBasicMaterial({ map: tex })); p.position.set(sx * (b.max.x * k + 0.03), b.max.y * k * 0.6, -len * 0.12); p.rotation.y = sx * Math.PI / 2; g.add(p); }
    }
    return g;
  }
  const truck = vehicle('delivery', 5.6, null, 'GRISTLE BURGER');
  if (!toyRides) { const bg = food('burger', 1.3); bg.position.set(0, 2.9, -0.5); truck.add(bg); }
  const van = vehicle('van', 4.6, null, null);
  const LANE = { near: P.BUILDING.z1 + 6.3, far: P.BUILDING.z1 + 11.0 };
  const cars = [{ g: truck, x: -40, tx: -40 }, { g: van, x: 50, tx: 50 }];
  function vehiclesTick(dt) {
    const g = G(), e = g.event;
    // the truck: coming closer while the clock runs; parked across the street while it takes people away; gone else
    const tm = g.mods.find((m) => m.why === 'truck' && g.t < m.until);
    if (e?.kind === 'threat') { const f = Math.min(1, (g.t - e.t0) / e.dur); cars[0].tx = 30 - f * 20; cars[0].z = LANE.far; }
    else if (tm) { cars[0].tx = 8; cars[0].z = LANE.far; }
    else cars[0].tx = -40;
    cars[1].tx = e?.kind === 'van' ? 13.5 : -40; cars[1].z = LANE.near;
    for (const c of cars) {
      const d = c.tx - c.x, v = Math.abs(d) > 30 ? 40 : 14;
      if (!c.g.visible && c.tx > -39) { c.x = 50; c.g.visible = true; }
      const x0 = c.x;
      c.x += Math.sign(d) * Math.min(Math.abs(d), v * dt);
      if (c.g.visible && c.x !== x0) c.g.userData.ride?.roll(x0 - c.x); // (toy look: the wheels turn; they face -x)
      if (c.g.visible && c.tx <= -39 && c.x <= -39) c.g.visible = false;
      c.g.position.set(c.x, 0, c.z ?? LANE.near); c.g.rotation.y = -Math.PI / 2;
    }
  }

  // ---------- the couriers' motors: parked in the bay, riding out of the garage door and back ----------
  const TIERS = ['rustbucket', 'zippy', 'vespetta', 'volt', 'viper'];
  const HELMETS = ['#e8432f', '#2f6fd6', '#f2a541', '#2f9a8c', '#9b5de5'];
  const bikes = new Map(); // staff id → { b, tier, k, path, len }
  const tierOf = (g) => TIERS[Math.min(4, Math.floor(S.itemOf(g, 'bay', 'motors') / 5))];
  function ridePath(k) {
    const m = P.MOTOR_AT(k), pts = [[m.x, m.z], ...P.RIDE], cum = [0];
    for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    return { pts, cum, len: cum[cum.length - 1] };
  }
  function syncBikes(dt) {
    const g = G(), live = new Set(), tier = tierOf(g);
    for (const s of g.staff) {
      if (s.role !== 'courier') continue;
      live.add(s.id);
      let w = bikes.get(s.id);
      if (w && w.tier !== tier && !(s.st === 'work' && s.anim === 'ride')) { w.b?.root.removeFromParent(); w.b?.dispose?.(); w.rider?.dispose(); bikes.delete(s.id); w = null; }
      if (!w) {
        const k = s.k % P.MOTORS;
        w = { b: null, tier, k, path: ridePath(k) }; bikes.set(s.id, w);
        const mount = (b) => {
          if (bikes.get(s.id) !== w) { b.dispose?.(); return; }
          if (TOY && !b.toy) { toyify(b.root); const bl = toyBlob(0.5 / 0.9, 0.4); bl.scale.z = 1.7; bl.renderOrder = -1; b.root.add(bl); } // (a soft contact shadow, along the motor)
          if (toyPpl) { // (toy look: our courier on the seat, playing `drive`: on ours at the game's scale, his bottom on the cushion; on today's x 1.1, as vehicle.js seats its rider)
            const r = people.makePerson(people.staffLook('courier', (s.id * 5 + 2) % 12, k)); r.obj.scale.setScalar(b.toy ? 1 : 1.1);
            if (b.seat) { r.obj.position.copy(b.seat.position); b.seat.parent.add(r.obj); } else { r.obj.position.set(0, 0.5, -0.1); b.model.add(r.obj); }
            r.play('drive', 0); w.rider = r;
          }
          if (!b.toy) b.root.scale.setScalar(0.9);
          scene.add(b.root); w.b = b;
        };
        if (toyRides) mount(garage.makeMotor(tier)); // (toy look: ours, garage.js, made at once: its card under it, its wheels turning)
        else makeBike(tier, { char: CHARS[(s.id * 5 + 2) % CHARS.length], helmet: HELMETS[k], rider: !toyPpl }).then(mount).catch(() => {});
      }
      const b = w.b; if (!b) continue;
      const riding = s.st === 'work' && s.anim === 'ride', m = P.MOTOR_AT(w.k);
      let x = m.x, z = m.z, ry = Math.PI / 2, speed = 0, show = true;
      if (riding) {
        const T = Math.max(0.1, s.dur), e = g.t - s.t0, L = Math.min(5, T * 0.35);
        const out = e < L, back = e > T - L;
        if (out || back) {
          const f = out ? e / L : (T - e) / L, d = (f * f * (3 - 2 * f)) * w.path.len, r = w.path;
          let i = 1; while (i < r.cum.length - 1 && r.cum[i] < d) i++;
          const a = r.pts[i - 1], c = r.pts[i], seg = r.cum[i] - r.cum[i - 1], u = seg > 0 ? (d - r.cum[i - 1]) / seg : 0;
          x = a[0] + (c[0] - a[0]) * u; z = a[1] + (c[1] - a[1]) * u;
          ry = Math.atan2(c[0] - a[0], c[1] - a[1]) + (back ? Math.PI : 0);
          speed = 7;
        } else show = false;
      }
      b.root.visible = show; b.root.position.set(x, 0, z); b.root.rotation.y = ry;
      if (b.rider) b.rider.obj.visible = riding;
      if (w.rider) { w.rider.obj.visible = riding; if (riding && show) w.rider.mixer.update(dt); }
      if (show) b.update(dt, speed, 0);
    }
    for (const [id, w] of bikes) if (!live.has(id)) { w.b?.root.removeFromParent(); w.b?.dispose?.(); w.rider?.dispose(); bikes.delete(id); }
  }
  // bags waiting on the shelf in the bay
  const bagViews = [];
  function syncBags() {
    const n = Math.min(6, G().bags.length);
    while (bagViews.length < n) {
      const i = bagViews.length, b = toyMeals ? meal('bag') : food('bag', 0.36);
      if (toyMeals) b.position.set(22.27 + (i % 3) * 0.34, KST, 0.6 + Math.floor(i / 3) * 0.3); // (toy look: ours on the counter's top, within its 1.25 m)
      else b.position.set(22.1 + (i % 3) * 0.42, KST + 0.01, 0.65 + Math.floor(i / 3) * 0.32);
      dyn.add(b); bagViews.push(b);
    }
    while (bagViews.length > n) bagViews.pop().removeFromParent();
  }
  // plates left on a table until a waiter clears it
  const dirtyViews = new Map(); // seat → mesh
  function syncDirty() {
    const g = G();
    for (const seat in g.dirty) {
      if (dirtyViews.has(seat)) continue;
      const sp = P.SPOTS[seat], [pre, i] = seat.split(':'), t = (pre === 'd' ? P.TABLES.dining : P.TABLES.terrace)[+i];
      if (toyMeals) { // (toy look: ours, its cup on the side away from the table's middle, turned a little by the seat)
        const left = sp.x < t.x, p = meal('dish_dirty');
        p.position.set(t.x + (left ? -0.24 : 0.24), H.table, t.z); p.rotation.y = (left ? Math.PI : 0) + ((+i * 7 + (left ? 3 : 0)) % 5 - 2) * 0.22;
        dyn.add(p); dirtyViews.set(seat, p); continue;
      }
      const p = new THREE.Group(); p.add(food('plate', 0.3));
      for (let k = 0; k < 3; k++) ball(0.025, M('#8a5a2e'), (k - 1) * 0.05, 0.03, (k % 2) * 0.04, p);
      const cup = food('cup', 0.1); cup.position.set(0.1, 0, -0.1); p.add(cup);
      p.position.set(t.x + (sp.x < t.x ? -0.24 : 0.24), H.table + 0.005, t.z); dyn.add(p); dirtyViews.set(seat, p);
    }
    for (const [seat, p] of dirtyViews) if (!g.dirty[seat]) { p.removeFromParent(); dirtyViews.delete(seat); }
  }
  // the managers, standing in their rooms with a name tag
  const mgrViews = new Map(); // room → view
  function syncManagers(dt) {
    const g = G();
    for (const room in g.mgr) {
      const M_ = S.MANAGERS[room], sp = P.MGR_SPOT[room];
      let v = mgrViews.get(room);
      if (!v) {
        v = toyPpl ? view('m' + room, 'mgr:' + room) // (toy look: as their portraits)
          : view('m' + room, M_.char, (vv, c) => { const tie = new THREE.Mesh(boxGeo(0.07, 0.2, 0.03), M('#c4302b')); tie.scale.setScalar(1 / CH); tie.position.set(0, 0.3, 0.115); c.obj.add(tie); });
        v.tag = markers.add({ x: sp.x, y: 2.75, z: sp.z, cls: 'mk viptag', html: `<span class="vt mgr">${M_.name}</span>` }); v.tag.el.style.pointerEvents = 'none';
        mgrViews.set(room, v);
      }
      setPose(v, sp.x, sp.z, sp.ry + Math.sin(g.t * 0.3 + sp.x) * 0.5, 'idle', 0, dt, false);
    }
    for (const [room, v] of mgrViews) if (!g.mgr[room]) { views.delete('m' + room); v.gone = true; freeChar(v.c); if (v.tag) dropMk(v.tag); mgrViews.delete(room); }
  }

  // ---------- tips by the chairs (a tap picks one up) ----------
  const tipViews = new Map(); // tip id → { g, mk }
  const coinMat = M('#f2c230', { metalness: 0.55, roughness: 0.3 }), billMat = M('#7cc46a', { roughness: 0.8 });
  function tipSpot(t, n) {
    // on the floor in front of the chair, a little apart if there are several
    const sp = P.SPOTS[t.seat] || P.SPOTS.front;
    return [sp.x + (n % 2 ? 0.18 : -0.12), sp.z + 0.5 + (n > 1 ? 0.18 : 0)];
  }
  function syncTips() {
    const g = G(), live = new Set(), per = {};
    for (const t of g.tips) {
      live.add(t.id);
      let v = tipViews.get(t.id);
      if (!v) {
        const n = per[t.seat] = (per[t.seat] || 0) + 1, [x, z] = tipSpot(t, n - 1);
        const tg = new THREE.Group(); tg.position.set(x, 0, z);
        if (toyRides) tg.add(own('garage', 'tip')); // (toy look: ours, three coins and a folded note in one piece)
        else {
          for (let k = 0; k < 3; k++) cyl(0.09, 0.09, 0.035, coinMat, (k - 1) * 0.04, k * 0.035, (k % 2) * 0.03, tg, 12);
          const bill = box(0.26, 0.012, 0.14, billMat, 0.12, 0, -0.08, tg, false); bill.rotation.y = 0.5;
        }
        dyn.add(tg);
        const mk = markers.add({ x, y: 0.55, z, cls: 'mk tipm', html: `<span class="tipb">${S.money(t.amount)}</span>`, onTap: () => game.collectTip(t.id) });
        v = { g: tg, mk, x, z, t: 0 }; tipViews.set(t.id, v);
      } else per[t.seat] = (per[t.seat] || 0) + 1;
    }
    for (const [id, v] of tipViews) if (!live.has(id)) { v.g.removeFromParent(); dropMk(v.mk); tipViews.delete(id); }
  }
  function tipsTick(dt) { for (const v of tipViews.values()) { v.t += dt; v.g.rotation.y = Math.sin(v.t * 2) * 0.15; } }

  // ---------- the mailbox by the front door (its flag is up when there's mail) ----------
  const MAILBOX = { x: 1.15, z: 23.65 };
  // (toy look: ours, garage.js: a cherry mailbox on a wooden post, its flag a part of it that turns about x)
  const mailRide = toyRides ? garage.makeRide('mailbox') : null;
  const mailbox = mailRide ? mailRide.root : new THREE.Group(); mailbox.position.set(MAILBOX.x, 0, MAILBOX.z); scene.add(mailbox);
  let flag = mailRide?.parts[0], flagAxis = 'x';
  if (!mailRide) {
    flagAxis = 'z';
    cyl(0.05, 0.06, 0.75, M('#3a3f4a'), 0, 0, 0, mailbox, 8);
    box(0.36, 0.3, 0.5, M('#c4302b', { roughness: 0.5 }), 0, 0.75, 0, mailbox);
    const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.5, 14, 1, false, 0, Math.PI), M('#c4302b', { roughness: 0.5 }));
    lid.rotation.set(Math.PI / 2, 0, Math.PI / 2); lid.position.set(0, 1.05, 0); lid.castShadow = true; mailbox.add(lid);
    box(0.26, 0.2, 0.02, M('#1f2329'), 0, 0.82, 0.26, mailbox, false);
    flag = new THREE.Group(); flag.position.set(0.2, 0.95, -0.1); mailbox.add(flag);
    box(0.03, 0.34, 0.03, M('#f2c230'), 0, 0, 0, flag); box(0.03, 0.12, 0.16, M('#f2c230'), 0, 0.22, 0.06, flag);
  }
  const mailMk = markers.add({ x: MAILBOX.x, y: 1.75, z: MAILBOX.z, cls: 'mk mailm', html: '', onTap: () => game.openMailbox() });
  let mailKey = null;
  function syncMailbox(dt) {
    const n = S.unread(G());
    flag.rotation[flagAxis] += ((n ? 0 : -Math.PI / 2) - flag.rotation[flagAxis]) * Math.min(1, dt * 6); // (up with mail, else down)
    if (mailKey !== n) { mailKey = n; mailMk.el.innerHTML = `<span class="mailb ${n ? 'new' : ''}">✉${n ? `<b>${n}</b>` : ''}</span>`; }
  }

  // ---------- pops: "+$12" where someone paid, "Full!" at the door ----------
  const popsUI = [];
  function pop(x, z, html, cls, y = 2.2) {
    if (document.hidden) return;
    const m = markers.add({ x, y, z, cls: `mk paypop ${cls}`, html });
    m.el.style.pointerEvents = 'none';
    popsUI.push({ m, t: 0 });
  }
  function popsTick(dt) {
    for (let i = popsUI.length - 1; i >= 0; i--) { const p = popsUI[i]; p.t += dt; p.m.pos.y += dt * 0.9; if (p.t > 1.1) { dropMk(p.m); popsUI.splice(i, 1); } }
  }
  let fullT = 0;
  function event(e) {
    if (e.kind === 'paid') { const v = views.get('c' + e.cust); if (v) pop(v.x, v.z, `+${S.money(e.amount)}`, 'cash'); }
    else if (e.kind === 'delivered') pop(27.6, 4.4, `+${S.money(e.amount)}`, 'cash', 1.6);
    else if (e.kind === 'tipped') { const v = tipViews.get(e.tip); if (v) pop(v.x, v.z, `+${S.money(e.amount)}`, 'cash tip', 1.0); }
    else if (e.kind === 'lost' && e.why === 'full') { if (fullT <= 0) { pop(P.SPOTS.front.x + 1.2, P.SPOTS.front.z, 'Full!', 'lost', 1.8); fullT = 1.2; } }
    else if (e.kind === 'built') { rebuildRoom(e.room, true); buildWalls(); burst(e.room); }
  }
  function burst(room) {
    const R = P.ROOMS[room];
    for (let i = 0; i < 18; i++) {
      const m = new THREE.Mesh(boxGeo(0.12, 0.12, 0.04), toyRides ? M(CONFETTI[i % 5], { gloss: 0.4 }) // (toy look: the palette's, in the toy material)
        : new THREE.MeshBasicMaterial({ color: ['#ffcf3f', '#ff6fae', '#5bd13b', '#3fa9ff', '#ffffff'][i % 5] }));
      m.position.set((R.x0 + R.x1) / 2, 1.2, (R.z0 + R.z1) / 2); dyn.add(m);
      const a = i / 18 * Math.PI * 2;
      confetti.push({ m, vx: Math.cos(a) * (2 + Math.random() * 2), vz: Math.sin(a) * (2 + Math.random() * 2), vy: 4 + Math.random() * 3, t: 0 });
    }
  }
  const confetti = [];
  const CONFETTI = ['#f0b93a', '#e0524a', '#5d9f4a', '#8fd3c3', '#fbf6ea']; // (toy look: mustard, cherry, leaf, mint, milk)
  function confettiTick(dt) {
    for (let i = confetti.length - 1; i >= 0; i--) {
      const c = confetti[i]; c.t += dt; c.vy -= 9 * dt;
      c.m.position.x += c.vx * dt; c.m.position.z += c.vz * dt; c.m.position.y = Math.max(0.05, c.m.position.y + c.vy * dt);
      c.m.rotation.x += dt * 6; c.m.rotation.y += dt * 4;
      if (c.t > 2.2) { c.m.removeFromParent(); confetti.splice(i, 1); }
    }
  }

  // ---------- camera: iso, drag to pan (with a glide), pinch / wheel to zoom, tap a room to open it ----------
  const cam = { x: 14, z: 11, vh: 30, tvh: 30, vx: 0, vz: 0, aim: null, shift: 0, tshift: 0 };
  const BOUNDS = { x0: -2, x1: 30, z0: -1, z1: 27 };
  const RIGHT = new THREE.Vector3(Math.cos(YAW), 0, -Math.sin(YAW)), FWD = new THREE.Vector3(-Math.sin(YAW), 0, -Math.cos(YAW));
  let W = innerWidth, Hh = innerHeight;
  function applyCam() {
    const a = W / Hh, vh = cam.vh;
    camera.left = -vh * a / 2; camera.right = vh * a / 2; camera.top = vh / 2; camera.bottom = -vh / 2;
    const d = 80;
    camera.position.set(cam.x + Math.sin(YAW) * Math.cos(ELEV) * d, Math.sin(ELEV) * d, cam.z + Math.cos(YAW) * Math.cos(ELEV) * d);
    camera.lookAt(cam.x, 0, cam.z);
    camera.setViewOffset(W, Hh, 0, cam.shift, W, Hh);
    camera.updateProjectionMatrix();
    if (TOY) farTick(); // (toy look: the far side of the street, toyOutside)
  }
  const clampCam = () => { cam.x = Math.max(BOUNDS.x0, Math.min(BOUNDS.x1, cam.x)); cam.z = Math.max(BOUNDS.z0, Math.min(BOUNDS.z1, cam.z)); };
  function panBy(dx, dy) { // screen pixels → ground
    const upp = cam.vh / Hh;
    cam.x -= (RIGHT.x * dx - FWD.x * dy / Math.sin(ELEV)) * upp;
    cam.z -= (RIGHT.z * dx - FWD.z * dy / Math.sin(ELEV)) * upp;
    clampCam();
  }
  const ZOOM = { min: 12, max: 56 };
  function defaultVh() { return W / Hh < 0.8 ? 30 : 24; }
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  function roomAtScreen(px, py) {
    ndc.set(px / W * 2 - 1, -(py / Hh) * 2 + 1);
    ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObjects(floors, false)[0];
    return hit ? hit.object.userData.room : null;
  }
  const canvasEl = game.canvas;
  const ptrs = new Map();
  let drag = null, pinch = null;
  canvasEl.addEventListener('pointerdown', (e) => {
    canvasEl.setPointerCapture?.(e.pointerId);
    ptrs.set(e.pointerId, { x: e.clientX, y: e.clientY });
    cam.aim = null;
    if (ptrs.size === 1) { drag = { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now(), moved: false, lx: e.clientX, ly: e.clientY, lt: performance.now() }; cam.vx = cam.vz = 0; }
    if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = { d: Math.hypot(a.x - b.x, a.y - b.y), vh: cam.vh, mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2 }; if (drag) drag.moved = true; }
  });
  canvasEl.addEventListener('pointermove', (e) => {
    const p = ptrs.get(e.pointerId); if (!p) return;
    p.x = e.clientX; p.y = e.clientY;
    if (pinch && ptrs.size >= 2) {
      const [a, b] = [...ptrs.values()], d = Math.hypot(a.x - b.x, a.y - b.y), mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      cam.vh = cam.tvh = Math.max(ZOOM.min, Math.min(ZOOM.max, pinch.vh * pinch.d / Math.max(20, d)));
      panBy(mx - pinch.mx, my - pinch.my); pinch.mx = mx; pinch.my = my;
      return;
    }
    if (!drag) return;
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (!drag.moved && Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0) > 7) drag.moved = true;
    if (drag.moved) {
      panBy(dx, dy);
      const now = performance.now(), dtm = Math.max(1, now - drag.lt) / 1000;
      const upp = cam.vh / Hh;
      cam.vx = cam.vx * 0.6 + 0.4 * (-(RIGHT.x * (e.clientX - drag.lx) - FWD.x * (e.clientY - drag.ly) / Math.sin(ELEV)) * upp / dtm);
      cam.vz = cam.vz * 0.6 + 0.4 * (-(RIGHT.z * (e.clientX - drag.lx) - FWD.z * (e.clientY - drag.ly) / Math.sin(ELEV)) * upp / dtm);
      drag.lx = e.clientX; drag.ly = e.clientY; drag.lt = now;
    }
    drag.x = e.clientX; drag.y = e.clientY;
  });
  const up = (e) => {
    const p = ptrs.get(e.pointerId); ptrs.delete(e.pointerId);
    if (ptrs.size < 2) pinch = null;
    if (!drag || ptrs.size) { if (!ptrs.size) drag = null; return; }
    if (!drag.moved && performance.now() - drag.t < 450 && p) {
      const room = roomAtScreen(p.x, p.y);
      if (room) game.openRoom(room); else game.ui?.closeRoom?.();
      cam.vx = cam.vz = 0;
    } else if (performance.now() - drag.lt > 80) { cam.vx = cam.vz = 0; }
    drag = null;
  };
  canvasEl.addEventListener('pointerup', up);
  canvasEl.addEventListener('pointercancel', up);
  canvasEl.addEventListener('wheel', (e) => { e.preventDefault(); cam.tvh = Math.max(ZOOM.min, Math.min(ZOOM.max, cam.tvh * Math.pow(1.0015, e.deltaY))); }, { passive: false });
  function camTick(dt) {
    if (!drag && !pinch && (cam.vx || cam.vz)) {
      cam.x += cam.vx * dt; cam.z += cam.vz * dt; clampCam();
      const k = Math.exp(-dt * 5); cam.vx *= k; cam.vz *= k;
      if (Math.hypot(cam.vx, cam.vz) < 0.05) cam.vx = cam.vz = 0;
    }
    if (cam.aim) { const k = 1 - Math.exp(-dt * 6); cam.x += (cam.aim[0] - cam.x) * k; cam.z += (cam.aim[1] - cam.z) * k; if (Math.hypot(cam.aim[0] - cam.x, cam.aim[1] - cam.z) < 0.02) cam.aim = null; }
    if (!pinch) cam.vh += (cam.tvh - cam.vh) * (1 - Math.exp(-dt * 10));
    cam.shift += (cam.tshift - cam.shift) * (1 - Math.exp(-dt * 8));
    applyCam();
  }
  // the camera to what an event is about: the truck or the van in the street, the guest of note → true if there's one
  function focusEvent() {
    const g = G(), e = g.event;
    let at = null;
    if (e?.kind === 'threat' || (!e && g.mods.some((m) => m.why === 'truck' && g.t < m.until))) at = [Math.max(2, Math.min(28, cars[0].tx)), 27];
    else if (e?.kind === 'van') at = [cars[1].tx, 26];
    else if (e?.cust) { const v = views.get('c' + e.cust); if (v) at = [v.x, v.z]; }
    if (!at) return false;
    cam.aim = at; cam.tvh = Math.min(cam.tvh, 24); cam.vx = cam.vz = 0;
    return true;
  }
  function focus(room, zoom) {
    const R = P.ROOMS[room];
    cam.aim = [(R.x0 + R.x1) / 2, (R.z0 + R.z1) / 2];
    if (zoom) cam.tvh = Math.max(ZOOM.min, Math.min(cam.tvh, zoom));
    cam.vx = cam.vz = 0;
  }

  // ---------- update ----------
  let lastSig = {};
  function update(dt, w, h) {
    W = w; Hh = h;
    const g = G();
    for (const room of S.ROOM_IDS) { const sg = sigOf(room); if (lastSig[room] !== sg) { const first = lastSig[room] == null; const lvChanged = !first && lastSig[room].split('|')[0] !== sg.split('|')[0]; lastSig[room] = sg; rebuildRoom(room, !first); if (lvChanged) buildWalls(); } }
    syncCustomers(dt, false);
    syncStaff(dt, false);
    syncPass();
    syncBikes(dt); syncBags(); syncDirty(); syncManagers(dt);
    if (toyMeals) mealsTick(); // (toy look: the food's instances, after everyone has moved)
    syncTips();
    syncMailbox(dt);
    lightTick();
    vehiclesTick(dt);
    syncLabels();
    syncScaffold(dt); syncTimer();
    fullT -= dt;
    popTick(dt); puffTick(dt); popsTick(dt); confettiTick(dt); tipsTick(dt); flingTick(dt);
    camTick(dt);
    markers.update(w, h);
    void g;
  }
  function snap() { for (const v of views.values()) v.placed = false; }

  buildOutside();
  buildWalls();
  cam.vh = cam.tvh = defaultVh();
  applyCam();
  return {
    scene, camera, update, event, focus, focusEvent, snap, markers, hurried, snapRoom,
    hold: (room) => held.add(room), clearOut: (room) => held.delete(room),
    lookAt(x, z, zoom) { cam.aim = [x, z]; if (zoom) cam.tvh = zoom; cam.vx = cam.vz = 0; },
    setShift(px) { cam.tshift = px; },
    resize(w, h) { W = w; Hh = h; applyCam(); },
    rebuildWalls: buildWalls,
    peek: () => ({ views: views.size, cam: { ...cam }, rooms: Object.fromEntries(Object.entries(roomGroups).map(([k, v]) => [k, v.sig])), pass: passPlates.size, tips: tipViews.size, bikes: [...bikes.values()].map((w) => ({ on: !!w.b?.root.visible, x: +(w.b?.root.position.x || 0).toFixed(1), z: +(w.b?.root.position.z || 0).toFixed(1), tier: w.tier })), dirty: dirtyViews.size, managers: mgrViews.size, scaffold: scaf && !scaf.out ? scaf.room : null, cars: cars.map((c) => ({ x: +c.x.toFixed(1), tx: c.tx, z: c.z, on: c.g.visible, kids: c.g.children.length })) }),
    // where a thing is on screen (px), for the tests: a tip, the mailbox
    screenOf(what) { const p = what === 'mailbox' ? [MAILBOX.x, 1.2, MAILBOX.z] : (() => { const v = tipViews.get(what); return v ? [v.x, 0.1, v.z] : null; })(); if (!p) return null; const v = new THREE.Vector3(...p).project(camera); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * Hh]; },
  };
}
