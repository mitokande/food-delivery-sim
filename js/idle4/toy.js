// Ferdi's "toy diner" look (design/ferdis-toy-look.md): the game's look. Everything it changes sits behind TOY, which
// is on unless the address says ?look=old: that still gives the look before it, untouched, and loads none of this.
// (Comments that say "under ?look=toy" date from when the parameter turned it on; they mean "under TOY".)
// Here: the one light rig (a warm key from the screen's upper left, lilac shade, a weak cool fill, the night's lamps)
// and the one material every lit surface goes through (a Lambert material with its light loop replaced: a soft
// two-step ramp, lilac shadows and occlusion, a lighter shade on light colours, rim sheen, gloss, painted chrome, glass,
// lamp glass, foliage, cloth, a light warm vignette).
import * as THREE from 'three';

export const TOY = new URLSearchParams(location.search).get('look') !== 'old';
// the game's grade (look.js) without its saturation boost, toe and S-curve, and with the shoulder starting late: with
// them a lit cherry came out pure red, mint and wood pure hues, ink black and a lit cream pressed back to its base. The
// palette's colours reach the screen as the light leaves them (the rig below is tuned for that).
export const TOY_GRADE = { sat: 1.0, toe: false, curve: 0.0, knee: 0.9 };
// the interface's pictures: a path of today's art → our own (assets/toyui/ui.json, read by toyui.js under the flag
// before the interface is made); today's path where there is none, and always without the flag (PICS stays empty)
export const PICS = {};
export const pic = (p) => PICS[p] || p;

// ---------------------------------------------------------------- shared uniforms (the clock sets them, toyTick)
const C = () => new THREE.Color();
const U = {
  toyShade: { value: C() }, // what the sky and ground light turn into on a face turned from the key (a multiplier)
  toyShadeCast: { value: C() }, // the same in a cast shadow (lilac: shadows on the floor read as shadows)
  toyBounce: { value: 1 }, // how much a light colour's shade is lifted back (the light a room throws back off it)
  toyLift: { value: C() }, // lilac added where the key doesn't reach (dark colours' shadows go lilac, not black)
  toyHaze: { value: C() }, // a warm sheen added where it does (lit colours go lighter, not more saturated)
  toyAO: { value: C() }, // the tint of the deepest baked occlusion (vertex alpha 0)
  toyRim: { value: C() }, // the rim sheen on the key side
  toySky: { value: C() }, toyHor: { value: C() }, toyGnd: { value: C() }, // the painted reflection: sky, horizon line, floor
  toyGlow: { value: 0.3 }, // lamp glass (id 3): how much it glows (more at night)
  toyLampC: { value: C() }, // the night's lamps: their colour × strength (0 by day)
  toyIndoor: { value: 0 }, // how much the lamps' light keeps the night sky off what they light
  toyLampMap: { value: null }, toyLampBox: { value: new THREE.Vector4(0, 0, 1, 1) }, // where they are: a field on the ground
  toyInk: { value: C() }, toyCard: { value: 1 }, // contact-shadow cards: their ink, their strength
  toyVig: { value: C() }, // the warm vignette: the tint the screen's corners go to
};

