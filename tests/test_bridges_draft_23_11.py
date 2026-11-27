"""Cau noi Zalo / WhatsApp -> bot moi gioi (Khanh 23/11).

Luat: dung lai toan bo nhung gi bot moi gioi dang co, cau chi them nguon tin
forward. Tin qua cau KHONG tu tao can, khong tu doc, khong tu hoi: cau gom dot,
giao cho bot; bot doc y nhu mot tin forward trong Telegram (the tom tat, cau
hoi con thieu) va chi khi moi gioi bam [Đúng rồi, lưu tin] thi tin moi vao kho.

Moi test di tron duong that:
  tin vao cau (Zalo: core.js + pyio.js that; WhatsApp: may chu HTTP that cua
  bridge.py tren 127.0.0.1, payload webhook dung dang Meta)
  -> bridge_save.forward_to_bot -> hang outbox 'bridge_forward'
  -> bot that (bot.main() trong tien trinh con, mang Telegram gia):
     job outbox 2 giay -> dang lai tin goc -> hang doi cap nhat -> luong
     nhan tin forward san co -> the tom tat -> bam cfm:save.
"""
import importlib
import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.request
from contextlib import closing
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

import db
import bridge_save
from core import config
from db import whatsapp as wam
from db import zalo as zdb

ROOT = Path(__file__).resolve().parent.parent
# Cau tra loi cua moi gioi cho cac truong bat buoc ma tin RID khong ghi.
_COMPLETE = {"property_type": "apartment", "district": "Sơn Trà", "bedrooms": 1,
             "bathrooms": 1, "furnishing": "full", "available_from": "2026-12-01",
             "min_lease_months": 6, "deposit_months": 1, "pet_policy": "ask",
             "price_vnd": 15_000_000, "primary_phone": "0905123456"}
PHOTO_DIR = Path(os.environ.get("E2E_RID_PHOTOS", r"D:\TrueNest\TrueNestAssistant\photos"))
UID = 7_230_001
DRAFT = ("draft", "pending_info")


def _rid_text():
    rows = json.loads((ROOT / "tests" / "data" / "fixpack_rid50.json").read_text(encoding="utf-8"))
    return rows[1]["text"]


def _rid_photos(n):
    if not PHOTO_DIR.is_dir():
        pytest.skip("khong co thu muc anh RID")
    files = sorted(p for p in PHOTO_DIR.glob("*.jpg") if not p.name.endswith(".thumb.jpg"))
    if len(files) < n:
        pytest.skip("thieu anh RID")
    return files[:n]


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "bridge.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "cau_noi", "Anh Cau Noi")
    db.update_broker(UID, pronoun="anh", phone="0905123456", display_name="Anh Nối")
    return UID


def _sql(query, args=()):
    with closing(db.core.connect()) as c:
        return [tuple(r) for r in c.execute(query, args)]


def _listings(uid):
    return _sql("SELECT id, status FROM tg_listings WHERE broker_id = ?", (uid,))


def _forward_rows():
    return [json.loads(r[0]) for r in _sql(
        "SELECT payload FROM outbox_notifications WHERE ntype = 'bridge_forward'")]


def _run_bot(uid, photos, mut=""):
    """Bot that doc hang outbox va dua tin qua luong forward san co."""
    # BRIDGE_MUT: chi bo kiem dot bien dat (xem bridge_bot_driver.py).
    mut = mut or os.environ.get("BRIDGE_MUT", "")
    spec = {"broker": uid, "photos": [str(p) for p in photos], "fill": _COMPLETE, "mut": mut}
    out = subprocess.run(
        [sys.executable, str(ROOT / "tests" / "bridge_bot_driver.py"), config.DB_PATH,
         json.dumps(spec)],
        capture_output=True, text=True, encoding="utf-8", timeout=240,
        env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("BRJSON ")]
    assert line, (out.returncode, out.stdout[-2000:], out.stderr[-4000:])
    return json.loads(line[-1][len("BRJSON "):])


