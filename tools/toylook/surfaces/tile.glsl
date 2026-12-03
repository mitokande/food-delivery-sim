// tile: the kitchen. Milk-white glazed tiles, 0.5 m, in stone grout: pillowy glazed edges, a soft sheen towards the
// key light, each tile a hair warmer or cooler.
const float T = 0.5, JOINT = 0.012, BEVEL = 0.035;

float height(vec2 p) { float d = grid(p, vec2(T), JOINT, 0.02).d; return 0.006 * sqrt(clamp(d / BEVEL, 0.0, 1.0)); }

vec3 surface(vec2 p) {
  Tile t = grid(p, vec2(T), JOINT, 0.02);
  vec4 h = rnd4(t.id, 5);
  vec3 c = mix(MILK, mix(CREAM_L, CHROME_L, 0.4 + 0.6 * h.y), 0.25 + 0.3 * h.x); // (warm and cool whites, never pure white)
  c *= 1.0 + 0.025 * fbm(p, 2.0, 3, 60); // (the glaze pools a little)
  // the glaze: a broad soft highlight on the side towards the key light
  vec2 g = t.lp / (T * 0.5);
  c *= 1.0 + 0.035 * clamp(dot(g, normalize(KEY.xy)), -1.0, 1.0);
  vec3 grout = mix(STONE, CHROME, 0.4) * (1.0 + 0.06 * fbm(p, 8.0, 2, 61));
  c = mix(grout, c, smoothstep(-0.002, 0.002, t.d));
  c *= keyShade(normalAt(p, 0.002), 0.6);
  return occlude(c, mix(0.8, 1.0, smoothstep(-0.006, BEVEL * 0.6, t.d)));
}
