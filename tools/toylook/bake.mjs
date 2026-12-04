// Bakes the floor surfaces of Ferdi's "toy diner" look (design/ferdis-toy-look.md, rule 4) to tileable textures:
// one GLSL fragment shader per surface (surfaces/<name>.glsl on top of lib.glsl), rendered in headless Chrome
// (software GL). Every pixel is a tent-filtered average of SS × SS sub-samples taken in linear light, so the
// supersampling and the downsampling are one pass and nothing aliases; encode.py then writes
// assets/toylook/<name>.webp and surfaces.json. Deterministic: the noise is integer-hashed, the encoder fixed.
//   node tools/toylook/bake.mjs [name ...] [--ss N] [--sheet <file.png>]
//   (no names: all of them; --sheet also draws a contact sheet, each surface tiled 3 × 3)
import { createRequire } from 'node:module';
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url);
let puppeteer;
try { puppeteer = require('puppeteer-core'); } catch { puppeteer = require('/root/.npm/_npx/110f701c48e68d66/node_modules/puppeteer-core'); }
const CHROME = process.env.CHROME || '/root/.cache/puppeteer/chrome/linux-148.0.7778.97/chrome-linux64/chrome';
const HERE = dirname(fileURLToPath(import.meta.url));
const OUT = resolve(HERE, '../../assets/toylook');

// name → world size of one repeat (metres; room floors are laid from the room's corner, so it divides whole metres),
// pixels (about 128 per metre: a zoomed-in phone), webp quality
const SURFACES = {
  checker: { metres: [4, 4], px: [512, 512], q: 80 },
  tile: { metres: [4, 4], px: [512, 512], q: 84 },
  terrazzo: { metres: [4, 4], px: [512, 512], q: 80 },
  planks: { metres: [4, 4], px: [512, 512], q: 80 },
  deck: { metres: [4, 4], px: [512, 512], q: 80 },
  carpet: { metres: [2, 2], px: [256, 256], q: 82 },
  pavers: { metres: [4, 4], px: [512, 512], q: 80 },
  asphalt: { metres: [8, 8], px: [512, 512], q: 76 },
  screed: { metres: [8, 8], px: [1024, 1024], q: 80 }, // (rooms are 7 to 14 m: a short repeat's cracks would show it)
  concrete: { metres: [4, 4], px: [512, 512], q: 80 },
  gravel: { metres: [4, 4], px: [512, 512], q: 78 },
};

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const SS = +opt('--ss', 6), SHEET = opt('--sheet', '');
const names = args.length ? args : Object.keys(SURFACES);
for (const n of names) if (!SURFACES[n]) throw new Error(`unknown surface ${n} (${Object.keys(SURFACES).join(', ')})`);

const LIB = readFileSync(join(HERE, 'lib.glsl'), 'utf8');
// the frame around a surface: wrap into the repeat, tent filter over ±RAD pixels (a smooth pixel footprint, no
// aliasing, mip-friendly), average in linear light, store sRGB
const MAIN = `
uniform vec2 uRes; uniform int uSS; uniform float uRad;
out vec4 outColor;
void main() {
  vec3 acc = vec3(0.0); float ws = 0.0;
  for (int j = 0; j < uSS; j++) for (int i = 0; i < uSS; i++) {
    vec2 f = ((vec2(i, j) + 0.5) / float(uSS) * 2.0 - 1.0) * uRad;
    float w = (uRad - abs(f.x)) * (uRad - abs(f.y));
    acc += w * surface(mod((gl_FragCoord.xy + f) / uRes * uR, uR)); ws += w;
  }
  outColor = vec4(toSrgb(ungrade(acc / ws)), 1.0);
}`;
const source = (name) => `#version 300 es
precision highp float; precision highp int;
uniform vec2 uR;
#line 1 1
${LIB}
#line 1 2
${readFileSync(join(HERE, 'surfaces', name + '.glsl'), 'utf8')}
#line 1 3
${MAIN}`;

// runs in the page: compile, draw in strips (software GL stays responsive), read back as base64 RGBA, bottom row first
function render({ src, w, h, R, ss, rad }) {
  const gl = document.createElement('canvas').getContext('webgl2');
  const sh = (type, s) => { const o = gl.createShader(type); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
  const pr = gl.createProgram();
  gl.attachShader(pr, sh(gl.VERTEX_SHADER, '#version 300 es\nvoid main() { gl_Position = vec4(gl_VertexID == 1 ? 3.0 : -1.0, gl_VertexID == 2 ? 3.0 : -1.0, 0.0, 1.0); }'));
  gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, src));
  gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(pr));
  const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, w, h);
  const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0);
  gl.useProgram(pr); gl.viewport(0, 0, w, h);
  gl.uniform2f(gl.getUniformLocation(pr, 'uRes'), w, h); gl.uniform2f(gl.getUniformLocation(pr, 'uR'), R[0], R[1]);
  gl.uniform1i(gl.getUniformLocation(pr, 'uSS'), ss); gl.uniform1f(gl.getUniformLocation(pr, 'uRad'), rad);
  gl.enable(gl.SCISSOR_TEST);
  const px = new Uint8Array(w * h * 4);
  for (let y = 0; y < h; y += 32) { gl.scissor(0, y, w, 32); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.readPixels(0, y, w, Math.min(32, h - y), gl.RGBA, gl.UNSIGNED_BYTE, px.subarray(y * w * 4)); }
  let s = ''; for (let i = 0; i < px.length; i += 0x8000) s += String.fromCharCode.apply(null, px.subarray(i, i + 0x8000));
  return btoa(s);
}

const tmp = mkdtempSync(join(tmpdir(), 'toylook-'));
const browser = await puppeteer.launch({ executablePath: CHROME, headless: 'new', args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => console.log('PAGEERROR', e.message));
  const job = { out: OUT, sheet: SHEET, surfaces: {} };
  for (const name of names) {
    const { metres, px: [w, h], q } = SURFACES[name], t0 = Date.now();
    const b64 = await page.evaluate(render, { src: source(name), w, h, R: metres, ss: SS, rad: 1.0 });
    const raw = Buffer.from(b64, 'base64'), flip = Buffer.alloc(raw.length), row = w * 4;
    for (let y = 0; y < h; y++) raw.copy(flip, (h - 1 - y) * row, y * row, (y + 1) * row); // (image top = v 1, as three.js flips it)
    writeFileSync(join(tmp, name + '.rgba'), flip);
    job.surfaces[name] = { raw: join(tmp, name + '.rgba'), w, h, metres, q };
    console.log(name, `${w}×${h}`, `${metres.join('×')} m`, ((Date.now() - t0) / 1000).toFixed(1) + 's');
  }
  writeFileSync(join(tmp, 'job.json'), JSON.stringify(job));
  execFileSync('python3', [join(HERE, 'encode.py'), join(tmp, 'job.json')], { stdio: 'inherit' });
} finally { await browser.close(); rmSync(tmp, { recursive: true, force: true }); }
