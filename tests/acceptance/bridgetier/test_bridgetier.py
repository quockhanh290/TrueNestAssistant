"""BRIDGETIER acceptance (04/12/2026). Spec: .coord/bridgetier-2026-12-04/spec.md (Khanh, phương án B).

ACCEPTANCE FILE (R21): written by the gate agent. Codex must not edit, rename, skip or xfail anything here;
make it pass by changing product code only (the files listed in the spec).

Real paths only (R7): db functions on a temp SQLite file (config.DB_PATH points at it, never broker_bot.db),
the bot handlers in intake/feat_bridge.py + intake/feat_zalo.py + intake/feat_whatsapp.py with a fake bot, the
webapp routes through webapp.server.ROUTES (same entry as tests/test_v3_bridges_27_11.py).
New product modules / names are fetched with need(), so a missing one turns only that test red.

Clock (R9): the grace deadline is moved at its source, the bridge_tier_meta row "activated_at", or by passing
``now`` to the functions whose spec signature takes it (bridge_refusal / due_notices / block_notice).
"""
import asyncio
import datetime as dt
import importlib
import inspect
import os
import pathlib
import sqlite3
import sys
import time
import types
from contextlib import closing
from zoneinfo import ZoneInfo

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SPEC = ".coord/bridgetier-2026-12-04/spec.md"
DAY = 86400
HOUR = 3600
VN = ZoneInfo("Asia/Ho_Chi_Minh")
ADMIN = 9_480_001
Z = 9_480_101      # Free broker with a Zalo link at activation (grace)
W = 9_480_102      # Free broker with a WhatsApp link at activation (grace)
L = 9_480_103      # Free broker who links Zalo AFTER activation (no grace)
F = 9_480_104      # Free broker, never linked, trial still available
P = 9_480_105      # paid Premium
T = 9_480_106      # Free stored tier, personal trial running
U = 9_480_107      # Free broker whose personal trial is used up
PZ = 9_480_108     # paid Premium who also had a Zalo link at activation

# Spec "Câu chữ nguyên văn" (C1–C6 và C3b ĐÃ DUYỆT 04/12/2026): asserted verbatim after filling placeholders.
C1 = ("Từ hôm nay, chuyển tin từ Zalo/WhatsApp về bot là quyền của gói Premium ({price}/tháng). {Pn} đang dùng "
      "cầu nên vẫn dùng miễn phí tới hết ngày {ngay}. Sau ngày đó, tin gửi qua Zalo/WhatsApp sẽ không vào danh mục nữa. "
      "Chuyển tiếp hoặc dán tin trên Telegram vẫn miễn phí như cũ.")
C2 = ("Còn 3 ngày (tới hết {ngay}) {pn} dùng cầu Zalo/WhatsApp miễn phí. Muốn tiếp tục chuyển tin từ Zalo/WhatsApp "
      "về bot, {pn} nâng Premium nhé. Chuyển tiếp trên Telegram vẫn miễn phí.")
C3 = ("Tin {pn} vừa gửi qua {kenh} chưa được đăng: cầu Zalo/WhatsApp là quyền của gói Premium. {Pn} dán hoặc chuyển "
      "tiếp tin đó vào bot trên Telegram (miễn phí), hoặc nâng Premium rồi gửi lại qua {kenh}.")
C3B = "Thêm một tin qua {kenh} chưa được đăng (cầu Zalo/WhatsApp cần gói Premium)."
C4A = ("Nối Zalo/WhatsApp là quyền của gói Premium ({price}/tháng). {Pn} có thể dùng thử Premium miễn phí 14 ngày.")
C4B = "Nối Zalo/WhatsApp là quyền của gói Premium ({price}/tháng)."
# Khanh 05/12: the bridge stays on Free, so «Chuyển tin từ Zalo/WhatsApp về bot» left the Premium list; early alerts stay.
C6 = ["Ưu tiên nhận khách từ hệ thống TrueNest so với gói Miễn phí"]
PRICE = "149.000 ₫"          # spec: {price} viết kiểu «149.000 ₫»; db/settings.py PREMIUM_PRICE_VND default 149_000
BTN_PLANS = "Xem gói Premium"     # spec "Nhãn nút"
BTN_TRIAL = "Dùng thử 14 ngày"    # spec "Nhãn nút"; account/feat_premium.py:155 uses callback premium:trial


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có ({SPEC}): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có ({SPEC})")
    return getattr(mod, attr)


