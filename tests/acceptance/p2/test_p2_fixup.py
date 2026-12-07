"""P2 test chap nhan — phan sua du lieu `deploy/vps/promote_fixup.py` (dac ta docs/plan/p2-dac-ta-chep-db-2026-12-07.md,
buoc 3 va buoc 5). Viet truoc khi co code: phai DO cho toi khi Codex viet xong.

GIAO DIEN DA CHOT (Codex viet theo dung the nay):
- `deploy/vps/promote_fixup.py` (khong phai package; test nap bang duong dan tep) co ham
      fixup(db_path, now=None) -> dict
  sua TAI CHO DB o `db_path` (la BAN SAO; ham khong bao gio mo DB nao khac), trong mot giao dich. `now` (epoch giay,
  mac dinh time.time()) la "luc chep". Bao cao tra ve co toi thieu cac khoa (gia tri int tru khi ghi khac):
      photo_file_id_cleared        so muc anh da xoa telegram_file_id (moi muc co web_url; ca muc dung tu cot cu)
      photo_only_file_id           so muc anh chi co file_id (giu nguyen)
      photo_only_file_id_listings  list id can co muc anh chi co file_id
      outbox_marked_sent           so dong outbox_notifications sent_at NULL -> now
      send_queue_failed            so dong send_queue 'queued' -> 'failed' (ly do 'promoted')
      pending_asks_closed          so dong pending_asks mo -> dong
      bridge_relay_out_closed      so dong bridge_relay_out da danh dau xong
      deleted                      dict {ten bang: so dong da xoa} cho bot_user_state, rate_hits, broker_bot_blocked,
                                   photo_upload_retries (chi dong reason 'fetch')
  Bang thieu (DB cu) thi bo qua, khong loi.
- CLI: `python deploy/vps/promote_fixup.py --db PATH` -> goi fixup(PATH), in bao cao tieng Viet, thoat 0.

Luat duoc ghim (dac ta buoc 3/5): xem ten tung test.
Ghi chu doan: send_queue khong co cot ly do -> 'promoted' chi nam trong bao cao/in ra, test chi kiem status='failed'.
Bang `photo_retry` cua dac ta trong code ten la `photo_upload_retries` (db/photo_retry.py).
"""
import importlib.util
import os
import shutil
import sqlite3
import subprocess
import sys

import pytest

import p2_seed as S

FIXUP = S.ROOT / "deploy" / "vps" / "promote_fixup.py"


@pytest.fixture(scope="module")
def template_db(tmp_path_factory):
    path = tmp_path_factory.mktemp("p2tpl") / "broker_bot.db"
    S.build_seeded_db(path)
    return path


@pytest.fixture()
def src(template_db, tmp_path):
    """Ban 'nguon' (giu nguyen de so) va ban 'chep' (fixup sua)."""
    source = tmp_path / "source.db"
    copy = tmp_path / "copy.db"
    shutil.copyfile(template_db, source)
    shutil.copyfile(template_db, copy)
    return source, copy


@pytest.fixture(scope="module")
def fixup_mod():
    if not FIXUP.exists():
        pytest.fail(f"chua co {FIXUP.relative_to(S.ROOT)} (P2 chua code)")
    spec = importlib.util.spec_from_file_location("p2_promote_fixup", FIXUP)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert callable(getattr(mod, "fixup", None)), "promote_fixup.py phai co ham fixup(db_path, now=None)"
    return mod


@pytest.fixture()
def fixed(fixup_mod, src):
    source, copy = src
    report = fixup_mod.fixup(str(copy), now=S.NOW)
    assert isinstance(report, dict)
    return source, copy, report


def _conn(path):
    return sqlite3.connect(str(path))


# ---- anh ---------------------------------------------------------------------------------------------------------

def test_photo_entries_with_web_url_lose_telegram_file_id(fixed):
    _, copy, report = fixed
    with _conn(copy) as c:
        seen_with_url = 0
        for lid in S.LISTING_PHOTOS:
            entries, _row = S.listing_entries(c, lid)
            assert entries, f"{lid}: phai con muc anh"
            for e in entries:
                if e.get("web_url"):
                    seen_with_url += 1
                    assert not e.get("telegram_file_id"), f"{lid}/{e['id']}: con file_id cua bot staging"
    assert seen_with_url == 5
    assert report["photo_file_id_cleared"] == 5