// ---------------------------------------------------------------- the shader
// Surface ids (the kit's uv.x, design doc): 0 clay, 1 gloss, 2 glass, 3 lamp glass, 5 chrome, 7 foliage, 9 cloth,
// 10 emissive. Per-surface differences are uniforms, never defines: one program family for every toy material.
const FRAG_PARS = /* glsl */`
uniform float toyId, toyGloss, toyFoot, toyGlow, toyIndoor, toyBounce;
uniform vec3 toyShade, toyShadeCast, toyLift, toyHaze, toyAO, toyRim, toySky, toyHor, toyGnd, toyLampC, toyVig;
varying vec2 vToyNdc;
uniform sampler2D toyLampMap;
uniform vec4 toyLampBox;
#ifdef TOY_KIT
varying float vToyId;
#endif
float toyIs( float id, float k ) { return 1.0 - step( 0.5, abs( id - k ) ); }
// the gentle two-step ramp: shade, a half tone, full light
float toyRamp( float x ) { return 0.45 * smoothstep( -0.08, 0.14, x ) + 0.55 * smoothstep( 0.28, 0.62, x ); }
// the painted reflection (world reflection vector r, key direction l, world position p, world normal's y): the floor
// below (darker straight down), the sky above, a bright horizon line, brighter towards the key. With the camera
// fixed at 44° down a vertical surface always sees the floor at the same angle, so the reflection rises towards the
// horizon with height (as it would: higher up, the floor it sees is further away) and the key-side streak is what
// makes a chrome post read as chrome. A flat face sees one angle all over (the camera is orthographic): broad soft
// diagonal glints painted across vertical faces by their position keep a steel front or a window from reading flat.
vec3 toyEnv( vec3 r, vec3 l, vec3 p, float ny ) {
	r.y += 0.55 * smoothstep( 0.0, 1.8, p.y ) * ( 1.0 - abs( ny ) );
	vec3 c = mix( toyGnd * mix( 0.6, 1.0, smoothstep( -0.85, -0.1, r.y ) ), toySky, smoothstep( -0.15, 0.35, r.y ) );
	c += toyHor * ( 1.0 - smoothstep( 0.0, 0.1, abs( r.y - 0.04 ) ) );
	float g = fract( ( p.x + p.z ) * 0.42 + p.y * 0.75 );
	c *= 0.8 + 0.5 * smoothstep( 0.0, 0.16, g ) * ( 1.0 - smoothstep( 0.24, 0.5, g ) ) * ( 1.0 - 0.6 * abs( ny ) );
	// round the key's side: brighter towards it, a crisp bright band facing it with a dark band beside it (what makes
	// a post or a pedestal read as polished metal)
	float k = dot( normalize( r.xz + vec2( 1e-4 ) ), normalize( l.xz + vec2( 1e-4 ) ) );
	c *= ( 0.5 + 0.5 * smoothstep( -0.6, 0.7, k ) ) * ( 1.0 - 0.4 * ( 1.0 - smoothstep( 0.0, 0.16, abs( k - 0.48 ) ) ) );
	return c + toyHor * ( smoothstep( 0.72, 0.88, k ) * 0.6 + pow( max( k, 0.0 ), 8.0 ) * 0.35 ) * ( 1.0 - abs( r.y ) );
}
`;
// soft, still shadows: four hardware-filtered taps on a fixed square `radius` texels wide, a smooth penumbra about
// 3.5 texels across (three's own PCF turns its five taps per pixel: a dither that crawls over the floor as the camera
// pans). One tap fewer than three's.
const SHADOW_PARS = /* glsl */`
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
#if defined( SHADOWMAP_TYPE_PCF )
float toyShadowAt( sampler2DShadow map, vec2 size, float intensity, float bias, float radius, vec4 c ) {
	c.xyz /= c.w; c.z += bias;
	if ( c.x < 0.0 || c.x > 1.0 || c.y < 0.0 || c.y > 1.0 || c.z > 1.0 ) return 1.0;
	vec2 d = 0.5 * radius / size;
	float s = texture( map, vec3( c.xy + d, c.z ) ) + texture( map, vec3( c.xy - d, c.z ) )
		+ texture( map, vec3( c.xy + vec2( d.x, - d.y ), c.z ) ) + texture( map, vec3( c.xy + vec2( - d.x, d.y ), c.z ) );
	return mix( 1.0, s * 0.25, intensity );
}
#else
float toyShadowAt( sampler2D map, vec2 size, float intensity, float bias, float radius, vec4 c ) { return getShadow( map, size, intensity, bias, radius, c ); }
#endif
#endif
`;
// the vertex colours: rgb the colour, alpha the baked occlusion (never the opacity)
const COLOR_FRAG = /* glsl */`
float toyOcc = 1.0;
#if defined( USE_COLOR_ALPHA )
	diffuseColor.rgb *= vColor.rgb; toyOcc = vColor.a;
#elif defined( USE_COLOR ) || defined( USE_INSTANCING_COLOR ) || defined( USE_BATCHING_COLOR )
	diffuseColor.rgb *= vColor.rgb;
#endif
`;
const LIGHT_FRAG = /* glsl */`
vec3 tV = isOrthographic ? vec3( 0.0, 0.0, 1.0 ) : normalize( vViewPosition );
float tNv = saturate( dot( normal, tV ) );
vec3 tWp = ( ( vec4( - vViewPosition, 1.0 ) - viewMatrix[ 3 ] ) * viewMatrix ).xyz;
vec3 tNw = inverseTransformDirection( normal, viewMatrix );
#ifdef TOY_KIT
float tId = floor( vToyId + 0.5 );
#else
float tId = toyId;
#endif
float tGl = toyIs( tId, 1.0 ), tGlass = toyIs( tId, 2.0 ), tLamp = toyIs( tId, 3.0 ), tMet = toyIs( tId, 5.0 );
float tLeaf = toyIs( tId, 7.0 ), tCloth = toyIs( tId, 9.0 ), tEmis = toyIs( tId, 10.0 );
float tGloss = max( toyGloss, 0.7 * tGl + tGlass + tMet );
// the key (directional light 0, the one with the shadow) through the ramp; the others are fill, wrapped
vec3 tL = vec3( 0.0, 1.0, 0.0 ), tKeyC = vec3( 0.0 ), tFill = vec3( 0.0 );
float tSh = 1.0, tVis = 0.0, tRamp = 0.0;
#if NUM_DIR_LIGHTS > 0
DirectionalLight tDl;
#pragma unroll_loop_start
for ( int i = 0; i < NUM_DIR_LIGHTS; i ++ ) {
	tDl = directionalLights[ i ];
	#if UNROLLED_LOOP_INDEX == 0
		#if defined( USE_SHADOWMAP ) && ( UNROLLED_LOOP_INDEX < NUM_DIR_LIGHT_SHADOWS )
		if ( receiveShadow ) tSh = toyShadowAt( directionalShadowMap[ i ], directionalLightShadows[ i ].shadowMapSize, directionalLightShadows[ i ].shadowIntensity, directionalLightShadows[ i ].shadowBias, directionalLightShadows[ i ].shadowRadius, vDirectionalShadowCoord[ i ] );
		#endif
		tL = tDl.direction; tKeyC = tDl.color;
		tRamp = toyRamp( mix( dot( normal, tL ), dot( normal, tL ) * 0.5 + 0.5, tLeaf * 0.5 ) ); tVis = tRamp * tSh;
	#else
		tFill += tDl.color * saturate( dot( normal, tDl.direction ) * 0.6 + 0.4 );
	#endif
}
#pragma unroll_loop_end
#endif
vec3 tAmb = ambientLightColor;
#if NUM_HEMI_LIGHTS > 0
#pragma unroll_loop_start
for ( int i = 0; i < NUM_HEMI_LIGHTS; i ++ ) {
	tAmb += getHemisphereLightIrradiance( hemisphereLights[ i ], normal );
}
#pragma unroll_loop_end
#endif
// the night's lamps: a field on the ground, lighting from above, fading out a few metres up (a room evenly, its pools a
// little more); where they shine the night sky's lilac gives way to them (or a lit room goes pink)
float tLampF = texture2D( toyLampMap, ( tWp.xz - toyLampBox.xy ) * toyLampBox.zw ).r;
float tLampK = tLampF / ( 0.35 + tLampF ) * 1.35 * ( 1.0 - smoothstep( 0.4, 4.5, tWp.y ) ) * ( 0.65 + 0.35 * tNw.y );
float tIn = 1.0 - toyIndoor * min( 1.0, tLampF * 1.6 );
tAmb *= tIn;
// diffuse: where the key doesn't reach the sky and ground light go darker, less so on light colours (bounce: a cream
// wall's shade side stays cream, a cherry seat's goes deep); in a cast shadow (a face turned to the key, shadowed) they
// go lilac and keep little bounce, so shadows on a light floor still read; occlusion goes lilac too. Pieces with no
// baked occlusion (today's kits, code-built boxes) get a little at their feet from their height (toyFoot)
toyOcc *= 1.0 - toyFoot * 0.4 * ( 1.0 - smoothstep( 0.0, 0.45, tWp.y ) ) * ( 1.0 - smoothstep( 0.5, 0.9, abs( tNw.y ) ) );
vec3 tAOc = mix( toyAO, vec3( 1.0 ), toyOcc );
vec3 tAlb = diffuseColor.rgb;
float tBw = min( 1.0, toyBounce * dot( tAlb, vec3( 0.2126, 0.7152, 0.0722 ) ) );
vec3 tShd = mix( mix( toyShade, vec3( 1.0 ), tBw ), mix( toyShadeCast, vec3( 1.0 ), tBw * 0.35 ), tRamp );
vec3 tIrr = ( tAmb * mix( tShd, vec3( 1.0 ), tVis ) + tFill + toyLampC * tLampK ) * tAOc + tKeyC * tVis * mix( tAOc, vec3( 1.0 ), 0.5 );
// lit: a warm sheen (lighter, not more saturated); shade: lilac (dark colours' shade goes lilac, not black)
vec3 tOut = tIrr * BRDF_Lambert( tAlb ) + mix( toyLift * tIn, toyHaze, tVis ) * toyOcc;
tOut += tAlb * tKeyC * ( tLeaf * 0.06 * smoothstep( 0.4, 1.0, tNw.y ) * tSh ); // foliage: a light top
// the painted reflection, a fresnel
vec3 tLw = inverseTransformDirection( tL, viewMatrix );
vec3 tEnv = toyEnv( inverseTransformDirection( reflect( - tV, normal ), viewMatrix ), tLw, tWp, tNw.y ) + toyLampC * ( tLampF * 0.15 ); // (at night: the lit room in it)
float tFr = pow( 1.0 - tNv, 3.0 );
// gloss (vinyl, enamel, glaze): a broad soft highlight from the key, the sky's sheen at grazing angles
float tNh = saturate( dot( normal, normalize( tL + tV ) ) );
float tSp = smoothstep( 0.25, 0.85, pow( tNh, mix( 6.0, 48.0, tGloss ) ) );
tOut += ( tKeyC * ( tSp * tSh * 0.3 ) + tEnv * ( tFr * 0.3 ) ) * tGloss * ( 1.0 - tMet );
// chrome: the painted reflection in the metal's colour, a sharp glint
vec3 tChr = tEnv * mix( vec3( 1.0 ), tAlb, 0.6 ) * ( 0.75 + 0.5 * tSh ) + tKeyC * ( tSh * smoothstep( 0.5, 0.9, pow( tNh, 64.0 ) ) * 0.5 );
tOut = mix( tOut, tChr, tMet * 0.85 );
// glass: a cool sheen, more opaque at grazing angles
tOut += tEnv * ( tGlass * ( 0.12 + 0.5 * tFr ) );
diffuseColor.a = mix( diffuseColor.a, 1.0, tGlass * tFr * 0.6 );
// the rim sheen on the key side (broader, and in the cloth's own colour, on cloth)
float tRim = pow( 1.0 - tNv, mix( 3.0, 1.7, tCloth ) ) * smoothstep( -0.25, 0.45, dot( normal, tL ) ) * tSh;
tOut += toyRim * mix( vec3( 1.0 ), tAlb * 1.6, tCloth ) * ( tRim * ( 1.0 - tMet ) );
// lamp glass glows (more at night); emissive surfaces are always lit
totalEmissiveRadiance += tAlb * ( tLamp * toyGlow );
tOut = mix( tOut, tAlb, tEmis );
reflectedLight.directDiffuse = tOut;
`;
// a very light warm vignette, from the fragment's place on the screen (the same on every toy surface, so it has no
// seams; the contact cards multiply what is under them, so they carry it too)
const VIG_FRAG = /* glsl */`
outgoingLight *= mix( vec3( 1.0 ), toyVig, smoothstep( 0.5, 1.5, length( vToyNdc ) ) );
`;
function patch(sh, own) {
  sh.uniforms.toyId = own.id; sh.uniforms.toyGloss = own.gloss; sh.uniforms.toyFoot = own.foot;
  Object.assign(sh.uniforms, U);
  sh.vertexShader = sh.vertexShader
    .replace('#include <common>', '#include <common>\nvarying vec2 vToyNdc;\n#ifdef TOY_KIT\nvarying float vToyId;\n#endif')
    .replace('#include <uv_vertex>', '#include <uv_vertex>\n#ifdef TOY_KIT\nvToyId = uv.x * 16.0 - 0.5;\n#endif')
    .replace('#include <project_vertex>', '#include <project_vertex>\nvToyNdc = gl_Position.xy / gl_Position.w;');
  sh.fragmentShader = sh.fragmentShader
    .replace('#include <common>', '#include <common>\n' + FRAG_PARS)
    .replace('#include <lights_lambert_pars_fragment>', 'varying vec3 vViewPosition;')
    .replace('#include <shadowmap_pars_fragment>', '#include <shadowmap_pars_fragment>\n' + SHADOW_PARS)
    .replace('#include <color_fragment>', COLOR_FRAG)
    .replace('#include <lights_lambert_fragment>', '')
    .replace('#include <lights_fragment_begin>', LIGHT_FRAG)
    .replace('#include <lights_fragment_maps>', '')
    .replace('#include <lights_fragment_end>', '')
    .replace('#include <opaque_fragment>', VIG_FRAG + '#include <opaque_fragment>');
}
// a Lambert material (its uniforms, maps, skinning, instancing, fog, shadows) with the toy light loop. A class so a
// clone() stays toy; its type stays MeshLambertMaterial (that picks the shader).
class ToyMaterial extends THREE.MeshLambertMaterial {
  constructor(p, id = 0, gloss = 0) {
    super(p);
    this.isToy = true;
    this.toyU = { id: { value: id }, gloss: { value: gloss }, foot: { value: this.vertexColors ? 0 : 1 } };
  }
  onBeforeCompile(sh) { patch(sh, this.toyU); }
  customProgramCacheKey() { return 'toy3'; }
  copy(s) { super.copy(s); if (s.toyU) this.toyU = { id: { value: s.toyU.id.value }, gloss: { value: s.toyU.gloss.value }, foot: { value: s.toyU.foot.value } }; return this; }
}

