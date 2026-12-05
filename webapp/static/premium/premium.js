/* PAYSAFE (04/12/2026): trang công khai /premium. Trang ngoài mini app (giống /kho): gọi thẳng POST /premium/paid,
   không qua api.js. Mọi câu lấy từ <script id="premium-texts"> (TEXTS trong webapp/premium_page.py). */
(function () {
  'use strict';
  var form = document.getElementById('premium-paid');
  var input = document.getElementById('account-code');
  var result = document.getElementById('premium-result');
  var texts = JSON.parse(document.getElementById('premium-texts').textContent);
  if (!form || !input || !result) return;

  function show(msg, isError) {
    result.textContent = msg;
    result.classList.toggle('is-error', !!isError);
  }

  input.addEventListener('input', function () {
    var clean = input.value.replace(/[^0-9]/g, '');
    if (clean !== input.value) input.value = clean;
  });

  form.addEventListener('submit', function (ev) {
    ev.preventDefault();
    var code = input.value.trim();
    if (!/^[0-9]{5,15}$/.test(code)) { show(texts.bad_code, true); return; }
    var btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    show('', false);
    fetch('/premium/paid', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code: code })
    }).then(function (res) {
      return res.json().catch(function () { return {}; }).then(function (body) { return { status: res.status, body: body }; });
    }).then(function (r) {
      if (r.status === 200 && r.body.ok) { show(texts.ok, false); form.reset(); }
      else if (r.status === 429) show(texts.rate_limited, true);
      else if (r.status === 400) show(texts.bad_code, true);
      else show(texts.network, true);
    }, function () {
      show(texts.network, true);
    }).then(function () { btn.disabled = false; });
  });
})();