def test_legacy_photo_file_ids_column_drops_ids_of_entries_with_web_url(fixed):
    _, copy, _ = fixed
    import json
    with _conn(copy) as c:
        got = {lid: json.loads(c.execute("SELECT photo_file_ids FROM tg_listings WHERE id=?", (lid,)).fetchone()[0])
               for lid in S.LISTING_PHOTOS}
    assert got["L1"] == []
    assert got["L2"] == ["FID_C"]
    assert got["L3"] == []
    flat = [f for v in got.values() for f in v]
    assert not (set(flat) & S.FILE_IDS_WITH_URL)


def test_photo_web_urls_and_entry_count_are_unchanged(fixed):
    source, copy, _ = fixed
    with _conn(source) as a, _conn(copy) as b:
        for lid in S.LISTING_PHOTOS:
            before, _ = S.listing_entries(a, lid)
            after, _ = S.listing_entries(b, lid)
            assert before, f"{lid}: du lieu mau phai co anh"
            assert [e.get("web_url") for e in after] == [e.get("web_url") for e in before]


def test_photo_entry_with_only_file_id_is_kept_and_counted(fixed):
    _, copy, report = fixed
    with _conn(copy) as c:
        entries, _ = S.listing_entries(c, S.ONLY_FILE_ID_LISTING)
    only = [e for e in entries if not e.get("web_url")]
    assert only, "muc chi co file_id phai con"
    assert [e["telegram_file_id"] for e in only] == ["FID_C"]
    assert report["photo_only_file_id"] == 1
    assert list(report["photo_only_file_id_listings"]) == [S.ONLY_FILE_ID_LISTING]


# ---- hang cho ----------------------------------------------------------------------------------------------------

def test_unsent_outbox_rows_get_sent_at_now_and_are_not_deleted(fixed):
    source, copy, report = fixed
    with _conn(source) as a, _conn(copy) as b:
        ids_before = sorted(r[0] for r in a.execute("SELECT id FROM outbox_notifications"))
        rows = dict(b.execute("SELECT id, sent_at FROM outbox_notifications").fetchall())
    assert ids_before, "du lieu mau phai co outbox"
    assert sorted(rows) == ids_before, "khong duoc xoa dong outbox (id la khoa chong trung)"
    assert rows["consent-fee:3:7001"] == S.NOW
    assert rows["o2"] == S.NOW
    assert rows["o3"] == S.T0 + 5, "dong da gui giu nguyen sent_at"
    assert report["outbox_marked_sent"] == 2


def test_queued_send_queue_rows_become_failed(fixed):
    _, copy, report = fixed
    with _conn(copy) as c:
        st = dict(c.execute("SELECT id, status FROM send_queue").fetchall())
    assert st, "du lieu mau phai co send_queue"
    assert st == {1: "failed", 2: "sent", 3: "failed"}
    assert report["send_queue_failed"] == 1


def test_open_pending_asks_are_closed_and_closed_ones_untouched(fixed):
    _, copy, report = fixed
    with _conn(copy) as c:
        rows = {r[0]: r[1:] for r in c.execute("SELECT id, closed_at, skip_how FROM pending_asks")}
    assert rows, "du lieu mau phai co pending_asks"
    assert all(v[0] is not None for v in rows.values()), rows
    assert rows[3] == (S.T0 + 100, "button")
    assert report["pending_asks_closed"] == 2


def test_bridge_relay_out_rows_are_marked_done_not_deleted(fixed):
    _, copy, report = fixed
    with _conn(copy) as c:
        rows = {r[0]: r[1:] for r in c.execute(
            "SELECT id, sent_at, failed_at, answered_at, options_json FROM bridge_relay_out")}
    assert sorted(rows) == [1, 2, 3]
    pending = [i for i, (sent, failed, _a, _o) in rows.items() if sent is None and failed is None]
    open_q = [i for i, (_s, _f, ans, opts) in rows.items() if ans is None and opts not in ("", "[]")]
    assert pending == [] and open_q == [], (pending, open_q)
    assert rows[3][2] == S.T0 + 2, "cau da tra loi giu nguyen"
    assert report["bridge_relay_out_closed"] == 2


@pytest.mark.parametrize("table,expected_left", [
    ("bot_user_state", 0), ("rate_hits", 0), ("broker_bot_blocked", 0), ("photo_upload_retries", 1)])
