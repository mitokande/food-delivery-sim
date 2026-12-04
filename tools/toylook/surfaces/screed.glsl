// screed: the floor of a room in ruins (level 0, cleared out or not yet). Bare cement screed in the palette's stone and
// cream: slow damp and dusty patches, saw-cut joints every 2 m, a few cracks wandering across it, stains, splashes of
// plaster. Plain enough that the junk on it reads, rough enough that the room reads as "not done up yet" next to the
// finished floors. Flat (the cracks and joints are colour): no bevel to light.
const float T = 2.0, JOINT = 0.014;

float height(vec2 p) { return 0.0; }

vec3 surface(vec2 p) {
  Tile t = grid(p, vec2(T), JOINT, 0.0);
  vec4 h = rnd4(t.id, 31);
  vec3 c = mix(STONE, CREAM_D, 0.52 + 0.1 * (h.x - 0.5)); // (each pour a shade apart)
  // slow unevenness: darker, damper patches and lighter, dustier ones
  float u = fbm(p, 0.4, 3, 32);
  c = mix(c, mix(STONE, INK_L, 0.18), smoothstep(0.04, 0.3, u) * 0.5);
  c = mix(c, mix(CREAM_D, CREAM, 0.4), smoothstep(-0.04, -0.3, u) * 0.55);
  c *= 1.0 + 0.04 * fbm(p, 2.0, 2, 33);
  // the trowel's sweeps: faint arcs
  float a = fbm(p, vec2(0.6, 0.6), 2, 34) * 9.0 + length(p - vec2(2.0, 1.0)) * 2.5;
  c *= 1.0 + 0.018 * sin(a * 6.2831853);
  // stains: a few large soft blotches (water, oil), low contrast
  vec3 st = chips(p, 1.0, 0.3, 0.12, 0.3, 35, 0.6);
  c = mix(c, mix(STONE, INK_L, 0.3 + 0.2 * st.y), st.x * 0.28);
  // splashes of plaster
  vec3 sp = chips(p, 0.45, 0.14, 0.016, 0.04, 36, 0.5);
  c = mix(c, mix(CREAM_L, MILK, sp.y), sp.x * 0.75);
  // cracks: where a wandering noise crosses zero, only here and there, about 2 cm wide with a soft edge
  float n = fbm(p + vec2(0.37, 1.7), 0.8, 2, 37), m = smoothstep(0.12, 0.26, fbm(p, 0.3, 2, 38));
  float cr = (1.0 - smoothstep(0.01, 0.026, abs(n))) * m;
  c = mix(c, mix(INK_L, STONE, 0.4), cr * 0.6);
  // the saw-cut joints
  c = mix(mix(STONE, INK_L, 0.32), c, smoothstep(-0.003, 0.003, t.d));
  return c;
}
