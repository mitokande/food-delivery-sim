// concrete: the car park beyond the alley. Large sawn concrete slabs (2 m) in a quiet warm grey between the pavement's
// cream and the street's ink (a dark asphalt plot drew the eye to the corner), soft joints, a slow unevenness, a few
// faint oil spots where the cars stand; no grit.
const float T = 2.0, JOINT = 0.014, BEVEL = 0.025;

float height(vec2 p) { return 0.003 * smoothstep(-0.001, BEVEL, grid(p, vec2(T), JOINT, 0.02).d); }

vec3 surface(vec2 p) {
  Tile t = grid(p, vec2(T), JOINT, 0.02);
  vec4 h = rnd4(t.id, 51);
  vec3 c = mix(STONE, CREAM_D, 0.42 + 0.12 * h.x);
  c *= 1.0 + 0.05 * fbm(p, 0.5, 3, 52) + 0.02 * (h.y - 0.5);
  vec3 k = chips(p, 1.0, 0.22, 0.07, 0.18, 53, 0.6); // (oil spots)
  c = mix(c, mix(STONE, INK_L, 0.4), k.x * 0.3);
  c = mix(mix(STONE, INK_L, 0.28), c, smoothstep(-0.002, 0.002, t.d));
  c *= keyShade(normalAt(p, 0.002), 0.5);
  return occlude(c, mix(0.86, 1.0, smoothstep(-0.004, BEVEL, t.d)));
}
