// asphalt: the street. Ink asphalt, a little lifted, with a soft stone speckle (pebbles a centimetre or two across: no
// finer grit, it only shimmers on a phone) and a slow, soft unevenness.
float height(vec2 p) { return 0.0; }

vec3 surface(vec2 p) {
  vec3 c = mix(INK_L, STONE, 0.12);
  c *= 1.0 + 0.14 * fbm(p, 0.25, 4, 70) + 0.05 * fbm(p, 3.0, 2, 74);
  vec3 k1 = chips(p, 0.06, 0.4, 0.007, 0.012, 72, 0.3), k2 = chips(p + 0.5, 0.09, 0.25, 0.01, 0.016, 73, 0.3);
  c = mix(c, mix(STONE, CREAM_D, k1.y), k1.x * 0.35);
  c = mix(c, k2.y < 0.6 ? INK : STONE, k2.x * 0.35);
  return c;
}
