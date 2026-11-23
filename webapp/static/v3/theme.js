/* TrueNest v3: bo mau (tn3.palette) + kieu danh sach can (tn3.list). Ap len <html data-palette data-list>.
 * Chi doc/ghi qua lop boc nen tang (prefGet/prefSet/prefLoad, haptic); khong tu cham vao Telegram hay trinh duyet.
 * Nap truoc cac trang; ap ngay luc nap, ap lai khi prefLoad keo duoc gia tri tu CloudStorage. */
(function () {
  'use strict';
  var PF = window.TrueNestPlatform;
  var KEY_PAL = 'tn3.palette', KEY_LIST = 'tn3.list';
  var PALETTES = [
    { code: 'cl', name: 'Claude kem cam', sub: 'Nút cam đất sét (mặc định)' },
    { code: 'clm', name: 'Claude kem mực', sub: 'Nút đen, cam chỉ làm nhấn' },
    { code: 'clo', name: 'Claude olive', sub: 'Nút ô-liu' },
    { code: 'clb', name: 'Claude xanh khói', sub: 'Nút xanh khói' }
  ];
  var LISTS = [
    { code: 'chat', name: 'Dòng ảnh nhỏ', sub: 'Ảnh vuông 48px, ba hàng chữ (hiện tại)' },
    { code: 'dense', name: 'Dày hơn', sub: 'Gọn, thấy nhiều căn hơn' },
    { code: 'luoi', name: 'Lưới 2 cột', sub: 'Ảnh to, vài chữ' },
    { code: 'anh', name: 'Thẻ ảnh lớn', sub: 'Ảnh rộng, giá nổi bật' }
  ];
  var DEFAULTS = { palette: 'cl', list: 'chat' };

  function allowed(list, code) { return list.some(function (x) { return x.code === code; }); }
  function pick(list, raw, fallback) { return allowed(list, raw) ? raw : fallback; }
  function read(key) { try { return PF.prefGet(key); } catch (e) { return null; } }
  function current() {
    return { palette: pick(PALETTES, read(KEY_PAL), DEFAULTS.palette), list: pick(LISTS, read(KEY_LIST), DEFAULTS.list) };
  }
  function apply(state) {
    var root = document.documentElement;
    root.setAttribute('data-palette', state.palette);
    root.setAttribute('data-list', state.list);
  }
  function applySaved() { apply(current()); }

  /* kind: 'palette' | 'list'. Gia tri la ma; ma la thi bo qua. */
  function choose(kind, code) {
    var state = current();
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

  window.TrueNestTheme = { PALETTES: PALETTES, LISTS: LISTS, current: current, apply: applySaved, choose: choose };
  applySaved();
  try { PF.prefLoad([KEY_PAL, KEY_LIST], applySaved); } catch (e) { /* khong co CloudStorage: giu gia tri cuc bo */ }
})();
