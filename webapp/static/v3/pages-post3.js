/* TrueNest v3: bai dang cua can va xem lai tin gui khach - markup v3 rieng.
 *   /listings/:id/post   xem, sao chep (PF.copyText), tao (API.generatePost), sua (API.savePost), tao lai (API.regeneratePost), dung lam mo ta
 *   /send/review?ids=&client=   xem lai tin truoc khi gui: chon mau, ngon ngu, sua chu; Gui cho khach / Sao chep noi dung
 * Nghiep vu giu y v2 (pages-more.js). Moi loi goi mang di qua TrueNestAPI; sao chep di qua TrueNestPlatform.copyText.
 * Bon trang thai: khung xuong, cau rong, loi mang (Thu lai, role=alert), 401. Mau chi qua bien token (v3.css, pham vi .v3-post-* va .v3-snd-*). */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, PF = window.TrueNestPlatform, UI = window.TrueNestUI, U3 = window.TrueNestUI3;
  var esc = UI.esc, I = UI.ICON;
  var T = UI.T || function (vi, s) { return s ? String(vi).replace(/\{(\w+)\}/g, function (m, k) { return k in s ? s[k] : m; }) : vi; };
  var TN = UI.TN || function (vi, n, s) { return T(vi, Object.assign({ n: n }, s || {})); }, TK = UI.TK || function (vi) { return vi; }, SV = UI.sv || function (x) { return x; }, reqT = UI.reqText || String;
  var LANGS = [['vi', 'Tiếng Việt'], ['en', 'English'], ['ko', '한국어'], ['zh', '中文'], ['ru', 'Русский']];

  function shell(title, cls, inner, sub) { return '<div class="tn-page v3-page ' + cls + '"><h1 class="' + (sub === undefined ? 'sr-only' : 'v3-h1') + '">' + esc(title) + '</h1>' + (sub === undefined ? '' : '<p class="v3-post-sub" data-sub>' + esc(sub) + '</p>') + inner + '</div>'; }
  function copyOut(text, okMsg) {
    var done = function (ok) { if (ok === false) { PF.haptic.error(); UI.toast(T('Chưa sao chép được. Nhấn giữ nội dung để sao chép thủ công.')); } else { PF.haptic.success(); UI.toast(okMsg); } };
    var p = PF.copyText(text);
    if (p && typeof p.then === 'function') p.then(done, function () { done(false); }); else done(true);
  }
  function titleOf(l) { return String(l.title_plain || l.title || '').trim() || [l.bedroom_label, l.district].filter(Boolean).join(' ') || T('Căn chưa có tiêu đề'); }
  function tierSheet(e) {
    UI.sheet(T('Cần nâng cấp gói'), function (box, sh) {
      box.innerHTML = UI.tierPrompt(e);
      box.addEventListener('click', function (ev) { if (ev.target.closest('[data-go]')) sh.close(); });
    });
  }

  /* =====================================================================================================
   * /listings/:id/post
   * ===================================================================================================== */
  function postSkeleton() {
    return UI.skWrap('<div class="v3-post-card">' + UI.sb('100%', 14) + UI.sb('90%', 14, 'margin-top:10px') + UI.sb('95%', 14, 'margin-top:10px') + UI.sb('60%', 14, 'margin-top:10px') + UI.sb('100%', 14, 'margin-top:20px') + UI.sb('80%', 14, 'margin-top:10px') + '</div>');
  }
  /* V3FIX 27/11 (mau T6): kenh dang chi la lua chon giao dien (may chu chua co API kenh): doi nhan Xem truoc va cach Chia se.
   * Nhom Telegram -> hop chon chat t.me/share/url (PF.openTelegramShare); Facebook / Zalo -> sao chep roi nhac dan vao app. */
  /* FBSHARE 11/12 (Khanh: «Thêm nút whatsapp đi»): WhatsApp di bang chia se kem anh + chu; may khong co bang thi mo wa.me voi chu bai. */
  var CHANNELS = [['facebook', 'Facebook'], ['zalo', 'Zalo'], ['whatsapp', 'WhatsApp'], ['telegram', 'Telegram']];
  App.route('/listings/:id/post', function () { return T('Bài đăng'); }, function (ctx) {
    var id = ctx.params.id, lang = 'vi', langs = [], text = '', outdated = false, canUseDescription = false, handle = null, busy = false, genErr = null, genKey = API.newKey(), loadedPost = false, regenNotice = '', regenNoticeAction = false;
    var channel = 'facebook', photos = null, postFailed = false;
    ctx.el.innerHTML = shell(T('Bài đăng'), 'v3-post',
      '<section class="v3-post-cfg v3-post-photos" data-photos hidden><h2 class="v3-post-ct" data-photos-title>' + esc(T('Ảnh kèm bài ({n})', { n: 0 })) + '</h2><div class="v3-post-strip" data-photo-strip></div><div data-photo-tools></div></section>' +
      '<section class="v3-post-cfg" data-cfg hidden><h2 class="v3-post-ct">' + esc(T('Đăng ở đâu')) + '</h2>' +
      '<div class="v3-post-lb">' + esc(T('Kênh')) + '</div><div class="v3-post-chs" data-channels role="group" aria-label="' + esc(T('Kênh')) + '"></div>' +
      '<div class="v3-post-lb">' + esc(T('Ngôn ngữ')) + '</div><div class="v3-seg v3-post-langs" data-langs role="tablist" aria-label="' + esc(T('Ngôn ngữ')) + '"></div></section><div data-body class="v3-post-body"></div>', '');
    var subEl = ctx.el.querySelector('[data-sub]'), cfgEl = ctx.el.querySelector('[data-cfg]'), langEl = ctx.el.querySelector('[data-langs]'), body = ctx.el.querySelector('[data-body]');
    var photosEl = ctx.el.querySelector('[data-photos]'), chEl = ctx.el.querySelector('[data-channels]');
    var phTitleEl = ctx.el.querySelector('[data-photos-title]'), phStripEl = ctx.el.querySelector('[data-photo-strip]');
    var phToolsEl = ctx.el.querySelector('[data-photo-tools]');
    /* NAMEBAR 11/12: cham anh = tai ban co dai ten moi gioi (may chu ve, URL ky han 30 phut lay mot lan). */
    var named = null, namedAt = 0, namedBusy = false;
    /* FBSHARE 11/12 (sau cong tac POSTSHARE_BROKERS, tat mac dinh): Chia se gui kem anh co ten.
     * Khanh 11/12 «tai anh luc bam vao bai dang»: bai hien xong moi tai ngam (khong cham luc mo man), chi khi cong tac bat
     * va may co bang chia se kem tep. Cham Chia se luc anh da san = mo bang ngay trong lan cham (iPhone chi can bam 1 lan);
     * con dang tai thi nut dem «Dang tai anh x/N…» (khong im lang), tai xong mo bang; may tu choi thi nhac cham lan nua. */
    var shareOn = false, shareFiles = null, shareFilesP = null, shareProgress = null, shareWaiting = false;
    function loadShareFiles() {
      if (shareFilesP) return shareFilesP;
      shareFilesP = namedList().then(function (items) {
        var order = (photos || []).map(function (p) { return items.filter(function (x) { return x.id === p.id; })[0]; }).filter(Boolean);
        return API.namedPhotoFiles(order.length ? order : items, 10, function (got, total) { shareProgress = { got: got, total: total }; if (shareWaiting) App.refreshChrome(); });
      }).then(function (files) { shareProgress = null; shareFiles = files; if (!files.length) shareFilesP = null; return files; },
        function () { shareProgress = null; shareFiles = null; shareFilesP = null; return []; });
      return shareFilesP;
    }
    function canShareWithFiles() { return shareOn && photos && photos.length && PF.canShareFilesApi && PF.canShareFilesApi(); }
    /* Khanh 11/12 (duyet nguyen van): kenh Facebook khong nhan chu tu dong, noi ro truoc khi cham Chia se. */
    function paintFbHint() { var h = body.querySelector('[data-fb-hint]'); if (h) h.hidden = !(channel === 'facebook' && canShareWithFiles()); }
    function preloadShareFiles() { if (text && canShareWithFiles() && !shareFiles && !shareFilesP) loadShareFiles(); }
    var textCopied = false;
    function openShareSheet(files) {
      /* Chep chu XONG roi moi mo bang (bang che trang thi lenh chep bat dong bo bi tu choi). */
      textCopied = (PF.copyTextNow ? PF.copyTextNow(text) : false) || textCopied;
      PF.shareFiles(files, channel === 'facebook' ? '' : text, function (res) {
        if (res === 'shared') {
          if (textCopied) { PF.haptic.success(); UI.toast(T('Đã sao chép nội dung bài đăng. Dán vào nếu ứng dụng chưa tự điền.')); }
          else UI.toast(T('Chưa sao chép được nội dung. Bấm Sao chép bài đăng rồi dán vào.'));
        }
        else if (res === 'notallowed') UI.toast(T('Ảnh đã sẵn sàng, bấm Chia sẻ lần nữa'));
        else if (res === 'error') copyOut(text, T('Đã sao chép, mở {channel} rồi dán bài', { channel: channelName() }));
      });
    }
    API.listing(id).then(function (d) {
      subEl.textContent = titleOf(d);
      photos = (Array.isArray(d.photos) ? d.photos : []).filter(function (x) { return x && (x.thumbnail || x.web_url); });
      paintPhotos(); paintFbHint(); preloadShareFiles();
    }, function () { subEl.hidden = true; photos = null; paintPhotos(); /* tieu de phu + anh, bo qua loi */ });

    function namedList() {
      if (named && Date.now() - namedAt < 25 * 60 * 1000) return Promise.resolve(named);
      return API.namedPhotos(id).then(function (r) { named = (r && r.items) || []; namedAt = Date.now(); return named; });
    }
    function downloadNamed(ids) {
      if (namedBusy || !ids.length) return;
      namedBusy = true; PF.haptic.tap();
      namedList().then(function (items) {
        var queue = ids.map(function (pid) { return items.filter(function (x) { return x.id === pid; })[0]; }).filter(Boolean), got = 0;
        function next() {
          var it = queue.shift();
          if (!it) { namedBusy = false; if (got) { PF.haptic.success(); UI.toast(T('Đã tải ảnh')); } return; }
          PF.downloadFile(it.url, it.file_name, function (ok) { if (ok) got += 1; else queue = []; next(); });
        }
        next();
      }, function (e) { namedBusy = false; PF.haptic.error(); UI.toast(UI.errorText(e)); });
    }
    if (photosEl) photosEl.addEventListener('click', function (e) {
      var one = e.target.closest('[data-named-photo]');
      if (one && one.getAttribute('data-named-photo')) { downloadNamed([one.getAttribute('data-named-photo')]); return; }
      if (e.target.closest('[data-named-all]')) downloadNamed((photos || []).map(function (p) { return p.id; }).filter(Boolean));
    });

    function channelName() { var f = CHANNELS.filter(function (c) { return c[0] === channel; })[0]; return f ? T(f[1]) : channel; }
    /* Anh kem bai: anh cua can (GET /api/listing/<id>), anh dau la anh bia. Chi hien thi: may chu chua co API chon anh cho bai. */
    function paintPhotos() {
      if (!photosEl) return;
      if (photos === null || postFailed) { photosEl.hidden = true; return; }
      if (phTitleEl) phTitleEl.textContent = T('Ảnh kèm bài ({n})', { n: photos.length });
      if (phStripEl) phStripEl.innerHTML = photos.length ? photos.map(function (p, i) {
        return '<button type="button" class="v3-post-pt" data-photo data-named-photo="' + esc(p.id || '') + '" aria-label="' + esc(T('Tải ảnh {n}', { n: i + 1 })) + '"><img src="' + esc(p.thumbnail || p.web_url) + '" alt="" loading="lazy">' + (i === 0 ? '<b class="v3-post-cover">' + esc(T('Ảnh bìa')) + '</b>' : '') + '</button>';
      }).join('') : '<p class="v3-post-nophoto">' + I.camera(18) + '<span>' + esc(T('Căn chưa có ảnh. Bài đăng sẽ không kèm ảnh.')) + '</span></p>';
      if (phToolsEl) phToolsEl.innerHTML = photos.length ? '<p class="v3-post-named"><span>' + esc(T('Chạm ảnh để tải ảnh kèm tên')) + '</span> <a href="' + U3.href('/settings/post') + '" data-go="/settings/post">' + esc(T('Đổi kiểu')) + '</a></p>' +
        (photos.length > 1 ? '<p class="v3-post-use"><button type="button" class="tn-btn tn-btn--soft tn-btn--wide" data-named-all>' + esc(T('Tải tất cả {n} ảnh', { n: photos.length })) + '</button></p>' : '') : '';
      photosEl.hidden = false;
    }
    function paintChannels() {
      chEl.innerHTML = CHANNELS.map(function (c) {
        var on = c[0] === channel;
        return '<button type="button" class="v3-chip' + (on ? ' is-on' : '') + '" data-channel="' + c[0] + '" aria-pressed="' + on + '">' + esc(T(c[1])) + '</button>';
      }).join('');
    }
    paintChannels();
    chEl.addEventListener('click', function (e) {
      var b = e.target.closest('[data-channel]'); if (!b || b.getAttribute('data-channel') === channel) return;
      PF.haptic.select(); channel = b.getAttribute('data-channel'); paintChannels();
      var h = body.querySelector('[data-prev-channel]'); if (h) h.textContent = channelName();
      var s = body.querySelector('[data-share-ch]'); if (s) s.textContent = channelName();
      paintFbHint();
    });
    function share() {
      if (!text) return;
      PF.haptic.tap();
      if (shareOn && channel === 'telegram' && PF.canSharePrepared && PF.canSharePrepared()) { shareTelegram(); return; }
      if (canShareWithFiles()) {
        if (shareWaiting) return;
        /* Chep ngay trong lan cham (iOS chi cho chep trong luc cham). */
        textCopied = PF.copyTextNow ? PF.copyTextNow(text) : false;
        if (shareFiles && shareFiles.length && PF.canShareFiles(shareFiles)) { openShareSheet(shareFiles); return; }
        shareWaiting = true;
        if (!shareProgress) shareProgress = { got: 0, total: Math.min(photos.length, 10) };
        App.refreshChrome();
        loadShareFiles().then(function (files) {
          shareWaiting = false; App.refreshChrome();
          if (files.length && PF.canShareFiles(files)) openShareSheet(files);
          else copyOut(text, T('Đã sao chép, mở {channel} rồi dán bài', { channel: channelName() }));
        });
        return;
      }
      if (channel === 'telegram' && PF.canShareText && PF.canShareText() && PF.openTelegramShare('', text)) return;
      if (channel === 'whatsapp' && PF.openLink) { PF.copyTextNow && PF.copyTextNow(text); PF.openLink('https://wa.me/?text=' + encodeURIComponent(text)); return; }
      copyOut(text, T('Đã sao chép, mở {channel} rồi dán bài', { channel: channelName() }));
    }
    /* Nhom Telegram: may chu luu san tin (anh bia co ten + chu bai lam chu thich; bai dai hon 1024 ky tu thi chi chu), Telegram mo hop chon chat. */
    var tgBusy = false;
    function shareTelegram() {
      if (tgBusy) return;
      tgBusy = true;
      UI.toast(T('Đang chuẩn bị tin để gửi…'));
      API.postSharePrepared(id, lang, API.newKey()).then(function (r) {
        tgBusy = false;
        if (!(r && r.id && PF.sharePrepared(r.id, function (ok) {
          if (ok) { PF.haptic.success(); UI.toast(T('Đã gửi')); } else UI.toast(T('Chưa gửi'));
        }))) { if (!PF.openTelegramShare('', text)) copyOut(text, T('Đã sao chép')); return; }
        if (r.kind === 'text') UI.toast(T('Nội dung bài đăng vượt giới hạn chú thích ảnh của Telegram. Tin gửi chỉ có văn bản.'));
      }, function () {
        tgBusy = false;
        if (!PF.openTelegramShare('', text)) copyOut(text, T('Đã sao chép'));
      });
    }

    function paintLangs() {
      langEl.innerHTML = LANGS.map(function (l) {
        var has = langs.indexOf(l[0]) >= 0;
        return '<button type="button" role="tab" class="v3-post-lg' + (has ? '' : ' is-empty') + '" data-lang="' + l[0] + '" aria-selected="' + (l[0] === lang) + '" aria-pressed="' + (l[0] === lang) + '">' + esc(l[1]) + (has ? '' : '<small>' + esc(T('chưa có')) + '</small>') + '</button>';
      }).join('');
      cfgEl.hidden = false;
    }
    paintLangs();
    langEl.addEventListener('click', function (e) {
      var b = e.target.closest('[data-lang]'); if (!b || b.getAttribute('data-lang') === lang) return;
      PF.haptic.select(); lang = b.getAttribute('data-lang'); text = ''; genErr = null; loadedPost = false; genKey = API.newKey(); paintLangs(); App.refreshChrome(); handle.reload();
    });
    function langName() { var f = LANGS.filter(function (l) { return l[0] === lang; })[0]; return f ? f[1] : lang; }
    function warn(inner) { return '<div class="v3-post-warn" role="alert">' + I.alert(20) + '<div>' + inner + '</div></div>'; }

    handle = UI.load(body, function () { return API.post(id, lang); }, function (r) {
      langs = r.langs || [];
      text = r.text || '';
      outdated = r.outdated === true;
      canUseDescription = r.can_use_as_description === true;
      shareOn = r.share_files === true;
      loadedPost = true;
      paintLangs();
      if (!text) {
        /* Loi tu choi cua may chu (goi Free voi ngon ngu tra phi, thieu thong tin...) hien nguyen van ngay trong khoi nay. */
        return genErr ? (UI.isTier(genErr) ? UI.tierPrompt(genErr) : UI.msg('alert', T('Chưa tạo được bài {lang}', { lang: langName() }), esc(UI.errorText(genErr)), '', 'alert'))
          : UI.emptyState('doc', T('Chưa có bài {lang}', { lang: langName() }), T('Bấm Tạo bài đăng để em viết bài từ thông tin căn.'));
      }
      var chars = Array.from(text).length, lines = text.split(/\r?\n/).filter(function (x) { return x.trim(); }).length;
      var regenBtn = ' <button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-regen>' + esc(T('Tạo lại bài')) + '</button>';
      var banner = (regenNotice ? warn(esc(SV(regenNotice)) + (regenNoticeAction ? regenBtn : '')) : '') + (outdated ? warn('<b>' + esc(T('Thông tin căn đã đổi')) + '</b>' + regenBtn) : '');
      return banner + '<section class="v3-post-prev"><div class="v3-post-ph"><span>' + esc(T('Xem trước')) + '</span><span class="v3-post-ph__r"><span data-prev-channel>' + esc(channelName()) + '</span><button type="button" class="v3-snd-edit" data-edit-post>' + I.pencil(14) + esc(T('Sửa bài')) + '</button></span></div>' +
        '<div class="v3-post-card tn-post" data-post-text tabindex="0">' + esc(text) + '</div>' +
        '<p class="v3-post-meta"><span>' + esc(T('Ký tự')) + ' <b class="tn-num">' + chars + '</b></span><span>' + esc(T('Dòng')) + ' <b class="tn-num">' + lines + '</b></span><span>' + esc(T('Ngôn ngữ')) + ' <b class="tn-num">' + langs.length + '/' + LANGS.length + '</b></span></p></section>' +
        (canUseDescription ? '<p class="v3-post-use"><button type="button" class="tn-btn tn-btn--soft tn-btn--wide" data-use-desc>' + esc(T('Dùng làm mô tả căn')) + '</button></p>' : '') +
        '<p class="v3-post-fn" data-fb-hint hidden>' + I.doc(16) + '<span>' + esc(T('Ảnh tự tải lên, bài viết đã sao chép, chỉ cần dán vào ô viết bài.')) + '</span></p>' +
        '<p class="v3-post-fn">' + I.doc(16) + '<span>' + esc(shareOn ? T('Ảnh đầu tiên là ảnh bìa. Khi chia sẻ, ảnh có tên sẽ được gửi kèm. Nếu thiết bị không hỗ trợ, hãy sao chép nội dung, tải ảnh ở trên rồi đăng kèm. Bấm Sửa bài để chỉnh nội dung.') : T('Ảnh đầu tiên là ảnh bìa. Khi chia sẻ, chỉ nội dung văn bản được gửi. Tải ảnh có tên ở trên rồi đăng kèm. Bấm Sửa bài để chỉnh nội dung.')) + '</span></p>';
    }, { what: 'bài đăng', skeleton: postSkeleton(), errorHtml: U3.loadError('bài đăng', 'listings'),
      onData: function () { postFailed = false; paintPhotos(); paintFbHint(); App.refreshChrome(); preloadShareFiles(); },
      onError: function () { text = ''; loadedPost = false; postFailed = true; langEl.innerHTML = ''; cfgEl.hidden = true; paintPhotos(); App.refreshChrome(); } });

    /* Tao bai: POST /api/post/<id>/generate (idempotent: bai da co thi tra lai bai do). */
    function generate() {
      if (busy || !loadedPost || text) return;
      busy = true; genErr = null; App.refreshChrome();
      API.generatePost(id, lang, genKey).then(function () {
        busy = false; genKey = API.newKey(); PF.haptic.success(); UI.toast(T('Đã tạo bài {lang}', { lang: langName() }));
        handle.reload();
      }, function (e) {
        busy = false; PF.haptic.error();
        if (e.status === 401) { handle.reload(); return; }
        genErr = e; text = ''; handle.reload();
      });
    }
    function regenerate() {
      if (busy) return;
      function send(confirmed) {
        busy = true; App.refreshChrome();
        API.regeneratePost(id, confirmed).then(function (r) {
          var issues = (r.skipped || []).concat(r.failed || []);
          busy = false; regenNotice = issues.map(function (item) { return item.error_vi; }).filter(Boolean).join('\n'); regenNoticeAction = false; PF.haptic.success(); handle.reload();
        }, function (e) {
          busy = false; PF.haptic.error();
          if (e.status === 409) {
            PF.confirm(SV((e.data && e.data.error_vi) || T('Bài đăng đã được sửa tay. Tạo lại?')), function (yes) { if (yes) send(true); });
          } else { regenNotice = UI.errorText(e); handle.reload(); }
        });
      }
      send(false);
    }
    function useAsDescription() {
      if (busy) return;
      busy = true; PF.haptic.tap(); App.refreshChrome();   /* cờ đặt trước khi tải xem trước: chặn bấm đúp mở hai hộp hỏi */
      API.previewPostDescription(id).then(function (r) {
        var preview = Array.from(r.description || '').slice(0, 200).join('');   /* chi de hien thi; ban xem truoc cua may chu moi la chuan */
        PF.confirm(T('Thay toàn bộ mô tả căn hiện tại bằng nội dung sau?') + '\n\n' + preview, function (yes) {
          if (!yes) { busy = false; App.refreshChrome(); return; }
          API.usePostAsDescription(id).then(function (res) {
            var sync = res.post_sync || {};
            busy = false; regenNotice = sync.notice_vi || ''; regenNoticeAction = (sync.kept || []).length > 0; PF.haptic.success(); UI.toast(T('Đã thay mô tả căn')); handle.reload();
          }, function (e) { busy = false; PF.haptic.error(); UI.toast(UI.errorText(e)); handle.reload(); });
        });
      }, function (e) { busy = false; App.refreshChrome(); PF.haptic.error(); UI.toast(UI.errorText(e)); });
    }
    body.addEventListener('click', function (e) {
      if (e.target.closest('[data-regen]')) regenerate();
      if (e.target.closest('[data-use-desc]')) useAsDescription();
      if (e.target.closest('[data-edit-post]')) editPost();
    });
    /* Sua bai: PUT /api/post/<id> { lang, text }. Bai trong / ngon ngu tra phi bi tu choi: hien loi cua may chu trong to. */
    function editPost() {
      PF.haptic.tap();
      UI.sheet(T('Sửa bài {lang}', { lang: langName() }), function (box, sh) {
        box.innerHTML = '<label class="v3-post-fld" for="v3-post-text"><span>' + esc(T('Nội dung bài')) + '</span><textarea id="v3-post-text" class="v3-post-ta" rows="10"></textarea></label>' +
          '<p class="v3-post-err" role="alert" data-err hidden></p><div class="v3-post-act"><button type="button" class="tn-btn tn-btn--soft" data-cancel>' + esc(T('Hủy')) + '</button><button type="button" class="tn-btn" data-ok>' + esc(T('Lưu bài')) + '</button></div>';
        var ta = box.querySelector('#v3-post-text'), err = box.querySelector('[data-err]'), ok = box.querySelector('[data-ok]');
        ta.value = text;
        box.querySelector('[data-cancel]').addEventListener('click', sh.close);
        ok.addEventListener('click', function () {
          ok.disabled = true; err.hidden = true; PF.haptic.tap();
          API.savePost(id, lang, ta.value).then(function (r) {
            PF.haptic.success(); regenNotice = r.notice_vi || ''; regenNoticeAction = (r.kept || []).length > 0; sh.close(); UI.toast(T('Đã lưu bài')); handle.reload();
          }, function (e) {
            ok.disabled = false; PF.haptic.error();
            err.textContent = UI.errorText(e); err.hidden = false;
          });
        });
      });
    }
    return {
      buttons: function () {
        if (!loadedPost) return {};
        if (!text) return { main: { text: T('Tạo bài đăng'), onClick: generate, disabled: busy, loading: busy } };
        /* Mau T6 (bo mau duyet 23/11): nut day = Sao chep bai dang + Chia se; Sua bai nam o dau khung Xem truoc. */
        return { main: { text: T('Sao chép bài đăng'), onClick: function () { copyOut(text, T('Đã sao chép')); } }, secondary: { text: shareWaiting && shareProgress ? T('Đang tải ảnh {got}/{n}…', { got: shareProgress.got, n: shareProgress.total }) : T('Chia sẻ'), onClick: share, loading: shareWaiting } };
      }
    };
  });

  /* =====================================================================================================
   * /send/review
   * ===================================================================================================== */
  var NATIVE = { vi: 'Tiếng Việt', en: 'English', ko: '한국어', zh: '中文', ru: 'Русский' };
  App.route('/send/review', function () { return T('Xem lại'); }, function (ctx) {
    var q = ctx.query || {}, ids = String(q.ids || '').split(',').filter(Boolean), cid = q.client || '';
    var clientName = '', lang = null, template = 'greet', busy = false, token = null, message = '', edited = false, loaded = false, key = API.newKey(), handle = null;
    if (!ids.length) {
      ctx.el.innerHTML = shell(T('Xem lại'), 'v3-send-review', UI.emptyState('building', T('Chưa chọn căn nào'), T('Chọn căn trước khi gửi cho khách.'),
        '<a class="tn-btn tn-btn--soft" href="' + U3.href('/listings') + '" data-go="/listings">' + esc(T('Mở danh sách căn')) + '</a>'));
      return { buttons: function () { return {}; } };
    }
    ctx.el.innerHTML = shell(T('Xem lại trước khi gửi'), 'v3-send-review', '<div data-review-body></div>', TN('{n} căn cho 1 khách', ids.length));
    var body = ctx.el.querySelector('[data-review-body]');
    var skeleton = UI.skWrap('<div class="v3-snd-list">' + UI.sb('70%', 16) + UI.sb('55%', 16, 'margin-top:10px') + '</div>' + UI.sb('45%', 32, 'margin:14px 0;border-radius:16px') + UI.sb('100%', 160, 'border-radius:14px'));

    function render(d) {
      loaded = true;
      lang = d.lang || lang || 'vi';
      message = d.text || '';
      var textLimit = Number(d.text_limit) || 1000, rows = {}, cl = d.client || null;
      clientName = cl && cl.name ? String(cl.name) : '';
      (d.listings || []).forEach(function (row) { rows[String(row.id)] = row; });
      var toHtml = cl ? UI.sec(T('Gửi cho')) + '<div class="v3-snd-to" data-client-card><span class="v3-snd-av" aria-hidden="true">' + esc(Array.from(clientName)[0] || '?') + '</span><span class="v3-snd-tt"><b>' + esc(clientName || T('Khách')) + '</b>' + (cl.summary ? '<span>' + esc(SV(reqT(cl.summary))) + '</span>' : '') + '</span></div>' : '';
      return toHtml + UI.sec(TN('{n} căn sẽ gửi', ids.length)) + '<div class="v3-snd-list">' + ids.map(function (rid) {
        var row = rows[String(rid)] || {}, price = row.price ? UI.fmtPrice(row.price) : '', age = row.age_days, stale = Number(age) >= 14;
        return '<div class="v3-snd-it" data-review="' + esc(rid) + '"><span class="v3-snd-ic">' + (row.photo ? '<img class="v3-snd-img" src="' + esc(row.photo) + '" alt="" loading="lazy">' : I.building(20)) + '</span><span class="v3-snd-nm">' + esc(row.title || rid) + '</span>' +
          (price || typeof age === 'number' ? '<span class="v3-snd-pr">' + (price ? '<b class="v3-num">' + esc(price) + '</b>' : '') + (typeof age === 'number' ? '<small' + (stale ? ' class="is-old"' : '') + '>' + (age > 0 ? T('{n} ngày', { n: age }) : TK('Hôm nay', 'hôm nay')) + '</small>' : '') + '</span>' : '') +
          (ids.length > 1 ? '<button type="button" class="v3-snd-rm" data-remove="' + esc(rid) + '">' + esc(T('Bỏ')) + '</button>' : '') + '</div>';
      }).join('') + '</div>' +
        ids.map(function (rid) { var r = rows[String(rid)] || {}; return U3.softreqBlock(rid, r.title || '', (d.softreq || {})[String(rid)]); }).join('') +
        UI.sec(T('Mẫu tin')) + '<div class="v3-snd-chips">' + (d.templates || []).map(function (x) {
          return '<button type="button" class="tn-chip' + (x.key === template ? ' is-on' : '') + '" data-template="' + esc(x.key) + '" aria-pressed="' + (x.key === template ? 'true' : 'false') + '">' + esc(T(x.label)) + '</button>';
        }).join('') + '</div>' +
        UI.sec(T('Ngôn ngữ')) + '<div class="v3-snd-chips">' + Object.keys(NATIVE).map(function (x) {
          return '<button type="button" class="tn-chip' + (x === lang ? ' is-on' : '') + '" data-lang="' + x + '" aria-pressed="' + (x === lang ? 'true' : 'false') + '">' + esc(NATIVE[x]) + '</button>';
        }).join('') + '</div>' +
        '<section class="v3-snd-msg"><div class="v3-post-ph"><span>' + esc(T('Lời nhắn')) + '</span><span class="v3-snd-acts"><button type="button" class="v3-snd-edit" data-copy>' + esc(T('Sao chép')) + '</button><button type="button" class="v3-snd-edit" data-edit-msg>' + I.pencil(14) + esc(T('Sửa')) + '</button></span></div>' +
        '<label class="v3-snd-fld" for="v3-review-message"><span class="sr-only">' + esc(T('Nội dung')) + '</span><textarea id="v3-review-message" class="v3-snd-ta" data-message maxlength="' + textLimit + '" rows="5">' + esc(message) + '</textarea></label>' +
        '<p class="v3-snd-cnt" data-counter>' + Array.from(message).length + '/' + textLimit + '</p></section>' +
        (d.reminder ? '<p class="v3-xb-note v3-snd-note">' + I.alert(18) + '<span>' + esc(SV(d.reminder)) + '</span></p>' : '') +
        '<p class="v3-post-fn">' + I.lock(16) + '<span>' + UI.addressText('Khách của __ADDRESS__ có thể xem ngay tên, số điện thoại và Zalo của __ADDRESS__. Khách đến qua TrueNest chỉ xem được số điện thoại sau khi xác nhận giờ xem.') + '</span></p>' +
        '<p class="v3-snd-res" data-result role="status"></p>';
    }
    function load() { var p = { listing_ids: ids, lang: lang, template: template }; if (cid) p.client_id = cid; return API.sendPreview(p); }
    function reload() { return handle.reloadQuietly().catch(function () {}); }
    function change(fn) {
      if (!edited) { fn(); return; }
      PF.confirm(T('Bỏ nội dung đã sửa?'), function (ok) { if (ok) { edited = false; fn(); } });
    }
    function submit(copy) {
      if (busy) return;
      busy = true; App.refreshChrome();
      /* RANUT 08/12: không bao giờ im lặng -- lời gọi Telegram có lúc mất vài giây, nói rõ đang làm gì. */
      var status = body.querySelector('[data-result]');
      function say(t) { if (status) status.textContent = t; }
      if (!copy) say(T('Đang chuẩn bị tin để gửi…'));
      var edit = body.querySelector('textarea[data-message]'); if (edit) message = edit.value;
      var p = { listing_ids: ids, lang: lang, template: template, text: message }; if (cid) p.client_id = cid;
      if (token) p.session_token = token;
      var prepared = !copy && PF.canSharePrepared && PF.canSharePrepared();
      var call = prepared ? API.prepareShare(p, key) : API.createShare(p, key);
      /* COPYLINK2 07/12: không có hộp chọn chat thì chép link; lệnh chép mở ngay lúc chạm (iOS từ chối chép trong .then của API). */
      var copied = !copy && !prepared && !PF.canShareText() ? PF.copyLater(call.then(function (r) { return r.url || r.message || message; })) : null;
      if (copied) copied.catch(function () { /* lỗi API báo qua failed */ });
      function sent(r, did) {
        busy = false; key = API.newKey();
        var result = body.querySelector('[data-result]');
        if (result) result.textContent = did === 'copy' ? T('Đã sao chép tin nhắn') : TN('Đã gửi {n} căn cho {name}', ids.length, { name: r.client_name || TK('khách', 'khách|the') });
        PF.haptic.success(); App.refreshChrome();
        /* AVAIL L3: máy chủ đã bỏ căn đã thuê -> báo A10 và vẽ lại màn với các căn còn lại. */
        if (r.avail_text) { UI.toast(r.avail_text); edited = false; reload(); }
      }
      function failed(e) {
        busy = false; say(''); App.refreshChrome();
        if (e && e.code === 'avail_cancelled') return;
        if (e && e.code === 'all_rented') { PF.haptic.error(); UI.toast(UI.errorText(e)); App.go('/listings'); return; }
        var dropped = e && e.data && e.data.listing_ids;
        if (Array.isArray(dropped) && dropped.length) { ids = ids.filter(function (x) { return dropped.indexOf(x) < 0; }); if (ids.length) reload(); else App.go('/listings'); }
        if (UI.isTier(e)) { tierSheet(e); return; }
        PF.haptic.error(); UI.toast(UI.errorText(e));
      }
      function done(r) {
        token = r.token || token; message = r.message || message; say('');
        var removed = r.avail_removed || [];
        if (removed.length) ids = ids.filter(function (x) { return removed.indexOf(x) < 0; });
        if (prepared && r.id && PF.sharePrepared(r.id, function (ok) {
          if (!ok) { busy = false; key = API.newKey(); UI.toast(T('Chưa gửi')); App.refreshChrome(); return; }
          API.confirmPreparedShare(r.token, API.newKey()).then(function (confirmed) { sent({ client_name: confirmed.client_name || r.client_name, avail_text: r.avail_text }, 'send'); }, failed);
        })) {
          UI.toast(r.avail_text || T('Chọn cuộc trò chuyện để gửi'));
          return;
        }
        busy = false; key = API.newKey();
        if (copy) PF.copyText(message);
        else if (copied) {
          /* MGFIX 14/12: ngoài Telegram lệnh chép có thể treo (tab không có tiêu điểm, khung nhúng không có quyền clipboard): sau 3 giây hiện hộp chép tay, không im lặng. */
          var shown = false, link = r.url || r.message || message;
          var manual = function () { if (shown) return; shown = true; U3.copySheet(T('Link của căn'), link); };
          var wait = setTimeout(manual, 3000);
          copied.then(function (c) { clearTimeout(wait); if (shown) return; shown = true; if (c.ok) UI.toast(T('Đã sao chép liên kết')); else U3.copySheet(T('Link của căn'), c.text); }, function () { clearTimeout(wait); manual(); });
        }
        else PF.openTelegramShare(r.url || '', message);
        if (r.notice) UI.toast(SV(r.notice));
        sent(r, copy ? 'copy' : 'send');
      }
      call.then(done, function (e) {
        if (prepared && !(e && (e.code === 'avail_cancelled' || e.code === 'all_rented'))) API.createShare(p, key).then(done, failed); else failed(e);
      });
    }
    U3.bindSoftreq(body);   // SOFTREQ: câu trả lời lưu ngay, không chặn nút gửi
    body.addEventListener('click', function (e) {
      if (e.target.closest('[data-copy]')) { var tc = body.querySelector('textarea[data-message]'); copyOut(tc ? tc.value : message, T('Đã sao chép tin nhắn')); return; }
      if (e.target.closest('[data-edit-msg]')) { var ta0 = body.querySelector('textarea[data-message]'); if (ta0) ta0.focus(); return; }
      var rem = e.target.closest('[data-remove]');
      if (rem) { if (ids.length > 1) { ids = ids.filter(function (x) { return x !== rem.getAttribute('data-remove'); }); reload(); } return; }
      var lg = e.target.closest('[data-lang]');
      if (lg) { var l = lg.getAttribute('data-lang'); PF.haptic.select(); change(function () { lang = l; reload(); }); return; }
      var tp = e.target.closest('[data-template]');
      if (tp) { var t = tp.getAttribute('data-template'); PF.haptic.select(); change(function () { template = t; reload(); }); }
    });
    body.addEventListener('input', function (e) {
      var ta = e.target; if (!ta || !ta.closest || !ta.closest('[data-message]')) return;
      edited = true; message = ta.value;
      var c = body.querySelector('[data-counter]'); if (c) c.textContent = Array.from(message).length + '/' + (ta.maxLength > 0 ? ta.maxLength : 1000);
      if (ta.style) { ta.style.height = 'auto'; ta.style.height = Math.max(160, ta.scrollHeight) + 'px'; }
    });
    handle = UI.load(body, load, render, { what: 'tin nhắn', skeleton: skeleton, errorHtml: U3.loadError('tin nhắn'), onData: function () { App.refreshChrome(); }, onError: function () { loaded = false; App.refreshChrome(); } });
    return {
      buttons: function () {
        if (!loaded) return {};
        return { main: { text: clientName ? T('Gửi cho {name}', { name: clientName }) : T('Gửi cho khách'), disabled: busy || !ids.length, loading: busy, onClick: function () { submit(false); } },
          secondary: { text: T('Quay lại chọn'), disabled: busy, onClick: function () { App.back(); } } };
      }
    };
  });
})();
