"""BRIDGETEXT C1 (Khanh 03/12): 2+ bài chữ đang chờ ảnh trên cầu, ảnh muộn -> hỏi «của bài nào» bằng số."""
from test_bridgefix3_27_11 import _rid_photos, _rid_texts, _story, broker  # noqa: F401


def _forward(texts, n):
    steps = []
    for i in range(n):
        steps += [{"forward": {"text": texts[3 + i], "src_ref": f"SRC_T{i}", "channel": "whatsapp"}}, {"quiet": 1.5}]
    return steps


def _run(broker, n, answer):
    texts = _rid_texts()
    p = _rid_photos(6, 1)
    steps = _forward(texts, n) + [{"age": 660}, {"run_job": "text_wait_review_job"}, {"quiet": 1.0}, {"age": 60},
        {"forward": {"photos": p, "src_ref": "SRC_LATE", "channel": "whatsapp"}}, {"quiet": 2.5}, {"mark_sent": True}]
    if answer:
        steps += [{"answer": {"text": answer, "quote": "last_options", "src_ref": "S_ANS", "channel": "whatsapp"}},
                  {"quiet": 2.5}]
    return _story(broker, p, steps, channel="whatsapp")


def _ask(res):
    return [r for r in res["relay"] if "ảnh này là của bài nào" in r["text"] and r["options"]]


def test_three_posts_numbered_question_then_right_number_joins(broker):
    res = _run(broker, 3, "3")
    ask = _ask(res)
    assert len(ask) == 1 and len(ask[0]["options"]) == 4, [(r["text"][:200], r["options"]) for r in ask]   # 3 bài + Không bài nào
    assert "Gõ số để chọn" in ask[0]["text"]
    third = ask[0]["options"][2]["label"]
    assert any(t["text"].startswith("Đã ghép 1 ảnh vào bài " + third[:25]) for t in res["relay"]), third
    assert not any("đã đưa vào mục Cần xem" in t["text"] for t in res["relay"])


def test_wrong_number_is_not_a_join(broker):
    res = _run(broker, 2, "9")
    texts = [r["text"] for r in res["relay"]]
    assert any(t.startswith("Số 9 không thuộc câu hỏi này") for t in texts), texts
    assert not any(t.startswith("Đã ghép 1 ảnh vào bài") for t in texts)


def test_none_of_them_goes_to_can_xem(broker):
    res = _run(broker, 2, "3")     # option 3 = «Không bài nào»
    texts = [r["text"] for r in res["relay"]]
    assert any("đã đưa 1 ảnh này vào mục Cần xem" in t for t in texts), texts
    assert not any(t.startswith("Đã ghép 1 ảnh vào bài") for t in texts)


def test_telegram_kept_notice_unchanged(broker):
    import db
    from intake import feat_intake
    t = _rid_texts()
    from test_bridgefix3_27_11 import UID
    db.create_paste_draft(UID, UID, raw_text=t[3], source="forward", forward_source="")
    row, _ = db.create_paste_draft(UID, UID, raw_text=t[5], source="forward", forward_source="")
    text = str(feat_intake._kept_notice(row, broker_id=UID, bridge=False))
    assert "nên ảnh gửi sau em sẽ hỏi" not in text, text    # câu của cầu; Telegram giữ câu PHOTOFIX6 cũ
