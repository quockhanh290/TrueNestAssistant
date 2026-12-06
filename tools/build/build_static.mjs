// Build-time only. Minify every .js under webapp/static into webapp/static-min (same relative paths).
// Source stays readable in the repo; the server serves the minified copy when it exists (webapp/server.py _resolve).
// Run: cd tools/build && npm ci && node build_static.mjs        (WEBAPP_MIN=0 on the server turns serving off)
import { build } from 'esbuild';
import { readdirSync, statSync, rmSync, mkdirSync } from 'node:fs';
import { join, relative, resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const src = resolve(here, '../../webapp/static');
const out = resolve(here, '../../webapp/static-min');
const SKIP_DIRS = new Set(['fonts']);

function walk(dir, acc = []) {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) { if (!SKIP_DIRS.has(name)) walk(p, acc); }
    else if (name.endsWith('.js')) acc.push(p);
  }
  return acc;
}

rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });
const files = walk(src);
let before = 0, after = 0;
for (const f of files) before += statSync(f).size;
await build({
  entryPoints: files,
  outdir: out,
  outbase: src,
  bundle: false,            // each file stays its own <script>; top-level names are kept (shared window globals)
  minify: true,             // whitespace + syntax + local identifiers
  legalComments: 'none',    // no comments survive
  target: 'es2019',         // safe for older Telegram WebViews
  charset: 'utf8',          // keep Vietnamese text readable, not \u escapes
  sourcemap: false,
  logLevel: 'warning',
});
for (const f of files) after += statSync(join(out, relative(src, f))).size;
console.log(JSON.stringify({ files: files.length, bytes_before: before, bytes_after: after,
  ratio: +(after / before).toFixed(3) }));
