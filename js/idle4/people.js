// Ferdi's "toy diner" look (idle4.html?look=toy): our own people, in place of the Kenney mini characters. Loaded only
// under the flag (world.js imports it with the kits). The kit (assets/models/people.glb, tools/blender/people.py) is a
// set of parts modelled on one rig: heads with their sculpted hair, bodies, sleeves, legs, hats, glasses, facial hair
// and the things people wear or hold, each vertex tied to one joint (rigid vinyl-toy parts: nothing stretches) and to a
// colour slot (skin, hair, top, ...). A person here is a LOOK: the parts and the colours for their slots. Each look is
// put together once into one skinned mesh (one draw call per person) and cached; people who look alike share its
// buffers. The rig and the clips are Kenney's (bone names, hierarchy, timing), adjusted to this figure by the build.
// A person has the same face as makeChar()'s (assets.js): { obj, mixer, actions, play, head }, so world.js poses,
// seats and animates both alike; ours carry `toy: true`, are at the game's scale (no CH) and can change clothes
// (dress(key): the owner's chef's hat when he cooks).
import * as THREE from 'three';
import { getNode, kitClips } from '../assets.js';
import { toyKit } from './toy.js';

let K = null; // the kit, read once: { bones (their rest), inverses, order, clips, palette, slots, holdAt, hatHair, shapes, looks }

// ---------------------------------------------------------------- the cast
// guests: 32 looks (c.ch picks one), [head, torso, arms, legs, extras, skin, hair, top, top2, bottom, shoes, accent]
const guest = (head, torso, arms, legs, extras, skin, hair, top, top2, bottom, shoes, accent = 'cherry') =>
  ({ head, torso, arms, legs, extras, c: { skin, hair, top, top2, bottom, shoes, accent } });
const GUEST_LOOKS = [
  guest('short', 'tee', 'short', 'long', [], 2, 'brown', 'tangerine', 'milk', 'denim', 'wood_dk'),
  guest('bob', 'dress', 'short', 'bare', [], 1, 'ginger', 'mint', 'milk', 'mint', 'cherry'),
  guest('curly', 'hoodie', 'long', 'long', [], 4, 'ink', 'mustard', 'wood_lt', 'navy', 'milk'),
  guest('horseshoe', 'jacket', 'long', 'long', ['face_glasses', 'face_moustache'], 2, 'grey', 'wood', 'cream', 'stone', 'wood_dk'),
  guest('bun', 'stripes', 'short', 'long', [], 3, 'chestnut', 'milk', 'navy', 'denim', 'ink'),
  guest('side', 'tee', 'short', 'shorts', [], 1, 'blond', 'sky', 'milk', 'cream_dk', 'milk'),
  guest('pony', 'tee', 'short', 'long', [], 5, 'ink', 'cherry', 'milk', 'denim', 'milk', 'mustard'),
  guest('crop', 'tee', 'long', 'long', ['face_beard'], 3, 'brown', 'leaf', 'milk', 'ink_lt', 'wood_dk'),
  guest('long', 'skirt', 'short', 'bare', [], 2, 'chestnut', 'cream', 'milk', 'plum', 'ink'),
  guest('buns', 'overalls', 'short', 'long', [], 1, 'ginger', 'milk', 'milk', 'denim', 'cherry', 'denim'),
  guest('slick', 'jacket', 'long', 'long', ['acc_tie'], 4, 'ink', 'navy', 'milk', 'navy', 'ink', 'cherry'),
  guest('wavy', 'dress', 'short', 'bare', [], 3, 'ink', 'rose', 'milk', 'rose', 'milk'),
  guest('short', 'hoodie', 'long', 'long', ['face_glasses'], 5, 'brown', 'sky', 'denim', 'ink_lt', 'milk'),
  guest('bob', 'tee', 'short', 'long', [], 2, 'blond', 'plum', 'milk', 'cream_dk', 'ink'),
  guest('crop', 'jacket', 'long', 'long', [], 1, 'grey', 'stone', 'cream', 'navy', 'wood_dk'),
  guest('curly', 'dress', 'short', 'bare', [], 4, 'brown', 'mustard', 'milk', 'mustard', 'wood_dk'),
  guest('side', 'overalls', 'short', 'long', [], 3, 'chestnut', 'cream', 'cream', 'mint_dk', 'ink', 'mint_dk'),
  guest('bun', 'tee', 'long', 'long', ['face_glasses'], 2, 'grey', 'plum', 'milk', 'stone', 'wood_dk'),
  guest('short', 'stripes', 'short', 'shorts', [], 4, 'brown', 'milk', 'cherry', 'denim', 'milk'),
  guest('pony', 'hoodie', 'long', 'long', [], 1, 'blond', 'mint', 'mint_dk', 'denim', 'cherry'),
  guest('horseshoe', 'tee', 'short', 'long', ['face_beard'], 4, 'grey', 'cherry', 'milk', 'stone', 'wood_dk'),
  guest('long', 'tee', 'short', 'long', [], 5, 'brown', 'sky', 'milk', 'ink_lt', 'milk'),
  guest('slick', 'tee', 'short', 'long', ['face_moustache'], 2, 'grey', 'milk', 'milk', 'wood', 'ink'),
  guest('buns', 'dress', 'short', 'bare', [], 3, 'brown', 'tangerine', 'milk', 'tangerine', 'mint_dk'),
  guest('side', 'jacket', 'long', 'long', [], 2, 'ginger', 'leaf', 'cream', 'denim', 'wood_dk'),
  guest('wavy', 'tee', 'short', 'long', [], 1, 'chestnut', 'denim', 'milk', 'cream_dk', 'cherry'),
  guest('crop', 'hoodie', 'long', 'shorts', [], 3, 'brown', 'cherry', 'cherry_dk', 'stone', 'milk'),
  guest('bob', 'skirt', 'short', 'bare', ['face_glasses'], 5, 'chestnut', 'mint', 'milk', 'navy', 'ink'),
  guest('curly', 'tee', 'short', 'long', [], 2, 'ginger', 'mustard', 'milk', 'denim', 'wood_dk'),
  guest('short', 'jacket', 'long', 'long', ['face_beard'], 5, 'ink', 'mint_dk', 'milk', 'ink_lt', 'ink'),
  guest('pony', 'stripes', 'short', 'long', [], 2, 'brown', 'milk', 'mint', 'denim', 'milk'),
  guest('bald', 'tee', 'short', 'long', ['face_moustache'], 3, 'grey', 'sky', 'milk', 'stone', 'wood_dk'),
];
// the staff's faces (s.id picks one of twelve, as today's code picks a character): [head, skin, hair, extra]
const FACES = [['short', 2, 'brown'], ['bob', 1, 'ginger'], ['crop', 4, 'ink'], ['pony', 3, 'ink'], ['side', 1, 'blond'],
  ['curly', 5, 'ink'], ['bun', 2, 'chestnut'], ['short', 3, 'ink', 'face_moustache'], ['long', 4, 'brown'],
  ['slick', 2, 'grey'], ['bun', 5, 'ink'], ['crop', 1, 'chestnut', 'face_beard']];