def run(value):
    return asyncio.run(value) if inspect.isawaitable(value) else value


def fill(tpl, pn="anh", **kw):
    return tpl.format(pn=pn, Pn=pn.capitalize(), price=PRICE, **kw)


def vn_ddmm(ts):
    return dt.datetime.fromtimestamp(ts, VN).strftime("%d/%m")


def labels(markup):
    if markup is None:
        return []
    return [b.text for row in markup.inline_keyboard for b in row]


def callbacks(markup):
    if markup is None:
        return []
    return [b.callback_data for row in markup.inline_keyboard for b in row]


# ---- fakes ---------------------------------------------------------------------------------------
class FakeBot:
    """Records every send. defaults=None so telegram.Update.de_json works with it."""
    defaults = None

    def __init__(self):
        self.calls = []
        self.fail_for = set()

    async def send_message(self, chat_id=None, text=None, **kw):
        self.calls.append({"chat_id": chat_id, "text": text or "", "kw": kw})
        if chat_id in self.fail_for:
            raise RuntimeError("send failed (test)")
        return types.SimpleNamespace(message_id=1000 + len(self.calls), photo=None, media_group_id=None)

    def to(self, chat_id):
        return [c for c in self.calls if c["chat_id"] == chat_id]


class FakeQueue:
    def __init__(self):
        self.items = []

    async def put(self, item):
        self.items.append(item)


def make_ctx():
    bot = FakeBot()
    app = types.SimpleNamespace(update_queue=FakeQueue(), user_data={}, bot=bot)
    return types.SimpleNamespace(bot=bot, application=app, user_data={}, chat_data={}, job_queue=None, args=[])


class FakeUpdate:
    def __init__(self, uid):
        self.replies = []      # (text, reply_markup)

        async def reply_text(text, **kw):
            self.replies.append((text, kw.get("reply_markup")))

        async def reply_photo(photo=None, caption="", **kw):
            self.replies.append((caption, kw.get("reply_markup")))
        self.effective_user = types.SimpleNamespace(id=uid, first_name="B", username=None)
        self.effective_chat = types.SimpleNamespace(id=uid)
        self.message = types.SimpleNamespace(reply_text=reply_text, reply_photo=reply_photo,
                                             chat=self.effective_chat, chat_id=uid)