def _shown_texts(c):
    """Visible text of one recorded bot call: text, caption, or an album's first caption
    (BRIDGELANE b 27/11: the "Tin chuyển từ" header now rides in the album caption)."""
    p = c["p"]
    out = [p.get("text") or "", p.get("caption") or ""]
    media = p.get("media")
    if isinstance(media, str):
        try:
            media = json.loads(media)
        except Exception:
            media = []
    for item in media or []:
        if isinstance(item, dict):
            out.append(item.get("caption") or "")
    return [t for t in out if t]

def _check_bot_path(res, uid, label, text, n_photos):
    calls = res["calls"]
    # 1) bot dang lai tin goc vao chat cua moi gioi (co nhan nguon), du anh
    heads = [c for c in calls if c["m"] in ("sendMessage", "sendMediaGroup", "sendPhoto")
             and any(f"Tin chuyển từ {label}" in t for t in _shown_texts(c))]
    assert heads and int(heads[0]["p"]["chat_id"]) == uid, calls[:5]
    groups = [c for c in calls if c["m"] in ("sendMediaGroup", "sendPhoto")
              and int(c["p"].get("chat_id") or 0) == uid]
    posted = sum(len(json.loads(c["p"]["media"]) if isinstance(c["p"].get("media"), str)
                     else c["p"].get("media") or [1]) for c in groups)
    assert posted == n_photos, groups
    # 2) luong forward san co cua bot tao the tom tat co nut luu
    card = res["card"]
    assert card is not None, [c["p"].get("text") for c in calls if c["m"] == "sendMessage"]
    assert int(card["p"]["chat_id"]) == uid
    # bot doc noi dung tin goc (so dien thoai/gia nam trong the hoac tin)
    lid = res["card_data"].split(":", 2)[2]
    # 3) truoc khi bam luu: dung mot can, van la nhap, du anh
    assert [r["status"] for r in res["before_tap"]] == ["draft"], res["before_tap"]
    assert res["before_tap"][0]["id"] == lid
    # 4) can nhap giu dung cac anh bot vua dang (ma anh Telegram that, dung thu tu)
    assert res["photos"] == [f"BRG{i}" for i in range(n_photos)], res["photos"]
    # 5) bam luu -> roi trang thai nhap
    after = {r["id"]: r["status"] for r in res["after"]}
    assert after[lid] not in DRAFT, (after, res["replies"])
    return lid


# ------------------------------------------------------------------ Zalo

@pytest.mark.skipif(shutil.which("node") is None, reason="can node")
def test_zalo_forward_goes_through_bot_intake_and_waits_for_approval(broker):
    photos = _rid_photos(2)
    text = _rid_text()
    code = zdb.create_pairing_code(broker)
    env = dict(os.environ, TRUENEST_PYTHON=sys.executable)
    out = subprocess.run(
        ["node", str(ROOT / "tests" / "bridge_zalo_driver.js"), "zalo-777", code, text,
         *map(str, photos)],
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=180)
    assert out.returncode == 0, out.stderr
    res = json.loads(out.stdout.strip().splitlines()[-1])
    bodies = [s["body"] for s in res["sent"]]
    assert any("Đã liên kết" in b for b in bodies), bodies
    assert not any("Đã chuyển sang Telegram" in b for b in bodies), bodies
    assert res["tgSent"] and res["tgSent"][0]["tg"] == broker

    # cau khong tao can nao; chi mot hang giao cho bot, anh nam trong thu muc cho
    assert _listings(broker) == []
    rows = _forward_rows()
    assert len(rows) == 1 and rows[0]["source"] == "zalo" and rows[0]["broker_id"] == broker
    assert rows[0]["text"] == text.strip() and len(rows[0]["photos"]) == 2
    assert all(os.path.isfile(p) for p in rows[0]["photos"])

    bot = _run_bot(broker, photos)
    _check_bot_path(bot, broker, "Zalo", text, 2)
    assert not os.path.exists(rows[0]["spool"])        # thu muc cho da don


# ------------------------------------------------------------------ WhatsApp

def _wa_msg(sender, mid, mtype, **body):
    return {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {
        "messaging_product": "whatsapp",
        "messages": [{"from": sender, "id": mid, "timestamp": "1", "type": mtype, **body}]}}]}]}