def test_conversation_state_rate_hits_block_flags_and_fetch_retries_are_deleted(fixed, table, expected_left):
    source, copy, report = fixed
    with _conn(source) as a, _conn(copy) as b:
        before = a.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        after = b.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    assert before > expected_left, "du lieu mau phai co dong de xoa"
    assert after == expected_left
    assert report["deleted"][table] == before - expected_left


def test_photo_retry_keeps_r2_rows(fixed):
    _, copy, _ = fixed
    with _conn(copy) as c:
        rows = c.execute("SELECT listing_id, entry_id, reason FROM photo_upload_retries").fetchall()
    assert rows == [("L1", "p_a", "r2")]


# ---- giu nguyen ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("table", ["reminder_log", "ops_counters", "settings", "pilot_mode", "renter_requests",
                                   "brokers"])
def test_kept_tables_are_byte_for_byte_unchanged(fixed, table):
    source, copy, _ = fixed
    with _conn(source) as a, _conn(copy) as b:
        before, after = S.dump(a, table), S.dump(b, table)
    assert before[1], f"du lieu mau phai co dong trong {table}"
    assert after == before


def test_version_mark_groupgate_and_open_renter_request_survive(fixed):
    from db import consent
    _, copy, _ = fixed
    with _conn(copy) as c:
        mark = c.execute("SELECT n FROM ops_counters WHERE name=? AND day=?",
                         (consent.VERSION_MARK, consent._version_pair())).fetchone()
        keys = {r[0]: r[1] for r in c.execute("SELECT key, value FROM settings WHERE key LIKE 'GROUPGATE_%'")}
        status = c.execute("SELECT status FROM renter_requests WHERE id='rq_open'").fetchone()
        pilot = c.execute("SELECT enabled FROM pilot_mode WHERE id=1").fetchone()
    assert mark == (int(S.T0),)
    assert keys == {"GROUPGATE_CHAT_ID": "-1001234567890", "GROUPGATE_INVITE_LINK": S.GROUPGATE_LINK}
    assert status == ("open",)
    assert pilot == (1,)


def test_every_other_table_is_unchanged_and_counts_match_except_cleared(fixed):
    source, copy, _ = fixed
    with _conn(source) as a, _conn(copy) as b:
        names = S.tables(a)
        assert len(names) > 100, "schema that phai du bang"
        assert S.tables(b) == names, "fixup khong duoc tao/xoa bang"
        changed = [t for t in names if t not in S.TOUCHED and S.dump(a, t) != S.dump(b, t)]
        ca, cb = S.counts(a), S.counts(b)
    assert changed == []
    diff = {t: (ca[t], cb[t]) for t in names if ca[t] != cb[t]}
    assert set(diff) <= S.CLEARED, diff


def test_fixup_is_idempotent_second_run_changes_nothing(fixup_mod, fixed):
    _, copy, _ = fixed
    with _conn(copy) as c:
        snap = {t: S.dump(c, t) for t in S.tables(c)}
    report = fixup_mod.fixup(str(copy), now=S.NOW + 60)
    with _conn(copy) as c:
        assert {t: S.dump(c, t) for t in S.tables(c)} == snap
    nums = [v for k, v in report.items() if isinstance(v, int) and k not in ("photo_only_file_id",)]
    assert nums and all(v == 0 for v in nums), report
    assert all(v == 0 for v in report["deleted"].values()), report


def test_fixup_result_passes_integrity_check_and_has_no_pending_queue(fixed):
    _, copy, _ = fixed
    with _conn(copy) as c:
        assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert c.execute("SELECT COUNT(*) FROM outbox_notifications WHERE sent_at IS NULL").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM send_queue WHERE status='queued'").fetchone()[0] == 0


def test_cli_fixes_the_given_db_and_exits_zero(src, tmp_path):
    if not FIXUP.exists():
        pytest.fail(f"chua co {FIXUP.relative_to(S.ROOT)} (P2 chua code)")
    source, copy = src
    env = dict(os.environ, BOT_DB_PATH=str(tmp_path / "unused.db"), PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, str(FIXUP), "--db", str(copy)], cwd=str(S.ROOT), env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=25)
    assert r.returncode == 0, r.stdout + r.stderr
    with _conn(copy) as c:
        assert c.execute("SELECT COUNT(*) FROM outbox_notifications WHERE sent_at IS NULL").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM bot_user_state").fetchone()[0] == 0
    assert S.GROUPGATE_LINK not in r.stdout + r.stderr, "khong in gia tri bi mat"
    assert not (tmp_path / "unused.db").exists(), "CLI chi mo DB duoc truyen --db"