// the uniforms: what each role wears over the face it has
const UNIFORM = {
  cook: { torso: 'chef', arms: 'long', legs: 'long', hat: 'toque', extras: ['acc_scarf'], c: { top: 'milk', top2: 'milk', bottom: 'ink_lt', shoes: 'ink', accent: 'cherry', hat: 'milk', hat2: 'milk' } },
  waiter: { torso: 'vest', arms: 'shirt', legs: 'long', extras: ['acc_bowtie', 'acc_apron'], c: { top: 'cherry', top2: 'milk', bottom: 'ink', shoes: 'ink', accent: 'ink' } },
  cashier: { torso: 'tee', arms: 'short', legs: 'long', hat: 'cap', extras: [], c: { top: 'mint', top2: 'milk', bottom: 'navy', shoes: 'ink', hat: 'mint', hat2: 'milk' } },
  courier: { torso: 'hoodie', arms: 'long', legs: 'long', hat: 'helmet', extras: ['acc_satchel'], c: { top: 'cherry', top2: 'cherry_dk', bottom: 'ink_lt', shoes: 'milk', accent: 'mustard', hat: 'cherry', hat2: 'milk' } },
};
const HELMET = ['cherry', 'denim', 'mustard', 'mint_dk', 'plum']; // (today's helmet colours by motor slot, in the palette)
const ONE = (head, torso, arms, legs, extras, hat, c) => ({ head, torso, arms, legs, extras, hat, c });
const CAST = {
  // the owner: the face on the office button (curly brown hair, a white tee, denim dungarees); the chef's hat with
  // the cherry band when he cooks (today's mark)
  you: ONE('curly', 'overalls', 'short', 'long', [], null, { skin: 2, hair: 'brown', top: 'milk', bottom: 'denim', shoes: 'wood_dk', accent: 'wood' }),
  'you:chef': ONE('curly', 'overalls', 'short', 'long', [], 'toque', { skin: 2, hair: 'brown', top: 'milk', bottom: 'denim', shoes: 'wood_dk', accent: 'wood', hat: 'milk', hat2: 'cherry' }),
  // the builder while a room is worked on: hard hat, hi-vis waistcoat, a hammer
  builder: ONE('crop', 'vest', 'shirt', 'long', ['face_beard', 'acc_hammer'], 'hard', { skin: 3, hair: 'brown', top: 'tangerine', top2: 'denim', bottom: 'denim', shoes: 'wood_dk', hat: 'mustard' }),
  // the managers, as their portraits (assets/ui4/faces)
  'mgr:entrance': ONE('wavy', 'dress', 'long', 'bare', [], null, { skin: 2, hair: 'ink', top: 'cherry', shoes: 'cherry' }),
  'mgr:dining': ONE('slick', 'vest', 'shirt', 'long', ['face_moustache', 'acc_bowtie'], null, { skin: 3, hair: 'ink', top: 'ink', top2: 'milk', bottom: 'ink', shoes: 'ink', accent: 'ink' }),
  'mgr:kitchen': ONE('bob', 'chef', 'long', 'long', ['acc_scarf'], 'toque', { skin: 1, hair: 'ink', top: 'milk', bottom: 'ink_lt', shoes: 'ink', accent: 'cherry', hat: 'milk', hat2: 'milk' }),
  'mgr:cashier': ONE('horseshoe', 'jacket', 'long', 'long', ['face_glasses', 'face_moustache'], null, { skin: 3, hair: 'grey', top: 'wood', top2: 'cream', bottom: 'stone', shoes: 'wood_dk' }),
  'mgr:terrace': ONE('pony', 'stripes', 'short', 'long', [], null, { skin: 2, hair: 'chestnut', top: 'navy', top2: 'milk', bottom: 'denim', shoes: 'milk', accent: 'cherry' }),
  'mgr:staff': ONE('braid', 'tee', 'short', 'long', ['acc_clipboard'], null, { skin: 1, hair: 'blond', top: 'leaf', bottom: 'stone', shoes: 'wood_dk', accent: 'leaf' }),
  'mgr:bay': ONE('short', 'hoodie', 'long', 'long', ['acc_headset'], 'cap_back', { skin: 2, hair: 'brown', top: 'tangerine', top2: 'wood_lt', bottom: 'denim', shoes: 'milk', hat: 'cream', hat2: 'cherry' }),
  // guests of note: the critic's bowler, monocle and moustache; the star's sunglasses; the inspector's cap and clipboard
  'vip:critic': ONE('slick', 'jacket', 'long', 'long', ['face_monocle', 'face_moustache', 'acc_tie'], 'bowler', { skin: 1, hair: 'grey', top: 'ink', top2: 'milk', bottom: 'ink', shoes: 'ink', accent: 'cherry', hat: 'ink', hat2: 'cherry' }),
  'vip:star': ONE('long', 'dress', 'short', 'bare', ['face_sunglasses'], null, { skin: 3, hair: 'blond', top: 'plum', shoes: 'mustard' }),
  'vip:inspector': ONE('short', 'coat', 'long', 'long', ['face_moustache', 'acc_clipboard'], 'peaked', { skin: 2, hair: 'grey', top: 'navy', bottom: 'navy', shoes: 'ink', hat: 'navy', hat2: 'navy' }),
};

