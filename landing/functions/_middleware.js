/* LANDING4 (Khanh 05/12/2026): put the admin numbers into the landing at Cloudflare, before the page reaches the
   visitor: no script on the visitor's machine, no flash, search engines and link previews see the right numbers.

   Reads GET <API_BASE>/api/public/landing (numbers, launch phase, test-group switch + invite link, bot link).
   Fresh answer kept 60 s; the last good answer kept 30 days and used while the app server cannot be reached;
   with neither, the page goes out as built (the numbers printed in it). Any error here -> the page as built. */
import { API_BASE } from './_env.js';
import { plan, decide, commentNumber, langOf, ogContent, memoAt, memoFresh, STAMP_HEADER, SELECTORS, ATTRS } from '../lib/logic.mjs';

const FRESH_S = 60;
const KEEP_S = 30 * 86400;
const TIMEOUT_MS = 2500;
let memo = null;                       // {at = when fetched from the app server, cfg} per isolate, in front of the Cache API

async function fetchConfig() {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), TIMEOUT_MS);
  try {
    const r = await fetch(API_BASE + '/api/public/landing', { signal: ctl.signal, headers: { accept: 'application/json' }, cf: { cacheTtl: 0 } });
    if (!r.ok) return null;
    const d = await r.json();
    return d && typeof d === 'object' ? d : null;
  } catch (e) {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

async function getConfig(ctx) {
  const now = Date.now();
  if (memoFresh(memo, now, FRESH_S)) return memo.cfg;
  const base = new URL(ctx.request.url).origin;
  const keyFresh = new Request(base + '/__landing-config/fresh');
  const keyLast = new Request(base + '/__landing-config/last');
  const cache = typeof caches !== 'undefined' ? caches.default : null;
  if (cache) {
    const hit = await cache.match(keyFresh);
    if (hit) { const cfg = await hit.json(); memo = { at: memoAt(hit.headers.get(STAMP_HEADER), now, FRESH_S), cfg }; return cfg; }
  }
  const cfg = await fetchConfig();
  if (cfg && plan(cfg)) {
    memo = { at: now, cfg };
    if (cache) {
      const body = JSON.stringify(cfg);
      ctx.waitUntil(Promise.all([
        cache.put(keyFresh, new Response(body, { headers: { 'content-type': 'application/json', 'cache-control': 'max-age=' + FRESH_S, [STAMP_HEADER]: String(now) } })),
        cache.put(keyLast, new Response(body, { headers: { 'content-type': 'application/json', 'cache-control': 'max-age=' + KEEP_S } })),
      ]).catch(() => {}));
    }
    return cfg;
  }
  if (memo) return memo.cfg;           // server down: the answer this isolate saw last
  if (cache) {
    const last = await cache.match(keyLast);
    if (last) return await last.json();
  }
  return null;
}

function rewrite(res, p, lang) {
  let rw = new HTMLRewriter();
  if (lang === 'en') {
    rw = rw.on('meta[data-en]', { element(el) {
      const v = ogContent(lang, { tag: 'meta', 'data-en': el.getAttribute('data-en') });
      if (v !== null) el.setAttribute('content', v);
    } });
  }
  if (!p) return finish(rw.transform(res));
  const handler = {
    element(el) {
      const seen = { tag: el.tagName };
      for (const a of ATTRS) { const v = el.getAttribute(a); if (v !== null) seen[a] = v; }
      const ch = decide(p, seen);
      if (ch.remove) { el.remove(); return; }
      if (ch.text !== undefined && ch.text !== null) el.setInnerContent(ch.text);
      if (ch.setAttr) for (const k of Object.keys(ch.setAttr)) el.setAttribute(k, ch.setAttr[k]);
      if (ch.removeAttr) for (const k of ch.removeAttr) el.removeAttribute(k);
    },
  };
  for (const sel of SELECTORS) rw = rw.on(sel, handler);
  // numbers between <!--n:field--> and <!--/n-->: write the new text after the first comment, drop the old text
  let skipping = false;
  rw = rw.onDocument({
    comments(c) {
      if (c.text === '/n') { skipping = false; return; }
      const text = commentNumber(p, c.text);
      if (text !== null) { c.after(text); skipping = true; }
    },
    text(t) { if (skipping) t.remove(); },
  });
  return finish(rw.transform(res), true);
}

function finish(out, live) {
  const headers = new Headers(out.headers);
  headers.delete('etag');
  headers.set('cache-control', 'public, max-age=0, must-revalidate');
  if (live) headers.set('x-landing-numbers', 'live');
  return new Response(out.body, { status: out.status, statusText: out.statusText, headers });
}

export async function onRequest(ctx) {
  // ask the static files without the browser's validators: a 304 would keep yesterday's numbers in the browser
  const req = new Request(ctx.request);
  req.headers.delete('if-none-match');
  req.headers.delete('if-modified-since');
  const res = await ctx.next(req);
  const type = res.headers.get('content-type') || '';
  if (res.status !== 200 || !type.includes('text/html')) return res;
  const lang = langOf(ctx.request.url);
  let p = null;
  try {
    p = plan(await getConfig(ctx));
  } catch (e) {
    p = null;
  }
  if (!p && lang !== 'en') return res;
  try {
    return rewrite(res, p, lang);
  } catch (e) {
    return res;
  }
}
