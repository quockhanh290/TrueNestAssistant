/* LANDING4 (Khanh 05/12/2026): the rules of the Pages Function, kept apart from Cloudflare so node tests can run them.
   landing/build.py prints the same numbers the same way (fmt_number); tests/test_landing4.py checks both agree. */

export const NUMBER_FIELDS = ['premium_price_vnd', 'trial_days', 'fee_rate_pct', 'fee_window_days', 'debt_grace_days',
  'listing_rate_free_per_hour', 'listing_rate_premium_per_hour', 'photo_daily_cap', 'send_max_listings',
  'broadcast_daily_limit', 'broadcast_weekly_limit', 'broadcast_cooldown_hours', 'source_daily_cap',
  'fee_floor_vnd', 'fee_cap_vnd', 'fee_max_share_pct', 'fee_short_months', 'fee_on_rent'];   // fee_on_rent: a switch, fmtNumber gives null
export const TEXT_FIELDS = ['terms_effective_date', 'terms_pending_date', 'terms_pending_changes'];   // TERMSYNC 08/12
export const PHASES = ['broker_trial', 'renter_trial', 'open'];

function group(digits, sep) {
  return digits.replace(/\B(?=(\d{3})+(?!\d))/g, sep);
}

/* Text of one number. vi: 149.000 ₫ and 27,5; en: 149,000 ₫ and 27.5. null when the value is not a usable number. */
export function fmtNumber(field, value, lang) {
  if (NUMBER_FIELDS.indexOf(field) < 0) return null;
  if (typeof value !== 'number' || !isFinite(value) || value < 0) return null;
  const pct = field === 'fee_rate_pct' || field === 'fee_max_share_pct';
  if (!pct && Math.floor(value) !== value) return null;
  if (pct && value > 100) return null;
  const en = lang === 'en';
  const whole = Math.floor(value);
  const frac = Math.round((value - whole) * 100) / 100;
  let text = group(String(whole), en ? ',' : '.');
  if (frac) text += (en ? '.' : ',') + frac.toFixed(2).slice(2).replace(/0+$/, '');
  return (field === 'premium_price_vnd' || field === 'fee_floor_vnd' || field === 'fee_cap_vnd') ? text + ' ₫' : text;
}

export function okLink(url) {
  return typeof url === 'string' && /^https:\/\/(t\.me|telegram\.me)\/[A-Za-z0-9_+\/-]+$/.test(url);
}

/* Server answer -> what the page needs. Anything missing or malformed stays as printed (null / undefined). */
export function plan(cfg) {
  if (!cfg || typeof cfg !== 'object') return null;
  const nums = {};
  for (const f of NUMBER_FIELDS) {
    if (fmtNumber(f, cfg[f], 'vi') !== null) nums[f] = cfg[f];
  }
  const texts = {};
  for (const f of TEXT_FIELDS.concat(['terms_pending_changes_en'])) {
    if (typeof cfg[f] === 'string' && cfg[f].length <= 400) texts[f] = cfg[f];
  }
  return {
    nums,
    texts,
    feeWaived: typeof cfg.fee_waived === 'boolean' ? cfg.fee_waived : null,
    phase: PHASES.indexOf(cfg.phase) >= 0 ? cfg.phase : null,
    gate: typeof cfg.groupgate === 'boolean' ? cfg.groupgate : null,
    invite: okLink(cfg.invite_link) ? cfg.invite_link : null,
    bot: okLink(cfg.bot_url) ? cfg.bot_url : null,
  };
}

