/* Landing price: replace the numbers written in the HTML with the ones set in the TrueNest admin page.
   The HTML keeps its own numbers as the fallback: a network error, a 3 s timeout or a bad answer changes nothing. */
(function () {
  // One place for the server address. Staging for now (the "Chat with Daisy" button points there too);
  // change to https://app.truenest.vn when production runs.
  var API_BASE = 'https://staging.truenest.vn';
  var TIMEOUT_MS = 3000;

  function group(n, sep) {
    return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, sep);
  }

  function apply(data) {
    var price = data && data.premium_price_vnd;
    var days = data && data.trial_days;
    var okPrice = typeof price === 'number' && isFinite(price) && price > 0 && Math.floor(price) === price;
    var okDays = typeof days === 'number' && isFinite(days) && days > 0 && Math.floor(days) === days;
    var nodes = document.querySelectorAll('[data-price]');
    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i];
      var kind = el.getAttribute('data-price');
      if (kind === 'premium' && okPrice) {
        var holder = el.closest('[data-l]');
        var en = holder && holder.getAttribute('data-l') === 'en';
        el.textContent = group(price, en ? ',' : '.') + ' ₫';
      } else if (kind === 'trial-days' && okDays) {
        el.textContent = String(days);
      }
    }
  }

  if (!window.fetch || !document.querySelector('[data-price]')) return;
  var ctl = window.AbortController ? new AbortController() : null;
  var timer = setTimeout(function () { if (ctl) ctl.abort(); }, TIMEOUT_MS);
  fetch(API_BASE + '/api/public/pricing', { signal: ctl ? ctl.signal : undefined, credentials: 'omit' })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) { clearTimeout(timer); if (d) apply(d); })
    .catch(function () { clearTimeout(timer); });
})();
