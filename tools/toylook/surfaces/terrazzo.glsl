// terrazzo: the entrance and the cashier. Cream terrazzo cast in 1 m slabs, thin brass-coloured joints, sparse
// low-contrast chips 1 to 5 cm across (no finer grit: it only shimmers on a phone).
const float T = 1.0, JOINT = 0.007, BEVEL = 0.006;

float height(vec2 p) { return 0.002 * smoothstep(0.0, BEVEL, grid(p, vec2(T), JOINT, 0.004).d); }

vec3 surface(vec2 p) {
  Tile t = grid(p, vec2(T), JOINT, 0.004);
  vec4 h = rnd4(t.id, 7);
  vec3 c = mix(CREAM, CREAM_L, 0.05 + 0.25 * h.x) * (1.0 + 0.03 * fbm(p, 1.0, 3, 80));
  for (int i = 0; i < 2; i++) {
    vec3 k = i == 0 ? chips(p, 0.06, 0.42, 0.006, 0.011, 91, 0.3) : chips(p, 0.12, 0.3, 0.012, 0.024, 92, 0.3);
    vec3 col = k.y < 0.4 ? CREAM_D : k.y < 0.62 ? MILK : k.y < 0.8 ? mix(STONE, CREAM, 0.3) : k.y < 0.9 ? mix(WOOD_L, CREAM, 0.45) : k.y < 0.96 ? mix(MINT, CREAM, 0.35) : mix(CHERRY_L, CREAM, 0.4);
    c = mix(c, col * (0.9 + 0.2 * k.z), k.x * 0.7);
  }
  vec3 brass = mix(MUSTARD, WOOD_D, 0.4);
  float inJoint = 1.0 - smoothstep(-0.0015, 0.0015, t.d);
  c = mix(c, brass, inJoint * 0.85);
  c *= keyShade(normalAt(p, 0.0015), 0.5);
  return occlude(c, mix(0.8, 1.0, smoothstep(-0.002, 0.006, t.d) + inJoint));
}
