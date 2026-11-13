"""May do khoang trong / chu lap / dieu khien trung. 390x844, sang+toi, khung dau + toan trang.
Can may chu tinh cong 8792. Chi doc mau, khong sua gi."""
import json, os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "http://127.0.0.1:8792/UI/mock-final-2026-11-04/"
MEN = ["home", "list", "matches", "matches-selected", "detail", "detail-free"]

JS = r"""
() => {
  const VH = 844;
  const vis = e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  const desc = e => (e.className && typeof e.className === 'string' ? e.tagName.toLowerCase() + '.' + e.className.trim().split(/\s+/).join('.') : e.tagName.toLowerCase());
  const txt = e => (e.getAttribute('aria-label') || e.textContent || '').replace(/\s+/g, ' ').trim();
  const abs = e => { const r = e.getBoundingClientRect(); return {x: r.left, y: r.top + scrollY, w: r.width, h: r.height, r: r.right, b: r.bottom + scrollY}; };
  const out = {rows: [], vgaps: [], repeats: [], dupctl: [], pagectl: {}};

  // ---- hang ngang: flex-row container
  document.querySelectorAll('body *').forEach(c => {
    const cs = getComputedStyle(c);
    if (!(cs.display === 'flex' || cs.display === 'inline-flex')) return;
    if (cs.flexDirection.startsWith('column')) return;
    if (!vis(c)) return;
    const kids = [...c.children].filter(vis);
    const tn = [...c.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim());
    if (!kids.length && !tn.length) return;
    const cr = abs(c);
    const L = cr.x + parseFloat(cs.paddingLeft), R = cr.r - parseFloat(cs.paddingRight), W = R - L;
    if (W < 80) return;
    const trs = tn.map(n => { const rg = document.createRange(); rg.selectNodeContents(n); const r = rg.getBoundingClientRect(); return {x: r.left, y: r.top + scrollY, w: r.width, h: r.height, r: r.right, b: r.bottom + scrollY}; }).filter(r => r.w > 0);
    const rs = kids.map(abs).concat(trs).sort((a, b) => a.x - b.x);
    const lines = []; rs.forEach(r => { const l = lines.find(l => Math.min(l.b, r.b) - Math.max(l.y, r.y) > 0.5 * Math.min(l.b - l.y, r.b - r.y)); if (l) { l.items.push(r); l.y = Math.min(l.y, r.y); l.b = Math.max(l.b, r.b); } else lines.push({y: r.y, b: r.b, items: [r]}); });
    lines.forEach(l => {
      const it = l.items; let maxGap = 0, where = ''; let prev = L;
      it.forEach((r, i) => { const g = r.x - prev; if (g > maxGap) { maxGap = g; where = i === 0 ? 'mep-trai->phan-tu-1' : 'giua ' + i + '-' + (i + 1); } prev = Math.max(prev, r.r); });
      const gEnd = R - prev; if (gEnd > maxGap) { maxGap = gEnd; where = 'phan-tu-cuoi->mep-phai'; }
      const used = it.reduce((a, r) => a + r.w, 0);
      out.rows.push({sel: desc(c), y: Math.round(cr.y), h: Math.round(cr.h), W: Math.round(W), n: it.length,
        maxGapPx: Math.round(maxGap), maxGapPct: Math.round(100 * maxGap / W), where,
        usedPct: Math.round(100 * used / W),
        kids: tn.map(n => 'txt[' + n.textContent.trim().slice(0,18) + ']').concat(kids.map(k => desc(k) + (txt(k) ? '[' + txt(k).slice(0, 18) + ']' : ''))).join(' | '),
        nearEmpty: (used / W < 0.30 && it.length <= 2)});
    });
  });

  // ---- khoang ho doc trong cung khoi
  document.querySelectorAll('article, section, .grp, .d-head, .card__main').forEach(c => {
    if (!vis(c)) return;
    const kids = [...c.children].filter(vis).map(k => ({k, r: abs(k), pos: getComputedStyle(k).position}))
      .filter(o => o.pos !== 'absolute' && o.pos !== 'fixed');
    kids.sort((a, b) => a.r.y - b.r.y);
    for (let i = 1; i < kids.length; i++) {
      const a = kids[i - 1], b = kids[i];
      if (b.r.y >= a.r.b - 2) { const g = b.r.y - a.r.b; if (g > 12) out.vgaps.push({card: desc(c), y: Math.round(a.r.b), gap: Math.round(g), between: desc(a.k) + ' -> ' + desc(b.k)}); }
    }
  });

  // ---- chu lap
  const SPL = s => s.split(/[·,\/|]/).map(x => x.trim()).filter(x => x.length >= 3);
  const leafTexts = (root, onlyFirst) => { const res = []; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let n;
    while ((n = w.nextNode())) { const p = n.parentElement; if (!p || !vis(p)) continue;
      if (onlyFirst) { const r = p.getBoundingClientRect(); if (r.top >= VH - 2 || r.bottom <= 0) continue; }
      const t = n.textContent.replace(/\s+/g, ' ').trim(); if (t) res.push(t); }
    return res; };
  const STOP = /^(căn|cho|và|của|Gọi|Chia sẻ)$/i;
  const rep = (name, leafs) => {
    const seen = {};
    leafs.forEach((t, i) => { const set = new Set([t, ...SPL(t)]);
      (t.match(/[\p{L}\p{N}]{3,}(?:\s[\p{L}\p{N}]{2,})*/gu) || []).forEach(x => set.add(x));
      set.forEach(s => { if (s.length >= 3 && !STOP.test(s)) (seen[s] = seen[s] || new Set()).add(i); }); });
    const res = Object.keys(seen).filter(s => seen[s].size >= 2);
    // bo chuoi con nam trong chuoi dai hon cung bi lap
    const filt = res.filter(s => !res.some(o => o !== s && o.includes(s) && seen[o].size === seen[s].size));
    if (filt.length) out.repeats.push({scope: name, strings: filt});
  };
  document.querySelectorAll('article.card').forEach((a, i) => rep('the#' + (i + 1), leafTexts(a)));
  document.querySelectorAll('.d-head,.hero,.contact,.m-head,.mrow,.frow').forEach(a => rep(desc(a), leafTexts(a)));
  rep('KHUNG-DAU(page)', leafTexts(document.body, true));

  // ---- dieu khien
  const KEY = t => { t = t.toLowerCase();
    if (/đã chọn|chọn căn|chọn để gửi/.test(t)) return 'chon';
    if (/gửi|send/.test(t)) return 'gui';
    if (/gọi|phone/.test(t)) return 'goi';
    if (/đặt lịch|calplus/.test(t)) return 'dat-lich';
    if (/chia sẻ|share/.test(t)) return 'chia-se';
    if (/sửa|edit/.test(t)) return 'sua';
    if (/bổ sung/.test(t)) return 'bo-sung';
    return null; };
  const ctlSel = 'button,a,.chk,.chosen,.sentl,.send,.sendm,.call,.more';
  const ctls = root => [...root.querySelectorAll(ctlSel)].filter(vis).map(e => {
    const ic = e.querySelector('use'); const lab = txt(e) || (ic ? ic.getAttribute('href') : '');
    const k = KEY(lab + ' ' + (ic ? ic.getAttribute('href') : '') + ' ' + e.className); const r = abs(e);
    return {el: desc(e), label: lab.slice(0, 30), key: k, w: Math.round(r.w), h: Math.round(r.h), y: Math.round(r.y)};
  });
  document.querySelectorAll('article.card, .mrow, .frow, .contact, .bar, .selbar, .dact').forEach((a, i) => {
    const cs = ctls(a); const byKey = {}; cs.forEach(c => { if (c.key) (byKey[c.key] = byKey[c.key] || []).push(c.el + '[' + c.label + ']'); });
    const dups = Object.entries(byKey).filter(([k, v]) => v.length >= 2).map(([k, v]) => k + ': ' + v.join(' + '));
    out.dupctl.push({scope: desc(a) + '#' + i, controls: cs.map(c => c.el + '[' + c.label + ']' + c.w + 'x' + c.h), dupSameKey: dups});
  });
  const all = ctls(document.body);
  const tally = f => { const t = {}; all.filter(f).forEach(c => { if (c.key) t[c.key] = (t[c.key] || 0) + 1; }); return t; };
  out.pagectl = {first: tally(c => c.y < VH), full: tally(() => true)};

  const cards = [...document.querySelectorAll('article.card')].filter(vis).map(abs);
  out.cards = {n: cards.length, heights: cards.map(c => Math.round(c.h)), startedInFirstView: cards.filter(c => c.y < VH - 20).length,
    fullyInFirstView: cards.filter(c => c.b <= VH).length};
  out.docH = document.documentElement.scrollHeight;
  const bar = document.querySelector('.bar,.selbar'); if (bar) { const b = bar.getBoundingClientRect(); out.bar = {top: Math.round(b.top), h: Math.round(b.height), pos: getComputedStyle(bar).position}; }
  return out;
}
"""

res = {}
with sync_playwright() as p:
    br = p.chromium.launch()
    for man in MEN:
        for sch in ("light", "dark"):
            ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1)
            pg = ctx.new_page()
            pg.goto(BASE + man + ".html", wait_until="load")
            pg.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", sch)
            pg.evaluate("document.fonts.ready.then(() => 1)")
            pg.wait_for_timeout(400)
            res["%s-%s" % (man, sch)] = pg.evaluate(JS)
            ctx.close()
    br.close()
json.dump(res, open(os.path.join(HERE, "shots", "audit-space.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("ok", len(res))
