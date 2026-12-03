// checker: the dining hall. Ink and cream terrazzo checker, 1 m tiles: cast terrazzo with round, soft chips, sparse and
// 1.5 to 3 cm across (finer grit only shimmers on a phone and reads as noise up close), a hair-thin joint with a
// rounded edge, each tile a touch different.
const float T = 1.0, JOINT = 0.005, BEVEL = 0.014;

float height(vec2 p) { return 0.004 * smoothstep(-0.002, BEVEL, grid(p, vec2(T), JOINT, 0.012).d); }

vec3 surface(vec2 p) {
  Tile t = grid(p, vec2(T), JOINT, 0.012);
  bool ink = ((t.id.x + t.id.y) & 1) == 0;
  vec4 h = rnd4(t.id, 3);
  // the cast: a soft charcoal (never dead black) or the palette's cream, each tile a touch lighter or darker
  vec3 c = ink ? mix(INK, INK_L, 0.28 + 0.12 * h.x) : mix(mix(CREAM, CREAM_D, 0.08), CREAM_L, 0.25 * h.x);
  c *= 1.0 + (ink ? 0.06 : 0.02) * fbm(p, 1.2, 2, 20 + int(h.y * 50.0)); // (a soft cloudy pour)
  // chips: round pebbles; pale stone and cream ones on ink, warm tan, brick and grey ones on cream
  vec3 k = ink ? chips(p, 0.085, 0.5, 0.0075, 0.014, 40, 0.15) : chips(p, 0.08, 0.42, 0.006, 0.011, 41, 0.15);
  vec3 col = ink ? (k.y < 0.5 ? mix(STONE, CREAM, 0.6) : k.y < 0.82 ? mix(STONE, INK_L, 0.35) : k.y < 0.95 ? CREAM_D : mix(MUSTARD, STONE, 0.5))
                 : (k.y < 0.4 ? mix(WOOD, CREAM_D, 0.4) : k.y < 0.7 ? mix(STONE, CREAM_D, 0.25) : k.y < 0.88 ? mix(CHERRY_D, CREAM_D, 0.35) : mix(INK_L, STONE, 0.3));
  c = mix(c, col * (0.92 + 0.16 * k.z), k.x * (ink ? 0.72 : 0.6));
  // the joint: a stone line between the tiles, shaded into a groove
  vec3 grout = mix(STONE, CREAM_D, 0.35);
  c = mix(grout, c, smoothstep(-0.0015, 0.0015, t.d));
  c *= keyShade(normalAt(p, 0.0015), 0.55);
  return occlude(c, mix(0.6, 1.0, smoothstep(-0.004, BEVEL * 0.8, t.d)));
}
