/* TrueNest v2 - router theo đường dẫn (/v2/...) với ngăn xếp trang.
 * - Mỗi trang là một <section> nằm trong ngăn xếp; đi tiếp thì ẩn trang dưới (giữ nguyên DOM, bộ lọc, vị trí cuộn),
 *   quay lại thì bỏ trang trên cùng và hiện lại trang dưới đúng như lúc rời đi.
 * - BackButton của Telegram (qua platform.js) luôn quay về trang vừa đứng; ẩn ở trang chính.
 * - Mở thẳng /v2/listings/<id>: ngăn xếp chỉ có 1 trang nhưng Back vẫn hiện và đưa về trang chính.
 * - Không đọc đối tượng nền tảng hay địa chỉ trang: mọi thứ đi qua TrueNestPlatform.
 *
 * Giao thức trang: App.route(mẫu, tiêu_đề, (ctx) => page). ctx có setTitle()
 * để trang chi tiết cập nhật tên khi dữ liệu về.
 * Hàm tạo trang tự vẽ vào ctx.el và trả về { buttons?(): {main?, secondary?}, onShow?(), onHide? } (đều tuỳ chọn).
 */
(function (root) {
  'use strict';
  var doc = root.document, PF = root.TrueNestPlatform;
  var routes = [], stack = [], host = null, swipePreview = null, swapNow = false;
  var RENTER_PAGES = ['/me', '/offers/', '/schedule/', '/booked/', '/contacts/', '/request/', '/debrief/', '/kept/', '/kho/', '/history/', '/deal/'];
  function isRenterPath(path) { return RENTER_PAGES.some(function (prefix) { return path === prefix || path.indexOf(prefix) === 0; }); }
  function isHubPath(path) { return path === '/' || path === '/me'; }

  function compile(pattern) {
    var keys = [];
    var re = new RegExp('^' + pattern.replace(/:([a-z]+)/g, function (_, k) { keys.push(k); return '([^/]+)'; }) + '$');
    return { re: re, keys: keys };
  }
  function match(path) {
    for (var i = 0; i < routes.length; i++) {
      var m = routes[i].c.re.exec(path);
      if (m) {
        var params = {};
        routes[i].c.keys.forEach(function (k, j) { try { params[k] = decodeURIComponent(m[j + 1]); } catch (e) { params[k] = m[j + 1]; } });
        return { route: routes[i], params: params };
      }
    }
    return null;
  }

  function top() { return stack[stack.length - 1]; }

  function isRootEntry(entry) { return !!(entry && entry.route && entry.route.c && entry.route.c.keys.length === 0); }
  function hasKeys(entry) { return !!(entry && entry.route && entry.route.c && entry.route.c.keys.length > 0); }
  function rootBelow(entry) {
    var found = null;
    /* WIDE-REFRESH 08/12: dòng của danh sách trỏ sang route ngoài tiền tố (Lịch xem › Chờ chốt: yêu cầu khách thuê mở
       /pick/:id) vẫn là chi tiết của danh sách đã mở nó; trước đây danh sách trái biến mất, /pick chiếm cả khung. */
    if (entry.listParent && entry.listParent !== entry && stack.indexOf(entry.listParent) >= 0) return entry.listParent;
    if (isAdminPath(entry.path)) {
      var aroot = adminListRoot(entry.path);
      if (!aroot || aroot === entry.path) return null;
      stack.forEach(function (candidate) { if (candidate !== entry && candidate.path === aroot) found = candidate; });
      return found;
    }
    stack.forEach(function (candidate) {
      if (candidate !== entry && isRootEntry(candidate) && entry.path.indexOf(candidate.path + '/') === 0) found = candidate;
    });
    return found;
  }
  function hasDynamicChild(path) {
    return routes.some(function (route) {
      return route.c.keys.length === 1 && route.pattern.indexOf(path + '/:') === 0 && route.pattern.slice(path.length + 2).indexOf('/') < 0;
    });
  }
  /* ADMINWIDE 07/12: Quan tri vao khung man lon voi menu cap hai (shell3.js). Danh sach/chi tiet chi o 5 man khai bao duoi day;
     moi trang /admin/:group khac la mot o chinh. Nhom «goc» la duong /admin/x (toi da 2 doan), bam menu thi reset ngan xep. */
  var ADMIN_LISTS = [
    { root: '/admin/brokers', child: /^\/admin\/brokers\/[^/]+$/ },
    { root: '/admin/pilot', child: /^\/admin\/pilot\/[^/]+$/ },
    { root: '/admin/ops', child: /^\/admin\/ops\/[^/]+$/ },
    { root: '/admin/timeline', child: /^\/admin\/timeline\/(?!broker\/)[^/]+\/[^/]+$/ },
    { root: '/admin/khoreview', child: /^\/admin\/khoreview\/[^/]+\/[^/]+(\/merge|\/preview)?$/ }
  ];
  function isAdminPath(path) { return path === '/admin' || String(path).indexOf('/admin/') === 0; }
  function adminListRoot(path) {
    for (var i = 0; i < ADMIN_LISTS.length; i++) if (path === ADMIN_LISTS[i].root || ADMIN_LISTS[i].child.test(path)) return ADMIN_LISTS[i].root;
    return null;
  }
  function isAdminListRoot(entry) { return !!(entry && adminListRoot(entry.path) === entry.path); }
  function shellAllowed(path, soon) {
    var wide = (PF.isWide && PF.isWide()) || (soon && PF.willGoWide && PF.willGoWide());
    return !!(wide && !opsMode && !isRenterPath(path) &&
      ['/welcome', '/terms', '/groupgate', '/accountblocked', '/trial'].indexOf(path) < 0);
  }
  function shellOn() { return !!(doc.documentElement && doc.documentElement.getAttribute('data-shell') === 'wide'); }

  function splitPathQuery(raw) {
    raw = String(raw || '/');
    var at = raw.indexOf('?'), path = at < 0 ? raw : raw.slice(0, at), query = {};
    if (at >= 0) raw.slice(at + 1).split('&').forEach(function (part) {
      if (!part) return;
      var bits = part.split('='), key, value;
      try { key = decodeURIComponent(bits.shift().replace(/\+/g, ' ')); value = decodeURIComponent(bits.join('=').replace(/\+/g, ' ')); }
      catch (e) { key = bits.shift(); value = bits.join('='); }
      if (key) query[key] = value;
    });
    return { path: path || '/', query: query };
  }

  /** Khoá so sánh query của một màn: bỏ khoá chạy thử (demo, broker_id) và giá trị rỗng, xếp theo tên. */
  function queryKey(q) {
    return Object.keys(q || {}).filter(function (k) { return k !== 'demo' && k !== 'broker_id' && q[k] !== '' && q[k] != null; })
      .sort().map(function (k) { return k + '=' + q[k]; }).join('&');
  }

  function mount(path, query) {
    var m = match(path) || { route: routes.notFound, params: {} };
    var el = doc.createElement('section');
    el.className = 'view';
    el.setAttribute('data-path', path);
    host.appendChild(el);
    var entry = { path: path, query: query || {}, el: el, page: null, scrollY: 0, title: m.route.title || '', route: m.route };
    entry.page = m.route.factory({ el: el, path: path, params: m.params,
                                   query: query || PF.query(), App: App,
                                   setTitle: function (data) { setTitle(entry, data); } }) || {};
    el.insertAdjacentHTML('afterbegin', root.TrueNestUI.pageHeader(titleFor(entry, null)));
    brandWatch(entry);
    return entry;
  }

  /* HEADBRAND 13/12 (Khanh chon B): trang co tieu de lon (h1) -> dai tren = logo + «TrueNest», dinh khi cuon; khi h1 cuon khuat duoi dai thi dai doi
     sang ten trang nho + duong ke manh. Trang chua co h1 nhin thay thi khung tu them (h1 sr-only -> h1 that; khong co -> chen h1 .v3-h1 voi chu dang hien tren dai).
     Mot IntersectionObserver + mot MutationObserver cho moi man, o day; khong trang nao tu lam. Khong ap: trang chinh (dai HUBSLIM), man khach thue, khung rong. */
  var GENERIC_TITLE = 'TrueNest';
  function brandEligible(entry) {
    return !shellOn() && !isHubPath(entry.path) && !isRenterPath(entry.path) && !(entry.page && entry.page.noBrand);
  }
  function headTitleText(head) {
    var node = head.querySelector('[data-page-title]');
    return String(node && node.textContent || '').replace(/\s+/g, ' ').trim();
  }
  function largeH1(entry, head) {
    var list = entry.el.querySelectorAll('h1');
    for (var i = 0; i < list.length; i++) {
      var h = list[i];
      if (head.contains(h) || h.__ltOwned || h.hasAttribute('data-dup-title') || /(^|\s)sr-only(\s|$)/.test(h.className || '')) continue;
      return h;
    }
    return null;
  }
  function ownH1(entry) {
    var list = entry.el.querySelectorAll('h1');
    for (var i = 0; i < list.length; i++) if (list[i].__ltOwned) return list[i];
    return null;
  }
  /* Trang tu ve h1 that sau khi ta da nang/chen h1: tra h1 cua ta ve nhu cu (sr-only) hoac go bo, de van dung mot h1. */
  function brandRelease(entry) {
    var list = entry.el.querySelectorAll('h1');
    for (var i = 0; i < list.length; i++) {
      var h = list[i]; if (!h.__ltOwned) continue;
      h.__ltOwned = false;
      if (h.__ltCls != null) h.className = h.__ltCls; else if (h.parentNode) h.parentNode.removeChild(h);
    }
  }
  function brandBuild(head) {
    if (head.querySelector('[data-page-brand]')) return;
    var brand = doc.createElement('span');
    brand.className = 'tn-page-header__brand'; brand.setAttribute('data-page-brand', '');
    brand.innerHTML = root.TrueNestUI.brandLogo(22, 'tn-page-header__logo') + '<b>TrueNest</b>';
    var lt = doc.createElement('span');
    lt.className = 'tn-page-header__lt'; lt.setAttribute('data-lt-label', ''); lt.setAttribute('aria-hidden', 'true');
    head.insertBefore(brand, head.firstChild); head.appendChild(lt);
  }
  function brandWatchH1(entry, h1, head) {
    var st = entry.brand;
    if (st.h1 === h1) return;
    if (st.io) { st.io.disconnect(); st.io = null; }
    st.h1 = h1;
    head.removeAttribute('data-lt-scrolled');
    if (!h1 || !root.IntersectionObserver) return;
    var hh = Math.max(head.offsetHeight || 0, 1);
    st.io = new root.IntersectionObserver(function (recs) {
      var r = recs[recs.length - 1];
      if (!r || entry.el.hidden) return;
      var past = !r.isIntersecting && r.boundingClientRect.bottom <= hh + 1;
      if (past) head.setAttribute('data-lt-scrolled', ''); else head.removeAttribute('data-lt-scrolled');
    }, { rootMargin: '-' + hh + 'px 0px 0px 0px', threshold: [0, 1] });
    st.io.observe(h1);
  }
  function brandSync(entry) {
    var st = entry.brand; if (!st) return;
    var head = entry.el.querySelector && entry.el.querySelector('[data-page-header]');
    /* HEADBRAND2 13/12: trang tu thay het noi dung khi ve lai (vd /market tai lazy roi innerHTML) lam mat dai dau -> dung lai dai tu tieu de route (chi trang moi gioi co tieu de). */
    if (!head && entry.el.insertAdjacentHTML && brandEligible(entry) && entry.route && entry.route.title && entry.el.querySelector('h1, .tn-page, main')) {
      entry.el.insertAdjacentHTML('afterbegin', root.TrueNestUI.pageHeader(titleFor(entry, entry.titleData)));
      head = entry.el.querySelector('[data-page-header]');
    }
    if (!head || typeof head.contains !== 'function' || !doc.createElement || !entry.el.querySelectorAll) return;   /* DOM gia cua test node: khong co thi bo qua */
    if (!brandEligible(entry)) {
      brandRelease(entry);
      if (head.hasAttribute('data-lt')) { head.removeAttribute('data-lt'); head.removeAttribute('data-lt-scrolled'); brandWatchH1(entry, null, head); }
      return;
    }
    var title = headTitleText(head), named = title && title !== GENERIC_TITLE ? title : '';
    var h1 = largeH1(entry, head);
    if (h1) brandRelease(entry);
    else if ((h1 = ownH1(entry))) { /* da nang/chen o luot truoc: dung lai, khong tao them */ }
    else {
      var page = entry.el.querySelector('.tn-page, main'), sr = entry.el.querySelector('h1.sr-only');
      if (sr && !head.contains(sr)) {
        sr.__ltCls = sr.className;
        sr.className = String(sr.className).replace(/(^|\s)sr-only(?=\s|$)/, '$1').trim() + ' v3-h1 tn-lt-h1';
        sr.__ltOwned = true; h1 = sr;
      } else if (named && page) {
        h1 = doc.createElement('h1'); h1.className = 'v3-h1 tn-lt-h1'; h1.__ltOwned = true;
        page.insertBefore(h1, page.firstChild);
      }
    }
    if (!h1) return;   /* chua co noi dung (dang dung) hoac khong co chu de gan: MutationObserver goi lai khi trang ve xong */
    if (h1.__ltOwned && named && h1.textContent !== named) h1.textContent = named;
    brandBuild(head);
    head.setAttribute('data-lt', '');
    var label = head.querySelector('[data-lt-label]'), want = named || String(h1.textContent || '').replace(/\s+/g, ' ').trim();
    if (label && label.textContent !== want) label.textContent = want;
    brandWatchH1(entry, h1, head);
  }
  function brandWatch(entry) {
    var st = entry.brand = { h1: null, io: null, mo: null, raf: 0 };
    function run() { st.raf = 0; if (st.mo) st.mo.disconnect(); try { brandSync(entry); } finally { if (st.mo) st.mo.observe(entry.el, { childList: true, subtree: true }); } }
    function soon() { if (!st.raf) st.raf = (root.requestAnimationFrame || function (f) { return setTimeout(f, 16); })(run); }
    if (root.MutationObserver) { st.mo = new root.MutationObserver(soon); st.mo.observe(entry.el, { childList: true, subtree: true }); }
    entry.__brandSoon = soon;
    brandSync(entry);
  }
  function brandStop(entry) {
    var st = entry.brand; if (!st) return;
    if (st.mo) st.mo.disconnect();
    if (st.io) st.io.disconnect();
    entry.brand = null;
  }

  function navLabel(path) {
    var nav = root.TrueNestV3Nav, items = nav && nav.items ? nav.items({ counts: {} }, {}) : [];
    for (var i = 0; i < items.length; i++) if (items[i].to === path) return items[i].label;
    return '';
  }
  function titleFor(entry, data) {
    var title = entry.title;
    if (typeof title === 'function') title = title(data);
    /* RENTERLANG 03/12: route khong tieu de (man khach thue, /pick) hien thanh nay toi khi trang tu ve; ten thuong hieu
     * khong phu thuoc ngon ngu, thay "Trang" tieng Viet ma khach en/ru/zh/ko tung thay khi lenh lay chu con cho. */
    title = String(title || 'TrueNest');
    /* WIDE 07/12 §12.5 + §13.4: o danh sach ghi dung nhan rail; o chi tiet khong ghi ten app. */
    if (shellOn() && isAdminPath(entry.path) && isAdminListRoot(entry) && root.TrueNestWideShell && root.TrueNestWideShell.adminLabel) {
      var alabel = root.TrueNestWideShell.adminLabel(entry.path);
      if (alabel) title = alabel;
    }
    if (shellOn() && !isAdminPath(entry.path) && isRootEntry(entry) && hasDynamicChild(entry.path)) {
      var label = navLabel(entry.path);
      if (label) title = label;
    }
    if (title === 'TrueNest' && shellOn() && hasKeys(entry)) {
      var parent = rootBelow(entry);
      if (parent && parent !== entry) {
        var base = navLabel(parent.path) || titleFor(parent, null);
        base = String(base).replace(/^Quản lý\s+/, '');
        title = 'Chi tiết ' + base.charAt(0).toLowerCase() + base.slice(1);
      }
    }
    return title;
  }
  function setTitle(entry, data) {
    entry.titleData = data;
    var title = titleFor(entry, data), node = entry.el.querySelector('[data-page-title]');
    if (node) node.textContent = title;
    if (entry.__brandSoon) entry.__brandSoon();
  }

  function measureActionbar(entry) {
    entry = entry || top(); if (!entry) return;
    var bar = entry.el.querySelector('.actionbar[data-chrome]'); if (!bar) return;
    /* A hidden action bar has no layout height.  Keep the last good
       measurement while the keyboard is open; syncActionbarFocus measures
       again as soon as the bar returns. */
    if (bar.hidden) return;
    if (entry.el.style.setProperty) entry.el.style.setProperty('--actionbar-h', bar.offsetHeight + 'px');
    else entry.el.style.actionbarH = bar.offsetHeight + 'px';
  }

  /* ---------- nút thay trong nội dung khi không có nút gốc của Telegram ---------- */
  function paintFallback(entry, spec) {
    if (doc.querySelectorAll) {
      Array.prototype.slice.call(doc.querySelectorAll('.actionbar[data-chrome]')).forEach(function (n) { n.parentNode.removeChild(n); });
    }
    Array.prototype.slice.call(entry.el.querySelectorAll('[data-chrome]')).forEach(function (n) { n.parentNode.removeChild(n); });
    entry.el.className = entry.el.className.replace(/\s?view--has-actionbar\b/g, '');
    if (entry.el.style.removeProperty) entry.el.style.removeProperty('--actionbar-h');
    else delete entry.el.style.actionbarH;
    var isHub = isHubPath(entry.path);
    var needBack = (!isHub || stack.length > 1) && !(entry.page && entry.page.noBack);
    if (needBack && !PF.hasNativeBack() && !shellOn()) {
      var crumb = doc.createElement('button');
      crumb.type = 'button'; crumb.className = 'crumb'; crumb.setAttribute('data-chrome', '');
      crumb.innerHTML = root.TrueNestUI.ICON.back(16) + '<span>' + root.TrueNestUI.esc((root.TrueNestUI.T || String)('Trang trước')) + '</span>';
      crumb.addEventListener('click', function () { App.back(); });
      var header = entry.el.querySelector('[data-page-header]');
      entry.el.insertBefore(crumb, header ? header.nextSibling : entry.el.firstChild);
    }
    var items = spec.tertiary ? [['tertiary', spec.tertiary]] : [];  /* KHOREVIEW2: ngoại lệ 3 nút đáy ở màn chấm cặp danh mục */
    if (spec.secondary) items.push(['secondary', spec.secondary]);
    if (spec.main) items.push(['main', spec.main]);
    if (spec.mainFirst) items.reverse();
    if (items.length) {
      var bar = doc.createElement('div');
      bar.className = 'actionbar'; bar.setAttribute('data-chrome', '');
      items.forEach(function (it) {
        var b = doc.createElement('button');
        b.type = 'button'; b.className = 'btn actionbar__btn actionbar__btn--' + it[0] + (it[1].destructive ? ' is-destructive' : '') + (it[1].loading ? ' is-loading' : '');
        if (it[1].icon) {
          var icon = doc.createElement('span');
          icon.className = 'actionbar__icon'; icon.setAttribute('aria-hidden', 'true'); icon.innerHTML = it[1].icon;
          b.appendChild(icon); b.appendChild(doc.createTextNode(it[1].text));
        } else b.textContent = it[1].text;
        b.disabled = !!it[1].disabled || !!it[1].loading;
        b.setAttribute('aria-busy', it[1].loading ? 'true' : 'false');
        if (it[1].testid) b.setAttribute('data-testid', it[1].testid);
        b.addEventListener('click', function () { if (!b.disabled) { PF.haptic.tap(); if (it[1].onClick) it[1].onClick(); } });
        bar.appendChild(b);
      });
      var wideHeader = shellOn() && !entry.el.querySelector('.v3-adm-pair') && entry.el.querySelector('.tn-page-header');   /* ADMINWIDE: 3 nut cham cap ghim day o chi tiet */
      (wideHeader || entry.el).appendChild(bar);
      if (!shellOn()) entry.el.className += ' view--has-actionbar';
      /* offsetHeight includes the actual safe-area padding: content always
         leaves exactly this much space, including on iPhone. */
      measureActionbar(entry);
      syncActionbarFocus(entry);
    }
  }
  function isTextEntry(el) {
    if (!el || !el.tagName) return false;
    if (String(el.tagName).toLowerCase() === 'textarea') return true;
    if (String(el.tagName).toLowerCase() !== 'input') return false;
    return ['', 'text', 'search', 'tel', 'email', 'url', 'number', 'password'].indexOf(String(el.getAttribute('type') || '').toLowerCase()) >= 0;
  }
  var tallestViewport = root.visualViewport ? root.visualViewport.height : root.innerHeight;
  function syncActionbarFocus(entry) {
    entry = entry || top(); if (!entry) return;
    var bar = entry.el.querySelector('.actionbar[data-chrome]'); if (!bar) return;
    if (shellOn()) { bar.hidden = false; toggleClass(entry.el, 'view--has-actionbar', false); return; }
    var active = doc.activeElement;
    var visibleHeight = root.visualViewport ? root.visualViewport.height : root.innerHeight;
    tallestViewport = Math.max(tallestViewport || 0, visibleHeight || 0);
    var keyboardOpen = tallestViewport - visibleHeight > 120;
    var hidden = !!(isTextEntry(active) && entry.el.contains && entry.el.contains(active)
      && keyboardOpen);
    bar.hidden = hidden;
    toggleClass(entry.el, 'view--has-actionbar', !hidden);
    if (!hidden) measureActionbar(entry);
  }
  if (doc.addEventListener) {
    doc.addEventListener('focusin', function () { syncActionbarFocus(); });
    doc.addEventListener('focusout', function () {
      if (root.requestAnimationFrame) root.requestAnimationFrame(function () { syncActionbarFocus(); });
      else syncActionbarFocus();
    });
  }
  if (root.visualViewport && root.visualViewport.addEventListener) {
    root.visualViewport.addEventListener('resize', function () { syncActionbarFocus(); });
  }
  if (PF.onSafeAreaChange) {
    PF.onSafeAreaChange(function () { measureActionbar(); });
  }

  var opsMode = false;

  function chrome() {
    var e = top(); if (!e) return;
    var hub = (opsMode && e.path === '/admin' && stack.length === 1) || (isHubPath(e.path) && stack.length === 1);
    var wideRoot = wideBackHidden(e);
    PF.setBack(hub || wideRoot || (e.page && e.page.noBack) ? null : function () { if (e.page && e.page.onBack && e.page.onBack()) return; App.back(); });
    var spec = (e.page && e.page.buttons && e.page.buttons()) || {};
    PF.setButtons(spec);
    paintFallback(e, spec);
  }
  function restoreSwipePreview() {
    if (!swipePreview) return;
    swipePreview.el.style.cssText = swipePreview.style;
    toggleClass(swipePreview.el, 'view--swipe-preview', false);
    swipePreview.el.hidden = swipePreview.hidden;
    swipePreview = null;
  }
  function toggleClass(el, name, on) {
    if (el.classList) { el.classList[on ? 'add' : 'remove'](name); return; }
    var words = String(el.className || '').split(/\s+/).filter(function (word) { return word && word !== name; });
    if (on) words.push(name);
    el.className = words.join(' ');
  }

  function show() {
    restoreSwipePreview();
    var e = top();
    syncShell(e);
    chrome();
    if (!shellOn()) root.scrollTo(0, e.scrollY || 0);
    root.TrueNestUI.reloadStale(e.el);
    if (e.page && e.page.onShow) e.page.onShow();
  }

  /* §12.3: an BackButton o goc muc va o chi tiet con truc tiep ngay tren danh sach; hien khi sau hon. */
  function wideBackHidden(e) {
    if (!shellOn()) return false;
    if (isAdminPath(e.path)) {
      if (stack.length === 1) return true;   /* menu cap hai thay vai tro quay lai */
      var alist = rootBelow(e);
      return !!(alist && stack.indexOf(e) === stack.indexOf(alist) + 1 && adminListRoot(e.path) !== null);
    }
    if (stack.length === 1 && isRootEntry(e)) return true;
    var list = rootBelow(e), at = stack.indexOf(e);
    return !!(list && hasKeys(e) && at === stack.indexOf(list) + 1 && e.path.slice(list.path.length + 1).indexOf('/') < 0);
  }
  /* §12.1: duong dan con co tham so ma ngan xep chua co goc muc -> goc muc la tien to tinh dai nhat cua mau route. */
  function parentRoutePath(entry) {
    if (isAdminPath(entry.path)) {
      var aroot = adminListRoot(entry.path);
      return aroot && aroot !== entry.path ? aroot : null;
    }
    if (!hasKeys(entry) || !entry.route.pattern) return null;
    var segs = entry.route.pattern.split('/'), out = [];
    for (var i = 1; i < segs.length; i++) { if (segs[i].charAt(0) === ':') break; out.push(segs[i]); }
    var p = '/' + out.join('/');
    if (p === '/' || p === entry.path) return null;
    var m = match(p);
    return m && m.route.pattern === p && m.route.c.keys.length === 0 ? p : null;
  }
  /* §12.2: danh sach dung mot minh -> mo dong [data-go] dau tien tro toi route con L.path/:xxx bang replace. */
  function firstChildTarget(list) {
    if (isAdminPath(list.path)) {
      var anodes = list.el.querySelectorAll('[data-go],[data-pair]');
      for (var k = 0; k < anodes.length; k++) {
        var pair = anodes[k].getAttribute('data-pair'), ab = pair ? pair.split('|') : null;
        var araw = ab ? '/admin/khoreview/' + encodeURIComponent(ab[0]) + '/' + encodeURIComponent(ab[1]) : anodes[k].getAttribute('data-go');
        var apath = splitPathQuery(araw).path;
        if (adminListRoot(apath) === list.path && apath !== list.path && !/\/(merge|preview)$/.test(apath)) return araw;
      }
      return null;
    }
    var nodes = list.el.querySelectorAll('[data-go]');
    for (var i = 0; i < nodes.length; i++) {
      var raw = nodes[i].getAttribute('data-go'), path = splitPathQuery(raw).path, m = match(path);
      if (!m || !m.route.pattern || m.route.c.keys.length !== 1) continue;
      if (m.route.pattern.indexOf(list.path + '/:') !== 0 || m.route.pattern.slice(list.path.length + 2).indexOf('/') >= 0) continue;
      if (path.slice(list.path.length + 1) === 'new') continue;
      return raw;
    }
    return null;
  }
  function scheduleAutoOpen(list) {
    /* do dinh ky 100 ms, tran 20 s (v2 khong dung bo quan sat DOM, xem test_miniapp_cleanup) */
    if (list.autoTried) return;
    list.autoTried = true;
    var tick = 0, timer = 0, done = false;
    function stop() { done = true; root.clearInterval(tick); root.clearTimeout(timer); }
    function attempt() {
      if (done) return;
      if (top() !== list || stack.length !== 1 || !shellOn()) { stop(); return; }
      var target = firstChildTarget(list);
      if (!target) return;
      stop();
      App.openChildReplace(target);
    }
    tick = root.setInterval(attempt, 100);
    timer = root.setTimeout(stop, 20000);
    root.setTimeout(attempt, 0);
  }

  function mountParent(e) {
    var parentPath = parentRoutePath(e);
    if (!parentPath) return null;
    var parent = mount(parentPath, {});
    parent.auto = true; parent.autoTried = true;
    stack.splice(stack.length - 1, 0, parent);
    PF.replace(e.path, { i: stack.length - 1 });
    if (Object.keys(e.query || {}).length && PF.replaceQuery) PF.replaceQuery(e.path, e.query, { i: stack.length - 1 });
    return parent;
  }
  function syncShell(e) {
    var enabled = shellAllowed(e.path), wasEnabled = shellOn(), list = enabled ? rootBelow(e) : null, empty = false;
    /* Old v2 callers and phone/renter routes have no shell work at all.  Apart
       from visibility, do not touch their DOM unless a live wide shell is
       being removed after a resize or route change. */
    if (!enabled && !wasEnabled) {
      /* RANUT 08/12: mở thẳng trang chi tiết lúc khung Telegram còn nhỏ nhưng sắp phóng toàn màn hình: dựng sẵn danh
         sách cha (ẩn) để nó nạp ngay; khi khung rộng ra, list = rootBelow(e) dùng lại nó, không chờ thêm. */
      if (stack.length === 1 && stack[0] === e && !isRootEntry(e) && shellAllowed(e.path, true)) mountParent(e);
      stack.forEach(function (s) { s.el.hidden = s !== e; });
      return;
    }
    if (!enabled && wasEnabled && stack.some(function (s) { return s.auto; })) {
      /* thu nho ve dien thoai: bo danh sach cha tu dung de Back dien thoai quay ve nhu cu */
      stack.filter(function (s) { return s.auto && s !== e; }).forEach(function (s) { stack.splice(stack.indexOf(s), 1); drop(s); });
      PF.replace(e.path, { i: stack.length - 1 });
    }
    if (enabled && !list && !isRootEntry(e)) list = mountParent(e) || list;
    if (enabled && !list && (isAdminPath(e.path) ? isAdminListRoot(e) : (isRootEntry(e) && hasDynamicChild(e.path)))) { list = e; empty = true; }
    if (enabled) doc.documentElement.setAttribute('data-shell', 'wide');
    else doc.documentElement.removeAttribute('data-shell');
    stack.forEach(function (s) {
      s.el.removeAttribute('data-pane');
      if (!enabled) { s.el.hidden = s !== e; return; }
      if (s === list) { s.el.setAttribute('data-pane', 'list'); s.el.hidden = false; }
      else if (s === e && s !== list) { s.el.setAttribute('data-pane', list ? 'detail' : 'main'); s.el.hidden = false; }
      else s.el.hidden = true;
    });
    if (enabled) stack.forEach(function (s) {
      var node = s.el.querySelector && s.el.querySelector('[data-page-title]');
      if (!node || s.el.hidden) return;
      var next = titleFor(s, s.titleData);
      if (node.textContent !== next) node.textContent = next;
    });
    if (root.TrueNestWideShell) root.TrueNestWideShell.sync({ enabled: enabled, empty: empty, active: list ? list.path : e.path, admin: enabled && isAdminPath(e.path) });
    if (enabled && empty && top() === list && stack.length === 1) scheduleAutoOpen(list);
  }

  /* WIDE-REFRESH 08/12 (lỗi 2): show() chỉ nạp lại trang TRÊN CÙNG khi dữ liệu đã đổi (reloadStale). Ở điện thoại danh
     sách được show() lại khi quay về nên luôn mới; ở màn rộng danh sách nằm ở ô trái cạnh chi tiết, không bao giờ là
     trang trên cùng, nên sửa giá / xác nhận lịch ở chi tiết xong danh sách vẫn hiện số cũ. api2.js báo mỗi lệnh ghi
     thành công qua TrueNestAPI.onWrite; ở đây gom lại một nhịp (để trang ghi xong tự điều hướng trước) rồi nạp lại
     yên lặng (giữ nội dung, không khung đang tải) mọi trang đang hiện mà không phải trang trên cùng. */
  var listRefreshTimer = 0;
  function refreshVisibleLists() {
    if (listRefreshTimer) return;
    listRefreshTimer = root.setTimeout(function () {
      listRefreshTimer = 0;
      if (!shellOn()) return;
      var cur = top();
      stack.forEach(function (s) {
        if (s !== cur && !s.el.hidden && s.el.getAttribute('data-pane') === 'list') root.TrueNestUI.reloadStale(s.el);
      });
    }, 0);
  }

  function leave() {
    var e = top(); if (!e) return;
    e.scrollY = root.pageYOffset || 0;
    if (e.page && e.page.onHide) e.page.onHide();
  }

  function drop(entry) {
    brandStop(entry);
    if (entry.page && entry.page.destroy) entry.page.destroy();
    if (entry.el.parentNode) entry.el.parentNode.removeChild(entry.el);
  }

  /* CXBACK 27/11 Khanh: chi tiết Cần xem mở thẳng bằng link/URL thì Back về danh sách /canxem, không nhảy về trang chính. */
  function parentOf(path) {
    return /^\/canxem\/[^/]/.test(String(path || '')) ? '/canxem' : null;
  }

  function goBack() {
    if (stack.length === 2 && stack[0].auto && shellOn()) {
      leave(); drop(stack.pop());
      PF.replace(top().path, { i: 0 });
      show(); return;
    }
    if (stack.length > 1) {
      if (swapNow) { leave(); drop(stack.pop()); show(); }
      PF.historyBack(); return;
    }
    if (isHubPath(top().path)) return;
    var target = opsMode ? '/admin' : (isRenterPath(top().path) ? '/me' : (parentOf(top().path) || '/'));
    leave();
    var old = stack.pop(); drop(old);
    PF.replace(target, { i: 0 });
    stack.push(mount(target));
    show();
  }

  function isHorizontalScroller(node) {
    while (node && node !== host) {
      var style = root.getComputedStyle ? root.getComputedStyle(node) : null;
      if (node.hasAttribute && node.hasAttribute('data-gallery')) return true;
      if (style && /(auto|scroll)/.test(style.overflowX) && node.scrollWidth > node.clientWidth) return true;
      node = node.parentNode;
    }
    return false;
  }
  function installEdgeSwipe() {
    var start = null, active = false, dimNow = .2;
    /* One animation only (the slide): the dim is stepped by hand so it reaches 0
       in the same 160 ms, with no second CSS animation running. */
    function fadeDim(el, from) {
      var t0 = null, ms = 160;
      function step(now) {
        if (t0 === null) t0 = now;
        var k = Math.min(1, (now - t0) / ms);
        el.style.setProperty('--swipe-dim', String(from * (1 - k)));
        if (k < 1 && swipePreview && swipePreview.el === el) root.requestAnimationFrame(step);
      }
      if (root.requestAnimationFrame) root.requestAnimationFrame(step); else el.style.setProperty('--swipe-dim', '0');
    }
    function showPrevious(entry) {
      var i = stack.indexOf(entry), previous = i > 0 ? stack[i - 1] : null;
      if (!previous) return;
      swipePreview = { el: previous.el, hidden: previous.el.hidden, style: previous.el.style.cssText };
      /* Same box as in flow: the page sits inside .app (max-width, centred, safe-area padding),
         so copy left/width from the page on top instead of stretching to the viewport. */
      var box = entry.el.getBoundingClientRect ? entry.el.getBoundingClientRect() : null;
      var boxCss = box && box.width ? 'left:' + box.left + 'px;width:' + box.width + 'px;' : 'left:0;right:0;';
      /* Fixed positioning puts the saved page behind the moving one without
         adding it back into document flow or sharing the current scroll. */
      previous.el.style.cssText = swipePreview.style + ';position:fixed;' + boxCss + 'top:' + -(previous.scrollY || 0) + 'px;z-index:1;pointer-events:none;';
      toggleClass(previous.el, 'view--swipe-preview', true);
      previous.el.hidden = false;
    }
    function blocked(target) { return shellOn() || !top() || isHubPath(top().path) || doc.querySelector('.scrim, .tn-viewer') || isHorizontalScroller(target); }
    host.addEventListener('touchstart', function (ev) {
      var t = ev.touches && ev.touches[0];
      if (!t || t.clientX > 24 || blocked(ev.target)) return;
      start = { x: t.clientX, y: t.clientY, entry: top() }; active = false;
    }, { passive: true });
    host.addEventListener('touchmove', function (ev) {
      if (!start) return;
      var t = ev.touches && ev.touches[0]; if (!t) return;
      var dx = t.clientX - start.x, dy = t.clientY - start.y;
      if (!active && (dx <= 0 || Math.abs(dx) < Math.abs(dy) * 2)) { if (Math.abs(dy) > 8) start = null; return; }
      if (dx > 0 && Math.abs(dx) >= Math.abs(dy) * 2) {
        if (!active) showPrevious(start.entry);
        active = true;
        toggleClass(start.entry.el, 'view--swiping', true);
        if (swipePreview) swipePreview.el.style.setProperty('--swipe-dim', String(dimNow = Math.max(.04, .20 - Math.min(dx, 120) / 750)));
        start.entry.el.style.transform = 'translateX(' + Math.min(dx, 120) + 'px)';
        start.entry.el.style.transition = 'none';
      }
    }, { passive: true });
    function finish(ev) {
      if (!start) return;
      var t = ev.changedTouches && ev.changedTouches[0], dx = t ? t.clientX - start.x : 0;
      var entry = start.entry, commit = active && dx >= 60;
      start = null;
      entry.el.style.transition = 'transform var(--motion) ease-out';
      var settled = false, after, timer;
      function settle() {
        if (settled) return; settled = true;
        if (entry.el.removeEventListener) entry.el.removeEventListener('transitionend', onEnd);
        if (root.clearTimeout) root.clearTimeout(timer);
        toggleClass(entry.el, 'view--swiping', false);
        entry.el.style.transition = '';
        after();
      }
      function onEnd(ev2) { if (ev2.target === entry.el && ev2.propertyName === 'transform') settle(); }
      if (commit) {
        /* The dim fades to 0 over the same duration as the slide, so the page
           swap below is invisible (SWIPEFIX 2.1). */
        if (swipePreview) fadeDim(swipePreview.el, dimNow);
        entry.el.style.transform = 'translateX(100%)';
        PF.haptic.select();
        /* Swap pages in the frame the slide ends; popstate comes later and
           finds the stack already in sync, so it draws nothing. */
        after = function () { swapNow = true; try { App.back(); } finally { swapNow = false; } };
      } else {
        entry.el.style.transform = '';
        after = restoreSwipePreview;
      }
      if (entry.el.addEventListener) entry.el.addEventListener('transitionend', onEnd);
      timer = root.setTimeout(settle, 220);
    }
    host.addEventListener('touchend', finish, { passive: true });
    host.addEventListener('touchcancel', finish, { passive: true });
  }

  var App = root.TrueNestApp = {
    route: function (pattern, title, factory) { routes.push({ pattern: pattern, c: compile(pattern), title: title, factory: factory }); },
    notFound: function (factory) { routes.notFound = { factory: factory }; },

    /** Đi tới trang con (thêm vào ngăn xếp). */
    go: function (path, query) {
      var parsed = splitPathQuery(path); path = parsed.path; query = query || parsed.query;
      if (opsMode && path.indexOf('/admin') !== 0) return;
      /* TGFIX 07/12: cùng đường dẫn nhưng khác ?query là màn khác (/support/new -> /support/new?cat=khac); trước chỉ so path nên bấm không đi đâu */
      if (top() && top().path === path && queryKey(top().query) === queryKey(query)) return;
      /* WIDE §3: di toi mot goc muc KHAC muc hien tai thi reset ngan xep nhu bam rail */
      if (shellOn() && top() && shellAllowed(path)) {
        var m0 = match(path), cur0 = top(), sec = rootBelow(cur0) || (isRootEntry(cur0) ? cur0 : null);
        if (m0 && m0.route.c.keys.length === 0 && hasDynamicChild(path) && (!sec || sec.path !== path) && !isAdminPath(path)) return App.openRoot(path);
        if (isAdminPath(path) && isAdminPath(cur0.path) && /^\/admin(\/[^/]+)?$/.test(path) && cur0.path !== path) return App.openRoot(path);
      }
      leave();
      PF.push(path, { i: stack.length });
      if (query && Object.keys(query).length && PF.replaceQuery) PF.replaceQuery(path, query, { i: stack.length });
      stack.push(mount(path, query));
      show();
    },
    openRoot: function (path) {
      var parsed = splitPathQuery(path); path = parsed.path;
      if (top() && top().path === path && stack.length === 1) return;
      leave();
      while (stack.length) drop(stack.pop());
      PF.replace(path, { i: 0 });
      stack.push(mount(path, parsed.query));
      show();
    },
    openChildReplace: function (path) {
      var parsed = splitPathQuery(path);
      leave();
      PF.replace(parsed.path, { i: stack.length });
      if (Object.keys(parsed.query).length && PF.replaceQuery) PF.replaceQuery(parsed.path, parsed.query, { i: stack.length });
      stack.push(mount(parsed.path, parsed.query));
      show();
    },
    goFromList: function (path) {
      var parsed = splitPathQuery(path), current = top(), list = current && rootBelow(current);
      if (!list || current === list) return App.go(path);
      if (current.path === parsed.path && queryKey(current.query) === queryKey(parsed.query)) return;
      leave();
      while (top() !== list) drop(stack.pop());
      PF.replace(parsed.path, { i: stack.length });
      if (Object.keys(parsed.query).length && PF.replaceQuery) PF.replaceQuery(parsed.path, parsed.query, { i: stack.length });
      var child = mount(parsed.path, parsed.query);
      child.listParent = list;
      stack.push(child);
      show();
    },
    /** Màn rộng: đóng khung chi tiết đang mở cạnh danh sách `path` để danh sách thành trang trên cùng (nút đáy của nó
     *  hiện). RANUT 08/12: chế độ Chọn để gửi ở Quản lý căn bị nút «Gửi khách» của căn tự mở che, gửi 1 căn thay vì 3.
     *  Trả true khi đã đóng; không có khung chi tiết (điện thoại, danh sách đang trên cùng) thì không làm gì. */
    showListOnly: function (path) {
      var cur = top(), list = cur && rootBelow(cur);
      if (!cur || !list || cur === list || list.path !== path) return false;
      leave();
      while (top() !== list) drop(stack.pop());
      PF.replace(list.path, { i: stack.length - 1 });
      if (Object.keys(list.query || {}).length && PF.replaceQuery) PF.replaceQuery(list.path, list.query, { i: stack.length - 1 });
      show();
      return true;
    },
    /** Quay lại trang vừa đứng; nếu đang ở trang mở thẳng (ngăn xếp 1 trang) thì về trang chính. */
    back: function () {
      var cur = top();
      /* Trang có thay đổi chưa lưu (form) tự hỏi lại trước khi rời: page.confirmLeave(tiếp) gọi `tiếp` khi người dùng đồng ý */
      if (cur && cur.page && cur.page.confirmLeave) { cur.page.confirmLeave(function () { goBack(); }); return; }
      goBack();
    },
    /** Thay trang đang đứng bằng trang khác (không thêm vào ngăn xếp): dùng sau khi lưu xong form để Back không quay về form cũ. */
    replace: function (path) {
      if (opsMode && splitPathQuery(path).path.indexOf('/admin') !== 0) return;
      var cur = top(); if (!cur) return App.go(path);
      /* Tách ?query như go(): "/listings/x/edit?field=a" phải khớp route /listings/:id/edit (lỗi "Mở form xác nhận" 17/11) */
      var parsed = splitPathQuery(path), query = Object.keys(parsed.query).length ? parsed.query : undefined; path = parsed.path;
      leave();
      var old = stack.pop(); drop(old);
      PF.replace(path, { i: stack.length });
      if (query && PF.replaceQuery) PF.replaceQuery(path, query, { i: stack.length });
      stack.push(mount(path, query));
      show();
    },
    /** Vẽ lại các nút gốc / nút thay thế của trang đang hiện (gọi khi trạng thái trang đổi, ví dụ đã chọn căn). */
    refreshChrome: chrome,
    current: function () { return top() ? top().path : ''; },

    /** Mở app: đọc đường dẫn hiện tại (hoặc start_param ở trang chính) rồi dựng trang đầu. */
    start: function (hostEl) {
      host = hostEl;
      var initial = splitPathQuery(PF.path()), path = initial.path, query = initial.query;
      var kept = PF.prefGet && PF.prefGet('address');
      if (kept) root.TrueNestUI.setAddress(kept);
      var renterPath = isRenterPath(path);
      if (root.TrueNestAPI) root.TrueNestAPI.onWrite = refreshVisibleLists;
      if (!renterPath && root.TrueNestAPI) {
        /* FEEBLOCK: a 403 terms_required from send/hold/confirm opens the terms screen; after agreeing the broker goes back. */
        root.TrueNestAPI.onTermsRequired = function () {
          if (!match('/terms')) { PF.navigateSameOrigin('/v3/terms'); return; }       /* /v2 has no terms screen: go to the v3 one inside the webview (openLink would leave to the browser, no initData) */
          if (top() && top().path !== '/terms') { App.consentReturnPath = top().path; App.go('/terms'); }
        };
        /* GROUPGATE: a 403 group_required on any broker call replaces the screen with /groupgate (v3 only has it). */
        root.TrueNestAPI.onGroupRequired = function (e) {
          App.groupGate = (e && e.data) || {};
          if (!match('/groupgate')) { PF.navigateSameOrigin('/v3/groupgate'); return; }
          if (!top() || top().path !== '/groupgate') App.replace('/groupgate');
        };
        /* 06/12: a 403 account_blocked (banned broker) on any broker call replaces the screen with /accountblocked (v3 only). */
        root.TrueNestAPI.onAccountBlocked = function () {
          if (!match('/accountblocked')) { PF.navigateSameOrigin('/v3/accountblocked'); return; }
          if (!top() || top().path !== '/accountblocked') App.replace('/accountblocked');
        };
      }
      if (renterPath && root.TrueNestAPI) {
        /* RENTERGATE: a 403 renter_closed on any /api/renter/* call replaces the screen with /me/closed (server text). */
        root.TrueNestAPI.onRenterClosed = function (e) {
          App.renterClosed = (e && e.data) || {};
          if (!match('/me/closed')) { PF.navigateSameOrigin('/v3/me/closed'); return; }
          if (!top() || top().path !== '/me/closed') App.replace('/me/closed');
        };
      }
      if (!renterPath && root.TrueNestAPI && root.TrueNestAPI.profile) {
        root.TrueNestAPI.profile().then(function (profile) {
          if (profile && profile.ops_session === true) {
            opsMode = true;
            PF.setSettings(null);
            show();
          }
          if (profile && profile.address) {
            root.TrueNestUI.setAddress(profile.address);
            if (PF.prefSet) PF.prefSet('address', profile.address);
          }
        }).catch(function () {});
      }
      installEdgeSwipe();
      if (PF.onWideChange) PF.onWideChange(function () { if (top()) show(); });
      if (!Object.keys(query).length && PF.query) query = PF.query() || query;
      if (path === '/') {
        var mapped = fromStartParam(PF.startParam());
        if (mapped) { path = mapped; }
      }
      PF.replace(path, { i: 0 });
      stack.push(mount(path, query));
      show();
      /* ISOLATE 14/12: a gate 403 that came back before the handlers above existed (OPENFAST prefetch) is handed over now, with the first page mounted. */
      if (!renterPath && root.TrueNestAPI && typeof root.TrueNestAPI.flushGates === 'function') root.setTimeout(function () { root.TrueNestAPI.flushGates(); }, 0);
      PF.setSettings(opsMode || renterPath ? null : function () { PF.haptic.tap(); App.go('/settings'); });
      PF.onPop(function (st) {
        var cur = top();
        if (!PF.inTelegram() && cur && cur.page && cur.page.confirmLeave) {
          cur.page.confirmLeave(function () { applyPop(st); }, function () {
            PF.push(cur.path, { i: stack.length - 1 });
          });
          return;
        }
        applyPop(st);
      });
      function applyPop(st) {
        var i = st && typeof st.i === 'number' ? st.i : 0;
        if (i < stack.length - 1) {
          leave();
          while (stack.length - 1 > i) drop(stack.pop());
          show();
        } else if (i > stack.length - 1) {
          leave();
          stack.push(mount(PF.path()));
          show();
        }
      }
      host.addEventListener('click', function (ev) {
        var bot = ev.target.closest && ev.target.closest('[data-open-bot]');
        if (bot && !ev.metaKey && !ev.ctrlKey && !ev.shiftKey && !ev.button) {
          ev.preventDefault();
          PF.haptic.tap();
          PF.openBotLink(bot.getAttribute('data-open-bot'));
          return;
        }
        var photo = ev.target.closest && ev.target.closest('[data-photo-link]');
        if (photo && !ev.metaKey && !ev.ctrlKey && !ev.shiftKey && !ev.button) {
          ev.preventDefault();
          PF.haptic.tap();
          PF.openBotLink(photo.getAttribute('data-photo-link'));
          return;
        }
        var field = ev.target.closest && ev.target.closest('[data-edit-field]');
        if (field && !ev.metaKey && !ev.ctrlKey && !ev.shiftKey && !ev.button) {
          ev.preventDefault();
          PF.haptic.select();
          App.go(field.getAttribute('data-edit-path'), { field: field.getAttribute('data-edit-field') });
          return;
        }
        var a = ev.target.closest && ev.target.closest('[data-go]');
        if (!a || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.button) return;
        ev.preventDefault();
        PF.haptic.select();
        if (a.closest && a.closest('.dk-rail')) App.openRoot(a.getAttribute('data-go'));
        else if (shellOn() && a.closest && a.closest('.view[data-pane="list"]')) App.goFromList(a.getAttribute('data-go'));
        else App.go(a.getAttribute('data-go'));
      });
    }
  };

  /** start_param -> đường dẫn. Chỉ chọn màn; quyền sở hữu căn/khách vẫn do máy chủ kiểm. */
  function fromStartParam(p) {
    if (!p) return '';
    var map = { cx: '/canxem', h: '/', me: '/me', mp: '/me/privacy', mpf: '/me/profile', dboard: '/dashboard', market: '/market', market_tt: '/market/thitruong', market_sl: '/market/solieu', settings: '/settings', admin: '/admin', kr: '/admin/khoreview', ka: '/admin/khoage', km: '/admin/khometrics', l: '/listings', c: '/clients', v: '/viewings', d: '/deals', s: '/shares', x: '/xbroker', p: '/profile', t: '/tools/templates', help: '/help', pay: '/pay', terms: '/terms', viecthu: '/trial', today: '/today', baoloi: '/report', hotro: '/support', fresh: '/listings/fresh', secretary: '/settings/secretary',
      mrep: '/settings/kho/report', mrl: '/settings/kho/report/listings', mrl_cold: '/settings/kho/report/listings/cold',
      new_l: '/listings/new', new_c: '/clients/new', new_v: '/viewings/new' };
    if (map.hasOwnProperty(p)) return map[p] === '/' ? '' : map[p];
    var renter = /^r_([0-9a-f]{12})$/.exec(p);
    if (renter) return '/request/rr:' + renter[1];
    var offers = /^o_([0-9a-f]{12})$/.exec(p);
    if (offers) return '/offers/rr:' + offers[1];
    var availability = /^av_([0-9a-f]{12})(?:_([0-9a-f]{12}))?$/.exec(p);
    if (availability) return '/schedule/rr:' + availability[1] + (availability[2] ? '/' + availability[2] : '');
    var booked = /^bk_([0-9a-f]{12})$/.exec(p);
    if (booked) return '/booked/rr:' + booked[1];
    var contacts = /^ct_([0-9a-f]{12})$/.exec(p);
    if (contacts) return '/contacts/rr:' + contacts[1];
    var ticket = /^hotro_(\d{1,9})$/.exec(p);   // HOTRO 07/12: startapp hotro_<số> -> một phiếu
    if (ticket) return '/support/' + ticket[1];
    var dupu = /^du_([0-9a-f]{12})$/.exec(p);   // DUPUPDATE2 L4: bot "Chọn trường…" -> màn cập nhật căn cũ của câu hỏi trùng
    if (dupu) return '/dupupdate/' + dupu[1];
    var kept = /^kp_([0-9a-f]{12})$/.exec(p);
    if (kept) return '/kept/rr:' + kept[1];
    var deal = /^dc_([0-9a-f]{12})_([0-9a-f]{12})$/.exec(p);
    if (deal) return '/deal/rr:' + deal[1] + '/' + deal[2];
    var debrief = /^db_([0-9a-f]{12})$/.exec(p);
    if (debrief) return '/debrief/rr:' + debrief[1];
    var kho = /^k_([0-9a-f]{12})$/.exec(p);
    if (kho) return '/kho/rr:' + kho[1];
    var pick = /^pk_([0-9a-f]{12})$/.exec(p);
    if (pick) return '/pick/rr:' + pick[1];
    var canxemPost = /^cx_([hpc])_([0-9a-f]{16})$/.exec(p);
    if (canxemPost) return '/canxem/' + { h: 'hold', p: 'photohold', c: 'cap' }[canxemPost[1]] + '/pd:' + canxemPost[2];
    var canxemStray = /^cx_s_([0-9a-f]{16})$/.exec(p);
    if (canxemStray) return '/canxem/stray/ph:' + canxemStray[1];
    var canxemShort = /^cx_([du])_([0-9a-f]{12})$/.exec(p);
    if (canxemShort) return '/canxem/' + (canxemShort[1] === 'd' ? 'draft/tg:' : 'dup/') + canxemShort[2];
    var outcomeScreen = /^vo_([0-9a-f]{12})$/.exec(p);   // OUTCOMEUI (Khanh 29/11): kết quả buổi xem khách TrueNest; mã buổi xem là "vw:" + 12 ký tự hex
    if (outcomeScreen) return '/viewings/vw:' + outcomeScreen[1] + '/outcome';
    var clientScreen = /^c([em])_([0-9a-f]{12})$/.exec(p);   // APPLINK1 (Khanh 29/11): ce_ = sửa khách, cm_ = căn hợp với khách
    if (clientScreen) return '/clients/cli:' + clientScreen[2] + (clientScreen[1] === 'e' ? '/edit' : '/matches');
    var listingEdit = /^le_([0-9a-f]{12})$/.exec(p);   // BRIDGETEXT (Khanh 03/12): le_ = sửa căn (Zalo/WhatsApp gửi link; startapp không mang được "?")
    if (listingEdit) return '/listings/tg:' + listingEdit[1] + '/edit';
    var listingReport = /^lr_([0-9a-f]{12})$/.exec(p);   // LISTINGREPORT L4: lr_ = báo cáo hiệu quả một căn
    if (listingReport) return '/listings/tg:' + listingReport[1] + '/report';
    var m = /^(l|c|x)_([A-Za-z0-9_-]{1,64})$/.exec(p);
    if (m) {
      var id = m[2];
      if (m[1] === 'l' && /^[0-9a-f]{12}$/.test(id)) id = 'tg:' + id;   // mã căn là "tg:" + 12 ký tự hex; ':' không dùng được trong startapp
      if (m[1] === 'x' && /^[0-9a-f]{12}$/.test(id)) id = 'mr:' + id;
      if (m[1] === 'c' && /^[0-9a-f]{12}$/.test(id)) id = 'cli:' + id;
      return { l: '/listings/', c: '/clients/', x: '/xbroker/' }[m[1]] + id;
    }
    return '';
  }
})(window);
