"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

CHATFIX nhóm D (Khanh chọn sửa 11/11).
D1  c07: tin tuyển dụng nhận cùng câu với chuyện phiếm ("chưa đủ dấu hiệu bất động sản").
    Tin tuyển dụng phải có lý do riêng (như tin bán nhà đã có), ở hàm dùng chung
    parser.intake_verdict (bot và mini app api_clients_deals cùng gọi).
D2  c09: Khanh thấy màn chọn căn lần đầu thiếu "(đã chọn 1/5)". Bản ghi c09 và lần chạy lại trên
    main 7cafdec ĐỀU có "(đã chọn 1/5)" ngay lần đầu -> chưa tái hiện (spec Q-D2). Ở đây chỉ có
    test bảo vệ.
Kiểm ý, không kiểm nguyên câu.
"""
import re

from cf_harness import bot_after, buttons, scenario


def _reply(name):
    outs = [e for e in bot_after(scenario(name)) if e["text"].strip()]
    assert outs, f"{name}: bot im lặng"
    return outs[-1]["text"]


def _verdicts():
    return scenario("d1_chat")["state"]["verdicts"]


def test_d1_job_post_verdict_has_own_reason():
    v = _verdicts()
    for k in ("job", "job2"):
        assert v[k][0] != "listing", f"tin tuyển dụng thành bài cho thuê: {v[k]}"
        assert v[k][1] != v["chat"][1], f"tin tuyển dụng cùng lý do với chuyện phiếm: {v[k][1]!r}"
        assert v[k][1] != v["sale"][1], f"tin tuyển dụng bị gọi là bài bán: {v[k][1]!r}"


def test_d1_job_forward_reply_differs_from_chitchat():
    chat = _reply("d1_chat")
    for name in ("d1_job", "d1_job_typed"):
        job = _reply(name)
        assert job != chat, f"{name}: tin tuyển dụng nhận đúng câu của chuyện phiếm: {job[:80]!r}"
        assert "dấu hiệu bất động sản" not in job, \
            f"{name}: vẫn nói 'chưa đủ dấu hiệu bất động sản' cho tin tuyển dụng"


def test_d1_guard_sale_and_chitchat_keep_their_reasons():
    v = _verdicts()
    assert v["sale"][0] == "not_rental" and "bán" in v["sale"][1], v["sale"]
    assert v["chat"][0] == "not_rental", v["chat"]
    assert "bán" in _reply("d1_sale").lower()
    chat = _reply("d1_chat")
    assert "Loại:" not in chat and any(d.startswith("menu:") for _, d in buttons(bot_after(scenario("d1_chat")))), \
        "chuyện phiếm không còn bị từ chối kèm nút về trang chính"


def test_d1_guard_rental_posts_still_accepted():
    assert _verdicts()["full"][0] == "listing"
    texts = [e["text"] for e in bot_after(scenario("d1_rental_guard"))]
    assert any("Loại:" in t and "10tr" in t for t in texts), \
        "bài cho thuê nhắc 'người đi làm' bị chặn nhầm"


def test_d2_guard_first_pick_shows_selected_count():
    res = scenario("d2_pick")
    outs = bot_after(res, res["state"]["m1"])
    head = outs[0]["text"].splitlines()[0] if outs else ""
    assert re.search(r"(?<!\d)1\s*/\s*\d+", head), f"màn chọn lần đầu không ghi số đã chọn: {head!r}"
    ticked = [lab for lab, _ in buttons(outs[:1]) if lab.startswith("✅ 🏠")]
    assert len(ticked) == 1, f"lần đầu phải có đúng 1 căn đã tick: {ticked}"