export const GUESTS = GUEST_LOOKS.length;
// a member of staff's look: their role's uniform over one of the twelve faces (n), a courier's helmet by motor (k)
export const staffLook = (role, n, k = 0) => (role === 'you' ? 'you' : role === 'courier' ? `courier:${n}:${k}` : `${role}:${n}`);

// a look key → { parts: [names], c: { slot: palette name } }
// keys: 'g:<n>' a guest, '<role>:<n>' a member of staff (n: their face), 'courier:<n>:<k>' (k: the motor's helmet),
// 'you', 'you:chef', 'builder', 'mgr:<room>', 'vip:<kind>'
function lookOf(key) {
  const [kind, a, b] = key.split(':');
  let L;
  if (kind === 'g') L = GUEST_LOOKS[(+a || 0) % GUEST_LOOKS.length];
  else if (UNIFORM[kind]) {
    const f = FACES[(+a || 0) % FACES.length], u = UNIFORM[kind];
    L = { head: f[0], torso: u.torso, arms: u.arms, legs: u.legs, hat: u.hat, extras: [...u.extras, ...(f[3] ? [f[3]] : [])], c: { ...u.c, skin: f[1], hair: f[2] } };
    if (kind === 'courier') L.c.hat = HELMET[(+b || 0) % HELMET.length];
  } else L = CAST[key] || GUEST_LOOKS[0];
  const hh = K.hatHair, head = L.hat ? hh[L.hat]?.[L.head] || hh['*'][L.head] || L.head : L.head; // (under a hat: the kit's hat_hair)
  const parts = [`head_${head}`, `torso_${L.torso}`, `arms_${L.arms}`, `legs_${L.legs}`, ...(L.hat ? [`hat_${L.hat}`] : []), ...L.extras];
  const skin = L.c.skin || 2;
  return { parts, c: { ...L.c, skin: `skin_${skin}`, blush: `blush_${skin}`, hair: `hair_${L.c.hair || 'brown'}` } };
}

