// Ferdi's "toy diner" look (idle4.html?look=toy): our own vehicles and the mailbox by the door, in place of today's (the
// courier game's scooters, Kenney's car kit, a box on a post). Loaded only under the flag (world.js imports it with the
// kits). The kit (assets/models/garage.glb, tools/blender/garage.py): each model is one mesh in the kit material and its
// contact card; what turns (a wheel, an axle's pair of wheels, the mailbox's flag) is a PART: each vertex carries its
// part in uv.v ((part + 0.5) / 16, 0 the body) and the model's extras `parts` give each part's pivot (it turns about x).
// A model is made once into one skinned geometry (a bone per part: one draw call, the wheels turning) and cached; each
// ride gets its own bones. A ride: { root, mesh, card, parts (the bones of parts 1..n), seat (where a rider's origin
// goes, or null), roll(d) (the wheels turn as for d metres forward), update(dt, speed) (makeBike()'s, for syncBikes),
// dispose() }, at the game's scale (no scaling), front +z.
import * as THREE from 'three';
import { getNode } from '../assets.js';
import { toyKit, toyShadow } from './toy.js';

// the motors by the game's tier names (world.js TIERS)
export const MOTOR = { rustbucket: 'motor_rustbucket', zippy: 'motor_zippy', vespetta: 'motor_vespetta', volt: 'motor_volt', viper: 'motor_viper' };
export const garageReady = () => ['mailbox', 'food_truck', 'tour_van', 'tip', 'puff', 'scaffold_post', 'scaffold_tube', ...Object.values(MOTOR)].every((n) => getNode('garage', n));

const shapes = new Map(); // model → { geo, card, pivots, ex }
function shape(name) {
  let s = shapes.get(name);
  if (s) return s;
  const node = getNode('garage', name);
  if (!node) return null;
  let body = null, card = null;
  node.traverse((o) => { if (o.isMesh) { if (o.material?.name === 'toy_shadow') card = o.geometry; else body = o.geometry; } });
  const ex = node.userData || {}, pivots = (ex.parts || []).map((p) => new THREE.Vector3(...p));
  // the joint per vertex from its part (uv.v), weight 1: rigid parts
  const uv = body.attributes.uv, n = uv.count, si = new Uint16Array(n * 4), sw = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) { si[i * 4] = Math.min(pivots.length, Math.floor(uv.getY(i) * 16)); sw[i * 4] = 1; }
  const geo = new THREE.BufferGeometry();
  for (const a of ['position', 'normal', 'uv', 'color']) geo.setAttribute(a, body.attributes[a]);
  geo.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); geo.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4));
  geo.setIndex(body.index);
  geo.computeBoundingSphere(); geo.boundingSphere.radius += 0.05; // (the parts turn in place: they never reach past it)
  s = { geo, card, pivots, ex, inv: [new THREE.Matrix4(), ...pivots.map((p) => new THREE.Matrix4().makeTranslation(-p.x, -p.y, -p.z))] };
  shapes.set(name, s);
  return s;
}

export function makeRide(name) {
  const s = shape(name);
  if (!s) return null;
  const root = new THREE.Group(); root.name = name;
  const base = new THREE.Bone(), parts = s.pivots.map((p) => { const b = new THREE.Bone(); b.position.copy(p); base.add(b); return b; });
  root.add(base);
  const mesh = new THREE.SkinnedMesh(s.geo, toyKit());
  mesh.castShadow = mesh.receiveShadow = true;
  mesh.boundingSphere = s.geo.boundingSphere.clone();
  root.add(mesh);
  const skeleton = new THREE.Skeleton([base, ...parts], s.inv);
  mesh.bind(skeleton, new THREE.Matrix4());
  let card = null;
  if (s.card) { card = new THREE.Mesh(s.card, toyShadow()); card.castShadow = card.receiveShadow = false; card.renderOrder = -1; root.add(card); }
  let seat = null;
  if (s.ex.seat) { seat = new THREE.Object3D(); seat.position.fromArray(s.ex.seat); base.add(seat); }
  // the wheels (parts on an axle: their pivot's height is their radius) turn as the ride goes forward
  const wheels = parts.filter((b) => b.position.y > 0.05 && name !== 'mailbox');
  const roll = (d) => { for (const b of wheels) b.rotation.x += d / b.position.y; };
  return {
    root, mesh, card, parts, seat, ex: s.ex, toy: true, model: base, rider: null, roll,
    update(dt, speed) { roll(speed * dt); }, // (makeBike()'s update: no lean, no springs at the game's zoom)
    dispose() { skeleton.dispose(); },
  };
}
// a courier's motor of a tier (world.js TIERS)
export const makeMotor = (tier) => makeRide(MOTOR[tier] || MOTOR.rustbucket);
