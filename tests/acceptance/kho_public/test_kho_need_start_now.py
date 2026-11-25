"""KHO-M24 do hien trang (24/11): bot khach HOM NAY xu ly /start kn_... (nut "Nho bot bao khi co can" tren /kho) ra sao.
Do, khong phai dac ta luot 3: khi luot 3 duoc giao, tep nay duoc thay bang test chap nhan cua luot do.
Ket qua do: ma kn_ khong bat dau bang "k_" nen bi bo qua -> /start binh thuong (loi chao + nut chon cach tao yeu cau),
khong bao loi, khong tao yeu cau, khong ghim can."""
from test_kho_start import UID, Env, datas, pins, requests_of, rw  # noqa: F401

import renter.renter_text as t   # noqa: E402

CODES = ("kn_sontra_2_p1_ap", "kn_a_a_a_a", "kn_nguhanhson_0x1_p3_vi")


def test_need_code_today_falls_back_to_the_normal_start_without_error(rw):
    for i, code in enumerate(CODES):
        uid = UID + 50 + i
        out = Env(rw, uid, "vi").start(code)
        assert out, "the bot answers"
        assert all(e.get("text") != t.get("khostart_gone", "vi") for e in out), "no 'home gone' message"
        assert any(d.startswith("rb:mode:") for d in datas(out)), "normal /start: choose how to make a request"
        assert not requests_of(rw, uid) and not pins(rw), "nothing saved from the code"

