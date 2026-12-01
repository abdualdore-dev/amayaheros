// Builds dist/: the files the hosting serves. Code is minified; tools, rules and notes stay out.
//   npm install && npm run build      (Cloudflare Pages: build command "npm run build", output folder "dist")
const fs = require('fs'), path = require('path'), { minify } = require('terser');
const root = path.join(__dirname, '..'), out = path.join(root, 'dist');
require('./build-orders.js');
fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(path.join(out, 'vendor'), { recursive: true });
const STATIC = ['manifest.webmanifest', 'orders.webmanifest', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'icon-maskable-512.png',
  'orders-192.png', 'orders-512.png', 'orders-maskable-512.png', 'orders-touch-icon.png'];
STATIC.forEach(f => fs.copyFileSync(path.join(root, f), path.join(out, f)));
fs.readdirSync(path.join(root, 'vendor')).filter(f => f.endsWith('.js')).forEach(f => fs.copyFileSync(path.join(root, 'vendor', f), path.join(out, 'vendor', f)));
// inline handlers call functions by name, so top-level names are kept; everything inside functions is shortened
const OPT = { compress: { passes: 2, keep_fargs: true }, mangle: { toplevel: false }, format: { comments: false } };
async function page(name) {
  const src = fs.readFileSync(path.join(root, name), 'utf8');
  const parts = src.split(/(<script>[\s\S]*?<\/script>)/);
  for (let i = 0; i < parts.length; i++) {
    const m = /^<script>([\s\S]*?)<\/script>$/.exec(parts[i]); if (!m) continue;
    const r = await minify(m[1], OPT); if (r.error) throw r.error;
    if (/<\/script/i.test(r.code)) throw new Error(name + ': minified code contains a closing script tag');
    parts[i] = '<script>' + r.code + '</script>';
  }
  let html = parts.join('').replace(/<!--(?!\[)[\s\S]*?-->/g, '');
  fs.writeFileSync(path.join(out, name), html);
  return [name, src.length, html.length];
}
(async () => {
  const rows = [];
  for (const f of ['index.html', 'orders.html', 'kds.html']) rows.push(await page(f));
  const sw = await minify(fs.readFileSync(path.join(root, 'firebase-messaging-sw.js'), 'utf8'), OPT);
  fs.writeFileSync(path.join(out, 'firebase-messaging-sw.js'), sw.code);
  fs.copyFileSync(path.join(root, 'hosting', '_headers'), path.join(out, '_headers'));
  fs.copyFileSync(path.join(root, 'hosting', 'robots.txt'), path.join(out, 'robots.txt'));
  rows.forEach(([n, a, b]) => console.log(n.padEnd(12), a, '->', b));
  console.log('dist ready');
})().catch(e => { console.error(e); process.exit(1); });
