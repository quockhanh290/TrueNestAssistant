// Runs the /kho data layer + i18n in node (no DOM, no network) and prints one JSON object. Used by test_kho_page.py.
const path = require('path');
const dir = process.argv[2];
const I = require(path.join(dir, 'kho-i18n.js'));
const D = require(path.join(dir, 'kho-data.js'));
const out = {};

// 1. every English key is a non-empty string in all five languages
out.empty = [];
Object.keys(I.STRINGS.en).forEach(k => I.LANGS.forEach(l => { if (!I.t(l, k) || !I.t(l, k).trim()) out.empty.push(l + ':' + k); }));
// a language that lacks the key answers in English, a made-up key answers with the key (never empty)
const missing = Object.keys(I.STRINGS.en).filter(k => !(k in I.STRINGS.ko));
out.missingKo = missing.length;
out.koFallsBack = missing.every(k => I.t('ko', k) === I.t('en', k));
out.unknownKey = I.t('zh', 'no.such.key');
out.unknownLang = I.t('xx', 'title') === I.t('en', 'title');
out.viKeysCoverEn = Object.keys(I.STRINGS.en).filter(k => !(k in I.STRINGS.vi));
// no hard-coded minimum n in any text that talks about it
out.hardMin = [];
['mk.lackP', 'pr.rule', 'me.p'].forEach(k => I.LANGS.forEach(l => { if (/\b(5|10)\b/.test(I.t(l, k))) out.hardMin.push(l + ':' + k); }));
out.minPlaceholder = ['mk.lackP', 'pr.rule', 'me.p'].every(k => I.STRINGS.en[k].includes('{min}') && I.STRINGS.vi[k].includes('{min}'));
out.sample = I.t('vi', 'pr.rule', { min: 5 });

// 2. price table: a cell below the minimum has no median and no fallback to a wider cell
const meta = { min_n: 5, labels: { property_type: {} }, cells: [
  { district: 'Hải Châu', bedrooms: 2, property_type: 'apartment', n: 7, median: 13500000 },
  { district: 'Hải Châu', bedrooms: 3, property_type: 'apartment', n: 4, median: null },
  { district: 'Sơn Trà', bedrooms: 2, property_type: 'apartment', n: 9, median: 14000000 },
  { district: 'Sơn Trà', bedrooms: 2, property_type: 'house', n: 2, median: null } ] };
const tm = D.tableModel(meta, 'apartment', 'vi');
out.cols = tm.cols.map(c => c.value);
out.minN = tm.minN;
const hc = tm.rows.find(r => r.district === 'Hải Châu');
out.hc2 = hc.cells[tm.cols.findIndex(c => c.value === 2)];
out.hc3 = hc.cells[tm.cols.findIndex(c => c.value === 3)];
out.hc1 = hc.cells[tm.cols.findIndex(c => c.value === 1)];
out.defaultType = D.defaultTableType(meta);
out.studioCols = D.tableModel(meta, 'studio', 'en').cols.map(c => c.value);

// 3. position on the detail page: only the server's verdict, same minimum
const e = { price_vnd: 12000000, district: 'Hải Châu', bedrooms: 2, property_type: 'apartment',
  market: { median: 14000000, p25: 12000000, p75: 16000000, count: 6, vs_median_pct: -14.3, level: 'low', min_n: 5 } };
const pos = D.position(e, 'vi', meta);
out.posOk = pos.ok; out.posCls = pos.cls; out.posKey = pos.key; out.posPct = pos.pct; out.posN = pos.n; out.posMin = pos.minN;
out.posScaleOrdered = pos.atP25 < pos.atMed && pos.atMed < pos.atP75;
const lack = D.position({ price_vnd: 1, district: 'x', bedrooms: 1, property_type: 'house', market: { insufficient_data: true, reason: 'too_few', count: 3, min_n: 5 } }, 'en', meta);
out.lackOk = lack.ok; out.lackN = lack.n; out.lackMin = lack.minN;
out.levels = ['very_low', 'low', 'fair', 'high', 'very_high'].map(l => D.position(Object.assign({}, e, { market: Object.assign({}, e.market, { level: l }) }), 'en', meta).cls);

// 4. API parameters
const f = D.emptyFilters(); f.district = 'Hải Châu'; f.beds = ['1', '2']; f.price = '8-15'; f.type = 'house'; f.sort = 'asc';
out.params = D.listParams(f, 2, 'ko');
out.paramsVi = D.listParams(D.emptyFilters(), 1, 'vi').lang;
out.activeCount = D.activeCount(f);

// 5. formatting
out.money = [D.fmtMoney(12500000, 'vi', true), D.fmtMoney(12500000, 'en', false), D.fmtMoney(12500000, 'ru', false), D.fmtMoney(12500000, 'ko', false), D.fmtMoney(12500000, 'zh', false)];
out.date = [D.fmtDate('2026-12-01', 'vi'), D.fmtDate('2026-12-01', 'en'), D.fmtDate(null, 'en'), D.fmtDate('soon', 'en')];
out.updToday = D.updated(Date.now() / 1000, 'vi', new Date()).today;
out.updOld = D.updated(Date.now() / 1000 - 5 * 86400, 'en', new Date()).today;

// 6. contact button: no bot name -> no link; a bad name -> no link
out.bot = [D.botUrl({ renter_bot: '' }), D.botUrl(null), D.botUrl({ renter_bot: 'a b"><x' }), D.botUrl({ renter_bot: 'truenest_sale_bot' })];
out.botDeep = [D.botUrl({ renter_bot: 'truenest_sale_bot' }, { start_code: 'k_0123456789ab' }), D.botUrl({ renter_bot: 'truenest_sale_bot' }, { start_code: 'k_0123&x=1' }), D.botUrl({ renter_bot: 'truenest_sale_bot' }, {})];

// 7. router
const r = D.parseLocation({ pathname: '/kho', search: '?view=list&district=S%C6%A1n%20Tr%C3%A0&beds=1,2,x&price=8-15&sort=desc&lang=ru' });
out.route = { view: r.view, district: r.filters.district, beds: r.filters.beds, price: r.filters.price, sort: r.filters.sort, lang: r.lang };
out.detailRoute = D.parseLocation({ pathname: '/kho/abc%2F1', search: '' }).id;
out.url = [D.routeUrl({ view: 'home' }), D.routeUrl({ view: 'detail', id: 'a b' }), D.routeUrl({ view: 'list', filters: f })];
out.badPrice = D.parseLocation({ pathname: '/kho', search: '?view=list&price=evil' }).filters.price;

// 8. compare: best marked, a full tie marks none
const defs = D.compareRows('en', meta), priceRow = defs[0];
out.best = D.bestIndexes(priceRow, [{ price_vnd: 9 }, { price_vnd: 7 }, { price_vnd: 8 }]);
out.tie = D.bestIndexes(priceRow, [{ price_vnd: 5 }, { price_vnd: 5 }]);
console.log(JSON.stringify(out));
