import datetime as dt

from reminders import feat_remind_digests


def test_midday_and_evening_escape_client_names(monkeypatch):
    now = dt.datetime(2026, 10, 20, 12, tzinfo=feat_remind_digests.vntime.VN_TZ)
    viewing = {"scheduled_at": int(now.timestamp()), "status": "scheduled", "client_name": "A <& B",
               "listing_ids": [], "feedback": '"Đã gọi <&"'}
    monkeypatch.setattr(feat_remind_digests.today, "viewings_for_day",
                        lambda *args, **kwargs: [viewing])
    monkeypatch.setattr(feat_remind_digests.today, "followup_clients_for",
                        lambda *args, **kwargs: [{"name": "A <& B", "id": "cli:1"}])
    monkeypatch.setattr(feat_remind_digests.remind_digests, "listings_created",
                        lambda *args, **kwargs: 0)
    monkeypatch.setattr(feat_remind_digests.remind_digests, "deals_between",
                        lambda *args, **kwargs: [])
    monkeypatch.setattr(feat_remind_digests.remind_digests, "feedback_viewings",
                        lambda *args, **kwargs: [{"id": "vw:1", "client_name": "A <& B"}])
    monkeypatch.setattr(feat_remind_digests.today, "listings_to_refresh",
                        lambda *args, **kwargs: [])
    monkeypatch.setattr(feat_remind_digests, "get_pronoun", lambda _uid: "anh")
    # GROUPC-3 skips items already mentioned today; this test has no database.
    monkeypatch.setattr(feat_remind_digests.remind_budget, "mention_count",
                        lambda *args, **kwargs: 0)
    monkeypatch.setattr(feat_remind_digests.remind_digests, "listing_ids_created",
                        lambda *args, **kwargs: [])

    start, noon, end = feat_remind_digests._bounds(now)
    midday = feat_remind_digests._midday(1, now, start, noon, end)[0]
    evening = feat_remind_digests._evening(1, now, start, noon, end)[0]
    assert "A &lt;&amp; B" in midday
    assert "A &lt;&amp; B" in evening
    assert "A <& B" not in midday + evening
