/* GROUPGATE (Khanh 05/12): the landing follows the admin switch «Chỉ môi giới trong nhóm thử nghiệm».
   The static HTML assumes the switch is ON (its default): every "Chat with Daisy" link scrolls to the block
   #mg-tham-gia at the bottom, whose one button «Tham gia nhóm thử nghiệm» gets the invite link from the server.
   Switch OFF: the links open the bot again (data-bot) and the block hides.
   A network error, a 3 s timeout or a bad answer changes nothing (the static HTML stays). */
(function () {
  // One place for the server address, same as price.js. Change to https://app.truenest.vn when production runs.
  var API_BASE = 'https://staging.truenest.vn';
  var TIMEOUT_MS = 3000;

  var block = document.getElementById('mg-tham-gia');
  if (!window.fetch || !block) return;
  var join = block.querySelector('[data-gg-join]');
  var noLink = block.querySelector('[data-gg-nolink]');

  function okLink(url) {
    return typeof url === 'string' && /^https:\/\/(t\.me|telegram\.me)\/[A-Za-z0-9_+\/-]+$/.test(url);
  }

  function gateOff() {
    var links = document.querySelectorAll('a[data-bot]');
    for (var i = 0; i < links.length; i++) {
      var bot = links[i].getAttribute('data-bot');
      if (okLink(bot)) links[i].setAttribute('href', bot);
    }
    block.hidden = true;
  }

  function gateOn(link) {
    if (!join || !okLink(link)) return;      // no link set: the "contact TrueNest" line stays
    join.setAttribute('href', link);
    join.hidden = false;
    if (noLink) noLink.hidden = true;
  }

  var ctl = window.AbortController ? new AbortController() : null;
  var timer = setTimeout(function () { if (ctl) ctl.abort(); }, TIMEOUT_MS);
  fetch(API_BASE + '/api/public/config', { signal: ctl ? ctl.signal : undefined, credentials: 'omit' })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (d) {
      clearTimeout(timer);
      if (!d) return;
      if (d.groupgate === false) gateOff();
      else if (d.groupgate === true) gateOn(d.invite_link);
    })
    .catch(function () { clearTimeout(timer); });
})();
