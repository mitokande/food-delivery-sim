// pavers: around the building. Large cream slabs, 1 m square, a stone one here and there, pillowy edges, soft sandy
// joints. Quiet (it is the largest surface on screen, and a fine grid only shimmers on a phone): almost no tone change
// from slab to slab, no grit; the pavement reads as outdoors by its warmer, darker cream and its plain slabs.
const float T = 1.0, JOINT = 0.014, BEVEL = 0.035;

float height(vec2 p) { return 0.005 * smoothstep(-0.001, BEVEL, grid(p, vec2(T), JOINT, 0.025).d); }

vec3 surface(vec2 p) {
  Tile t = grid(p, vec2(T), JOINT, 0.025);
  vec4 h = rnd4(t.id, 9);
  vec3 c = mix(CREAM_D, CREAM, 0.6 + 0.14 * h.y);
  c = mix(c, mix(STONE, CREAM_D, 0.6), h.x < 0.07 ? 0.15 : 0.0); // (a stone slab here and there)
  c *= 1.0 + 0.012 * (h.z - 0.5) + 0.03 * fbm(p, 1.0, 2, 50);
  vec3 sand = mix(STONE, CREAM_D, 0.62);
  c = mix(sand, c, smoothstep(-0.002, 0.002, t.d));
  c *= keyShade(normalAt(p, 0.002), 0.5);
  return occlude(c, mix(0.82, 1.0, smoothstep(-0.004, BEVEL, t.d)));
}