/* One element of the page, as the Function sees it -> the changes to make. `el` has the element's attributes. */
export function decide(p, el) {
  const ch = {};
  if (el['data-n'] !== undefined) {
    const f = el['data-n'];
    if (p.nums[f] !== undefined) ch.text = fmtNumber(f, p.nums[f], el['data-nl'] === 'en' ? 'en' : 'vi');
  }
  if (el['data-when'] === 'fee_waived' && p.feeWaived !== null) {
    if (p.feeWaived) ch.removeAttr = ['hidden']; else ch.remove = true;
  }
  if (el['data-bot'] !== undefined) {
    const bot = p.bot || (okLink(el['data-bot']) ? el['data-bot'] : null);
    if (bot) ch.setAttr = Object.assign(ch.setAttr || {}, { 'data-bot': bot });
    if (p.gate === false && bot) ch.setAttr = Object.assign(ch.setAttr || {}, { href: bot });
  }
  if (el['data-terms-pending'] !== undefined && p.texts && p.texts.terms_pending_date) ch.removeAttr = (ch.removeAttr || []).concat(['hidden']);
  if (el['data-gg-block'] !== undefined && p.gate === false) ch.setAttr = Object.assign(ch.setAttr || {}, { hidden: '' });
  if (el['data-gg-join'] !== undefined && p.gate === true && p.invite) {
    ch.setAttr = Object.assign(ch.setAttr || {}, { href: p.invite });
    ch.removeAttr = ['hidden'];
  }
  if (el['data-gg-nolink'] !== undefined && p.gate === true && p.invite) ch.setAttr = Object.assign(ch.setAttr || {}, { hidden: '' });
  if (el.tag === 'html' && p.phase) ch.setAttr = Object.assign(ch.setAttr || {}, { 'data-phase': p.phase });
  return ch;
}

/* A number between comments <!--n:field--> ... <!--/n--> (landing/build.py): the comment text -> the new text, or null
   (null: leave what is printed). */
export function commentNumber(p, text) {
  const m = /^n:([a-z_]+)(:en)?$/.exec(text || '');
  if (m && TEXT_FIELDS.indexOf(m[1]) >= 0) {        // TERMSYNC 08/12: a text of the Terms page
    const key = m[2] && m[1] === 'terms_pending_changes' ? 'terms_pending_changes_en' : m[1];
    const t = p.texts ? p.texts[key] : undefined;
    return typeof t === 'string' ? t : null;
  }
  if (!m || p.nums[m[1]] === undefined) return null;
  return fmtNumber(m[1], p.nums[m[1]], m[2] ? 'en' : 'vi');
}

export const SELECTORS = ['html', '[data-terms-pending]', '[data-n]', '[data-when]', '[data-bot]', '[data-gg-block]', '[data-gg-join]', '[data-gg-nolink]'];
export const ATTRS = ['data-terms-pending', 'data-n', 'data-nl', 'data-when', 'data-bot', 'data-gg-block', 'data-gg-join', 'data-gg-nolink'];

/* ?lang=en (coordinator 06/12): link previews in English. The build puts the English value of each head meta in data-en
   (sentences from the landing's own table, image og-landing-en.jpg); the Function copies it into content. */
export function langOf(url) {
  try { return new URL(url).searchParams.get('lang') === 'en' ? 'en' : 'vi'; } catch (e) { return 'vi'; }
}
export function ogContent(lang, el) {
  if (lang !== 'en' || el.tag !== 'meta') return null;
  const v = el['data-en'];
  return typeof v === 'string' && v ? v : null;
}

// LANDINGCACHE (Khanh 06/12): how long an isolate may keep the numbers it got from the Cache API. The age counts from
// when the copy was FETCHED from the app server (stamped on the cached copy), not from when this isolate read it, so a
// visitor never sees numbers older than FRESH_S in total. A copy without a readable stamp is used once, not kept.
export const STAMP_HEADER = 'x-fetched-at';
export function memoAt(stamp, now, freshS) {
  const t = Number(stamp);
  if (stamp === null || stamp === undefined || stamp === '' || !Number.isFinite(t) || t > now) return now - freshS * 1000;
  return t;
}
export function memoFresh(memo, now, freshS) {
  return !!memo && now - memo.at < freshS * 1000;
}
