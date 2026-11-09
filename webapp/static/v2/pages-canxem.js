(function (root) {
  'use strict';
  /* CANXEM 08/11: "Cần xem" - the posts, photos and duplicate questions the bot is holding for the broker.
     Data and every action come from /api/canxem (review_queue.py, the same functions the bot buttons call).
     Colours via tokens only; irreversible actions ask again through PF.confirm. */
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var esc = UI.esc;
  var KIND = {
    hold: { icon: 'clipboard', name: 'Bài chờ ảnh' },
    photohold: { icon: 'camera', name: 'Ảnh chờ chữ' },
    stray: { icon: 'image', name: 'Ảnh lạc' },
    dup: { icon: 'refresh', name: 'Tin trùng' },
    draft: { icon: 'building', name: 'Căn nháp' }
  };
  var ERR = {
    gone: 'Mục này đã được xử lý hoặc hết hạn rồi ạ.',
    not_found: 'Mục này không còn nữa ạ.',
    rate_limited: '__ADDRESS__ đăng nhanh quá, đợi một lát rồi thử lại nhé.',
    empty_text: 'Dán chữ mô tả trước đã ạ.',
    not_rental: 'Đoạn chữ này chưa giống tin cho thuê ạ.',
    bad_target: 'Chọn căn hoặc bài để ghép trước ạ.'
  };

  function ageText(ts) {
    var sec = Math.max(0, Date.now() / 1000 - Number(ts || 0)), min = Math.floor(sec / 60);
    if (min < 1) return 'vừa xong';
    if (min < 60) return min + ' phút trước';
    if (min < 1440) return Math.floor(min / 60) + ' giờ trước';
    return Math.floor(min / 1440) + ' ngày trước';
  }
  function leftText(item) {
    if (item.expires_at == null) return 'giữ đến khi xử lý';
    var sec = Number(item.expires_at) - Date.now() / 1000;
    if (sec <= 0) return 'sắp hết hạn';
    if (sec < 86400) return 'còn ' + Math.max(1, Math.ceil(sec / 3600)) + ' giờ';
    return 'còn ' + Math.ceil(sec / 86400) + ' ngày';
  }
  function errText(e) {
    var code = e && e.body && e.body.error || e && e.code || '';
    var vi = e && e.body && e.body.error_vi || e && e.error_vi || '';
    return UI.addressText(vi || ERR[code] || 'Chưa làm được, thử lại giúp em nhé.');
  }
  var VALUE = {
    furnishing: { full: 'Đầy đủ', basic: 'Cơ bản', none: 'Không nội thất' },
    pet_policy: { allowed: 'Cho nuôi', not_allowed: 'Không nuôi', negotiable: 'Thương lượng' },
    property_type: { apartment: 'Căn hộ', house: 'Nhà nguyên căn', studio: 'Studio', villa: 'Villa', room: 'Phòng' }
  };
  function fmtValue(key, value) {
    if (value == null || value === '') return '-';
    if (key === 'price_vnd') return UI.fmtPrice(value) || String(value);
    return (VALUE[key] && VALUE[key][value]) || String(value);
  }
  function itemPath(item) { return '/canxem/' + encodeURIComponent(item.kind) + '/' + encodeURIComponent(item.id); }

  /* CXTHUMB 08/11: real photo thumbnails (signed temporary URLs from the server); a photo that fails to load
     falls back to the kind icon tile. One capture listener per screen catches every <img> error. */
  function iconTile(kind) {
    var meta = KIND[kind] || KIND.draft;
    return '<span class="tn-th tn-th--none cx-th" aria-hidden="true">' + UI.ICON[meta.icon](26) + '</span>';
  }
  function watchImages(el) {
    el.addEventListener('error', function (ev) {
      var img = ev.target;
      if (!img || img.tagName !== 'IMG' || !img.classList.contains('cx-img')) return;
      var box = img.parentNode;
      if (img.classList.contains('cx-gimg')) {
        var grid = box.parentNode, card = grid && grid.parentNode;
        box.parentNode.removeChild(box);
        if (grid && !grid.children.length && card && card.parentNode) card.parentNode.removeChild(card);
        return;
      }
      var row = img.closest('[data-cx-row]');
      var holder = document.createElement('span');
      holder.innerHTML = iconTile(row ? row.getAttribute('data-kind') : 'draft');
      var badge = box.querySelector('.cx-tbadge');
      if (badge) box.removeChild(badge);
      box.replaceChild(holder.firstChild, img);
    }, true);
  }
  function photoGrid(d, title) {
    var list = d.thumbs || [];
    if (!list.length) return '';
    return '<div class="tn-card cx-card" data-cx-photos><h3>' + esc(title + ' · ' + list.length) + '</h3><div class="cx-grid">' +
      list.map(function (url) {
        return '<span class="cx-gcell"><img class="cx-img cx-gimg" src="' + esc(url) + '" alt="" loading="lazy"></span>';
      }).join('') + '</div></div>';
  }

  /* ---------------------------------------------------------------- list */
  function listRow(item) {
    var meta = KIND[item.kind === 'draft' && item.old_id ? 'dup' : item.kind] || KIND.draft;
    var late = item.expiring_soon;
    var thumb = item.thumb
      ? '<span class="cx-thw"><img class="tn-th cx-img" src="' + esc(item.thumb) + '" alt="" loading="lazy"><i class="cx-tbadge" aria-hidden="true">' + UI.ICON[meta.icon](13) + '</i></span>'
      : iconTile(item.kind);
    var photos = item.photo_count ? UI.ICON.camera(14) + item.photo_count : '';
    return '<a class="tn-cr cx-row" data-cx-row data-kind="' + esc(item.kind) + '" href="/v2' + itemPath(item) + '" data-go="' + esc(itemPath(item)) + '">' + thumb +
      '<span class="tn-cr__b"><span class="tn-ln tn-ln1"><span>' + esc(item.title) + '</span><span class="cx-age' + (late ? ' is-late' : '') + '">' + esc(ageText(item.received_at)) + '</span></span>' +
      '<span class="tn-ln tn-ln2"><span>' + esc(meta.name + (item.sub ? ' · ' + item.sub : '')) + '</span></span>' +
      '<span class="tn-ln tn-ln3"><span>' + (photos ? '<span class="tn-sp">' + photos + '</span>' : '') + '</span>' +
      '<span class="' + (late ? 'tn-lack' : '') + '">' + (late ? UI.ICON.alert(14) : '') + esc(leftText(item)) + '</span></span></span></a>';
  }

  App.route('/canxem', 'Cần xem', function (ctx) {
    watchImages(ctx.el);
    ctx.el.innerHTML = '<main class="cx-page" data-canxem-list><div data-cx-body></div></main>';
    var body = ctx.el.querySelector('[data-cx-body]');
    UI.load(body, function () { return API.canxem(); }, function (data) {
      var items = data && data.items || [];
      if (!items.length) return '';
      return '<p class="tn-hint cx-sum">' + items.length + ' mục bot đang giữ, mới nhất trên cùng</p>' +
        '<div class="tn-grp" style="--sep:90px">' + items.map(listRow).join('') + '</div>';
    }, {
      what: 'danh sách Cần xem',
      /* Same shape as listRow: hint line, then 64px-thumb rows with three lines (Khanh 08/11). */
      skeleton: UI.skWrap('<div class="tn-hint cx-sum" style="margin:1em 0">' + UI.sb('55%', 12, 'margin:3px 0') + '</div><div class="tn-grp" style="--sep:90px">' +
        [0, 1, 2, 3].map(function () { return '<div class="tn-cr cx-row tn-cr--sk"><div class="tn-th tn-skb"></div><span class="tn-cr__b">' + UI.sb('62%', 16) + UI.sb('48%', 12) + UI.sb('80%', 12) + '</span></div>'; }).join('') + '</div>'),
      empty: UI.emptyState('clipboard', 'Không có gì cần xem', UI.addressText('Bot không đang giữ bài, ảnh hay câu hỏi nào của __ADDRESS__.'))
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- detail */
  function fieldRows(fields, labels) {
    var keys = Object.keys(fields || {});
    if (!keys.length) return '';
    return '<div class="tn-rows cx-kv">' + keys.map(function (key) {
      return UI.row({ label: (labels || {})[key] || key, val: fmtValue(key, fields[key]), plain: true });
    }).join('') + '</div>';
  }
  function compare(item) {
    var labels = item.labels || {};
    var oldFields = item.old && item.old.fields || {}, newFields = item.new && item.new.fields || {};
    var keys = Object.keys(newFields).concat(Object.keys(oldFields).filter(function (k) { return !(k in newFields); }));
    var head = '<div class="cx-cmp" data-cx-compare><div class="cx-cmp__h"></div><div class="cx-cmp__h">Tin mới</div><div class="cx-cmp__h">Tin cũ</div>';
    return head + keys.map(function (k) {
      var diff = String(newFields[k] == null ? '' : newFields[k]) !== String(oldFields[k] == null ? '' : oldFields[k]);
      return '<div class="cx-cmp__k">' + esc(labels[k] || k) + '</div><div' + (diff ? ' class="is-diff"' : '') + '>' + esc(fmtValue(k, newFields[k])) +
        '</div><div' + (diff ? ' class="is-diff"' : '') + '>' + esc(fmtValue(k, oldFields[k])) + '</div>';
    }).join('') + '</div>';
  }

  App.route('/canxem/:kind/:id', 'Chi tiết', function (ctx) {
    var kind = ctx.params.kind, id = ctx.params.id;
    var data = null, picked = '', busy = false, text = '', alive = true;
    watchImages(ctx.el);
    ctx.el.innerHTML = '<main class="cx-page" data-canxem-detail data-kind="' + esc(kind) + '"><div data-cx-body></div></main>';
    var body = ctx.el.querySelector('[data-cx-body]');
    var loader;

    function done(message) {
      busy = false; PF.haptic.success && PF.haptic.success();
      if (message) UI.toast(message);
      App.back();
    }
    function fail(e) {
      busy = false; App.refreshChrome();
      if (e && e.status === 401) { UI.toast('Phiên đã hết, mở lại app giúp em nhé.'); return; }
      if (e && (e.status === 404 || e.status === 409)) { UI.toast(errText(e)); App.back(); return; }
      UI.toast(errText(e));
    }
    function run(action, payload, message, then) {
      if (busy) return;
      busy = true; App.refreshChrome();
      API.canxemAct(kind, id, action, payload || {}).then(function (res) {
        if (!alive) return;
        if (then) { busy = false; then(res); return; }
        done(message);
      }, fail);
    }
    function ask(message, action, payload, doneMessage, then) {
      PF.confirm(message, function (ok) { if (ok) run(action, payload, doneMessage, then); });
    }
    function openListing(res) {
      busy = false;
      if (res && res.open) App.replace(res.open); else App.back();
    }

    function view(d) {
      data = d;
      var meta = KIND[kind] || KIND.draft, late = d.expiring_soon;
      var pills = '<div class="cx-pills">' + UI.pill(meta.name, 'open') + (d.expires_at != null ? UI.pill(leftText(d), late ? 'urgent' : 'soon') : '') + '</div>';
      var inner = '';
      if (kind === 'hold') {
        inner = '<div class="tn-card cx-card"><h3>Bài đã dán</h3><p class="cx-quote">' + esc(d.raw_text || '') + '</p></div>' +
          photoGrid(d, 'Ảnh đang giữ') + fieldRows(d.fields, d.labels) +
          '<p class="tn-hint cx-sum">' + (d.photo_count ? d.photo_count + ' ảnh đang chờ cùng bài này.' : 'Chưa có ảnh. Gửi ảnh vào bot để ghép thành căn.') + '</p>';
      } else if (kind === 'photohold') {
        inner = '<p class="cx-ask">' + esc(d.photo_count + ' ảnh đang chờ chữ mô tả') + '</p>' + photoGrid(d, 'Ảnh đang giữ') +
          '<div class="tn-card cx-card"><textarea class="cx-text" data-cx-text maxlength="4000" placeholder="Dán chữ mô tả căn vào đây">' + esc(text) + '</textarea></div>';
      } else if (kind === 'stray') {
        var cands = d.candidates || [];
        inner = '<p class="cx-ask">' + esc(d.title) + '</p><p class="tn-hint cx-sum">' + esc(d.photo_count + ' ảnh bot chưa biết cho căn nào.') + '</p>' + photoGrid(d, 'Ảnh đang giữ') +
          (cands.length ? '<div class="tn-rows" data-cx-cands>' + cands.map(function (c) {
            var key = c.kind + ':' + c.id, on = picked === key;
            return '<button type="button" class="tn-row cx-cand' + (on ? ' is-on' : '') + '" data-cand="' + esc(key) + '" role="radio" aria-checked="' + on + '">' +
              '<span class="tn-row__lb">' + esc(c.label || 'Căn') + '<span class="tn-row__sub">' + (c.kind === 'hold' ? 'Bài đang chờ ảnh' : 'Căn trong kho') + '</span></span>' +
              '<span class="cx-radio' + (on ? ' is-on' : '') + '" aria-hidden="true">' + UI.ICON.check(14) + '</span></button>';
          }).join('') + '</div>' : '<p class="tn-hint cx-sum">Chưa có căn hay bài nào để ghép. Chọn Tạo tin mới để giữ ảnh chờ chữ.</p>');
      } else if (kind === 'dup') {
        var oldId = d.old && d.old.id, oldKind = d.old && d.old.kind;
        inner = '<p class="cx-ask">Tin này giống một tin đã có</p>' + photoGrid(d, 'Ảnh tin mới') + compare(d) +
          (oldId && oldKind === 'listing' ? '<a class="cx-link" href="/v2/listings/' + esc(oldId) + '" data-go="/listings/' + esc(oldId) + '">Xem tin cũ ›</a>' : '');
      } else if (d.old) {
        var oldDraft = d.old.status === 'draft' || d.old.status === 'pending_info';
        inner = '<p class="cx-ask">' + (oldDraft ? 'Căn nháp này giống một nháp khác' : 'Căn nháp này giống một căn đã có') + '</p>' +
          photoGrid(d, 'Ảnh căn nháp') + compare(d) +
          (oldDraft ? '' : '<a class="cx-link" href="/v2/listings/' + esc(d.old.id) + '" data-go="/listings/' + esc(d.old.id) + '">Xem căn cũ ›</a>');
      } else {
        var miss = d.missing || [];
        inner = '<div class="tn-card cx-card"><h3>' + esc(d.title) + '</h3><p>' + (miss.length ? 'Còn thiếu ' + miss.length + ' mục trước khi lưu.' : 'Đủ thông tin, mở form để xác nhận.') + '</p></div>' + photoGrid(d, 'Ảnh của căn') +
          (miss.length ? '<div class="tn-rows">' + miss.map(function (m) { return UI.row({ icon: 'alert', label: m.label || m.field, plain: false }); }).join('') + '</div>' : '');
      }
      return '<div class="cx-detail">' + pills + inner + '</div>';
    }
    function bind() {
      Array.prototype.forEach.call(body.querySelectorAll('[data-cand]'), function (b) {
        b.addEventListener('click', function () { picked = b.getAttribute('data-cand'); PF.haptic.select(); body.innerHTML = view(data); bind(); App.refreshChrome(); });
      });
      var box = body.querySelector('[data-cx-text]');
      if (box) box.addEventListener('input', function () { text = box.value; App.refreshChrome(); });
    }

    var loaded = false;
    /* Back from the form after the item was settled: it is gone (404/409). That is not an error, go back quietly. */
    function loadItem() {
      return API.canxemItem(kind, id).then(function (d) { loaded = true; return d; }, function (e) {
        if (loaded && alive && e && (e.status === 404 || e.status === 409)) { App.back(); return new Promise(function () {}); }
        throw e;
      });
    }
    loader = UI.load(body, loadItem, function (d) { var html = view(d); return html; }, {
      what: 'mục này', notFound: 'Mục này đã được xử lý hoặc hết hạn rồi ạ.',
      onData: function () { bind(); App.refreshChrome(); }
    });

    function buttons() {
      if (!data) return {};
      if (kind === 'draft' && data.old) {
        var intoDraft = data.old.status === 'draft' || data.old.status === 'pending_info';
        return {
          secondary: { text: intoDraft ? 'Giữ riêng' : 'Giữ làm căn mới', loading: busy,
            onClick: function () { run('keep', {}, '', openListing); } },
          main: { text: intoDraft ? 'Gộp vào nháp kia' : 'Cập nhật căn cũ', loading: busy,
            onClick: function () {
              run('update', { old_id: data.old.id }, '', function (res) {
                if (res && res.conflicts) UI.toast('Có ' + res.conflicts + ' mục khác nhau, em để ' + UI.address() + ' chọn Đổi hay Giữ.');
                openListing(res);
              });
            } }
        };
      }
      if (kind === 'draft') return {
        secondary: { text: 'Xoá nháp', destructive: true, loading: busy, onClick: function () { ask('Xoá căn nháp này? Không hoàn tác được.', 'delete', {}, 'Đã xoá nháp ạ.'); } },
        main: { text: 'Mở form xác nhận', loading: busy, onClick: function () { App.replace(data.form || ('/listings/' + id + '/edit')); } }
      };
      if (kind === 'hold') return {
        secondary: { text: 'Huỷ bài này', destructive: true, loading: busy, onClick: function () { ask('Huỷ bài này? Bot sẽ bỏ bài đang giữ.', 'cancel', {}, 'Đã huỷ bài ạ.'); } },
        main: { text: 'Ghép thành căn', loading: busy, disabled: !(data.photo_count > 0),
          onClick: function () { run('merge', {}, '', openListing); } }
      };
      if (kind === 'photohold') return {
        secondary: { text: 'Huỷ ảnh', destructive: true, loading: busy, onClick: function () { ask('Huỷ các ảnh đang chờ? Không hoàn tác được.', 'cancel', {}, 'Đã huỷ ảnh ạ.'); } },
        main: { text: 'Dán chữ mô tả', loading: busy, disabled: !String(text).trim(),
          onClick: function () { run('text', { text: text }, '', openListing); } }
      };
      if (kind === 'stray') {
        var has = (data.candidates || []).length > 0;
        var make = { text: 'Tạo tin mới', loading: busy, onClick: function () { ask('Giữ ảnh này làm tin mới, chờ chữ mô tả?', 'new', {}, '', function (res) { busy = false; if (res && res.open) App.replace(res.open); else App.back(); }); } };
        if (!has) return { main: make };
        return {
          secondary: { text: make.text, loading: busy, onClick: make.onClick },
          main: { text: 'Ghép vào căn đã chọn', loading: busy, disabled: !picked,
            onClick: function () { var p = picked.split(':'); run('attach', { target_kind: p[0], target_id: p.slice(1).join(':') }, '', openListing); } }
        };
      }
      return {
        secondary: { text: 'Vẫn tạo tin mới', loading: busy, onClick: function () { ask('Giữ tin này làm tin mới, không gộp vào tin cũ?', 'new', {}, '', openListing); } },
        main: { text: 'Cập nhật căn cũ', loading: busy, onClick: function () { run('update', { old_id: data.old && data.old.id }, '', openListing); } }
      };
    }
    return { buttons: buttons, destroy: function () { alive = false; } };
  });
})(window);
