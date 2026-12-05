// Builds mobile/www: the web game as the store apps ship it. The apps are Idle Restaurant Manager, the idle restaurant manager
// (idle3.html, which becomes the apps' index.html), or with APP_PAGE=idle4.html its remake, Ferdi's (the iOS builds
// from Xcode Cloud ship that one for testing: ios/App/ci_scripts/ci_post_clone.sh). The game's own files are copied unchanged; what the
// site loads from CDNs (three.js and its addons, the Draco decoder, es-module-shims, the Google fonts) comes from
// node_modules / mobile/fonts instead, so the apps start and play offline. @capacitor/core and @adapty/capacitor join
// the import map for js/native.js. Anything that changes shape here (idle3.html, the three version, Adapty's build)
// stops the build instead of shipping a half-offline app.
//
//   node scripts/build-web.mjs        (npm run web; npm run android / ios also sync the native projects)
//   APP_PAGE=idle4.html npm run ios   (Ferdi's instead)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const MOBILE = path.resolve(HERE, '..'), ROOT = path.resolve(MOBILE, '..'), WWW = path.join(MOBILE, 'www');
const NM = path.join(MOBILE, 'node_modules');
// the game's files the page loads (assets/src holds the raw kits the packed GLBs were made from: only a fallback)
// the apps' game, and what only the other one needs (left out)
const PAGES = {
  'idle3.html': ['js/idle3/lab.js', 'js/idle3/lab-worker.js', 'js/idle3/labbar.js', 'js/idle3/bot.js', 'css/idle3-lab.css',
    'js/idle4', 'css/idle4.css', 'assets/ui4', 'assets/story/rival.webp', 'assets/models/CREDITS-furniture.md',
    'assets/models/kit-restaurant-bits.glb', 'assets/models/kit-furniture-bits.glb', 'assets/models/kit-furniture.glb',
    'css/idle4-toy.css', 'css/idle4-toy-skin.css', 'assets/toylook', 'assets/toyui'],
  'idle4.html': ['js/idle3', 'css/idle3.css', 'css/idle3-lab.css', 'js/idle4/bot.js'],
};
const PAGE = process.env.APP_PAGE || 'idle3.html';
if (!PAGES[PAGE]) { console.error(`build-web: APP_PAGE must be one of ${Object.keys(PAGES).join(', ')}`); process.exit(1); }
// (assets/toylook, assets/toyui: Ferdi's toy look, its baked surfaces and its interface's pictures)
const GAME = ['css', 'js', 'assets/audio', 'assets/icons', 'assets/models', 'assets/story', 'assets/ui4', 'assets/toylook', 'assets/toyui'];
// the site's other games (the courier game's page, the earlier idle prototypes): not in the apps. The courier game's
// modules stay, both idle games are built on them (the city, the sky, the audio, the bikes)
// (the balance labs and playtest bars are tools for the web)
const NOT = ['js/main.js', 'js/idle', 'js/idle2', 'css/idle2.css', 'assets/story/CREDITS.md', ...PAGES[PAGE]];
const CDN = /cdn\.jsdelivr\.net|unpkg\.com|cdnjs\.cloudflare\.com|fonts\.googleapis\.com|fonts\.gstatic\.com/;

const die = (msg) => { console.error('build-web: ' + msg); process.exit(1); };
const copy = (from, to) => fs.cpSync(from, to, { recursive: true });
const read = (f) => fs.readFileSync(f, 'utf8');
function swap(text, from, to, what) {
  if (!text.includes(from)) die(`${what}: expected to find ${JSON.stringify(from.slice(0, 80))} (did ${PAGE} change? update this script)`);
  return text.split(from).join(to);
}

fs.rmSync(WWW, { recursive: true, force: true });
for (const p of GAME) copy(path.join(ROOT, p), path.join(WWW, p));
for (const p of NOT) fs.rmSync(path.join(WWW, p), { recursive: true, force: true });
copy(path.join(ROOT, PAGE), path.join(WWW, 'index.html'));

// ---- three.js: the version the site's import map names, from node_modules
let html = read(path.join(WWW, 'index.html'));
const ver = html.match(/three@([\d.]+)\/build\/three\.module\.js/)?.[1] || die('no three@x.y.z in the import map');
const have = JSON.parse(read(path.join(NM, 'three/package.json'))).version;
if (have !== ver) die(`the game uses three ${ver}, mobile/ has ${have}: run  npm i -E three@${ver}  in mobile/`);
const THREE = path.join(NM, 'three'), VT = path.join(WWW, 'vendor/three');
copy(path.join(THREE, 'build/three.module.js'), path.join(VT, 'build/three.module.js'));
copy(path.join(THREE, 'build/three.core.js'), path.join(VT, 'build/three.core.js'));
copy(path.join(THREE, 'examples/jsm/libs/draco/gltf'), path.join(VT, 'examples/jsm/libs/draco/gltf'));
// the addons the game imports, and what they import in turn
const jsFiles = (dir) => fs.readdirSync(dir, { recursive: true }).filter((f) => f.endsWith('.js')).map((f) => path.join(dir, f));
const todo = new Set();
for (const f of jsFiles(path.join(WWW, 'js'))) for (const m of read(f).matchAll(/from\s+['"]three\/addons\/([^'"]+)['"]/g)) todo.add(m[1]);
for (const rel of todo) {
  const src = path.join(THREE, 'examples/jsm', rel);
  if (!fs.existsSync(src)) die(`three/addons/${rel} is not in three ${ver}`);
  copy(src, path.join(VT, 'examples/jsm', rel));
  for (const m of read(src).matchAll(/(?:from|import)\s*['"](\.{1,2}\/[^'"]+)['"]/g)) todo.add(path.posix.join(path.posix.dirname(rel), m[1]));
}