// ---------------------------------------------------------------- the kit
export function peopleReady() {
  if (K) return true;
  const rig = getNode('people', 'rig'), clips = kitClips('people');
  if (!rig || !clips?.length) return false;
  const ex = rig.userData;
  const bones = [];
  const walk = (src, parent) => {
    for (const n of src.children) {
      if (!ex.bones.includes(n.name)) continue;
      bones.push({ name: n.name, parent, p: n.position.clone(), q: n.quaternion.clone() });
      walk(n, n.name);
    }
  };
  walk(rig, null);
  // the rest pose's inverse bind matrices (shared by every skeleton: they never change)
  const tmp = makeBones(bones);
  tmp.root.updateMatrixWorld(true);
  const order = ex.bones.map((b) => tmp.byName[b]);
  const inverses = order.map((b) => b.matrixWorld.clone().invert());
  const palette = {};
  for (const [k, v] of Object.entries(ex.palette)) palette[k] = new THREE.Color(v); // (sRGB hex → the linear working space)
  // walking with both hands full: the legs from 'walk', the arms from 'holding-both' (as assets.js does); eating at
  // the table: seated, the arms from 'interact-right' (as world.js does for today's characters)
  const C = Object.fromEntries(clips.map((c) => [c.name, c]));
  const armsOf = (c) => new Set(c.tracks.filter((t) => /^arm-/.test(t.name)).map((t) => t.name));
  const derived = [];
  if (C.walk && C['holding-both']) { const arms = armsOf(C['holding-both']); derived.push(new THREE.AnimationClip('walk-hold', C.walk.duration, [...C.walk.tracks.filter((t) => !arms.has(t.name)), ...C['holding-both'].tracks])); }
  if (C.sit && C['interact-right']) { const arms = armsOf(C['interact-right']); derived.push(new THREE.AnimationClip('sit-eat', C['interact-right'].duration, [...C.sit.tracks.filter((t) => !arms.has(t.name)), ...C['interact-right'].tracks.filter((t) => arms.has(t.name))])); }
  const torso = bones.find((b) => b.name === 'torso'), root = bones.find((b) => b.name === 'root');
  const holdAt = [ex.hold[0], ex.hold[1] - torso.p.y - root.p.y, ex.hold[2] - torso.p.z - root.p.z]; // (in the torso's frame)
  K = { bones, inverses, order: ex.bones, clips: [...clips, ...derived], palette, slots: ex.slots, holdAt, hatHair: ex.hat_hair, shapes: new Map(), looks: new Map() };
  return true;
}

function makeBones(spec) {
  const byName = {};
  let root = null;
  for (const s of spec) {
    const b = new THREE.Bone(); b.name = s.name; b.position.copy(s.p); b.quaternion.copy(s.q);
    byName[s.name] = b;
    if (s.parent) byName[s.parent].add(b); else root = b;
  }
  return { root, byName };
}

