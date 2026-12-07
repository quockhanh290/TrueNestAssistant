"""TGFIX 07/12 mục 4: bot khách Ember, tài khoản Telegram tiếng Anh.
(a) /start -> lời chào en (A1) + nút; bấm «Tiếng Việt» -> tin chỉ còn mode_prompt vi, mất lời chào.
    Gốc: feat_renter on_callback nhánh action 'lang' (không có chữ gõ trước) lưu bước mode rồi vẽ _step_view -> mode_prompt.
(b) /start lại -> vẫn tiếng Anh. Gốc: on_start chỉ đọc language_code của Telegram, bỏ qua ngôn ngữ đã chọn (lưu ở
    nháp) và ngôn ngữ của yêu cầu (renter_rules.stored_language: nháp -> yêu cầu -> mới nhất -> Telegram).
Đường thật: renter.feat_renter qua harness CB1 (DB tạm, Telegram giả)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent / "acceptance" / "clientbot"
sys.path.insert(0, str(HERE))
from cb_harness import U1, datas, env, prod  # noqa: E402,F401

from renter import renter_text as text  # noqa: E402


def _tok(env):
    return env.draft(U1)["token"]


def test_picking_vietnamese_redraws_the_greeting_in_vietnamese(env):
    prod("renter.feat_renter")
    out = env.cmd(U1, "start", "en")
    assert out[-1]["text"] == text.get("greeting", "en")
    out = env.tap(U1, "rb:lang:%s:vi" % _tok(env), "en")
    assert out[-1]["text"] == text.get("greeting", "vi")              # trước sửa: text.get("mode_prompt", "vi")
    assert {d.rsplit(":", 1)[-1] for d in datas(out, "rb:mode:")} == {"text", "ask"}
    assert len(datas(out, "rb:lang:")) == 5
    assert env.draft(U1)["language"] == "vi" and env.draft(U1)["step"] == "mode"


def test_chosen_language_survives_a_new_start(env):
    prod("renter.feat_renter")
    env.cmd(U1, "start", "en")
    env.tap(U1, "rb:lang:%s:vi" % _tok(env), "en")
    out = env.cmd(U1, "start", "en")
    assert out[-1]["text"] == text.get("greeting", "vi")              # trước sửa: lời chào tiếng Anh
    assert env.draft(U1)["language"] == "vi"


def test_unknown_telegram_language_then_pick_shows_the_greeting(env):
    prod("renter.feat_renter")
    out = env.cmd(U1, "start", None)
    assert env.draft(U1)["step"] == "lang"
    out = env.tap(U1, "rb:lang:%s:vi" % _tok(env), None)
    assert out[-1]["text"] == text.get("greeting", "vi")
    out = env.cmd(U1, "start", None)                                   # đã chọn: không hỏi lại ngôn ngữ
    assert out[-1]["text"] == text.get("greeting", "vi") and env.draft(U1)["step"] == "mode"


def test_new_renter_still_follows_telegram(env):
    prod("renter.feat_renter")
    out = env.cmd(U1, "start", "en")
    assert out[-1]["text"] == text.get("greeting", "en") and env.draft(U1)["language"] == "en"
