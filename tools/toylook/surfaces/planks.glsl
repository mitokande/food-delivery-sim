// planks: the staff room. Warm wood boards along x, 1/6 m wide, cut at staggered joints, each board its own tone, a
// soft grain, rounded edges and dark seams.
const float W = 1.0 / 6.0, JOINT = 0.004, BEVEL = 0.008;

float height(vec2 p) { return 0.003 * smoothstep(-0.001, BEVEL, boards(p, W, 4, JOINT, 0.004, 11).d); }

// wood grain on a board: long streaks, and thin late-wood lines that wander across it
float grain(vec2 q, vec2 lp, float w, vec4 h, int salt) {
  float streak = fbm(q, vec2(0.5, 24.0), 3, salt + int(h.z * 40.0));
  float f = fract(lp.y / w * 2.0 + 3.0 * fbm(q, vec2(0.4, 3.0), 2, salt + 50) + h.w * 5.0);
  float line = exp(-pow((f - 0.5) / 0.11, 2.0));
  return 0.4 * streak - 0.12 * line;
}

vec3 surface(vec2 p) {
  Tile t = boards(p, W, 4, JOINT, 0.004, 11);
  vec4 h = rnd4(t.id, 12);
  vec3 c = mix(WOOD, WOOD_L, 0.1 + 0.5 * h.x);
  c = mix(c, WOOD_D, 0.25 * h.y * h.y); // (a few darker boards)
  c *= 1.0 + grain(p + h.zw * vec2(3.0, 1.0), t.lp, W, h, 13);
  vec3 seam = mix(WOOD_D, INK, 0.4);
  c = mix(seam, c, smoothstep(-0.0012, 0.0012, t.d));
  c *= keyShade(normalAt(p, 0.0015), 0.55);
  return occlude(c, mix(0.6, 1.0, smoothstep(-0.002, BEVEL, t.d)));
}