// ---------------------------------------------------------------- the materials
// today's options → a toy surface: metal → chrome, low roughness → gloss, see-through and smooth → glass, a strong
// glow → lamp glass; `gloss` (0..1) and `metal` say it directly
function surface(o) {
  const r = o.roughness ?? 0.82, mt = o.metalness ?? 0;
  if (o.metal || mt >= 0.4) return [5, 1];
  if (o.transparent && (o.opacity ?? 1) < 0.9 && r <= 0.35 && !o.map) return [2, 1];
  if ((o.emissiveIntensity ?? 0) >= 0.75 && o.emissive) return [3, 0.6];
  const g = o.gloss ?? Math.min(1, Math.max(0, (0.62 - r) / 0.5) + (mt > 0.15 ? 0.3 : 0));
  return [g >= 0.12 ? 1 : 0, g];
}
const DROP = ['gloss', 'metal', 'roughness', 'metalness', 'envMap', 'envMapIntensity', 'roughnessMap', 'metalnessMap', 'normalMap', 'normalScale', 'clearcoat', 'clearcoatRoughness'];
function build(color, o) {
  const [id, g] = surface(o), p = { ...o };
  for (const k of DROP) delete p[k];
  if (color != null) p.color = color;
  const m = new ToyMaterial(p, id, g);
  // (kit pieces come double sided from their exporter but are closed: their back faces cast, which keeps acne off
  // the lit faces; open shapes built here with side: DoubleSide keep casting from both)
  if (o.shadowSide == null && o.side !== THREE.DoubleSide) m.shadowSide = THREE.BackSide;
  return m;
}
// a cached material for code-built meshes. opts: { gloss: 0..1, metal: true, vertexColors: true (rgb: the colour,
// a: baked ambient occlusion, 1 = open), map, emissive, emissiveIntensity, transparent, opacity, side, roughness,
// metalness (today's M() options, mapped by surface()) }
const mats = new Map();
export function toyMat(color, o = {}) {
  const k = color + JSON.stringify(o, (key, v) => (v && v.isTexture ? v.uuid : v));
  if (!mats.has(k)) mats.set(k, build(color, o));
  return mats.get(k);
}
// the same, not cached: for materials made per object (a floor with its own texture repeat), in today's
// MeshStandardMaterial options
export const toyMaterial = (o = {}) => build(o.color ?? null, o);
// the one material of our own kit models (assets/models/diner.glb): colour and occlusion from COLOR_0, the kind of
// surface from a per-face id in uv.x
let kit = null;
export function toyKit() {
  if (!kit) { kit = new ToyMaterial({ vertexColors: true, name: 'toy' }, 0, 0); kit.defines = { TOY_KIT: '' }; kit.shadowSide = THREE.BackSide; }
  return kit;
}
// the contact-shadow cards baked under the kit models and the occlusion strips along the wall bases (material
// `toy_shadow`: COLOR_0 rgb a tint, a the strength): they multiply what's under them towards lilac ink. Unlit, not
// graded (a graded white would darken the card's whole rectangle), there in every quality tier (in the low one, with
// no real-time shadows, they are all that seats a piece on the floor). The strength is eased out (a(2 - 2a): a card's
// broad, faint skirt counts nearly double, its 0.5 core stays) so that a card reads as a soft shadow on a phone, not
// only as a dark point under each foot.
let shadow = null;
export function toyShadow() {
  if (shadow) return shadow;
  shadow = new THREE.MeshBasicMaterial({
    vertexColors: true, transparent: true, depthWrite: false, toneMapped: false, name: 'toy_shadow',
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstColorFactor, blendDst: THREE.ZeroFactor,
    blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
  });
  shadow.onBeforeCompile = (sh) => {
    sh.uniforms.toyInk = U.toyInk; sh.uniforms.toyCard = U.toyCard;
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 toyInk;\nuniform float toyCard;')
      .replace('#include <opaque_fragment>', `
#ifdef USE_COLOR_ALPHA
	float tA = vColor.a;
#else
	float tA = 0.0;
#endif
	tA = min( tA, 0.5 ) * ( 2.0 - 2.0 * min( tA, 0.5 ) );
	gl_FragColor = vec4( mix( vec3( 1.0 ), toyInk * diffuseColor.rgb, saturate( tA * toyCard ) ), 1.0 );`)
      .replace('#include <fog_fragment>', ''); // (a fogged card would have to fade to white; the scene has no fog)
  };
  shadow.customProgramCacheKey = () => 'toy-shadow2';
  return shadow;
}
// a soft round contact shadow for what has none baked (a character, a piece of someone else's kit): a card in
// toyShadow() to add as a child at the feet (r in the parent's units). A disc with a broad core that falls off
// smoothly to the rim (a cone from a single centre vertex read as a dark dot), at most `strength` (a card's 0..0.5).
// One geometry per size and strength.
const blobs = new Map(), BLOB = [[0, 1], [0.55, 0.8], [1, 0]]; // (radius, strength) rings; the card shader eases them out
export function toyBlob(r = 0.34, strength = 0.42) {
  const k = r + ':' + strength;
  if (!blobs.has(k)) {
    const seg = 10, pos = [0, 0, 0], col = [1, 1, 1, strength], idx = []; // (30 triangles)
    for (let j = 1; j < BLOB.length; j++) for (let i = 0; i < seg; i++) {
      const a = (i / seg) * Math.PI * 2, rr = BLOB[j][0] * r;
      pos.push(Math.cos(a) * rr, 0, -Math.sin(a) * rr); col.push(1, 1, 1, BLOB[j][1] * strength);
      const v = 1 + (j - 1) * seg + i, w = 1 + (j - 1) * seg + ((i + 1) % seg);
      if (j === 1) idx.push(0, v, w); else idx.push(v - seg, v, w, v - seg, w, w - seg);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 4));
    g.setIndex(idx);
    blobs.set(k, g);
  }
  const m = new THREE.Mesh(blobs.get(k), toyShadow());
  m.position.y = 0.012; m.renderOrder = 1; m.castShadow = m.receiveShadow = false;
  return m;
}
// a loaded piece of someone else's kit, a character or a vehicle: its lit materials swapped for toy ones (colour,
// maps, vertex colours, transparency, skinning kept: skinning and instancing come from the mesh). Unlit materials
// (signs, glows) stay. Each source material maps to one toy material, so clones share them. Our own kit's materials
// (`toy`, `toy_shadow` in diner.glb) become toyKit() and toyShadow(); a card casts no shadow.
const swapped = new WeakMap();
function toyOf(m) {
  if (m?.name === 'toy' && !m.isToy) return toyKit();
  if (m?.name === 'toy_shadow' && m !== shadow) return toyShadow();
  if (!m || m.isToy || !(m.isMeshStandardMaterial || m.isMeshPhongMaterial || m.isMeshLambertMaterial || m.isMeshToonMaterial)) return m;
  let t = swapped.get(m);
  if (!t) {
    const o = {
      color: m.color, map: m.map, vertexColors: m.vertexColors, transparent: m.transparent, opacity: m.opacity, side: m.side,
      alphaTest: m.alphaTest, depthWrite: m.depthWrite, alphaMap: m.alphaMap, name: m.name,
      roughness: m.roughness ?? (m.shininess != null ? Math.max(0.1, 1 - m.shininess / 100) : 0.82), metalness: m.metalness ?? 0,
    };
    if (m.emissive && (m.emissive.r || m.emissive.g || m.emissive.b)) Object.assign(o, { emissive: m.emissive, emissiveIntensity: m.emissiveIntensity, emissiveMap: m.emissiveMap });
    if (/metal|steel|chrome/i.test(m.name)) o.metal = true;
    if (/glass/i.test(m.name)) Object.assign(o, { roughness: 0.1, metalness: 0 });
    delete o.side; t = build(null, o); t.side = m.side; t.color.copy(m.color);
    swapped.set(m, t);
  }
  return t;
}
export function toyify(root) {
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.material = Array.isArray(o.material) ? o.material.map(toyOf) : toyOf(o.material);
    if (o.material === shadow) o.castShadow = o.receiveShadow = false;
  });
  return root;
}

