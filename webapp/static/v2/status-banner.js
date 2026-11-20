/* Non-blocking Bot API delay banner. Network calls stay in api2.js; path/language stay in platform.js. */
(function (root) {
  'use strict';
  var RENTER_PATHS = /^\/(me|offers|schedule|pick|booked|history|kept|contacts|debrief|request|kho|deal)(\/|$)/;
  var TEXT = {
    en: 'Bot messages are delayed. Actions in the app are still saved.',
    vi: 'Tin nhắn từ bot đang chậm. Thao tác trong ứng dụng vẫn được lưu.'
  };

  function start(host) {
    var platform = root.TrueNestPlatform;
    var renterMode = RENTER_PATHS.test(platform.path());
    root.TrueNestAPI.botStatus(renterMode).then(function (data) {
      if (!data || !data.delayed) return;
      var banner = root.document.createElement('div');
      banner.className = 'tn-bot-delay';
      banner.setAttribute('role', 'status');
      banner.setAttribute('data-bot-delay', data.bot || (renterMode ? 'renter' : 'broker'));
      var lang = String(platform.userLanguage ? platform.userLanguage() : '').toLowerCase();
      banner.textContent = TEXT[lang === 'vi' || lang.indexOf('vi-') === 0 ? 'vi' : 'en'];
      host.insertBefore(banner, host.firstChild);
    }).catch(function () { /* Banner status must never block the app. */ });
  }

  root.TrueNestStatusBanner = { start: start };
})(typeof window !== 'undefined' ? window : this);
