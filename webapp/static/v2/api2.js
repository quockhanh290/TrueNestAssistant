/* TrueNest v2 - lớp gọi API duy nhất.
 * Tầng 2 trong 3 tầng. Không đụng DOM, không biết gì về giao diện; chỉ trả dữ liệu thuần.
 * Dùng được từ bất kỳ framework nào: window.TrueNestAPI.listings({...}) -> Promise<{items,total,limit,offset}>.
 *
 * Xác thực (theo đúng cách webapp/server.py đọc):
 *  - Chế độ dev: URL trang có ?demo=1&broker_id=X  -> chuyển tiếp hai tham số này cho mọi lời gọi.
 *    Server chỉ chấp nhận khi chạy với WEBAPP_DEV=1.
 *  - Trong Telegram: header X-Telegram-Init-Data = initData (server kiểm chữ ký).
 *  Cả hai đọc qua platform.js (TrueNestPlatform); tệp này không tự đọc đối tượng nền tảng hay địa chỉ trang.
 */
(function (root) {
  'use strict';

  /* ISOLATE 14/12: broker gate handlers (onTermsRequired / onGroupRequired / onAccountBlocked) are set by router.js in
   * App.start. Since OPENFAST the hub's first calls fly BEFORE that, so a 403 can arrive with no handler yet and was
   * dropped: a banned broker saw the generic error card. Keep the first such event and hand it over when the router
   * calls TrueNestAPI.flushGates() right after it installs the handlers. */
  var pendingGates = {};
  function fireGate(name, e) {
    root.setTimeout(function () {
      var api = root.TrueNestAPI;
      if (api && typeof api[name] === 'function') api[name](e); else if (!pendingGates[name]) pendingGates[name] = e;
    }, 0);
  }

  /* data = thân JSON máy chủ trả khi lỗi (có thể rỗng): form cần fields[], suggested_value, candidates[]... */
  function ApiError(status, code, message, data) {
    var e = new Error(message || code || ('HTTP ' + status));
    e.name = 'ApiError';
    e.status = status;
    e.code = code || '';
    e.data = data || {};
    /* FEEBLOCK: the broker has not agreed to the terms. Tell whoever listens (the router opens /terms); no DOM here. */
    if (status === 403 && (code === 'terms_required' || code === 'terms' || code === 'consent_required')) {
      fireGate('onTermsRequired', e);
    }
    /* GROUPGATE: the broker is not in the test group. The router opens /groupgate with the server's text; no DOM here. */
    if (status === 403 && code === 'group_required') {
      fireGate('onGroupRequired', e);
    }
    /* 06/12 account_blocked: a banned broker. The router opens /accountblocked; no DOM here. */
    if (status === 403 && code === 'account_blocked') {
      fireGate('onAccountBlocked', e);
    }
    /* RENTERGATE: the renter side is not open to this renter yet. The router opens /me/closed with the server's text; no DOM here. */
    if (status === 403 && code === 'renter_closed' && root.TrueNestAPI && typeof root.TrueNestAPI.onRenterClosed === 'function') {
      root.setTimeout(function () { root.TrueNestAPI.onRenterClosed(e); }, 0);
    }
    /* RENTERCONSENT: renter-specific consent must never open the broker terms screen. */
    if (status === 403 && code === 'renter_consent_required' && root.TrueNestAPI && typeof root.TrueNestAPI.onRenterConsentRequired === 'function') {
      root.setTimeout(function () { root.TrueNestAPI.onRenterConsentRequired(e); }, 0);
    }
    return e;
  }

  /** Mã ngẫu nhiên (UUID v4) cho header Idempotency-Key: mỗi form sinh một mã khi mở, thử lại thì gửi cùng mã. */
  function newKey() {
    var c = root.crypto;
    if (c && c.randomUUID) return c.randomUUID();
    var b = new Uint8Array(16);
    if (c && c.getRandomValues) c.getRandomValues(b); else for (var i = 0; i < 16; i++) b[i] = Math.floor(Math.random() * 256);
    b[6] = (b[6] & 0x0f) | 0x40; b[8] = (b[8] & 0x3f) | 0x80;
    var h = Array.prototype.map.call(b, function (x) { return (x < 16 ? '0' : '') + x.toString(16); }).join('');
    return h.slice(0, 8) + '-' + h.slice(8, 12) + '-' + h.slice(12, 16) + '-' + h.slice(16, 20) + '-' + h.slice(20);
  }

  function P() { return root.TrueNestPlatform; }
  /* Mã căn có dấu ':' (vd "tg:622fd3b0d39a"). Máy chủ không giải mã %3A trong đường dẫn nên giữ nguyên ':'. */
  function seg(id) { return encodeURIComponent(id).replace(/%3A/gi, ':'); }

  /* AVAIL L3: ba lệnh tạo link/trang chia sẻ. Máy chủ trả 422 availability_required kèm câu hỏi thì nhờ lớp giao diện
   * (API.onAvailability, tệp avail-sheet.js) hỏi rồi gửi lại với availability {mã căn: 'available'|'rented'}. Câu trả lời
   * được ghi vào chính body để lệnh dự phòng (prepare lỗi -> createShare) không hỏi lại. */
  function shareWrite(send, body, key) {
    function post(k) { return send(body, k); }
    return post(key || newKey()).catch(function (e) {
      var ask = root.TrueNestAPI && root.TrueNestAPI.onAvailability;
      if (!(e && e.status === 422 && e.code === 'availability_required' && e.data && e.data.question && ask)) throw e;
      var keys = {};
      return ask(e.data.question, function (rented) {
        var answers = {};
        (e.data.pending_ids || []).forEach(function (id) { answers[id] = rented.indexOf(id) >= 0 ? 'rented' : 'available'; });
        var sig = JSON.stringify(answers);
        body.availability = answers;
        if (!keys[sig]) keys[sig] = newKey();     /* thử lại đúng câu trả lời đó thì giữ khoá cũ */
        return post(keys[sig]).then(function (r) {
          if (rented.length && r) r.avail_removed = rented.slice();
          return r;
        }, function (err) {
          if (err && err.code === 'all_rented') wrote();     /* máy chủ đã chuyển các căn sang Đã thuê */
          else delete body.availability;
          throw err;
        });
      });
    });
  }

  /** Mô tả chế độ xác thực hiện tại, để giao diện nói được vì sao bị 401. */
  function authMode() { return P().authMode(); }

  var REQ_SCOPED = /^\/api\/renter\/(request|offers|debrief|stock|schedule|booked|contacts|kept|deal-check|history|review|followup)\//;
  function buildRequest(path, params) {
    var qs = new URLSearchParams();
    if (params) {
      Object.keys(params).forEach(function (k) {
        var v = params[k];
        if (v === undefined || v === null || v === '') return;
        qs.set(k, String(v));
      });
    }
    var headers = {};
    /* Ngon ngu khach da chon (hoac theo Telegram, roi en): may chu doi chu moi man theo gia tri nay. */
    /* LANGFIX 29/11: khach da tu chon thi header thang moi man. Chua chon: man gan yeu cau (REQ_SCOPED) khong gui, de may chu dung ngon ngu khach dang nhan bot; man khong gan yeu cau thi theo tu dong/Telegram. */
    if (P().userLanguage && String(path).indexOf('/api/renter/') === 0) {
      var chosen = P().chosenLanguage ? P().chosenLanguage() : '';
      if (chosen) headers['X-App-Lang'] = chosen;
      else if (!REQ_SCOPED.test(String(path))) headers['X-App-Lang'] = P().userLanguage();
    }
    var dev = P().authParams();
    if (dev) {
      qs.set('demo', '1');
      if (dev.broker_id) qs.set('broker_id', dev.broker_id);
    } else if (P().initData()) {
      headers['X-Telegram-Init-Data'] = P().initData();
    }
    var s = qs.toString();
    return { url: path + (s ? (path.indexOf('?') < 0 ? '?' : '&') + s : ''), headers: headers };
  }

  /* OPENPERF 14/12: do thoi gian mo app tren may that. Moc: api1s (lenh API dau tien roi di), api1 (tra loi dau tien ve),
   * hub (trang chinh ve xong, goi tu pages-hub.js), splash (man cho tat, goi tu index.html). Gui MOT lan (fetch keepalive,
   * cung header initData), sau khi trang chinh hien (+0,4 s cho moc splash) hoac sau 15 s (co to=1). Chi mo o trang chinh
   * '/', khong start_param; loi gui bo qua im lang. Chi so + chuoi ngan, khong du lieu ca nhan. */
  var perfMarks = {}, perfSent = false, perfOn = false;
  function perfNow() { var pf = root.performance; return pf && pf.now ? Math.round(pf.now()) : null; }
  function perfNote(name) { if (perfOn && !perfSent && perfMarks[name] === undefined) perfMarks[name] = perfNow(); }
  function perfSend(timedOut) {
    if (perfSent) return;
    perfSent = true;
    try {
      var body = P().openPerf ? P().openPerf() : {};
      ['api1s', 'api1', 'hub', 'splash'].forEach(function (k) { if (perfMarks[k] !== undefined) body[k] = perfMarks[k]; });
      body.to = timedOut ? 1 : 0;
      Object.keys(body).forEach(function (k) { if (body[k] === null || body[k] === undefined) delete body[k]; });
      var r = buildRequest('/api/perf/open');
      r.headers['Content-Type'] = 'application/json';
      var p = root.fetch(r.url, { method: 'POST', headers: r.headers, body: JSON.stringify(body), keepalive: true });
      if (p && p.then) p.then(null, function () {});
    } catch (e) { /* do khong duoc chan viec gi */ }
  }
  function perfStart() {
    try {
      var p = P();
      if (!root.fetch || p.path() !== '/' || (p.startParam && p.startParam()) || !(p.authParams() || p.initData())) return;
      perfOn = true;
      root.setTimeout(function () { perfSend(true); }, 15000);
    } catch (e) { perfOn = false; }
  }

  var writeVersion = 0;
  /* WIDE-REFRESH 08/12: sau mỗi lệnh ghi thành công báo lớp trên (router) qua API.onWrite, để danh sách đang hiện
   * cạnh chi tiết ở màn rộng được nạp lại. Chỉ gọi hàm, không đụng DOM. */
  function wrote() {
    writeVersion++;
    var api = root.TrueNestAPI;
    if (api && typeof api.onWrite === 'function') { try { api.onWrite(writeVersion); } catch (e) { /* không làm hỏng lệnh ghi */ } }
  }
  var listingCodesCache = null, listingCodesRequest = null;
  var areaOptionsCache = null, areaOptionsRequest = null;

  /* Ra soat khach thue 15/11: loader goi prefetchRenter() ngay khi api2.js chay xong (song song voi viec tai
   * phan ma con lai), nen lenh doc du lieu + chu giao dien da bay san luc trang mo. Chi dung MOT lan, toi da
   * 20 giay; khong khop url (bo loc, request khac) thi di duong thuong. Chu giao dien khong doi trong mot phien
   * nen nho theo url, man sau mo khong phai hoi lai. */
  var preCache = {}, textsMemo = {}, prefetching = false, inflight = {};
  function request(method, path, params, body, extraHeaders) {
    if (method === 'GET' && !extraHeaders) {
      var key = buildRequest(path, params).url;
      var hit = preCache[key];
      if (hit && !prefetching) {
        delete preCache[key];
        if (Date.now() - hit.t < 20000) {
          /* OPENFAST 14/12: lenh doc san con dang bay thi trang thu hai hoi cung GET (router + trang chinh deu hoi
           * /api/profile) dung chung no, nhu luat RANUT ben duoi, khong gui lenh thu hai. */
          var hk = key + '#' + writeVersion;
          if (!inflight[hk]) {
            inflight[hk] = hit.p;
            var hsettle = function () { if (inflight[hk] === hit.p) delete inflight[hk]; };
            hit.p.then(hsettle, hsettle);
          }
          return hit.p;
        }
      }
      if (prefetching) {
        var started = doRequest(method, path, params, body, extraHeaders);
        preCache[key] = { t: Date.now(), p: started };
        started.then(null, function () {});
        return started;
      }
      /* RANUT 08/12: hai trang hỏi cùng một GET khi đang chờ (lúc mở app /api/profile 2 lần) -> dùng chung một lệnh.
         Khoá kèm writeVersion: GET gửi sau một lệnh ghi không nhận kết quả cũ. */
      var fk = key + '#' + writeVersion;
      if (inflight[fk]) return inflight[fk];
      var pending = doRequest(method, path, params, body, extraHeaders);
      inflight[fk] = pending;
      var settle = function () { if (inflight[fk] === pending) delete inflight[fk]; };
      pending.then(settle, settle);
      return pending;
    }
    return doRequest(method, path, params, body, extraHeaders);
  }
  function textsGet(path) {
    if (!textsMemo[path]) {
      textsMemo[path] = request('GET', path).then(function (data) { return data; }, function () {
        /* Lay chu that bai (mat mang/may chu loi): tra chu du phong de man van co chu o moi trang thai,
         * khong nho lai de lan sau con thu hoi. Loi cua DU LIEU van la loi that, do trang tu xu ly. */
        delete textsMemo[path];
        var FB = root.TrueNestRenterFallback, tail = String(path).split('/').pop();
        return { texts: FB ? FB.texts(tail.split('-').pop()) : {}, fallback: true };
      });
    }
    return textsMemo[path];
  }
  function prefetchRenter(path) {
    var m, id;
    function run(fn) { prefetching = true; try { fn(); } catch (e) { /* khong lam hong viec mo man */ } prefetching = false; }
    try {
      if (path === '/me') run(function () { API.renterHubTexts(); API.renterMe(''); });
      else if (path === '/me/profile') run(function () { API.renterHubTexts(); API.renterProfile(); });
      else if ((m = /^\/(request|kho|debrief)\/([^/]+)$/.exec(path))) {
        /* RENTSPEED 09/12: Yeu cau / Kho / Debrief hoi du lieu + chu ngay khi api2.js san sang (truoc: cho dung xong ma trang moi hoi). */
        id = decodeURIComponent(m[2]);
        run(function () {
          if (m[1] === 'request') { API.renterTexts(); API.renterRequest(id); }
          else if (m[1] === 'kho') { API.renterKhoTexts(); API.renterStock(id); }
          else { API.renterDebriefTexts(); API.renterDebrief(id); }
        });
      }
      else if ((m = /^\/(offers|schedule|booked|contacts|kept|history)\/([^/]+)$/.exec(path))) {
        id = decodeURIComponent(m[2]);
        run(function () {
          if (m[1] === 'offers') { API.renterTexts(); API.renterOffers(id); }
          else if (m[1] === 'history') API.renterHistory(id);
          else {
            API.renterScheduleTexts();
            if (m[1] === 'schedule') API.renterSchedule(id);
            else if (m[1] === 'booked') API.renterBooked(id);
            else if (m[1] === 'contacts') API.renterContacts(id);
            else API.renterKept(id);
          }
        });
      }
    } catch (e) { prefetching = false; }
  }

  /* OPENFAST 14/12: trang chinh moi gioi hoi bot-status + profile + today + terms chi SAU KHI tai va chay xong ~78 tep ma
   * (do staging 14/12: 1,2 s khong co lenh nao toi may chu). Loader goi ham nay ngay khi api2.js chay xong, nen bon lenh do
   * bay song song voi viec tai ma; trang dung lai qua preCache (cung url, toi da 20 giay, mot lan). Chi trang chinh, khong
   * co start_param (start_param chon man khac). Lenh nao khong ai dung thi het han, khong ghi gi. */
  function prefetchBroker(path) {
    try {
      if (path !== '/' || (P().startParam && P().startParam())) return;
      prefetching = true;
      try { API.botStatus(false); API.profile(); API.today(); API.terms(); } catch (e) { /* khong lam hong viec mo man */ }
      prefetching = false;
    } catch (e) { prefetching = false; }
  }

  /* LANGFIX2: lan dau (chua chon, chua co ngon ngu tu dong) hoi may chu ngon ngu bot truoc MOI lenh /api/renter/ khac,
   * nen khong man nao ve chu bang ngon ngu Telegram roi moi doi. Co ngon ngu khac thi nap + tai lai (lenh treo, khong ve gi). */
  var langGate = null, langDone = false;
  /* Chu giao dien chon ngon ngu LUC GOI (sau cong ngon ngu), khong luc tao ham: neu cong dang hoi may chu thi doi. */
  function afterLang(fn) { var gate = langProbe('/api/renter/texts'); return gate ? gate.then(fn) : fn(); }
  function langProbe(path) {
    var p = P();
    if (!p.userLanguage || !p.autoLanguage || String(path).indexOf('/api/renter/') !== 0 || path === '/api/renter/lang') return null;
    if (langDone || p.chosenLanguage() || p.autoLanguage()) return null;
    if (!langGate) {
      var asked = doRequest('GET', '/api/renter/lang', null, undefined, { 'X-App-Lang': '' }).then(function (d) {
        var lang = d && d.lang;
        /* RENTSPEED 09/12: doi ngon ngu ngay tai cho (khong tai lai trang, truoc +5 s): chua lenh nao ve chu, lenh sau tinh lai theo ngon ngu moi. */
        if (lang && !p.adoptLanguage(lang, true)) p.settleLanguage(lang);
      }, function () { /* khong hoi duoc: de lenh that tu bao loi cua no */ });
      var cap = new Promise(function (ok) { setTimeout(ok, 3000); });   /* tran thoi gian: cong khong bao gio giu lenh qua 3 giay */
      langGate = Promise.race([asked, cap]).then(function () { langDone = true; });
    }
    return langGate;
  }
  /* ADMINFIX 06/12: moi lan deploy, webapp tat ~5 giay (06/12 16:29:43-16:29:47 VN); cloudflared tra 502 voi than
   * HTML cua Cloudflare, khong phai JSON cua may chu. Chi truong hop nay (502/503 khong co than JSON = may chu chua
   * nghe, lenh chua toi) moi thu lai sau 1, 2, 3 giay (tong 6 giay), cho GET, PUT, DELETE hoac lenh co Idempotency-Key.
   * Mat mang / 504 giu nguyen: bao loi ngay (lenh co the da toi may chu; man tu hien trang thai loi mang).
   * Loi 502/503 co than JSON la cau tra loi that cua may chu (vd bill_send_failed): khong thu lai. */
  var RESTART_WAITS = [1000, 2000, 3000, 4000, 5000];   /* EDGERETRY vong 6: 15 giay, phu cua so 5-10 giay Cloudflare bo ket noi ban bi treo */
  function waitMs(ms) {
    var st = typeof root.setTimeout === 'function' ? root.setTimeout : setTimeout;
    return new Promise(function (resolve) { st(resolve, ms); });
  }
  function fetchThroughRestart(url, init) {
    var m = init.method, keyed = !!(init.headers && init.headers['Idempotency-Key']);
    var safe = m === 'GET' || m === 'PUT' || m === 'DELETE' || keyed;
    var tries = 0, netTries = 0;
    function again() { return waitMs(RESTART_WAITS[tries++]).then(once); }
    /* EDGERETRY 10/12 (vong 8 tach hai truong hop): (1) May chu/duong ham (502/503/530 khong co than JSON): bac thang 15 giay o tren,
     * vi do la luc Cloudflare chua bo ket noi ban cu (5-10 giay). (2) fetch LOI (TypeError: mat mang ngay o trinh duyet, khong toi duoc
     * Cloudflare): chi thu lai GET MOT lan sau 1 giay, va CHI thu khi trinh duyet bao navigator.onLine === true (offline hoac khong co navigator: man loi hien ngay) - cho 15 giay luc
     * dang mat mang that la qua lau; duong ham doi ban khong gay loi fetch, no tra 5xx. Lenh ghi gap loi mang van bao ngay. */
    var NET_WAITS = [1000];
    function once() {
      return fetch(url, init).then(function (res) {
        return res.text().then(function (txt) {
          var json = false;
          if (txt) { try { json = typeof JSON.parse(txt) === 'object'; } catch (e) { json = false; } }
          if (safe && !json && (res.status === 502 || res.status === 503 || res.status === 530) && tries < RESTART_WAITS.length) return again();
          return { res: res, txt: txt };
        });
      }, function (err) {
        if (m === 'GET' && netTries < NET_WAITS.length && typeof navigator !== 'undefined' && navigator.onLine === true) return waitMs(NET_WAITS[netTries++]).then(once);
        throw err;
      });
    }
    return once();
  }
  function doRequest(method, path, params, body, extraHeaders) {
    var gate = langProbe(path);
    if (gate) return gate.then(function () { return doRequest(method, path, params, body, extraHeaders); });
    var r = buildRequest(path, params);
    var init = { method: method, headers: r.headers };
    perfNote('api1s');
    if (extraHeaders) Object.keys(extraHeaders).forEach(function (k) { init.headers[k] = extraHeaders[k]; });
    /* body null = không có thân (BROKERKHO-GROUPS 04/12): JSON.stringify(null) = "null", máy chủ trả 400 body_must_be_object. */
    if (body !== undefined && body !== null) {
      init.headers['Content-Type'] = 'application/json';
      init.body = JSON.stringify(body);
    }
    return fetchThroughRestart(r.url, init).then(function (got) {
      var res = got.res;
      perfNote('api1');
      return Promise.resolve(got.txt).then(function (txt) {
        var data = null;
        if (txt) { try { data = JSON.parse(txt); } catch (e) { data = null; } }
        if (!res.ok) {
          throw ApiError(res.status, data && data.error, data && (data.error_vi || data.error), data);
        }
        /* Every successful non-GET response can have changed data shown by a
         * page lower in the router stack.  Keep this state here: API is the
         * sole HTTP layer and deliberately has no knowledge of the DOM. */
        if (method !== 'GET') wrote();
        /* LANGFIX 29/11: man gan yeu cau tra ve ngon ngu cua yeu cau; khach chua chon thi app theo no (nap vao 'tu dong', tai lai mot lan). */
        if (method === 'GET' && data && data.lang && REQ_SCOPED.test(String(path))) {
          var P2 = P();
          if (P2.adoptLanguage && P2.chosenLanguage && !P2.chosenLanguage() && P2.adoptLanguage(data.lang)) return new Promise(function () {});   /* trang dang tai lai: khong ve gi bang ngon ngu cu */
        }
        return data == null ? {} : data;
      });
    }, function () {
      throw ApiError(0, 'network', 'Không kết nối được máy chủ');
    });
  }

  function uploadPhoto(file) { return uploadBytes('/api/photos', file); }

  function uploadBytes(path, file) {
    var r = buildRequest(path);
    var init = { method: 'POST', headers: r.headers, body: file };
    init.headers['Content-Type'] = file.type || 'application/octet-stream';
    return fetch(r.url, init).then(function (res) {
      return res.text().then(function (txt) {
        var data = null; try { data = txt ? JSON.parse(txt) : null; } catch (e) { data = null; }
        if (!res.ok) throw ApiError(res.status, data && data.error, data && (data.error_vi || data.error), data);
        wrote(); return data || {};
      });
    }, function () { throw ApiError(0, 'network', 'Không kết nối được máy chủ'); });
  }

  /** Poll the renter schedule briefly after Telegram says a contact was shared.
   * The bot receives that contact asynchronously, so the first GET may still be empty. */
  function waitForRenterContact(id, attempts, delay) {
    var left = Math.max(1, Number(attempts) || 12), pause = Math.max(50, Number(delay) || 500);
    function poll() {
      return request('GET', '/api/renter/schedule/' + seg(id)).then(function (data) {
        left--;
        if (data.shared_phone || left <= 0) return data;
        return new Promise(function (resolve) { root.setTimeout(resolve, pause); }).then(poll);
      });
    }
    return poll();
  }

  var API = {
    ApiError: ApiError,
    authMode: authMode,
    newKey: newKey,
    writeVersion: function () { return writeVersion; },
    onWrite: null,
    botStatus: function (renterMode) {
      return request('GET', renterMode ? '/api/renter/bot-status' : '/api/bot-status');
    },

    /** GET /api/listings -> { items, total, limit, offset, filter_groups }.
     *  params: q, bedrooms ('studio'|'2'|'3+'), status, min_price, max_price, district,
     *          pet_friendly ('true'), furnishing, min_area, min_score, ids (<=20), limit (<=100), offset */
    listings: function (params) { return request('GET', '/api/listings', params); },
    /* Mọi căn của MG theo trang 100 (máy chủ trần limit 100), tới đủ total; dùng cho màn cần đủ căn (Trang kho: Căn ẩn, Nhóm).
     * Trần 50 trang để không lặp vô hạn nếu máy chủ trả total sai. */
    listingsAll: function (params) {
      var out = [];
      function page(offset) {
        var q = {}; Object.keys(params || {}).forEach(function (k) { q[k] = params[k]; });
        q.limit = 100; q.offset = offset;
        return request('GET', '/api/listings', q).then(function (r) {
          var items = (r && (r.items || r.listings)) || [];
          out = out.concat(items);
          var total = r && typeof r.total === 'number' ? r.total : null;
          if (items.length === 100 && (total === null || out.length < total) && offset < 4900) return page(offset + 100);
          return out;
        });
      }
      return page(0);
    },
    /** includeStale: true -> include_stale=1, false -> include_stale=0 (the picker's "Hiện cả căn cũ" switch); omitted -> server default (only fresh listings, OLDDEFAULT 10/11). */
    sendListings: function (clientId, includeStale) {
      var q = {}; if (clientId) q.client_id = clientId;
      if (includeStale === true || includeStale === false) q.include_stale = includeStale ? '1' : '0';
      return request('GET', '/api/send/listings', Object.keys(q).length ? q : null);
    },
    sendClients: function (ids) {
      var query = (ids || []).map(function (id) { return encodeURIComponent(id); }).join(',');
      return request('GET', '/api/send/clients' + (query ? '?ids=' + query : ''));
    },
    sendPreview: function (body) { return request('POST', '/api/send/preview', null, body); },
    /** GET /api/listing/<id> -> bản chi tiết (có phone, available_from, address...). */
    listing: function (id) { return request('GET', '/api/listing/' + seg(id)); },
    listingLink: function (id, key, lang) { return shareWrite(function (b, k) { return request('POST', '/api/listing/' + encodeURIComponent(id).replace(/%3A/gi, ':') + '/link', null, b, { 'Idempotency-Key': k }); }, lang ? { lang: lang } : {}, key); },
    /** AVAIL L3: cài đặt «Khi chia sẻ căn cho khách». GET -> { mode: ask|auto|off, title, options:[{key,label,hint?}] }. */
    shareMode: function (lang) { return request('GET', '/api/share-mode', lang ? { lang: lang } : null); },
    setShareMode: function (mode) { return request('PUT', '/api/share-mode', null, { mode: mode }); },
    /** One cached code table for every listing form and display surface. */
    listingCodes: function () {
      if (listingCodesCache) return Promise.resolve(listingCodesCache);
      if (!listingCodesRequest) listingCodesRequest = request('GET', '/api/listing-codes').then(function (data) {
        listingCodesCache = data.fields || {}; return listingCodesCache;
      }, function (e) { listingCodesRequest = null; throw e; });
      return listingCodesRequest;
    },
    areaOptions: function () {
      if (areaOptionsCache) return Promise.resolve(areaOptionsCache);
      if (!areaOptionsRequest) areaOptionsRequest = request('GET', '/api/area-options').then(function (data) {
        areaOptionsCache = data || { districts: [], wards: [] }; return areaOptionsCache;
      }, function (e) { areaOptionsRequest = null; throw e; });
      return areaOptionsRequest;
    },

    /** GET /api/location-suggest?kind=street|building&q= -> { items: [{ name, value }] } (tối đa 5, gợi ý từ danh mục bản đồ). */
    locationSuggest: function (kind, query) {
      return request('GET', '/api/location-suggest?kind=' + encodeURIComponent(kind) + '&q=' + encodeURIComponent(query == null ? '' : query));
    },

    /** GET /api/today -> { registered, bot_link?, date, viewings[], followups[], stale_listings{count,window_days}, counts{listings,clients,viewings_upcoming,xbroker_pending}, status_counts }
     *  Phía máy chủ (phiên G) có thể chưa có: khi đó ApiError.status === 404 và từng khối hiện "chưa có dữ liệu". */
    today: function (seen) { return request('GET', '/api/today' + (seen ? '?seen=' + encodeURIComponent(seen) : '')); },   /* H7: seen=dashboard|brief */
    /** MARKET L5: bản tin đã cắt theo gói ở máy chủ; giao diện không tự suy lại thẻ. */
    market: function () { return request('GET', '/api/market'); },
    marketLookup: function (district, bed) { return request('GET', '/api/market/lookup', { district: district, bed: bed }); },
    /* NENLAM9 12/12: đếm bấm nút thẻ «Nên làm» (đã bấm thì thẻ nghỉ 7 ngày). */
    marketOpen: function (kind, key) { return request('POST', '/api/market/open', null, { kind: kind, key: key }); },
    pay: function () { return request('GET', '/api/pay'); },
    credit: function () { return request('GET', '/api/credit'); },
    /** SPONSOR2: GET /api/sponsor/pick/<mr> -> { state, available, listings[], summary, pn, price_vnd }; POST /api/sponsor/send/<mr> {listing_id} -> { ok, available } */
    sponsorPick: function (mr) { return request('GET', '/api/sponsor/pick/' + seg(mr)); },
    sponsorSend: function (mr, listingId) { return request('POST', '/api/sponsor/send/' + seg(mr), null, { listing_id: listingId }); },
    /** SPONSOR2: POST /api/renter/sponsored {on} -> { ok, on } (the renter's tick box, same row as the bot) */
    renterSponsored: function (on) { return request('POST', '/api/renter/sponsored', null, { on: !!on }); },
    /** CONSENTGATE: terms state, versioned legal documents, and explicit two-checkbox acceptance. */
    terms: function () { return request('GET', '/api/terms'); },
    legal: function (kind, lang) { return request('GET', '/api/legal', { doc: kind, lang: lang || 'vi' }); },
    acceptTerms: function (body) { return request('POST', '/api/terms/accept', null, body); },
    payBill: function (file, manual) { return uploadBytes('/api/pay/bill' + (manual ? '?manual=1' : ''), file); },
    creditTopup: function (amount, file) { return uploadBytes('/api/credit/topup?amount=' + encodeURIComponent(amount), file); },
    /** GET /api/post/<id>?lang=vi -> { lang, text, ... } */
    post: function (id, lang) { return request('GET', '/api/post/' + seg(id), { lang: lang || 'vi' }); },
    /** GET /api/shares[?client_id=] -> { shares: [{token,title,client_id,client_name,listing_count,view_count,booking_count,created_at,expires_at,cancelled,expired}] } (404 khi khách không phải của mình) */
    shares: function (clientId) { return request('GET', '/api/shares', clientId ? { client_id: clientId } : null); },
    share: function (token) { return request('GET', '/api/share/' + seg(token)); },
    /** GET /api/xbroker -> { requests: [{id,summary,urgency,response_count,max_responders,created_at,budget_max,bedrooms,district}], trial } */
    xbroker: function () { return request('GET', '/api/xbroker'); },
    /** GET /api/xbroker/mine -> { requests:[{id,client_id,client_name,summary,request_state,days_left,proposed_total,created_at}] }. */
    xbrokerMine: function () { return request('GET', '/api/xbroker/mine'); },
    /** POST /api/xbroker/<request>/hold -> { kind:'held'|'already'|'full', slot_minutes_left }. Idempotency-Key làm thao tác giữ chỗ an toàn khi chạm lại. */
    holdXbroker: function (requestId, key) { return request('POST', '/api/xbroker/' + seg(requestId) + '/hold', null, {}, { 'Idempotency-Key': key || newKey() }); },
    /** GET /api/profile -> { name, phone, zalo, facebook (chuỗi rỗng khi chưa đặt), pronoun, tier, score, completeness, freshness, ..., stats } */
    profile: function () { return request('GET', '/api/profile'); },
    /** PUT /api/admin/test-tier { tier:'free'|'pro'|'max' } — owner-only test switch. */
    setTestTier: function (tier) { return request('PUT', '/api/admin/test-tier', null, { tier: tier }); },
    /** GET /api/admin/settings -> { groups:[{id,label_vi,items[]}], audit[], cache_seconds } (chỉ admin; người khác 403). */
    adminSettings: function () { return request('GET', '/api/admin/settings'); },
    /** B8: GET /api/admin/reviews?days=N -> { brokers[] }; GET /api/admin/reviews/<broker>?days=N -> { reviews[] } (admin only). */
    adminReviews: function (days) { return request('GET', '/api/admin/reviews', days ? { days: days } : null); },
    adminReview: function (broker, days) { return request('GET', '/api/admin/reviews/' + seg(broker), days ? { days: days } : null); },
    /** KHOREVIEW2 L1b/L2/L3 (chỉ admin): chấm cặp kho, tin cũ, số liệu. Máy chủ kiểm quyền; 403 nếu không phải admin. */
    adminKhoReview: function () { return request('GET', '/api/admin/khoreview'); },
    adminKhoPair: function (a, b, shown) { return request('GET', '/api/admin/khoreview/pair', { a: a, b: b, shown: shown || undefined }); },
    adminKhoLabeled: function (label) { return request('GET', '/api/admin/khoreview/labeled', { label: label || 'all' }); },
    adminKhoLabel: function (a, b, label) { return request('POST', '/api/admin/khoreview/label', null, { a: a, b: b, label: label }); },
    adminKhoPreview: function (body) { return request('POST', '/api/admin/khoreview/preview', null, body); },
    adminKhoPublish: function (body) { return request('POST', '/api/admin/khoreview/publish', null, body); },
    adminKhoUnmerge: function (body) { return request('POST', '/api/admin/khoreview/unmerge', null, body); },
    /** ZALOQR: GET /api/admin/zalo/qr -> { status:'unpaired'|'pairing'|'paired'|'failed'|'offline', qr_png_b64, expires_in_s } (admin only; QR only in memory). */
    adminZaloQr: function () { return request('GET', '/api/admin/zalo/qr'); },
    /** ZALOQR: POST /api/admin/zalo/pair -> { status } (admin only; starts QR pairing on the Zalo bridge). */
    adminZaloPair: function () { return request('POST', '/api/admin/zalo/pair', null, {}); },
    adminKhoStock: function () { return request('GET', '/api/admin/khostock'); },
    adminKhoAge: function () { return request('GET', '/api/admin/khoage'); },
    adminKhoHold: function (body) { return request('POST', '/api/admin/khoage/hold', null, body); },
    adminTimelinePairs: function (q, brokerId) { var o = {}; if (q) o.q = q; if (brokerId) o.broker_id = brokerId; return request('GET', '/api/admin/timeline/pairs', q || brokerId ? o : null); },
    adminRenewalMismatches: function () { return request('GET', '/api/admin/renewal-mismatches'); },
    adminTimeline: function (requestId, brokerId) { return request('GET', '/api/admin/timeline', { request_id: requestId, broker_id: brokerId }); },
    adminTimelineNudge: function (requestId, brokerId) { return request('POST', '/api/admin/timeline/nudge', null, { request_id: requestId, broker_id: Number(brokerId) }); },
    adminBrokers: function (params) { return request('GET', '/api/admin/brokers', params || null); },
    adminBroker: function (id) { return request('GET', '/api/admin/brokers/' + encodeURIComponent(id)); },
    adminBrokerChart: function (id) { return request('GET', '/api/admin/brokers/' + encodeURIComponent(id) + '/chart'); },
    /* PILOTTRACK 06/12: tien do nhom thu nghiem (chi admin, chi doc) */
    adminPilot: function () { return request('GET', '/api/admin/pilot'); },
    adminPilotOne: function (id) { return request('GET', '/api/admin/pilot/' + encodeURIComponent(id)); },
    /* PILOTBUG 06/12: tien do cua chinh moi gioi, bao loi va quan tri bao loi. */
    pilotMe: function () { return request('GET', '/api/pilot/me'); },
    bugMeta: function () { return request('GET', '/api/bugs/meta'); },
    createBug: function (body, key) { return request('POST', '/api/bugs', null, body, { 'Idempotency-Key': key || newKey() }); },
    myBugs: function () { return request('GET', '/api/bugs/mine'); },
    myBug: function (id) { return request('GET', '/api/bugs/mine/' + encodeURIComponent(id)); },
    adminBugs: function (status) { return request('GET', '/api/admin/bugs', status ? { status: status } : null); },
    adminBug: function (id) { return request('GET', '/api/admin/bugs/' + encodeURIComponent(id)); },
    updateAdminBug: function (id, body, key) { return request('PUT', '/api/admin/bugs/' + encodeURIComponent(id), null, body, { 'Idempotency-Key': key || newKey() }); },
    /* HOTRO 07/12: phiếu hỗ trợ. Mọi POST gửi Idempotency-Key (form sinh một mã khi mở, Gửi lại dùng cùng mã). */
    supportMeta: function () { return request('GET', '/api/support/meta'); },
    mySupport: function () { return request('GET', '/api/support'); },
    mySupportTicket: function (id) { return request('GET', '/api/support/' + seg(id)); },
    createSupport: function (body, key) { return request('POST', '/api/support', null, body, { 'Idempotency-Key': key || newKey() }); },
    addSupportMessage: function (id, body, key) { return request('POST', '/api/support/' + seg(id) + '/messages', null, body, { 'Idempotency-Key': key || newKey() }); },
    uploadSupportPhoto: function (file) { return uploadBytes('/api/photos?purpose=support', file); },
    adminSupport: function (status) { return request('GET', '/api/admin/support', status ? { status: status } : null); },
    adminSupportTicket: function (id) { return request('GET', '/api/admin/support/' + seg(id)); },
    updateAdminSupport: function (id, body, key) { return request('POST', '/api/admin/support/' + seg(id), null, body, { 'Idempotency-Key': key || newKey() }); },
    /* OPSLOG 06/12: nhat ky van hanh (chi admin, chi doc); params: tab, level, source, broker, since, result, limit */
    adminOps: function (params) { return request('GET', '/api/admin/ops', params || null); },
    adminOpsOne: function (id) { return request('GET', '/api/admin/ops/' + encodeURIComponent(id)); },
    adminKhoMetrics: function (days) { return request('GET', '/api/admin/khometrics', { days: days || 30 }); },
    /** PUT /api/admin/settings { key, value[, notify_waitlist] } -> { key, old, new, changed[, rentwait_queued] }.
     *  RENTWAIT 13/12: extra.notify_waitlist=true only after the admin confirmed «Mở cho tất cả» (RENTERGATE_MODE 3). */
    putAdminSetting: function (key, value, extra) {
      var body = { key: key, value: value };
      if (extra && extra.notify_waitlist === true) body.notify_waitlist = true;
      return request('PUT', '/api/admin/settings', null, body);
    },
    /** PUT /api/admin/settings { key, reset:true } -> về mặc định. */
    resetAdminSetting: function (key) { return request('PUT', '/api/admin/settings', null, { key: key, reset: true }); },

    /** GET /api/client/<id> -> chi tiết khách + viewings[] */
    client: function (id) { return request('GET', '/api/client/' + seg(id)); },
    /** GET /api/referral -> { link, invited, qualified, needed, reward_months_active, max_stack } */
    referral: function () { return request('GET', '/api/referral'); },
    /** SECSCREEN 15/12: GET /api/secretary/auto -> { enabled, wait_minutes, hours:{start,end}|null, scope:{greet,ask,match}, greet_text, greet_max, greet_default:{vi,en},
     *  notify_silent, wait_min, wait_max, premium, tier_locked, connected, stale_count, fresh_ui }.  PUT cùng đường dẫn nhận từng phần (enabled, wait_minutes, hours|null, scope:{...}, greet_text, notify_silent);
     *  gói Miễn phí: 403 { error:'tier_required' }. */
    secretaryAuto: function () { return request('GET', '/api/secretary/auto'); },
    setSecretaryAuto: function (patch) { return request('PUT', '/api/secretary/auto', null, patch); },
    /** GET /api/notify/prefs -> { prefs: [{key,label,enabled}] } */
    notifyPrefs: function () { return request('GET', '/api/notify/prefs'); },

    /** GET /api/clients -> { clients: [...] } */
    clients: function (status) { return request('GET', '/api/clients', status ? { status: status } : null); },
    /** GET /api/viewings?scope=upcoming|past|all -> { viewings:[{id,client_id,client_name,listing_ids,scheduled_at,status,status_vi,notes,listing_titles,address}], awaiting_feedback:[...] }.
     *  Cần gói Pro: 403 { error:'tier_required', error_vi, feature, required_tier }. */
    viewings: function (scope) { return request('GET', '/api/viewings', scope ? { scope: scope } : null); },
    /** GET /api/deals -> { month, month_total (hoa hồng MỌI deal của tháng), fee_paid_vnd, fee_owed_vnd, closed: [đã trả phí sàn], negotiating: [còn nợ phí sàn] };
     *  months=1..12 -> { by_month:[{month,total_commission_vnd,fee_paid_vnd,fee_owed_vnd,paid_*,owed_*}] }. Gói Free: 403 { error:'tier_required', error_vi, feature, required_tier }. */
    deals: function (month, months) {
      var params = {};
      if (month) params.month = month;
      if (months) params.months = months;
      return request('GET', '/api/deals', Object.keys(params).length ? params : null);
    },

    /** GET /api/client/<id>/matches?include_stale=1 -> { client:{id,name,budget_min,budget_max,bedrooms,district,property_type}, total, include_stale,
     *  items:[listing_summary + match_score (0-100, đã nhân hệ số độ mới), savings_vnd, age_days, freshness_label, warning_label (null | câu cảnh báo của máy chủ)],
     *  hidden_draft_count, hidden_stale_count (quá 60 ngày), hidden_budget_floor_count, hidden:{hard:{}, stale:n} } */
    clientMatches: function (id, includeStale, like) {
      var q = includeStale ? { include_stale: '1', limit: 100 } : { limit: 100 };
      if (like) q.like = like;   // VIEWINGTIME 1b: khách chưa có nhu cầu -> căn tương tự căn này
      return request('GET', '/api/client/' + seg(id) + '/matches', q);
    },
    clientViewingListings: function (id) { return request('GET', '/api/client/' + seg(id) + '/viewing-listings'); },
    /** GET /api/listing/<id>/clients -> { count, items:[{id,name,status,urgency,match_score}] } (khách còn mở, xếp theo điểm khớp) */
    listingClients: function (id) { return request('GET', '/api/listing/' + seg(id) + '/clients'); },
    /** GET /api/share-bookings -> { items:[{id,token,link,listing_id,listing_title,name,phone,preferred_date,note,created_at,share_view_count}] } */
    shareBookings: function () { return request('GET', '/api/share-bookings'); },
    /** POST /api/listing/<id>/softreq { answers:{ key: 'y'|'n'|'u' } } -> { answers }. SOFTREQ: chỉ chủ căn ghi; người khác nhận 404. */
    setSoftreq: function (listingId, answers) { return request('POST', '/api/listing/' + seg(listingId) + '/softreq', null, { answers: answers }); },
    /** GET /api/propose/<request_id> -> { request, has_slot, slot_released:false, can_release, propose_cooldown_until, already_submitted, listings[], failed_summary, stale_count, max_listings }. Chỉ đọc, không có tác dụng phụ. */
    propose: function (requestId) { return request('GET', '/api/propose/' + seg(requestId)); },
    /** POST /api/propose/<request_id>/release -> { released }. */
    releasePropose: function (requestId) { return request('POST', '/api/propose/' + seg(requestId) + '/release'); },
    declineLead: function (requestId) { return request('POST', '/api/propose/' + seg(requestId) + '/decline'); },
    /** POST /api/propose/<request_id> { listing_ids } -> { ok, submitted_count, submitted_ids }. Lỗi: 403 propose_cooldown|no_slot, 410 expired, 422 no_eligible, 404 (error_vi là câu cho người dùng). Idempotency-Key giữ kết quả khi gửi lại. */
    submitPropose: function (requestId, listingIds, key, availability) { return request('POST', '/api/propose/' + seg(requestId), null, availability ? { listing_ids: listingIds, availability: availability } : { listing_ids: listingIds }, { 'Idempotency-Key': key || newKey() }); },
    /** GET /api/premium/status -> { tier, tier_expires_at, pending:{id,tier_requested,created_at}|null, trials:{feature:{remaining,limit}}, plans:[{tier,price_vnd,benefits_vi[],transfer_info}] } */
    premiumStatus: function () { return request('GET', '/api/premium/status'); },
    /** Cài đặt › Nối Zalo / WhatsApp (v3, Khanh 27/11): trạng thái, lấy mã nối, huỷ nối. channel: 'zalo' | 'whatsapp'. */
    bridges: function () { return request('GET', '/api/bridges'); },
    helpCommands: function () { return request('GET', '/api/help'); },
    bridgeCode: function (channel) { return request('POST', '/api/bridges/code', null, { channel: channel }); },
    bridgeUnlink: function (channel) { return request('POST', '/api/bridges/unlink', null, { channel: channel }); },
    /** LINKQR: POST /api/bridges/send { channel } -> bot gửi nút + QR vào chat Telegram; trả mã đang dùng + link. */
    bridgeSend: function (channel) { return request('POST', '/api/bridges/send', null, { channel: channel }); },
    startPersonalTrial: function (key) { return request('POST', '/api/premium/trial', null, {}, { 'Idempotency-Key': key || newKey() }); },
    /** GET /api/trial/<feature> -> { feature, allowed, remaining (-1 = không giới hạn), limit, required_tier } */
    trial: function (feature) { return request('GET', '/api/trial/' + seg(feature)); },
    /** PUT /api/notify/prefs { pref, enabled } -> { ok, pref, enabled }. (Mã máy chủ đọc khoá "enabled", không phải "value" như đặc tả.) */
    setNotifyPref: function (pref, enabled) { return request('PUT', '/api/notify/prefs', null, { pref: pref, enabled: !!enabled }); },
    setNotifyQuiet: function (quiet) { return request('PUT', '/api/notify/prefs', null, { pref: 'quiet', enabled: quiet }); },

    /* ---------- lệnh ghi (docs/design/api-writes-2026-10-17.md). POST bắt buộc header Idempotency-Key. ---------- */
    /** POST /api/listings { fields, duplicate_action?, duplicate_of? } -> 201 { id, status, quality_score, missing_fields, listing }
     *  Lỗi: 400 bad_field(+fields[]), 409 possible_duplicate(+candidates[]), 429 rate_limited. */
    createListing: function (body, key) { return request('POST', '/api/listings', null, body, { 'Idempotency-Key': key || newKey() }); },
    /** PUT /api/listing/<id> { fields, duplicate_action? } -> 200 { updated[], listing }. Chỉ gửi trường đã đổi.
     *  409 duplicate_listing (+candidates[]) khi nháp hoàn tất bị trùng; gửi lại duplicate_action:'new' để đăng. */
    updateListing: function (id, fields, expected, duplicateAction) { var body = { fields: fields }; if (expected) body.expected = expected; if (duplicateAction) body.duplicate_action = duplicateAction; return request('PUT', '/api/listing/' + seg(id), null, body); },
    /** Xoá đúng một entry ảnh ổn định, không thay thế mảng URL. */
    deleteListingPhoto: function (id, entryId) { return request('DELETE', '/api/listing/' + seg(id) + '/photo/' + seg(entryId)); },
    uploadPhoto: uploadPhoto,
    /** POST /api/clients (thân phẳng: name, phone, budget_min, budget_max, bedrooms, district, property_type, urgency, requirements_raw, move_in_date, pets, lease_months, duplicate_action?) -> 201 { id, client }
     *  Lỗi: 409 duplicate_client (+error_vi, candidates[{id,name,phone,status,status_vi}]) trừ khi thân có duplicate_action:'new'. */
    postXbroker: function (clientId, key) { return request('POST', '/api/clients/' + seg(clientId) + '/xbroker', null, {}, { 'Idempotency-Key': key || newKey() }); },
    /** XBROKER2 2C: GET /api/xbroker/<request>/board -> { request{state,days_left,client_name}, items[], contacts[], counts, can_act }. */
    xbBoard: function (id) { return request('GET', '/api/xbroker/' + seg(id) + '/board'); },
    /** POST /api/xbroker/<request>/shortlist | skip { proposed_id, on } -> { ok }; lỗi: 409 listing_rented|not_proposed|already_confirmed, 410 closed|expired. */
    xbShortlist: function (id, listingId, on) { return request('POST', '/api/xbroker/' + seg(id) + '/shortlist', null, { proposed_id: listingId, on: on !== false }, { 'Idempotency-Key': newKey() }); },
    xbSkip: function (id, listingId, on) { return request('POST', '/api/xbroker/' + seg(id) + '/skip', null, { proposed_id: listingId, on: on !== false }, { 'Idempotency-Key': newKey() }); },
    /** POST /api/xbroker/<request>/confirm { proposed_ids } -> { ok, responders }: mở liên hệ môi giới của các căn đã xác nhận. */
    xbConfirm: function (id, listingIds) { return request('POST', '/api/xbroker/' + seg(id) + '/confirm', null, { proposed_ids: listingIds }, { 'Idempotency-Key': newKey() }); },
    xbClose: function (id) { return request('POST', '/api/xbroker/' + seg(id) + '/close', null, {}, { 'Idempotency-Key': newKey() }); },
    createClient: function (body, key) { return request('POST', '/api/clients', null, body, { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/clients/parse { kind:'client', text } -> parsed client fields. */
    parseClient: function (text) { return request('POST', '/api/clients/parse', null, { kind: 'client', text: text }); },
    /** PUT /api/client/<id> { fields } -> 200 { updated[], ask_commission, client }. `notes` bị từ chối (use_notes_route).
     *  ask_commission = true khi trạng thái thật sự đổi sang đã ký / đã thuê: giao diện hỏi có ghi hoa hồng không. */
    updateClient: function (id, fields) { return request('PUT', '/api/client/' + seg(id), null, { fields: fields }); },
    /** POST /api/client/<id>/notes { note } -> { ok }. Ghi chú chỉ thêm vào cuối. */
    addClientNote: function (id, note, key) { return request('POST', '/api/client/' + seg(id) + '/notes', null, { note: note }, { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/client/<id>/cancel {} -> 200 { id, cancelled, changed, client }. Đưa khách về Đã huỷ và giữ nguyên dòng (không xoá hẳn). Idempotency-Key bắt buộc; gọi lại vô hại. */
    cancelClient: function (id, key) { return request('POST', '/api/client/' + seg(id) + '/cancel', null, {}, { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/viewings { client_id, listing_ids?, date:'YYYY-MM-DD', time:'HH:MM' (giờ VN), notes? } -> 201 { id, scheduled_at, warnings:[{code:'time_overlap',viewing_id}] } */
    createViewing: function (body, key) { return request('POST', '/api/viewings', null, body, { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/deals { client_id, listing_id?, commission_amount, closed_date?, notes? } -> 201 { id, commission_vnd, fee:{platform_fee_vnd,paid,bank,momo,transfer_note}, client_status }
     *  Lỗi: 409 duplicate_deal (+existing_id). */
    createDeal: function (body, key) { return request('POST', '/api/deals', null, body, { 'Idempotency-Key': key || newKey() }); },
    /** PUT /api/deal/<id> { commission_amount?, closed_date?, notes? } -> deal edit result. */
    updateDeal: function (id, body, key) { return request('PUT', '/api/deal/' + seg(id), null, body, { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/deal/<id>/cancel {} -> { deleted, ask_client_status, client }. */
    cancelDeal: function (id, key) { return request('POST', '/api/deal/' + seg(id) + '/cancel', null, {}, { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/client/<id>/reopen {} -> 200 { id, reopened, changed, client }. Khách Đã huỷ về Mới. 400 not_cancelled, 404 not_found. Idempotency-Key bắt buộc. */
    reopenClient: function (id, key) { return request('POST', '/api/client/' + seg(id) + '/reopen', null, {}, { 'Idempotency-Key': key || newKey() }); },

    /* ---------- vòng U1b: hồ sơ, gói, quản lý tin, bài đăng (đối chiếu webapp/api.py và api_clients_deals.py) ---------- */
    /** PUT /api/profile { fields: { name|display_name, phone, zalo, facebook, pronoun } } -> { ok }.
     *  Lỗi 400 { error:'bad_field', field, reason, error_vi }. Máy chủ ghi lần lượt từng trường: trường đứng trước trường lỗi đã được ghi. */
    saveContacts: function (channels, key) { return request('PUT', '/api/profile/contacts', null, { channels: channels }, { 'Idempotency-Key': key || newKey() }); },
    uploadZaloQr: function (file) { return uploadBytes('/api/profile/contacts/zalo-qr', file); },
    deleteZaloQr: function () { return request('DELETE', '/api/profile/contacts/zalo-qr', null, null); },
    updateProfile: function (fields) { return request('PUT', '/api/profile', null, { fields: fields }); },
    /** BOTLANG 09/12: PUT /api/profile { fields: { ui_lang: 'vi'|'en' } } -> bot môi giới nói theo ngôn ngữ app. */
    setUiLang: function (lang) { return request('PUT', '/api/profile', null, { fields: { ui_lang: lang } }); },
    /** BROKER-KHO: trang kho riêng /m/<tên>. GET -> cài đặt trang (402 tier_required: state locked|expired + text_vi). */
    brokerPage: function () { return request('GET', '/api/broker-page'); },
    /** LISTINGREPORT L3: GET /api/listing/<id>/report?range=7d|30d|all -> { listing, range, first_day, last_day, locked, tiles, by_channel, sources, daily, clients, tips, cold, data_since }.
     *  Gói Miễn phí: 200 với locked + 3 ô (sent, views, contacts), các ô khác null. Lỗi: 404 not_found. */
    listingReport: function (id, range) { return request('GET', '/api/listing/' + seg(id) + '/report', { range: range || '30d' }); },
    /** GET /api/broker-page/report?range= -> { slug, shown, range, locked, tiles, tips, sources, top_listings, by_channel, contact_clients, actions, daily, data_since }. 402 khi trang khoá (s_stock), 404 no_page. */
    pageReport: function (range) { return request('GET', '/api/broker-page/report', { range: range || '30d' }); },
    /** GET /api/broker-page/report/listings?range=&sort=views|contacts|cold -> { total, range, sort, rows[{id,title,photo,views,contacts,viewings,won,reason,days}] }. Gói Miễn phí: 403 tier_required. */
    pageReportListings: function (range, sort) { return request('GET', '/api/broker-page/report/listings', { range: range || '30d', sort: sort || 'views' }); },
    updateBrokerPage: function (fields) { return request('PUT', '/api/broker-page', null, fields, { 'Idempotency-Key': newKey() }); },
    hideListingOnPage: function (id, hidden) { return request('PUT', '/api/broker-page/hidden', null, { listing_id: id, hidden: !!hidden }, { 'Idempotency-Key': newKey() }); },
    createPageGroup: function (title) { return request('POST', '/api/broker-page/groups', null, { title: title }, { 'Idempotency-Key': newKey() }); },
    updatePageGroup: function (id, fields) { return request('PUT', '/api/broker-page/groups/' + encodeURIComponent(id), null, fields, { 'Idempotency-Key': newKey() }); },
    deletePageGroup: function (id) { return request('DELETE', '/api/broker-page/groups/' + encodeURIComponent(id), null, null, { 'Idempotency-Key': newKey() }); },
    verifyPhone: function () { return request('POST', '/api/broker-page/verify-phone', null, {}, { 'Idempotency-Key': newKey() }); },
    /** POST /api/premium/request { tier:'pro'|'max' } -> { id, tier }. Lỗi: 400 bad_tier, 409 not_upgrade | pending_exists (đều có error_vi). */
    requestPremium: function (tier) { return request('POST', '/api/premium/request', null, { tier: tier }); },
    /** PUT /api/listing/<id>/status { status: submitted|rented|negotiating|deposited|uncertain|deleted } -> { status }.
     *  Lỗi: 404 not_found, 400 { error: bad_transition | missing_info, missing_fields[] } + error_vi (câu của db/listing_rules, hiện nguyên văn). */
    setListingStatus: function (id, status) { return request('PUT', '/api/listing/' + seg(id) + '/status', null, { status: status }); },
  /** FLOWFIX-D F16: POST /api/listing/<id>/rented-by { request_id: id | null } -> { ok }. null = "Không, khách khác". */
  answerRentedBy: function (id, requestId, key) { return request('POST', '/api/listing/' + seg(id) + '/rented-by', null, { request_id: requestId }, { 'Idempotency-Key': key || newKey() }); },
  /** FLOWFIX-D F15: POST /api/listing/<id>/reopen { choice: 'free' | 'rented' } -> { ok, kind, status, message_vi } | 409 stale. */
  reopenListing: function (id, choice, key) { return request('POST', '/api/listing/' + seg(id) + '/reopen', null, { choice: choice }, { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/listing/<id>/refresh { status:'available'|'rented' } -> { ok, status, velocity_flagged?, warning_vi?, message_vi? }. */
    refreshListing: function (id, status) { return request('POST', '/api/listing/' + seg(id) + '/refresh', null, { status: status }); },
    /** BULKCONFIRM 16/12: POST /api/listings/bulk_status { ids, action:'available'|'rented' } -> { results:[{ id, ok, error?, followup? }] }. */
    bulkListingStatus: function (ids, action) { return request('POST', '/api/listings/bulk_status', null, { ids: ids, action: action }); },
    /** POST /api/post/<id>/generate { lang } -> { lang, text, langs }. Idempotency-Key bắt buộc; gọi lại trả bài đã có.
     *  Lỗi: 404 not_found, 400 bad_lang | generation_failed | tier_required (+ required_tier, feature); đều có error_vi. */
    generatePost: function (id, lang, key) { return request('POST', '/api/post/' + seg(id) + '/generate', null, { lang: lang || 'vi' }, { 'Idempotency-Key': key || newKey() }); },
    regeneratePost: function (id, confirm) { return request('POST', '/api/post/' + seg(id) + '/regenerate', null, confirm ? { confirm: true } : {}, { 'Idempotency-Key': newKey() }); },
    usePostAsDescription: function (id) { return request('POST', '/api/post/' + seg(id) + '/use-as-description', null, { lang: 'vi' }, { 'Idempotency-Key': newKey() }); },
    /** GET /api/post/<id>/description-preview?add=1,4 -> { description, dropped: [{ index, text, reason, warn, can_add }] }. add = chỉ số các dòng đã bỏ muốn thêm lại. */
    previewPostDescription: function (id, add) { return request('GET', '/api/post/' + seg(id) + '/description-preview', { lang: 'vi', add: (add || []).join(',') }); },
    confirmListingDescription: function (id, text) { return request('POST', '/api/listing/' + seg(id) + '/description/confirm', null, { text: text }, { 'Idempotency-Key': newKey() }); },
    postSettings: function () { return request('GET', '/api/post-settings'); },
    /** NAMEBAR 11/12: GET /api/listing/<id>/named-photos -> { items: [{ id, url, file_name }], style, brand }. url ký, hạn 30 phút, tải không cần header. */
    namedPhotos: function (id) { return request('GET', '/api/listing/' + seg(id) + '/named-photos'); },
    /** FBSHARE 11/12: tải các ảnh có tên (URL ký, cùng origin, không cần header) thành File để đưa vào bảng chia sẻ.
     *  items: [{url, file_name}] của namedPhotos, đã sắp ảnh bìa trước; lấy tối đa max ảnh. Ảnh nào lỗi thì bỏ, không làm hỏng cả lô.
     *  onProgress(xong, tổng) gọi lúc bắt đầu và sau mỗi ảnh. Trả Promise<File[]> (rỗng khi trình duyệt không có File). */
    namedPhotoFiles: function (items, max, onProgress) {
      var list = (items || []).slice(0, max || 10), got = 0, tick = typeof onProgress === 'function' ? onProgress : function () {};
      tick(0, list.length);
      if (typeof root.File !== 'function' || typeof fetch !== 'function') return Promise.resolve([]);
      return Promise.all(list.map(function (it) {
        /* /api/sharephoto/: cùng chữ ký với ảnh có tên, máy chủ không đếm là lượt tải. */
        return fetch(String(it.url).replace('/api/namedphoto/', '/api/sharephoto/'), { credentials: 'same-origin' }).then(function (res) {
          if (!res.ok) return null;
          return res.blob().then(function (b) { return new root.File([b], String(it.file_name || 'truenest.jpg').replace(/[^A-Za-z0-9._-]+/g, '-'), { type: b.type || 'image/jpeg' }); });
        }).then(null, function () { return null; }).then(function (f) { got += 1; tick(got, list.length); return f; });
      })).then(function (files) { return files.filter(Boolean); });
    },
    /** FBSHARE 11/12: POST /api/listing/<id>/post-share-prepared {lang} -> { id, kind: photo|text, photos } (Telegram shareMessage). */
    postSharePrepared: function (id, lang, key) { return request('POST', '/api/listing/' + seg(id) + '/post-share-prepared', null, { lang: lang || 'vi' }, { 'Idempotency-Key': key || newKey() }); },
    postPreview: function () { return request('GET', '/api/post/preview'); },
    /** DEFAULTS1: GET /api/listing-defaults -> { fields: [{ field, label, value|null, choices: [{ value, label }] }] }. */
    listingDefaults: function () { return request('GET', '/api/listing-defaults'); },
    /** PUT /api/listing-defaults { field, value } (value null = bỏ mặc định) -> { ok }. Lỗi 400 bad_field. */
    setListingDefault: function (field, value) { return request('PUT', '/api/listing-defaults', null, { field: field, value: value }); },
    setPostSettings: function (values) { return request('PUT', '/api/post-settings', null, values); },
    /** PUT /api/post/<id> { lang, text } -> { lang, langs }. Lỗi 400 empty | bad_lang | tier_required, 404; đều có error_vi. */
    savePost: function (id, lang, text) { return request('PUT', '/api/post/' + seg(id), null, { lang: lang, text: text }); },

    /** POST /api/share { listing_ids, title, client_id } -> { token, url, listing_count }. Idempotency-Key bắt buộc.
     *  Lỗi: 402 tier_required | 400 (error_vi là câu của máy chủ: tối đa 4 căn, khách đã huỷ, tin không gửi được...). */
    createShare: function (body, key) { return shareWrite(function (b, k) { return request('POST', '/api/share', null, b, { 'Idempotency-Key': k }); }, body, key); },
    prepareShare: function (body, key) { return shareWrite(function (b, k) { return request('POST', '/api/share/prepare', null, b, { 'Idempotency-Key': k }); }, body, key); },
    confirmPreparedShare: function (token, key) { return request('POST', '/api/share/' + seg(token) + '/confirm', null, {}, { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/share/<token>/cancel {} -> { cancelled:true } | 404. Idempotency-Key bắt buộc. */
    cancelShare: function (token, key) { return request('POST', '/api/share/' + seg(token) + '/cancel', null, {}, { 'Idempotency-Key': key || newKey() }); },

    /* ---------- vòng U1b phần 2: lịch xem có xác nhận, bài đăng sẵn ---------- */
    /** POST /api/viewing/<id>/done {} -> { id, status, changed, viewing }. Lỗi 409 viewing_closed | not_found. */
    doneViewing: function (id, feedback, key, liked) { return request('POST', '/api/viewing/' + seg(id) + '/done', null, liked ? { liked: true } : (feedback ? { feedback: feedback } : {}), { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/viewing/<id>/cancel { no_show? } -> { id, status, changed, viewing }. no_show=true: lưu Đã huỷ với lý do Khách không đến. */
    cancelViewing: function (id, noShow, key) { return request('POST', '/api/viewing/' + seg(id) + '/cancel', null, noShow ? { no_show: true } : {}, { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/viewing/<id>/confirm {} hoặc { time:'HH:MM' } (giờ VN trong buổi khách chọn; lịch có preferred_band bắt buộc, danh sách giờ ở band_hours của GET /api/viewings) -> { id, status, changed, viewing, warnings?, warning_vi? }. Lỗi 400 hour_required | hour_outside_band | hour_too_soon (kèm band_hours) | bad_field (giờ đã qua), 409 not_pending | viewing_closed. */
    confirmViewing: function (id, key, time) { return request('POST', '/api/viewing/' + seg(id) + '/confirm', null, time ? { time: time } : {}, { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/viewing/<id>/reschedule { date:'YYYY-MM-DD', time:'HH:MM' (giờ VN) } -> { id, status:'scheduled', viewing, warnings?, warning_vi? }. */
    rescheduleViewing: function (id, date, time, key) { return request('POST', '/api/viewing/' + seg(id) + '/reschedule', null, { date: date, time: time }, { 'Idempotency-Key': key || newKey() }); },
    /** POST /api/viewing/<id>/decline {} -> { id, status:'cancelled', viewing }. */
    /** OUTCOMEUI: GET /api/viewing/<id>/outcome -> { viewing_id, client_id, client_name, scheduled_at, status, happened, open, homes:[{listing_id,title,sub,photo,outcome}] } | 404 (không phải buổi khách TrueNest của môi giới này). */
    viewingOutcome: function (id) { return request('GET', '/api/viewing/' + seg(id) + '/outcome'); },
    /** OUTCOMEUI: POST /api/viewing/<id>/outcome { listing_id, outcome: closed|closing|considering|dropped } -> { ok, offer_deal, client_id }. Lỗi 400 viewing_no_show | listing_not_in_viewing, 404. */
    saveViewingOutcome: function (id, listingId, outcome, key) { return request('POST', '/api/viewing/' + seg(id) + '/outcome', null, { listing_id: listingId, outcome: outcome }, { 'Idempotency-Key': key || newKey() }); },
    /** OUTCOMEUI: POST /api/viewing/<id>/outcome { no_show: true } -> { ok, no_show, client_id } | 409 has_outcome | 404. Cùng các bước như nút Khách không đến của bot. */
    viewingNoShow: function (id, key) { return request('POST', '/api/viewing/' + seg(id) + '/outcome', null, { no_show: true }, { 'Idempotency-Key': key || newKey() }); },
    /** BOOKALL 08/12: POST /api/viewing/<id>/confirm { time?, listings:[id] } — chốt giờ và các căn chủ đồng ý (căn bỏ tích thành «không xem được»). */
    confirmViewingListings: function (id, key, time, listings) { var body = {}; if (time) body.time = time; if (listings) body.listings = listings; return request('POST', '/api/viewing/' + seg(id) + '/confirm', null, body, { 'Idempotency-Key': key || newKey() }); },
    /** BOOKALL 08/12: POST /api/viewing/<id>/listing/<lid>/answer { ok } — trả lời MỘT căn khách thêm vào buổi đã hẹn. */
    answerViewingListing: function (id, listingId, ok, key) { return request('POST', '/api/viewing/' + seg(id) + '/listing/' + seg(listingId) + '/answer', null, { ok: !!ok }, { 'Idempotency-Key': key || newKey() }); },
    declineViewing: function (id, key) { return request('POST', '/api/viewing/' + seg(id) + '/decline', null, {}, { 'Idempotency-Key': key || newKey() }); },
    /** GET /api/posts -> { items:[{listing_id,title,price,price_vnd,district,cover,status,langs[],vi_text,confirmed_at}], total } */
    posts: function () { return request('GET', '/api/posts'); },

    /* ---------- Mẫu tin nhắn (docs/design/templates-marketing-2026-10-18.md mục 3; webapp/api_templates.py) ---------- */
    /** GET /api/templates?client_id=&listing_id= -> { items:[{key,id,builtin,name,title,content,filled,blanks[],unknown[],updated_at?}],
     *  context:{client:{id,name}|null, listing:{id,label}|null, listing_source:'explicit'|'last_viewed'|null}, limits:{name_max,content_max,custom_max,custom_count} }.
     *  Chỉ đọc. Mã khách/căn lạ bị bỏ qua (context ghi null), không trả 404. */
    templates: function (clientId, listingId, lang) { return request('GET', '/api/templates', { client_id: clientId, listing_id: listingId, lang: lang || undefined }); },
    /** POST /api/templates { name, content } -> 201 { item }. Lỗi: 400 bad_field(+fields[], values[] khi unknown_placeholder), 409 limit_reached. */
    createTemplate: function (body, key) { return request('POST', '/api/templates', null, body, { 'Idempotency-Key': key || newKey() }); },
    /** PUT /api/template/<id> { name?, content? } -> 200 { item }. Mẫu có sẵn hoặc của người khác: 404. */
    updateTemplate: function (id, body) { return request('PUT', '/api/template/' + seg(id), null, body); },
    /** POST /api/template/<id>/delete -> 200 { ok, deleted }. 404 = đã mất (giao diện coi như đã xoá). */
    deleteTemplate: function (id) { return request('POST', '/api/template/' + seg(id) + '/delete', null, {}); },
    renterTexts: function () {
      return afterLang(function () {
        var platform = P(), lang = platform.userLanguage ? platform.userLanguage() : '';
        return textsGet('/api/renter/texts/' + seg(lang || 'en'));
      });
    },
    renterScheduleTexts: function (forced) {   // forced: the broker pick screen follows the broker's app language (tn3.lang: 'vi' or 'en'), whatever the viewer's Telegram says
      return afterLang(function () {
        var platform = P(), lang = forced || (platform.userLanguage ? platform.userLanguage() : '');
        return textsGet('/api/renter/schedule-texts/' + seg(lang || 'en'));
      });
    },
    renterDebriefTexts: function () {
      return afterLang(function () {
        var platform = P(), lang = platform.userLanguage ? platform.userLanguage() : '';
        return textsGet('/api/renter/texts/' + seg('debrief-' + (lang || 'en')));
      });
    },
    renterRequest: function (id) { return request('GET', '/api/renter/request/' + seg(id)); },
    renterSave: function (id, changes) { return request('PUT', '/api/renter/request/' + seg(id), null, { changes: changes }); },
    /** RENTMAP 08/12: bản đồ ghim vị trí khách. */
    renterNearMap: function (lang) { return request('GET', '/api/renter/near/map', { lang: lang || undefined }); },
    renterNearTap: function (x, y) { return request('GET', '/api/renter/near/tap', { x: x, y: y }); },
    renterNearSearch: function (q) { return request('GET', '/api/renter/near/search', { q: q }); },
    renterNearRead: function (body) { return request('POST', '/api/renter/near', null, body); },
    renterNearMapMode: function () { return request('GET', '/api/renter/near/mapmode'); },
    renterClose: function (id, reason) { return request('POST', '/api/renter/request/' + seg(id) + '/close', null, reason ? { reason: reason } : {}); },
    renterMe: function (requestId) {
      return request('GET', '/api/renter/me', requestId ? { request: requestId } : null);
    },
    renterSetLanguage: function (code) { return request('POST', '/api/renter/language', null, { language: code }); },
    renterProfile: function () { return request('GET', '/api/renter/profile'); },
    deleteRenterProfile: function () { return request('POST', '/api/renter/profile/delete', null, {}); },
    renterHubTexts: function () {
      return afterLang(function () {
        var platform = P(), lang = platform.userLanguage ? platform.userLanguage() : '';
        /* Ngon ngu khach chon, khong thi Telegram; ma rong hoac ngoai 5 ngon ngu thi tieng Anh (khach chot 16/11). */
        return textsGet('/api/renter/texts/' + seg('hub-' + (lang || 'en')));
      });
    },
    renterHistory: function (id) { return request('GET', '/api/renter/history/' + seg(id)); },
    renterOffers: function (id, filters) { return request('GET', '/api/renter/offers/' + seg(id), filters || null); },
    renterSkip: function (id, key) { return request('POST', '/api/renter/offers/' + seg(id) + '/skip', null, { key: key }); },
    renterUnskip: function (id, key) { return request('POST', '/api/renter/offers/' + seg(id) + '/unskip', null, { key: key }); },
    renterRequestMore: function (id) { return request('POST', '/api/renter/offers/' + seg(id) + '/more', null, {}); },
    renterOfferHome: function (id, key) { return request('GET', '/api/renter/offers/' + seg(id) + '/home/' + seg(key)); },
    renterAsk: function (id, key, body) { return request('POST', '/api/renter/offers/' + seg(id) + '/home/' + seg(key) + '/ask', null, body || {}); },
    renterAskList: function (id, key) { return request('GET', '/api/renter/offers/' + seg(id) + '/home/' + seg(key) + '/ask'); },
    /** KHO 05/11: GET /api/renter/stock/<rid> -> {lang, texts, read_only, request, items}; POST .../ask {keys} -> {ok, count, next}. */
    renterStock: function (id) { return request('GET', '/api/renter/stock/' + seg(id)); },
    renterStockAsk: function (id, keys, seenPrices) { return request('POST', '/api/renter/stock/' + seg(id) + '/ask', null, { keys: keys, seen_prices: seenPrices || {} }); },
    renterStockSkip: function (id, key, priceVnd) { return request('POST', '/api/renter/stock/' + seg(id) + '/skip', null, { key: key, price_vnd: priceVnd }); },
    renterKhoTexts: function () {
      return afterLang(function () {
        var platform = P(), lang = platform.userLanguage ? platform.userLanguage() : '';
        return textsGet('/api/renter/texts/' + seg('kho-' + (lang || 'en')));
      });
    },
    renterShortlist: function (id, keys) { return request('POST', '/api/renter/offers/' + seg(id) + '/shortlist', null, { keys: keys }); },
    renterSchedule: function (id, home) { return request('GET', '/api/renter/schedule/' + seg(id), home ? { home: home } : null); },
    renterBooked: function (id) { return request('GET', '/api/renter/booked/' + seg(id)); },
    waitForRenterContact: waitForRenterContact,
    renterContacts: function (id) { return request('GET', '/api/renter/contacts/' + seg(id)); },
    renterKept: function (id) { return request('GET', '/api/renter/kept/' + seg(id)); },
    saveRenterKept: function (id, choice) { return request('POST', '/api/renter/kept/' + seg(id), null, { choice: choice }); },
    renterDebrief: function (id) { return request('GET', '/api/renter/debrief/' + seg(id)); },
    saveRenterDebrief: function (id, body) { return request('POST', '/api/renter/debrief/' + seg(id), null, body); },
    clearRenterDebriefNote: function (id, body) { return request('POST', '/api/renter/debrief/' + seg(id) + '/clear-note', null, body); },
    /** B8: POST /api/renter/review/<id> { viewing, stars: 1..5 | null, tags[] } (internal rating of the broker). */
    saveRenterReview: function (id, body) { return request('POST', '/api/renter/review/' + seg(id), null, body); },
    renterDealCheck: function (id, home) { return request('GET', '/api/renter/deal-check/' + seg(id) + '/' + seg(home)); },
    saveRenterDealCheck: function (id, home, answer) { return request('POST', '/api/renter/deal-check/' + seg(id) + '/' + seg(home), null, { answer: answer }); },
    saveRenterFollowup: function (id, body) { return request('POST', '/api/renter/followup/' + seg(id), null, body); },
    saveRenterSchedule: function (id, body) { return request('POST', '/api/renter/schedule/' + seg(id), null, body); },
    cancelRenterBooking: function (id, key) { return request('POST', '/api/renter/schedule/' + seg(id) + '/cancel', null, { key: key }); },
    renterViewing: function (id) { return request('GET', '/api/renter-viewing/' + seg(id)); },
    confirmRenterViewing: function (id, slot, agreedPrices, listingIds) { var body = { slot_at: slot }; if (agreedPrices && Object.keys(agreedPrices).length) body.agreed_prices = agreedPrices; if (listingIds && listingIds.length) body.listing_ids = listingIds; return request('POST', '/api/renter-viewing/' + seg(id) + '/confirm', null, body); },
    declineRenterViewing: function (id) { return request('POST', '/api/renter-viewing/' + seg(id) + '/decline', null, {}); },
    /** CANXEM 08/11: GET /api/canxem -> {items, count}; GET /api/canxem/<kind>/<id>; POST .../<action>. Same functions as the bot buttons. */
    canxem: function () { return request('GET', '/api/canxem'); },
    canxemItem: function (kind, id) { return request('GET', '/api/canxem/' + seg(kind) + '/' + seg(id)); },
    canxemAct: function (kind, id, action, body) { return request('POST', '/api/canxem/' + seg(kind) + '/' + seg(id) + '/' + seg(action), null, body || {}); }
  };

  /** OPENPERF 14/12: pages-hub.js bao «trang chinh ve xong»; index.html bao «man cho tat». Moc dau tien thang. */
  API.perfMark = function (name) {
    if (name !== 'hub' && name !== 'splash') return;
    perfNote(name);
    if (name === 'hub' && perfOn && !perfSent) root.setTimeout(function () { perfSend(false); }, 400);
  };
  perfStart();
  API.prefetchRenter = prefetchRenter;
  API.prefetchBroker = prefetchBroker;
  API.flushGates = function () {
    Object.keys(pendingGates).forEach(function (name) {
      var e = pendingGates[name];
      if (typeof API[name] === 'function') { delete pendingGates[name]; API[name](e); }
    });
  };
  /** Chu du phong theo ngon ngu Telegram (man tu lay chu tu du lieu, vd Lich su, dung lam gia tri dau). */
  API.fallbackTexts = function () {
    var FB = root.TrueNestRenterFallback, p = P();
    return FB ? FB.texts(p && p.userLanguage ? p.userLanguage() : '') : {};
  };
  root.TrueNestAPI = API;
  /** RCREATE 09/12: man «Tao nhu cau» (/request/new). Draft = nhap cua bot de dien san; create = cung duong voi nut Gui cua bot. */
  API.renterDraft = function () { return request('GET', '/api/renter/draft'); };
  API.renterCreate = function (fields) { return request('POST', '/api/renter/request', null, { fields: fields }); };
  /** AVAIL UI do tuoi (11/12): man «Can sap het uu tien» (sau cong AVAIL_FRESH_UI_ENABLED; tat thi may chu tra 404). */
  API.listingsFresh = function () { return request('GET', '/api/listings/fresh'); };
  API.confirmAvailable = function (ids) { return request('POST', '/api/listings/confirm-available', null, { ids: ids }); };
})(typeof window !== 'undefined' ? window : this);