// ---------------------------------------------------------------- the light rig
// Key from the screen's upper left (the camera looks from +x +z: screen left is -x +z), shadows falling right; a weak
// cool fill from the screen's right; cream sky light, lilac ground light. One shadow map, fixed in the world over the
// building and the street (it never follows the camera, so nothing swims when it pans or zooms).
const KEY = new THREE.Vector3(-15, 30, 21), FILL = new THREE.Vector3(16, 11, -5);
const SHADOW_BOX = { x0: -4, x1: 33, z0: -4, z1: 31, y1: 10.5 }; // (the building, the pavement, the trees; the neighbours' tops)
let rig = null;
export function toyRig(scene, hemi, sun) {
  const t = sun.target.position;
  sun.position.copy(t).addScaledVector(KEY.clone().normalize(), 60);
  const fill = new THREE.DirectionalLight('#cfd6ff', 0.55); fill.position.copy(t).add(FILL); fill.target = sun.target; scene.add(fill);
  // the shadow camera fitted to SHADOW_BOX as the key sees it
  sun.updateMatrixWorld(); sun.shadow.camera.position.copy(sun.position); sun.shadow.camera.lookAt(t); sun.shadow.camera.updateMatrixWorld();
  const inv = sun.shadow.camera.matrixWorldInverse, b = new THREE.Box3(), p = new THREE.Vector3();
  for (const x of [SHADOW_BOX.x0, SHADOW_BOX.x1]) for (const z of [SHADOW_BOX.z0, SHADOW_BOX.z1]) for (const y of [0, SHADOW_BOX.y1]) b.expandByPoint(p.set(x, y, z).applyMatrix4(inv));
  Object.assign(sun.shadow.camera, { left: b.min.x, right: b.max.x, bottom: b.min.y, top: b.max.y, near: Math.max(1, -b.max.z - 20), far: -b.min.z + 5 });
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0002; sun.shadow.normalBias = 0.035; sun.shadow.radius = 1.5;
  // the lamps' field: 0.5 m a texel over the building and the street
  const box = { x0: -8, z0: -6, w: 44, d: 48, n: 2 };
  const data = new Uint8Array(box.w * box.n * box.d * box.n);
  const tex = new THREE.DataTexture(data, box.w * box.n, box.d * box.n, THREE.RedFormat, THREE.UnsignedByteType);
  tex.magFilter = tex.minFilter = THREE.LinearFilter; tex.needsUpdate = true;
  U.toyLampMap.value = tex; U.toyLampBox.value.set(box.x0, box.z0, 1 / box.w, 1 / box.d);
  rig = { scene, hemi, sun, fill, lamps: { box, data, tex, key: '' } };
  return rig;
}
// the night's lamps on the ground: [{ x0, z0, x1, z1, k }] rooms (soft edges) and [{ x, z, r, k }] pools; redrawn only
// when the list changes (a room's level)
export function toyLamps(list) {
  if (!rig) return;
  const L = rig.lamps, key = JSON.stringify(list);
  if (key === L.key) return; L.key = key;
  const { box, data } = L, W = box.w * box.n, D = box.d * box.n;
  const f = new Float32Array(W * D);
  const at = (u, n) => Math.max(0, Math.min(n, Math.floor(u * box.n)));
  for (const l of list) {
    const [x0, x1, z0, z1] = l.r ? [l.x - l.r, l.x + l.r, l.z - l.r, l.z + l.r] : [l.x0 - 0.6, l.x1 + 0.6, l.z0 - 0.6, l.z1 + 0.6];
    for (let j = at(z0 - box.z0, D); j < at(z1 - box.z0, D - 1) + 1; j++) for (let i = at(x0 - box.x0, W); i < at(x1 - box.x0, W - 1) + 1; i++) {
      const x = box.x0 + (i + 0.5) / box.n, z = box.z0 + (j + 0.5) / box.n;
      let v;
      if (l.r) { const d = Math.hypot(x - l.x, z - l.z) / l.r; if (d >= 1) continue; v = (1 - d * d) * (1 - d * d); }
      else { const e = Math.min(x - l.x0, l.x1 - x, z - l.z0, l.z1 - z); if (e <= -0.6) continue; v = Math.min(1, (e + 0.6) / 1.4); v = v * v * (3 - 2 * v); } // (spilling over the room's walls)
      f[j * W + i] += v * l.k;
    }
  }
  for (let i = 0; i < f.length; i++) data[i] = Math.min(255, Math.round(f[i] * 255));
  L.tex.needsUpdate = true;
}
// [night, day, dusk] per value: night → day by `day`, then towards dusk by `dusk` (world.js daylight(): dusk is 1 at
// 7:00 and 19:36, fading over an hour and a half)
// The day is fitted to the palette (lit faces between a colour's base and light value at the same saturation, shade
// near its dark value shifted lilac); the warmth is in the haze, the rim and the grade's warm highlights, not in a
// tinted key (a warm key turns cherry pure red and wood orange). Dusk and night shift the colours but keep them.
const RIG = {
  sky: ['#2a2f5e', '#9cc3d3', '#e8a283'],
  hemiSky: ['#aeaad8', '#f4f4ff', '#ffe4d8'], hemiGnd: ['#5e5898', '#b7b0bd', '#a194c2'], hemiI: [1.15, 2.815, 2.4],
  key: ['#ccd0f4', '#ffeedc', '#ffd8a8'], keyI: [0.55, 1.1, 1.35],
  fill: ['#8a90e8', '#cfd6ff', '#b4a8ff'], fillI: [0.22, 0.3, 0.3],
  shade: ['#dcd8ff', '#c1a878', '#b0a0a0'], shadeCast: ['#c8c4f0', '#aaacc1', '#a898c0'], bounce: [0.9, 1.25, 1.1],
  lift: ['#2a2450', '#202332', '#262040'], haze: ['#0c0a18', '#101700', '#1a1008'], ao: ['#4a3f86', '#8d86c9', '#8a6fb8'],
  rim: ['#7d86e0', '#ffe7c4', '#ffb27a'], rimI: [0.25, 0.12, 0.25],
  envSky: ['#4c5394', '#d8deec', '#f0c8b0'], envHor: ['#ffd9a0', '#ffffff', '#fff0d8'], envGnd: ['#3e3a5c', '#a39aa6', '#94788a'],
  lamp: ['#ffdba6', '#ffdba6', '#ffdba6'], lampI: [3.4, 0, 0], indoor: [0.85, 0, 0], glow: [2.2, 0.15, 0.5],
  ink: ['#5a5196', '#3f3678', '#4a3672'], card: [1.15, 1.35, 1.25], vig: ['#d8d4ec', '#f4ebdd', '#f0e0d4'],
};
const tc = new THREE.Color(), td = new THREE.Color();
function mixRig(k, day, dusk) {
  const v = RIG[k];
  if (typeof v[0] === 'number') { const a = v[0] + (v[1] - v[0]) * day; return a + (v[2] - a) * dusk; }
  return tc.set(v[0]).lerp(td.set(v[1]), day).lerp(td.set(v[2]), dusk);
}
// the material's side of the clock (also set at load: a toy material drawn before the rig is lit as by day)
function tone(day, dusk) {
  const m = (k) => mixRig(k, day, dusk);
  U.toyShade.value.copy(m('shade')); U.toyShadeCast.value.copy(m('shadeCast')); U.toyBounce.value = m('bounce'); U.toyLift.value.copy(m('lift')); U.toyHaze.value.copy(m('haze')); U.toyAO.value.copy(m('ao'));
  U.toyRim.value.copy(m('rim')).multiplyScalar(m('rimI'));
  U.toySky.value.copy(m('envSky')); U.toyHor.value.copy(m('envHor')); U.toyGnd.value.copy(m('envGnd'));
  U.toyLampC.value.copy(m('lamp')).multiplyScalar(m('lampI')); U.toyGlow.value = m('glow'); U.toyIndoor.value = m('indoor');
  U.toyInk.value.copy(m('ink')); U.toyCard.value = m('card'); U.toyVig.value.copy(m('vig'));
}
tone(1, 0);
// the clock (world.js lightTick: day 0..1, dusk 0..1): the lights, the sky, the material's uniforms
export function toyTick(day, dusk) {
  if (!rig) return;
  const { scene, hemi, sun, fill } = rig, m = (k) => mixRig(k, day, dusk);
  scene.background.copy(m('sky'));
  hemi.color.copy(m('hemiSky')); hemi.groundColor.copy(m('hemiGnd')); hemi.intensity = m('hemiI');
  sun.color.copy(m('key')); sun.intensity = m('keyI');
  fill.color.copy(m('fill')); fill.intensity = m('fillI');
  tone(day, dusk);
}
