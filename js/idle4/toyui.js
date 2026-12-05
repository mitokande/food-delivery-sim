// Ferdi's "toy diner" look (idle4.html?look=toy): the interface's skin and pictures (design/ferdis-toy-look.md, "The
// interface as built"). Loaded only under the flag, by main.js before the interface is made: the skin's two style
// sheets (css/idle4-toy-skin.css, the parts as border-images, made by tools/toyui/skin.py; css/idle4-toy.css, what
// wears them), `toyui` on the root element (every rule of the skin hangs from it), and the manifest of our own pictures
// (assets/toyui/ui.json, tools/toyui/manifest.py): today's path → ours, which toy.js's pic() then serves wherever the
// interface asks for a picture. The pictures the first screen shows (its `preload`) are decoded before the boot screen
// goes, so nothing pops in or shifts. If the manifest can't be read, today's pictures stay (in the toy skin).
import { PICS } from './toy.js';

const sheet = (href) => new Promise((done) => {
  const l = document.createElement('link');
  l.rel = 'stylesheet'; l.href = href; l.onload = l.onerror = done;
  document.head.append(l);
});
const decode = (src) => new Promise((done) => { const im = new Image(); im.onload = im.onerror = done; im.src = src; });

export async function toyUI() {
  const [, , man] = await Promise.all([
    sheet('css/idle4-toy-skin.css?v=1'), sheet('css/idle4-toy.css?v=1'),
    fetch('assets/toyui/ui.json?v=1').then((r) => (r.ok ? r.json() : null)).catch(() => null),
  ]);
  document.documentElement.classList.add('toyui');
  if (!man) { console.warn('idle4 toy ui: no manifest'); return; }
  Object.assign(PICS, man.swap);
  await Promise.race([Promise.all((man.preload || []).map(decode)), new Promise((r) => setTimeout(r, 4000))]);
}