// ---- the rest of the CDN: es-module-shims (iOS before 16.4 has no import maps), fonts, @capacitor/core
const V = path.join(WWW, 'vendor');
copy(path.join(NM, 'es-module-shims/dist/es-module-shims.js'), path.join(V, 'es-module-shims.js'));
copy(path.join(NM, '@capacitor/core/dist/index.js'), path.join(V, 'capacitor-core.js'));
copy(path.join(MOBILE, 'fonts'), path.join(WWW, 'fonts'));

// ---- @adapty/capacitor (in-app purchases): its module build is many files with extensionless imports, which only a
// bundler loads. Its one-file build (the SDK and @adapty/core in one script) wants @capacitor/core as a global
// `capacitorExports`, so it becomes a module that imports @capacitor/core and exports what the script returns
let adapty = read(path.join(NM, '@adapty/capacitor/dist/plugin.js'));
adapty = swap(adapty, 'var capacitorAdaptyCapacitorPlugin = (function (exports, core) {', 'const Adapty = (function (exports, core) {', '@adapty/capacitor');
adapty = swap(adapty, '})({}, capacitorExports);', '})({}, CapacitorCore);', '@adapty/capacitor').replace(/\/\/# sourceMappingURL=.*\s*$/, '');
const names = [...adapty.matchAll(/^\texports\.(\w+) = /gm)].map((m) => m[1]);
if (!names.includes('adapty')) die('@adapty/capacitor: its one-file build no longer exports adapty');
fs.writeFileSync(path.join(V, 'adapty-capacitor.js'), `import * as CapacitorCore from '@capacitor/core';\n${adapty}\nexport const { ${names.join(', ')} } = Adapty;\n`);

// ---- index.html
const CDN_THREE = `https://cdn.jsdelivr.net/npm/three@${ver}/`;
html = html.replace(/<link rel="preconnect"[^>]*>\n/g, '');
html = html.replace(/<link rel="stylesheet" href="https:\/\/fonts\.googleapis\.com\/[^"]*">/, '<link rel="stylesheet" href="fonts/fonts.css">');
html = html.replace(/<script async src="https:\/\/cdn\.jsdelivr\.net\/npm\/es-module-shims@[^"]*"><\/script>/, '<script async src="vendor/es-module-shims.js"></script>');
html = swap(html, `"three": "${CDN_THREE}build/three.module.js",`, `"three": "./vendor/three/build/three.module.js",\n  "@capacitor/core": "./vendor/capacitor-core.js",\n  "@adapty/capacitor": "./vendor/adapty-capacitor.js",`, 'import map');
html = swap(html, `"three/addons/": "${CDN_THREE}examples/jsm/"`, '"three/addons/": "./vendor/three/examples/jsm/"', 'import map');
fs.writeFileSync(path.join(WWW, 'index.html'), html);
// (what the page itself names must be there: a stylesheet or the module dropped by NOT above would be a blank app)
for (const m of html.matchAll(/(?:href|src)="([^":]+?)(?:\?[^"]*)?"/g)) if (!fs.existsSync(path.join(WWW, m[1]))) die(`${PAGE} loads ${m[1]}, which is not in www`);

// ---- the game's own CDN links (the Draco decoder path)
for (const f of jsFiles(path.join(WWW, 'js'))) {
  const s = read(f);
  if (s.includes(CDN_THREE)) fs.writeFileSync(f, s.split(CDN_THREE).join('vendor/three/'));
}

// ---- nothing may still come from a CDN
const left = [path.join(WWW, 'index.html'), ...jsFiles(path.join(WWW, 'js')), ...fs.readdirSync(path.join(WWW, 'css')).map((f) => path.join(WWW, 'css', f))]
  .flatMap((f) => read(f).split('\n').map((l, i) => [f, i + 1, l])).filter(([, , l]) => CDN.test(l));
if (left.length) die('still loaded from a CDN:\n' + left.map(([f, i, l]) => `  ${path.relative(WWW, f)}:${i}  ${l.trim().slice(0, 140)}`).join('\n'));

const size = (d) => fs.readdirSync(d, { recursive: true, withFileTypes: true }).filter((e) => e.isFile()).reduce((n, e) => n + fs.statSync(path.join(e.parentPath, e.name)).size, 0);
console.log(`www: ${(size(WWW) / 1048576).toFixed(1)} MB (three ${ver}, ${[...todo].length} addon files)`);
