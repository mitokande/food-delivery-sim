// carpet: the office. Deep cherry carpet: a calm tone-on-tone diamond lattice that reads from afar and a soft, slow
// pile (nothing finer than a few centimetres: a fine weave only shimmers on a phone).
float height(vec2 p) { return 0.0; }

vec3 surface(vec2 p) {
  vec3 c = mix(CHERRY_D, CHERRY, 0.3); // (deep: a large saturated area shouts over the furniture)
  // the lattice: diagonal bands 0.5 m apart, a shade lighter, soft-edged
  vec2 r = vec2(p.x + p.y, p.x - p.y) / 0.5;
  vec2 f = abs(fract(r) - 0.5);
  float line = 1.0 - smoothstep(0.03, 0.075, min(f.x, f.y));
  c = mix(c, mix(CHERRY_D, CHERRY, 0.62), line * 0.5);
  // the pile, brushed one way and another
  c *= 1.0 + 0.05 * fbm(p, 5.0, 2, 30) + 0.05 * fbm(p, 1.0, 2, 31);
  return c;
}
