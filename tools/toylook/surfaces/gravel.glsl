// gravel: the little park across the street. Raked sand and gravel in cream and stone, pebbles 1.5 to 3 cm across (no
// finer grit: it shimmers on a phone), a slow unevenness; close to the pavement's tone, so the edge of the picture
// stays quiet.
float height(vec2 p) { return 0.0; }

vec3 surface(vec2 p) {
  vec3 c = mix(CREAM_D, CREAM, 0.4);
  c *= 1.0 + 0.07 * fbm(p, 0.4, 3, 61);
  c *= 1.0 + 0.012 * sin((p.y + 0.15 * fbm(p, 0.5, 2, 64)) * 6.2831853 * 4.0); // (raked)
  vec3 k1 = chips(p, 0.05, 0.45, 0.008, 0.014, 62, 0.4), k2 = chips(p + 0.3, 0.08, 0.3, 0.012, 0.02, 63, 0.4);
  c = mix(c, mix(STONE, CREAM_D, k1.y), k1.x * 0.4);
  c = mix(c, mix(CREAM_L, STONE, k2.y), k2.x * 0.35);
  return c;
}