WA_SECRET = "test-app-secret"   # WAVPS W1: Meta signs every webhook body with the App Secret


def _post(port, payload):
    import hashlib
    import hmac
    raw = json.dumps(payload).encode()
    sig = "sha256=" + hmac.new(WA_SECRET.encode(), raw, hashlib.sha256).hexdigest()
    req = urllib.request.Request(f"http://127.0.0.1:{port}/wa-webhook", data=raw,
                                 headers={"Content-Type": "application/json", "X-Hub-Signature-256": sig})
    with urllib.request.urlopen(req, timeout=60) as r:
        assert r.status == 200
        r.read()   # bridge answers 200 first (Meta wants it fast); EOF = handling done


@pytest.fixture
def wa_bridge(monkeypatch, broker):
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    from batch import Batcher
    monkeypatch.setattr(bridge, "APP_SECRET", WA_SECRET)
    sent, graph, tg = [], [], []
    photos = _rid_photos(2)
    media = {f"media{i}": p.read_bytes() for i, p in enumerate(photos)}
    monkeypatch.setattr(bridge, "wa_send_text",
                        lambda to, body, quote_msg_id="": sent.append(body) or True)
    monkeypatch.setattr(bridge, "wa_send_reaction", lambda *a, **k: True)
    monkeypatch.setattr(bridge, "_graph_post", lambda payload: graph.append(payload) or True)
    monkeypatch.setattr(bridge, "tg_send", lambda tid, text: tg.append((tid, text)))
    monkeypatch.setattr(bridge, "download_media", lambda mid: media.get(mid))
    clock = [5_000_000.0]
    bridge._engines.clear()
    bridge._rate.clear()
    bridge._engines["84905111222"] = Batcher(now=lambda: clock[0])
    srv = ThreadingHTTPServer(("127.0.0.1", 0), bridge.Handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        yield bridge, srv.server_address[1], clock, sent, graph, tg, photos
    finally:
        srv.shutdown()
        srv.server_close()
        bridge._engines.clear()


def test_whatsapp_webhook_goes_through_bot_intake_and_waits_for_approval(wa_bridge, broker):
    bridge, port, clock, sent, graph, tg, photos = wa_bridge
    assert bridge.HOST == "127.0.0.1" and bridge.PORT == 8090   # chi nghe loopback
    phone = "84905111222"
    code = wam.create_wa_pairing_code(broker)
    _post(port, _wa_msg(phone, "w0", "text", text={"body": code}))
    assert wam.get_telegram_id_by_phone(phone) == broker
    assert tg and tg[0][0] == broker

    text = _rid_text()
    _post(port, _wa_msg(phone, "w1", "text", text={"body": text}))
    _post(port, _wa_msg(phone, "w2", "image", image={"id": "media0"}))
    _post(port, _wa_msg(phone, "w3", "image", image={"id": "media1"}))
    assert _forward_rows() == []                   # chua dong dot thi chua giao
    clock[0] += 16
    bridge._tick_once()
    assert graph == []                             # khong con the hoi o phia WhatsApp
    assert not any("Đã chuyển sang Telegram" in s for s in sent), sent
    assert _listings(broker) == []                 # cau khong tu tao can
    rows = _forward_rows()
    assert len(rows) == 1 and rows[0]["source"] == "whatsapp"
    assert rows[0]["text"] == text.strip() and len(rows[0]["photos"]) == 2

    bot = _run_bot(broker, photos)
    _check_bot_path(bot, broker, "WhatsApp", text, 2)


# ------------------------------------------------------------------ cong lui

def test_forward_to_bot_refuses_unknown_broker_and_non_images(broker):
    assert bridge_save.forward_to_bot(999, "x", [], "zalo")["error"] == "no_broker"
    out = bridge_save.forward_to_bot(broker, "", [b"not an image"], "zalo")
    assert out == {"ok": False, "photos_ok": 0, "photos_failed": 1, "error": "empty"}
    assert _forward_rows() == []
