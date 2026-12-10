/* TrueNest v3: bo mau (tn3.palette) + kieu danh sach can (tn3.list). Ap len <html data-palette data-list>.
 * Chi doc/ghi qua lop boc nen tang (prefGet/prefSet/prefLoad, haptic); khong tu cham vao Telegram hay trinh duyet.
 * Nap truoc cac trang; ap ngay luc nap, ap lai khi prefLoad keo duoc gia tri tu CloudStorage. */
(function () {
  'use strict';
  var PF = window.TrueNestPlatform, UI = window.TrueNestUI || {};   /* ten/mo ta giu tieng Viet; Cai dat dich luc ve (UI.T) */
  var KEY_PAL = 'tn3.palette', KEY_LIST = 'tn3.list', KEY_LANG = 'tn3.lang';
  var PALETTES = [
    { code: 'cl', name: 'Kem cam', sub: 'Nút cam đất sét (mặc định)' },
    { code: 'clm', name: 'Kem mực', sub: 'Nút đen, cam chỉ làm nhấn' },
    { code: 'clo', name: 'Olive', sub: 'Nút ô-liu' },
    { code: 'clb', name: 'Xanh khói', sub: 'Nút xanh khói' }
  ];
  var LISTS = [
    { code: 'chat', name: 'Dòng ảnh nhỏ', sub: 'Ảnh vuông 48px, ba hàng chữ (hiện tại)' },
    { code: 'dense', name: 'Dày hơn', sub: 'Gọn, thấy nhiều căn hơn' },
    { code: 'luoi', name: 'Lưới 2 cột', sub: 'Ảnh to, vài chữ' },
    { code: 'anh', name: 'Thẻ ảnh lớn', sub: 'Ảnh rộng, giá nổi bật' }
  ];
  /* BROKER-EN 03/12 (Khanh): ngon ngu app moi gioi, mac dinh tieng Viet; ten ngon ngu viet bang chinh ngon ngu do. */
  var LANGS = [
    { code: 'vi', name: 'Tiếng Việt' },
    { code: 'en', name: 'English' }
  ];
  var DEFAULTS = { palette: 'cl', list: 'chat', lang: 'vi' };

  function allowed(list, code) { return list.some(function (x) { return x.code === code; }); }
  function pick(list, raw, fallback) { return allowed(list, raw) ? raw : fallback; }
  function read(key) { try { return PF.prefGet(key); } catch (e) { return null; } }
  function current() {
    return { palette: pick(PALETTES, read(KEY_PAL), DEFAULTS.palette), list: pick(LISTS, read(KEY_LIST), DEFAULTS.list),
             lang: pick(LANGS, read(KEY_LANG), DEFAULTS.lang) };
  }
  function apply(state) {
    var root = document.documentElement;
    root.setAttribute('data-palette', state.palette);
    root.setAttribute('data-list', state.list);
  }
  function applySaved() { apply(current()); }
  /* Chu da ve bang ngon ngu luc nap trang (UI.lang); ngon ngu da luu khac (doi o Cai dat, hoac CloudStorage keo ve
   * tu may khac) thi tai lai trang. Chi khi bang tieng Anh da nap, de khong bao gio tai lai vo han. */
  function syncLang() {
    if (!window.TrueNestI18nEN || !UI.lang) return;
    if (current().lang !== UI.lang()) PF.reloadPage();
  }

  /* BOTLANG (Khanh 09/12): ngon ngu app cung luu o may chu (brokers.ui_lang) de bot moi gioi noi theo. Chi goi qua
   * api2.js (TrueNestAPI.setUiLang, lop goi API duy nhat); khong sua doi tuong TrueNestAPI. Loi mang thi im lang,
   * lan khoi dong sau thu lai. Khong bao gio doc ngon ngu cua Telegram.
   * Dong bo MOT lan: day len thanh cong thi ghi dau KEY_SYNCED (chi localStorage cua may nay, khoa khong bat dau
   * bang 'tn3.' nen khong len CloudStorage); lan khoi dong sau thay dau trung lua chon thi khong goi nua. May chu chi
   * ghi khi gia tri khac (UPDATE ... WHERE ui_lang IS NOT ?). Chua tung chon (khong co tn3.lang) thi khong day gi. */
  var KEY_SYNCED = 'tn3local.langSynced';
  function chosenLang() { var v = read(KEY_LANG); return allowed(LANGS, v) ? v : null; }
  function pushLang(code) {
    var a = window.TrueNestAPI;
    /* Chi app moi gioi (bang tieng Anh chi nap cho moi gioi; man khach thue khong co ho so moi gioi de ghi). */
    if (!window.TrueNestI18nEN || !a || typeof a.setUiLang !== 'function') return Promise.resolve(false);
    var p;
    try { p = Promise.resolve(a.setUiLang(code)); } catch (e) { return Promise.resolve(false); }
    return p.then(function () { try { PF.prefSet(KEY_SYNCED, code); } catch (e) { /* im lang */ } return true; },
                  function () { return false; });
  }
  function startupSync() {
    var local = chosenLang();
    if (!local || read(KEY_SYNCED) === local) return;
    pushLang(local);
  }

  /* kind: 'palette' | 'list' | 'lang'. Gia tri la ma; ma la thi bo qua. */
  function choose(kind, code) {
    var state = current();
    if (kind === 'lang') {
      if (!allowed(LANGS, code)) return state;
      state.lang = code;
      PF.prefSet(KEY_LANG, code);
      /* Gui len may chu roi moi tai lai trang (tai lai giua chung se huy yeu cau); mang treo thi 1,5 giay van tai lai. */
      var gone = false;
      var go = function () { if (gone) return; gone = true; syncLang(); };
      pushLang(code).then(go, go);
      setTimeout(go, 1500);
      return state;
    }
    if (kind === 'palette') {
      if (!allowed(PALETTES, code)) return state;
      state.palette = code;
      PF.prefSet(KEY_PAL, code);
    } else {
      if (!allowed(LISTS, code)) return state;
      state.list = code;
      PF.prefSet(KEY_LIST, code);
    }
    apply(state);
    return state;
  }

  window.TrueNestTheme = { PALETTES: PALETTES, LISTS: LISTS, LANGS: LANGS, current: current, apply: applySaved, choose: choose };
  applySaved();
  try { PF.prefLoad([KEY_PAL, KEY_LIST, KEY_LANG], function () { applySaved(); syncLang(); startupSync(); }); } catch (e) { /* khong co CloudStorage: giu gia tri cuc bo */ startupSync(); }
})();
