// deck: the terrace. Wide weathered deck boards along x, 0.25 m, with open gaps between them, screws at the joints.
const float W = 0.25, GAP = 0.014, BEVEL = 0.012;

float height(vec2 p) { return 0.004 * smoothstep(-0.001, BEVEL, boards(p, W, 2, GAP, 0.006, 21).d); }

vec3 surface(vec2 p) {
  Tile t = boards(p, W, 2, GAP, 0.006, 21);
  vec4 h = rnd4(t.id, 22);
  vec3 c = mix(mix(WOOD, WOOD_L, 0.3 + 0.5 * h.x), CREAM_D, 0.12 + 0.12 * h.y); // (sun-bleached)
  // the grain: streaks, wandering lines, a bleached patch here and there
  vec2 q = p + h.zw * vec2(3.0, 1.0);
  float f = fract(t.lp.y / W * 3.0 + 3.0 * fbm(q, vec2(0.3, 3.0), 2, 25) + h.w * 5.0);
  c *= 1.0 + 0.4 * fbm(q, vec2(0.5, 16.0), 3, 23 + int(h.z * 40.0)) - 0.1 * exp(-pow((f - 0.5) / 0.1, 2.0));
  c = mix(c, CREAM_D, 0.12 * smoothstep(0.05, 0.3, fbm(p, vec2(0.75, 3.0), 2, 24)));
  // screws: a pair at each end of the board
  vec2 e = vec2(t.size.x * 0.5 - abs(t.lp.x) - 0.05, abs(t.lp.y) - W * 0.25);
  c = mix(c, mix(WOOD_D, INK, 0.3), 0.7 * (1.0 - smoothstep(0.005, 0.008, length(e))));
  vec3 gap = mix(INK, INK_L, 0.3);
  c = mix(gap, c, smoothstep(-0.002, 0.002, t.d));
  c *= keyShade(normalAt(p, 0.002), 0.55);
  return occlude(c, mix(0.5, 1.0, smoothstep(-0.003, BEVEL, t.d)));
}