# ---- world ---------------------------------------------------------------------------------------
class World:
    def __init__(self, mp, path):
        from core import config
        import db
        self.path = path
        mp.setattr(config, "DB_PATH", path)
        mp.setenv("BOT_DB_PATH", path)
        mp.setenv("WA_PHONE_NUMBER_ID", "1234567890123")    # tests/test_v3_bridges_27_11.py: WhatsApp enabled
        mp.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset(), raising=False)
        mp.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN, raising=False)
        db.init_db(path)
        from db import zalo, whatsapp
        zalo.init_zalo_tables(path)
        whatsapp.init_whatsapp_tables(path)
        for uid in (Z, W, L, F, P, T, U, PZ):
            db.get_or_create_broker(uid, f"u{uid}", f"MG {uid}")
            self.exec("UPDATE brokers SET pronoun='anh' WHERE user_id=?", (uid,))
        for uid in (P, PZ):
            self.exec("UPDATE brokers SET tier='premium', tier_expires_at=? WHERE user_id=?",
                      (time.time() + 60 * DAY, uid))
        self.exec("UPDATE brokers SET trial_ends_at=? WHERE user_id=?", (time.time() + 7 * DAY, T))
        self.exec("UPDATE brokers SET trial_ends_at=? WHERE user_id=?", (time.time() - DAY, U))
        self.link_zalo(Z)
        self.link_wa(W)
        self.link_zalo(PZ)
        from db import gate
        assert gate.effective_tier(F, path=path) == "free", "fixture: F free (no pilot, no trial)"
        assert gate.effective_tier(U, path=path) == "free", "fixture: U free (trial ended)"
        assert gate.effective_tier(P, path=path) == "premium", "fixture: P premium"
        assert gate.effective_tier(T, path=path) == "premium", "fixture: T on personal trial"
        assert gate.personal_trial_available(F, path=path) and not gate.personal_trial_available(U, path=path)

    def link_zalo(self, uid):
        self.exec("INSERT INTO zalo_links (zalo_id, telegram_id, zalo_name, linked_at) VALUES (?,?,?,?)",
                  (f"zalo-{uid}", uid, "Z", int(time.time())))

    def link_wa(self, uid):
        self.exec("INSERT INTO wa_links (phone, telegram_id, wa_name, linked_at) VALUES (?,?,?,?)",
                  (f"8490{uid}", uid, "W", int(time.time())))

    def exec(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute(sql, args)
            conn.commit()

    def rows(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.row_factory = sqlite3.Row
            return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def has_table(self, name):
        return bool(self.rows("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)))

    # -- bridge tier
    def activate(self):
        """First run of the new code on this DB (spec 2: migrate(path))."""
        need("db.bridge_tier", "migrate")(self.path)

    def activated_at(self):
        rows = self.rows("SELECT value FROM bridge_tier_meta WHERE key='activated_at'")
        assert rows, "spec 2: bridge_tier_meta phải có key activated_at sau migrate"
        return float(rows[0]["value"])

    def set_activated_at(self, ts):
        """Move the grace clock at its source (R9)."""
        self.exec("UPDATE bridge_tier_meta SET value=? WHERE key='activated_at'", (str(int(ts)),))

    def deadline(self, days=30):
        return self.activated_at() + days * DAY

    def grace(self, uid):
        rows = self.rows("SELECT * FROM bridge_grace WHERE broker_id=?", (uid,))
        return rows[0] if rows else None

    def code_rows(self, uid):
        n = 0
        for table in ("zalo_pairing_codes", "wa_pairing_codes"):
            if self.has_table(table):
                n += len(self.rows(f"SELECT 1 FROM {table} WHERE telegram_id=?", (uid,)))
        return n


@pytest.fixture
def w(monkeypatch, tmp_path):
    world = World(monkeypatch, str(tmp_path / "bridgetier.db"))
    # BRIDGEFREE 05/12 (Khanh): cầu thuộc gói Miễn phí; luật Premium dưới đây chỉ chạy khi admin bật TIER_PREMIUM_BRIDGE.
    from db import settings
    settings.set("TIER_PREMIUM_BRIDGE", True, ADMIN, path=world.path)
    return world


def refusal(uid, now=None):
    fn = need("db.bridge_tier", "bridge_refusal")
    return fn(uid) if now is None else fn(uid, now=now)


# ======================================================================== 1. feature_refusal / bridge_refusal
def test_free_broker_is_refused_the_bridge_feature(w):
    from db import gate
    r = gate.feature_refusal(F, "bridge")
    assert r is not None and r["kind"] == "tier_required" and r["feature"] == "bridge", r
    # spec 1: FEATURE_TIER["bridge"]="premium", FEATURE_NAME_VI["bridge"]="Cầu Zalo/WhatsApp" (db/gate.py:346 builds text_vi)
    # BRIDGEFREE 05/12: bảng mặc định là "free"; fixture w bật TIER_PREMIUM_BRIDGE nên cầu cần Premium.
    assert gate.tier_needed("bridge") == "premium"
    assert "Cầu Zalo/WhatsApp" in r["text_vi"], r["text_vi"]


def test_paid_premium_broker_may_use_the_bridge(w):
    from db import gate
    w.activate()
    assert gate.feature_refusal(P, "bridge") is None
    assert refusal(P) is None, "spec 2: Premium hiệu lực -> bridge_refusal None"


def test_broker_on_personal_trial_may_use_the_bridge(w):
    from db import gate
    w.activate()
    assert gate.feature_refusal(T, "bridge") is None
    assert refusal(T) is None, "spec luật (e): dùng thử 14 ngày tính là Premium"


def test_pilot_mode_lets_a_free_broker_use_the_bridge(w):
    from db import gate
    w.activate()
    assert refusal(F) is not None, "trước khi bật PILOT_MODE, F (Free, không chuyển tiếp) bị chặn"
    assert gate.set_pilot_mode(ADMIN, True, path=w.path)["kind"] == "ok"
    assert gate.feature_refusal(F, "bridge") is None
    assert refusal(F) is None, "spec luật (e): PILOT_MODE tính là Premium"


def test_refusal_payload_shape_and_trial_flag(w):
    w.activate()
    r = refusal(F)
    assert r == {"kind": "tier_required", "feature": "bridge", "trial_available": True,
                 "text_vi": fill(C4A)}, r                              # spec 2 bridge_refusal + C4a
    r = refusal(U)
    assert r is not None and r["trial_available"] is False and r["text_vi"] == fill(C4B), r   # C4b


# ======================================================================== 2. one-time activation
def test_brokers_linked_at_first_migrate_get_the_grace(w):
    w.activate()
    for uid in (Z, W):
        g = w.grace(uid)
        assert g is not None and g.get("eligible") == 1, f"spec 2: {uid} có liên kết lúc kích hoạt -> dòng eligible=1"
        assert refusal(uid) is None, f"{uid} còn chuyển tiếp -> được dùng cầu"
    assert w.grace(F) is None, "F không có liên kết -> không có dòng chuyển tiếp"


def test_broker_who_links_after_activation_gets_no_grace(w):
    w.activate()
    w.link_zalo(L)
    w.activate()                       # the bot restarts: migrate runs again
    g = w.grace(L)
    assert g is None or not g.get("eligible"), "spec luật (a): người nối sau áp luật ngay"
    r = refusal(L)
    assert r is not None and r["kind"] == "tier_required", r


def test_second_migrate_keeps_activated_at(w):
    w.activate()
    first = w.activated_at()
    w.set_activated_at(first - 5 * DAY)
    moved = w.activated_at()
    w.activate()
    assert w.activated_at() == moved, "spec 2: activated_at ghi một lần, migrate lần sau không đổi"
    assert len(w.rows("SELECT * FROM bridge_tier_meta WHERE key='activated_at'")) == 1


# ======================================================================== 3. deadline
def test_grace_allows_before_the_deadline_and_blocks_after(w):
    w.activate()
    end = w.deadline(30)
    assert refusal(Z, now=end - 60) is None, "còn chuyển tiếp -> cầu đi được"
    r = refusal(Z, now=end + 60)
    assert r is not None and r["kind"] == "tier_required", "quá hạn chuyển tiếp -> bị chặn"


def test_grace_days_setting_moves_the_deadline(w):
    from db import settings
    w.activate()
    assert settings.get("BRIDGE_GRACE_DAYS", w.path) == 30, "spec 2: BRIDGE_GRACE_DAYS mặc định 30"
    start = w.activated_at()
    assert refusal(Z, now=start + 20 * DAY) is None
    settings.set("BRIDGE_GRACE_DAYS", 10, ADMIN, path=w.path)
    assert refusal(Z, now=start + 9 * DAY) is None
    assert refusal(Z, now=start + 11 * DAY) is not None, "spec 2: đọc lúc gọi, quản trị đổi thì hạn đổi theo"


def test_grace_ended_broker_is_blocked_at_the_handler(w):
    feat_bridge = importlib.import_module("intake.feat_bridge")
    w.activate()
    w.set_activated_at(time.time() - 31 * DAY)
    ctx = make_ctx()
    run(feat_bridge.handle_bridge_forward(ctx, {"broker_id": Z, "source": "zalo", "text": "Cho thuê căn 2PN 12tr"}))
    assert ctx.application.update_queue.items == [], "quá hạn chuyển tiếp: không update nào vào hàng"
    sent = ctx.bot.to(Z)
    assert len(sent) == 1 and sent[0]["text"] == fill(C3, kenh="Zalo"), sent


def test_grace_broker_post_still_goes_through_the_handler(w):
    feat_bridge = importlib.import_module("intake.feat_bridge")
    w.activate()
    ctx = make_ctx()
    run(feat_bridge.handle_bridge_forward(ctx, {"broker_id": W, "source": "whatsapp", "text": "Cho thuê căn 2PN 12tr"}))
    assert len(ctx.application.update_queue.items) == 1, "còn chuyển tiếp: tin vào hàng như cũ"
    assert not [c for c in ctx.bot.to(W) if "chưa được đăng" in c["text"]]
    assert refusal(W) is None


# ======================================================================== 4. handle_bridge_forward
def _forward(ctx, uid, source="zalo", spool=None):
    feat_bridge = importlib.import_module("intake.feat_bridge")
    payload = {"broker_id": uid, "source": source, "text": "Cho thuê căn 2PN Hải Châu 12tr"}
    if spool:
        payload["spool"] = spool
    run(feat_bridge.handle_bridge_forward(ctx, payload))


def test_blocked_broker_post_is_not_queued(w):
    w.activate()
    assert refusal(F) is not None
    ctx = make_ctx()
    _forward(ctx, F)
    assert ctx.application.update_queue.items == [], "spec 3: bị chặn -> không update nào vào hàng"


def test_blocked_broker_gets_exactly_one_c3_with_the_plans_button(w):
    w.activate()
    ctx = make_ctx()
    _forward(ctx, F, source="whatsapp")
    sent = ctx.bot.to(F)
    assert len(sent) == 1, f"spec 3: đúng 1 tin báo cho chính MG, nhận {sent}"
    assert sent[0]["text"] == fill(C3, kenh="WhatsApp"), sent[0]["text"]          # C3 duyệt 04/12
    assert any(BTN_PLANS in t for t in labels(sent[0]["kw"].get("reply_markup"))), "C3 kèm nút «Xem gói Premium»"
    assert [c["chat_id"] for c in ctx.bot.calls] == [F], "không gửi cho ai khác"


def test_second_drop_within_24h_gets_the_short_notice_without_button(w):
    w.activate()
    ctx = make_ctx()
    _forward(ctx, F, source="zalo")
    _forward(ctx, F, source="zalo")
    sent = ctx.bot.to(F)
    assert len(sent) == 2, f"spec block_notice: mọi tin bị bỏ đều có đúng 1 tin báo, nhận {len(sent)}"
    second = sent[1]
    assert second["text"] != sent[0]["text"], "lần sau trong 24 giờ là C3b, không phải C3"
    assert second["text"] == fill(C3B, kenh="Zalo"), second["text"]              # C3b duyệt 04/12
    assert BTN_PLANS not in " ".join(labels(second["kw"].get("reply_markup"))), "C3b không nút"
    assert ctx.application.update_queue.items == []


def test_drop_after_24h_gets_the_full_c3_again(w):
    w.activate()
    ctx = make_ctx()
    _forward(ctx, F)
    g = w.grace(F)
    assert g is not None and g["last_block_notice_at"], "spec block_notice: ghi mốc last_block_notice_at"
    w.exec("UPDATE bridge_grace SET last_block_notice_at=? WHERE broker_id=?",
           (float(g["last_block_notice_at"]) - DAY - 60, F))
    _forward(ctx, F)
    sent = ctx.bot.to(F)
    assert len(sent) == 2 and sent[1]["text"] == fill(C3, kenh="Zalo"), sent
    assert any(BTN_PLANS in t for t in labels(sent[1]["kw"].get("reply_markup")))


def test_block_notice_full_then_short_then_full_after_24h(w):
    block_notice = need("db.bridge_tier", "block_notice")
    w.activate()
    t0 = time.time()
    a = block_notice(F, "zalo", t0)
    b = block_notice(F, "zalo", t0 + 3 * HOUR)
    c = block_notice(F, "zalo", t0 + DAY + 1)
    assert a is not None and b is not None and c is not None, "spec: block_notice KHÔNG BAO GIỜ None"
    assert a["full"] is True and a["text"] == fill(C3, kenh="Zalo"), a
    assert b["full"] is False and b["text"] == fill(C3B, kenh="Zalo"), b          # C3b duyệt 04/12
    assert c["full"] is True, "≥ 24 giờ sau mốc -> C3 lại"
    g = w.grace(F)
    assert g is not None and not g.get("eligible"), "dòng tạo chỉ để ghi mốc thì eligible khác 1"
    assert refusal(F, now=t0 + HOUR) is not None, "dòng ghi mốc không cho hưởng chuyển tiếp"


def test_premium_broker_post_still_goes_into_the_queue(w):
    w.activate()
    ctx = make_ctx()
    _forward(ctx, P)
    assert len(ctx.application.update_queue.items) == 1, "Premium: update vào hàng như cũ"
    assert not [c for c in ctx.bot.to(P) if "chưa được đăng" in c["text"]]
    assert refusal(P) is None


def test_blocked_post_spool_is_still_cleaned(w):
    import bridge_save
    w.activate()
    root = bridge_save.spool_root()
    spool = os.path.join(root, "lot-test-1")
    os.makedirs(spool, exist_ok=True)
    pathlib.Path(spool, "a.jpg").write_bytes(b"\xff\xd8\xff" + b"0" * 10)
    ctx = make_ctx()
    _forward(ctx, F, spool=spool)
    assert refusal(F) is not None
    assert ctx.application.update_queue.items == []
    assert not os.path.exists(spool), "spec 3: vẫn chạy khối finally dọn spool"


# ======================================================================== 5. handle_bridge_answer
def test_bridge_answer_passes_for_a_free_broker_past_grace(w):
    feat_bridge = importlib.import_module("intake.feat_bridge")
    w.activate()
    w.set_activated_at(time.time() - 31 * DAY)
    assert refusal(Z) is not None, "Z đã hết chuyển tiếp"
    ctx = make_ctx()
    run(feat_bridge.handle_bridge_answer(ctx, {"broker_id": Z, "channel": "zalo", "kind": "text", "text": "1"}))
    assert len(ctx.application.update_queue.items) == 1, "spec luật (c): bridge_answer vẫn cho qua"
    assert not [c for c in ctx.bot.to(Z) if "chưa được đăng" in c["text"]]


# ======================================================================== 6. /linkzalo, /linkwhatsapp
def _cmd(name, uid):
    from intake import feat_whatsapp, feat_zalo
    fn = getattr(feat_zalo, name, None) or getattr(feat_whatsapp, name)
    u = FakeUpdate(uid)
    run(fn(u, make_ctx()))
    assert u.replies, f"{name} phải trả lời"
    return u.replies[-1]


def test_linkzalo_free_with_trial_gets_c4a_and_no_code(w):
    w.activate()
    text, kb = _cmd("cmd_linkzalo", F)
    assert w.code_rows(F) == 0, "spec 3: refusal -> không cấp mã"
    assert "quyền của gói Premium" in text
    assert text == fill(C4A), text                                               # C4a duyệt 04/12
    assert any(BTN_TRIAL in t for t in labels(kb)), "trial_available -> nút «Dùng thử 14 ngày»"
    assert "premium:trial" in callbacks(kb), "dùng đúng callback dùng thử đang có (account/feat_premium.py:155)"
    assert any(BTN_PLANS in t for t in labels(kb)), "luôn có «Xem gói Premium»"


def test_linkzalo_free_without_trial_gets_c4b_without_trial_button(w):
    w.activate()
    text, kb = _cmd("cmd_linkzalo", U)
    assert w.code_rows(U) == 0
    assert text == fill(C4B), text                                               # C4b duyệt 04/12
    assert not any(BTN_TRIAL in t for t in labels(kb))
    assert any(BTN_PLANS in t for t in labels(kb))


def test_linkwhatsapp_free_gets_refusal_and_no_code(w):
    w.activate()
    text, _kb = _cmd("cmd_linkwhatsapp", F)
    assert w.code_rows(F) == 0
    assert text == fill(C4A), text


def test_linkzalo_premium_still_gets_a_code(w):
    w.activate()
    _cmd("cmd_linkzalo", P)
    assert w.code_rows(P) == 1, "Premium vẫn được cấp mã như cũ"
    assert refusal(P) is None


# ======================================================================== 7. API
def call(method, path, uid, body=None):
    from webapp import server
    for route in server.ROUTES:
        params = route.match(method, path)
        if params is not None:
            data, code = route.fn(server.Req(uid, params, {}, body or {}, auth_user={"id": uid}))[:2]
            return code, data
    raise AssertionError(f"no route {method} {path}")


def test_post_code_free_is_402_without_code(w):
    w.activate()
    code, data = call("POST", "/api/bridges/code", F, {"channel": "zalo"})
    assert code == 402, (code, data)
    assert data == {"error": "tier_required", "feature": "bridge", "text": fill(C4A), "trial_available": True}, data
    assert w.code_rows(F) == 0


def test_post_send_free_is_402_without_code(w):
    w.activate()
    code, data = call("POST", "/api/bridges/send", U, {"channel": "whatsapp"})
    assert code == 402 and data.get("error") == "tier_required" and data.get("text") == fill(C4B), (code, data)
    assert data.get("trial_available") is False
    assert w.code_rows(U) == 0


def test_get_bridges_tier_block(w):
    w.activate()
    code, free = call("GET", "/api/bridges", F)
    assert code == 200 and "zalo" in free and "whatsapp" in free, "giữ nguyên khoá cũ"
    assert free.get("tier") == {"locked": True, "grace_until": None, "text": fill(C4A)}, free.get("tier")
    _c, grace = call("GET", "/api/bridges", Z)
    tier = grace.get("tier") or {}
    assert tier.get("locked") is False, tier
    assert tier.get("grace_until") is not None and abs(float(tier["grace_until"]) - w.deadline(30)) < 2, tier
    _c, prem = call("GET", "/api/bridges", P)
    assert (prem.get("tier") or {}).get("locked") is False, prem.get("tier")


def test_premium_post_code_still_200(w):
    w.activate()
    code, data = call("POST", "/api/bridges/code", P, {"channel": "zalo"})
    assert code == 200 and data.get("code"), (code, data)
    assert refusal(P) is None


# ======================================================================== 8. due_notices / C1 / C2
def _kinds(notices, uid):
    return sorted(n["kind"] for n in notices if n["broker_id"] == uid)


def test_start_notice_once_and_never_for_premium(w):
    due = need("db.bridge_tier", "due_notices")
    mark = need("db.bridge_tier", "mark_notice")
    w.activate()
    now = w.activated_at() + HOUR
    first = due(now)
    assert _kinds(first, Z) == ["start"] and _kinds(first, W) == ["start"], first
    assert _kinds(first, PZ) == [], "spec 2: không gửi cho Premium hiệu lực"
    assert _kinds(first, F) == [], "không có chuyển tiếp -> không báo"
    ngay = vn_ddmm(w.deadline(30) - 1)
    z = [n for n in first if n["broker_id"] == Z][0]
    assert z["text_vi"] == fill(C1, ngay=ngay), z["text_vi"]                    # C1 duyệt 04/12
    mark(Z, "start", now)
    again = due(now + HOUR)
    assert _kinds(again, Z) == [], "start chỉ một lần"
    assert _kinds(again, W) == ["start"]


def test_reminder_only_in_last_three_days_once(w):
    due = need("db.bridge_tier", "due_notices")
    mark = need("db.bridge_tier", "mark_notice")
    w.activate()
    end = w.deadline(30)
    mark(Z, "start", w.activated_at() + HOUR)
    assert "reminder" not in _kinds(due(end - 4 * DAY), Z), "trước 3 ngày cuối: chưa nhắc"
    inside = due(end - 2 * DAY)
    assert _kinds(inside, Z) == ["reminder"], inside
    r = [n for n in inside if n["broker_id"] == Z][0]
    assert r["text_vi"] == fill(C2, ngay=vn_ddmm(end - 1)), r["text_vi"]       # C2 duyệt 04/12
    mark(Z, "reminder", end - 2 * DAY)
    assert _kinds(due(end - DAY), Z) == [], "reminder một lần"
    assert _kinds(due(end + HOUR), W) == [], "quá hạn: không báo gì nữa"


def test_deadline_date_is_vietnam_date_not_host_date(w):
    due = need("db.bridge_tier", "due_notices")
    w.activate()
    end = dt.datetime(2027, 1, 5, 5, 0, tzinfo=VN).timestamp()       # 05/01 05:00 VN = 04/01 22:00 UTC
    w.set_activated_at(end - 30 * DAY)
    assert vn_ddmm(end - 1) == "05/01"
    assert dt.datetime.fromtimestamp(end - 1, dt.timezone.utc).strftime("%d/%m") == "04/01", \
        "R12: ca này phải có ngày máy/UTC khác ngày Việt Nam"
    notices = due(end - 20 * DAY)
    z = [n for n in notices if n["broker_id"] == Z]
    assert z and z[0]["text_vi"] == fill(C1, ngay="05/01"), z


def test_send_tier_notices_sends_c1_and_marks_only_after_success(w):
    send_tier_notices = need("intake.feat_bridge", "send_tier_notices")
    due = need("db.bridge_tier", "due_notices")
    w.activate()
    now = w.activated_at() + HOUR
    ctx = make_ctx()
    ctx.bot.fail_for.add(W)
    run(send_tier_notices(ctx, now))
    z = ctx.bot.to(Z)
    assert len(z) == 1 and z[0]["text"] == fill(C1, ngay=vn_ddmm(w.deadline(30) - 1)), z
    assert any(BTN_PLANS in t for t in labels(z[0]["kw"].get("reply_markup"))), "C1 kèm nút «Xem gói Premium»"
    assert w.grace(Z)["start_notice_at"], "gửi được -> mark_notice"
    assert not w.grace(W)["start_notice_at"], "gửi lỗi -> không mark"
    assert ctx.bot.to(PZ) == []
    left = due(now + 60)
    assert _kinds(left, W) == ["start"] and _kinds(left, Z) == []


def test_paste_expiry_job_sends_the_tier_notices(w):
    feat_bridge = importlib.import_module("intake.feat_bridge")
    w.activate()
    start = w.activated_at()
    day_vn = dt.datetime.fromtimestamp(start + DAY, VN).replace(hour=10, minute=0, second=0, microsecond=0)
    now = day_vn.timestamp()                    # 10:00 VN: inside PASTE_EXPIRY_HOURS (intake/feat_bridge.py:466)
    ctx = make_ctx()
    run(feat_bridge.paste_expiry_job(ctx, now=now))
    z = ctx.bot.to(Z)
    assert len(z) == 1 and z[0]["text"] == fill(C1, ngay=vn_ddmm(w.deadline(30) - 1)), z


# ======================================================================== 9. send_queue: Premium first
def _queue_world(w, monkeypatch):
    from db import renter_scan, send_queue
    monkeypatch.setattr(renter_scan, "lead_still_due", lambda *a, **k: True)
    monkeypatch.setattr(renter_scan, "lead_payload_current", lambda *a, **k: True)
    now = dt.datetime(2026, 12, 10, 10, 0, tzinfo=VN).timestamp()        # daytime VN: no quiet hours
    return send_queue, now


def _recorder():
    order = []

    async def send(broker_id, payload):
        order.append(broker_id)
    return order, send


def test_premium_lead_is_sent_before_an_older_free_lead(w, monkeypatch):
    send_queue, now = _queue_world(w, monkeypatch)
    assert send_queue.enqueue("renter_lead", "rq-free", F, {"x": 1}, now=now - 10, path=w.path)
    assert send_queue.enqueue("renter_lead", "rq-prem", P, {"x": 2}, now=now - 5, path=w.path)
    ids = {r["broker_id"]: r["id"] for r in w.rows("SELECT id, broker_id FROM send_queue")}
    assert ids[F] < ids[P], "fixture: dòng Free có id nhỏ hơn"
    order, send = _recorder()
    run(send_queue.send_due(send, now=now, path=w.path))
    assert order == [P, F], f"spec 4: lead Premium đứng trước lead Free, nhận {order}"


def test_no_lead_is_dropped_or_delayed(w, monkeypatch):
    send_queue, now = _queue_world(w, monkeypatch)
    send_queue.enqueue("renter_lead", "rq-free", F, {}, now=now - 10, path=w.path)
    send_queue.enqueue("renter_lead", "rq-prem", P, {}, now=now - 5, path=w.path)
    order, send = _recorder()
    run(send_queue.send_due(send, now=now, path=w.path))
    assert sorted(order) == sorted([F, P]), f"Q1/Q4: cả hai đều gửi trong cùng lượt, nhận {order}"
    rows = w.rows("SELECT broker_id, status FROM send_queue ORDER BY id")
    assert all(r["status"] == "sent" for r in rows), rows


def test_other_kinds_keep_id_order_ahead_of_free_leads(w, monkeypatch):
    send_queue, now = _queue_world(w, monkeypatch)
    send_queue.enqueue("renter_lead", "rq-free", F, {}, now=now - 10, path=w.path)
    send_queue.enqueue("renter_home_reply", "rq-other", U, {}, now=now - 8, path=w.path)
    send_queue.enqueue("renter_lead", "rq-prem", P, {}, now=now - 5, path=w.path)
    order, send = _recorder()
    run(send_queue.send_due(send, now=now, path=w.path))
    # spec 4 khoá sắp: (0 nếu không phải lead Free, 1 nếu lead Free), id
    assert order == [U, P, F], order


# ======================================================================== 10. plan_cards
def test_premium_card_lists_the_bridge_first(w):
    from db import brokers
    prem = [c for c in brokers.plan_cards() if c["tier"] == "premium"][0]
    assert prem["benefits_vi"][1:1 + len(C6)] == C6, prem["benefits_vi"]     # C6; cau 81 (05/12): sau dong «Toàn bộ tính năng gói Miễn phí»
    assert not any("Zalo/WhatsApp" in b for b in prem["benefits_vi"])         # Khanh 05/12: cầu không là quyền Premium
    free = [c for c in brokers.plan_cards() if c["tier"] == "free"][0]
    assert not any("Zalo/WhatsApp" in b for b in free["benefits_vi"])


def test_grace_and_button_copy_is_verbatim_as_approved():
    """Khanh duyệt nguyên văn 04/12/2026: câu phụ chuyển tiếp + nhãn nút vi/en."""
    from db import bridge_tier
    assert bridge_tier.TEXTS_VI["grace"] == "Miễn phí tới hết {ngay}"
    assert bridge_tier.TEXTS_EN["grace"] == "Free until the end of {ngay}"
    assert bridge_tier.TEXTS_VI["plans_button"] == "Xem gói Premium"
    assert bridge_tier.TEXTS_EN["plans_button"] == "See Premium plans"
    assert bridge_tier.TEXTS_VI["trial_button"] == "Dùng thử 14 ngày"
    assert bridge_tier.TEXTS_EN["trial_button"] == "Try free for 14 days"
