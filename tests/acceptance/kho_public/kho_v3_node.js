// KHO-V3 (decision 78, 23/11/2026): runs the /kho data layer + i18n in node and prints one JSON object.
// Used by test_kho_v3.py. No DOM, no network.
const path = require('path');
const dir = process.argv[2];
const I = require(path.join(dir, 'kho-i18n.js'));
const D = require(path.join(dir, 'kho-data.js'));
const out = { hasPriceStory: typeof D.priceStory === 'function' };
if (out.hasPriceStory) {
  const base = { id: 'x', price_vnd: 12500000, copies: 1, broker_count: 1 };
  const cases = {
    single: base,
    manyBrokersManyPrices: Object.assign({}, base, { copies: 3, broker_count: 2, other_prices: [13500000],
      price_counts: [{ price_vnd: 12500000, count: 2 }, { price_vnd: 13500000, count: 1 }] }),
    manyBrokersOnePrice: Object.assign({}, base, { copies: 2, broker_count: 2 }),
    oneBrokerManyPrices: Object.assign({}, base, { copies: 2, broker_count: 1, other_prices: [13500000],
      price_counts: [{ price_vnd: 12500000, count: 1 }, { price_vnd: 13500000, count: 1 }] }),
    suspect: Object.assign({}, base, { copies: 3, broker_count: 3, other_prices: [13500000, 175000000],
      suspect_prices: [175000000], price_counts: [{ price_vnd: 12500000, count: 1 },
        { price_vnd: 13500000, count: 1 }, { price_vnd: 175000000, count: 1 }] }),
  };
  out.story = {};
  Object.keys(cases).forEach(k => {
    out.story[k] = {};
    I.LANGS.forEach(l => { out.story[k][l] = D.priceStory(cases[k], l); });
  });
  out.money13 = D.fmtMoney(13500000, 'vi', false);
  out.money175 = D.fmtMoney(175000000, 'vi', false);
}
// every English key exists, non-empty, in all five languages (no silent English fallback for new keys)
out.notTranslated = [];
Object.keys(I.STRINGS.en).forEach(k => ['vi', 'ko', 'zh', 'ru'].forEach(l => {
  if (!(k in I.STRINGS[l]) || !String(I.STRINGS[l][k]).trim()) out.notTranslated.push(l + ':' + k);
}));
out.viValues = Object.keys(I.STRINGS.vi).map(k => String(I.STRINGS.vi[k]));
console.log(JSON.stringify(out));