// the merged buffers of a set of parts (position, normal, uv, the joint per vertex, the slot per vertex, the baked
// colour), shared by every look that wears the same parts
function shape(parts) {
  const key = parts.join('+');
  let s = K.shapes.get(key);
  if (s) return s;
  const geos = [];
  for (const name of parts) {
    const node = getNode('people', name);
    let g = null; node?.traverse((o) => { if (!g && o.isMesh) g = o.geometry; });
    if (g) geos.push(g); else console.warn('people: no part', name);
  }
  let nv = 0, ni = 0;
  for (const g of geos) { nv += g.attributes.position.count; ni += g.index ? g.index.count : g.attributes.position.count; }
  const pos = new Float32Array(nv * 3), nrm = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), base = new Float32Array(nv * 4);
  const si = new Uint16Array(nv * 4), sw = new Float32Array(nv * 4), slot = new Uint8Array(nv), idx = new Uint16Array(ni);
  let v0 = 0, i0 = 0;
  for (const g of geos) {
    const P = g.attributes.position, N = g.attributes.normal, U = g.attributes.uv, U1 = g.attributes.uv1, Cc = g.attributes.color;
    for (let i = 0; i < P.count; i++) {
      const v = v0 + i;
      pos[v * 3] = P.getX(i); pos[v * 3 + 1] = P.getY(i); pos[v * 3 + 2] = P.getZ(i);
      nrm[v * 3] = N.getX(i); nrm[v * 3 + 1] = N.getY(i); nrm[v * 3 + 2] = N.getZ(i);
      uv[v * 2] = U.getX(i); uv[v * 2 + 1] = U.getY(i);
      base[v * 4] = Cc.getX(i); base[v * 4 + 1] = Cc.getY(i); base[v * 4 + 2] = Cc.getZ(i); base[v * 4 + 3] = Cc.itemSize > 3 ? Cc.getW(i) : 1;
      slot[v] = Math.floor(U1.getX(i) * 16); si[v * 4] = Math.floor(U1.getY(i) * 16); sw[v * 4] = 1;
    }
    if (g.index) for (let k = 0; k < g.index.count; k++) idx[i0 + k] = g.index.getX(k) + v0;
    else for (let k = 0; k < P.count; k++) idx[i0 + k] = k + v0;
    v0 += P.count; i0 += g.index ? g.index.count : P.count;
  }
  s = {
    position: new THREE.BufferAttribute(pos, 3), normal: new THREE.BufferAttribute(nrm, 3), uv: new THREE.BufferAttribute(uv, 2),
    skinIndex: new THREE.BufferAttribute(si, 4), skinWeight: new THREE.BufferAttribute(sw, 4), index: new THREE.BufferAttribute(idx, 1),
    slot, base, tris: ni / 3,
  };
  K.shapes.set(key, s);
  return s;
}
// a look's geometry: the shape's shared buffers, its own colours (the slots filled in, the occlusion kept)
function lookGeometry(key) {
  let g = K.looks.get(key);
  if (g) return g;
  const L = lookOf(key), s = shape(L.parts);
  const n = s.slot.length, col = new Float32Array(n * 4);
  const bySlot = K.slots.map((name) => (L.c[name] ? K.palette[L.c[name]] || null : null));
  for (let v = 0; v < n; v++) {
    const c = s.slot[v] ? bySlot[s.slot[v]] : null;
    if (c) { col[v * 4] = c.r; col[v * 4 + 1] = c.g; col[v * 4 + 2] = c.b; } else { col[v * 4] = s.base[v * 4]; col[v * 4 + 1] = s.base[v * 4 + 1]; col[v * 4 + 2] = s.base[v * 4 + 2]; }
    col[v * 4 + 3] = s.base[v * 4 + 3];
  }
  g = new THREE.BufferGeometry();
  for (const a of ['position', 'normal', 'uv', 'skinIndex', 'skinWeight']) g.setAttribute(a, s[a]);
  g.setAttribute('color', new THREE.BufferAttribute(col, 4));
  g.setIndex(s.index);
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.8, 0), 1.05);
  K.looks.set(key, g);
  return g;
}
export const lookTris = (key) => (peopleReady() ? shape(lookOf(key).parts).tris : 0);

// ---------------------------------------------------------------- a person
export function makePerson(key) {
  if (!peopleReady()) return null;
  const { root, byName } = makeBones(K.bones);
  const obj = new THREE.Group(); obj.name = 'person';
  obj.add(root);
  const mesh = new THREE.SkinnedMesh(lookGeometry(key), toyKit());
  mesh.castShadow = true; mesh.receiveShadow = false;
  mesh.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.8, 0), 1.05); // (the pose never reaches past it: culled off screen)
  obj.add(mesh);
  const skeleton = new THREE.Skeleton(K.order.map((b) => byName[b]), K.inverses);
  mesh.bind(skeleton, new THREE.Matrix4());
  const mixer = new THREE.AnimationMixer(obj);
  const actions = {};
  for (const clip of K.clips) actions[clip.name] = mixer.clipAction(clip);
  let cur = null;
  const play = (name, fade = 0.2, { once = false, speed = 1 } = {}) => {
    const a = actions[name]; if (!a || a === cur) return a;
    a.reset(); a.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat); a.clampWhenFinished = once; a.timeScale = speed;
    if (cur) cur.crossFadeTo(a, fade, false); a.play();
    cur = a; return a;
  };
  const p = {
    obj, mixer, actions, play, head: byName.head, mesh, toy: true, look: key,
    holdIn: byName.torso, holdAt: K.holdAt, // (where a carried thing goes: on the torso, between the mittens)
    dress(k) { if (k !== p.look) { p.look = k; mesh.geometry = lookGeometry(k); } },
    dispose() { skeleton.dispose(); },
  };
  return p;
}
