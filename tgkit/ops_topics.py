"""OPSTHREAD (29/11/2026): chu de (topic) trong chat rieng giua admin va bot ops.

Telegram bat "Threaded mode" cho bot (BotFather), roi bot tao tung chu de bang createForumTopic.
Tep `ops_topics.json` cung thu muc voi tin bao (OPS_ALERT_DIR) giu ten -> message_thread_id.

    python -m tgkit.ops_topics --env-file /etc/truenest/ops.env ensure   tao chu de con thieu, in thread_id
    python -m tgkit.ops_topics --env-file /etc/truenest/ops.env show     doc tep, khong goi mang
    python -m tgkit.ops_topics ensure-missing   chi tao chu de con thieu khi da bat (bot ops goi luc khoi dong, TGFIX 07/12)

Quy tac: CHUA co tep (hoac OPS_TOPICS=0) -> thread_id() tra None -> moi tin gui nhu cu, khong tham so
message_thread_id. Duong gui KHONG goi mang de tim thread; chi `ensure` (CLI) va `recreate` (khi Telegram bao
"thread not found", dung 1 lan cho moi tin) moi goi createForumTopic. HTTP tho (urllib) nen chay duoc tren
python-telegram-bot 21.6 lan 22.8. Khong bao gio in token.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

log = logging.getLogger(__name__)

CAN_XU_LY, HE_THONG, BAO_CAO, CUNG, CAU, SWEEP = "can_xu_ly", "he_thong", "bao_cao", "cung", "cau", "sweep"
HO_TRO = "ho_tro"          # HOTRO 07/12 (Khanh): phiếu hỗ trợ + tin Báo lỗi về một chủ đề riêng
KEYS = (CAN_XU_LY, HE_THONG, BAO_CAO, CUNG, CAU, SWEEP, HO_TRO)
NAMES = {CAN_XU_LY: "Cần xử lý", HE_THONG: "Hệ thống", BAO_CAO: "Báo cáo",
         CUNG: "Cung", CAU: "Cầu", SWEEP: "Sweep", HO_TRO: "Hỗ trợ"}
# mau duyet 29/11: dong dau cua Sweep va Cung/Cau chi la nhan; icon mau cua chu de (createForumTopic.icon_color)
ICON_COLORS = {CAN_XU_LY: 0xFB6F5F, HE_THONG: 0x6FB9F0, BAO_CAO: 0xCB86DB,
               CUNG: 0x8EEE98, CAU: 0xFFD67E, SWEEP: 0xFF93B2, HO_TRO: 0x6FB9F0}

# Bang loai tin -> chu de (mot noi duy nhat). Tin co nut callback cua ops_act deu la "can_xu_ly".
KIND_TOPIC = {
    "act": CAN_XU_LY, "bill": CAN_XU_LY, "premium": CAN_XU_LY, "kho_review": CAN_XU_LY,
    "incident": HE_THONG, "recovery": HE_THONG, "bot_health": HE_THONG, "public_health": HE_THONG,
    "disk": HE_THONG, "backup": HE_THONG, "restore": HE_THONG, "bridge": HE_THONG, "ssh": HE_THONG,
    "ai_budget": HE_THONG, "tunnel": HE_THONG,
    "report_daily": BAO_CAO, "report_weekly": BAO_CAO, "ai_cost": BAO_CAO,
    "supply": CUNG, "demand": CAU, "sweep": SWEEP,
    # HOTRO 07/12: phiếu hỗ trợ (O1-O9) và tin Báo lỗi PILOTBUG (báo lỗi mới, nháp tin nhóm, không nhắn được) về «Hỗ trợ»
    "support": HO_TRO, "bug_report": HO_TRO, "group_draft": HO_TRO,
}
# ops_act: tin khoi phuc (khong nut) cua cac tin hieu he thong di vao He thong, con lai Can xu ly
SYSTEM_SIGNALS = frozenset({
    "bridge_conn", "bridge_session", "bridge_service", "bridge_tunnel", "ssh_login", "ssh_password", "webapp_dev",
    "queue_stuck", "web_slow", "web_5xx", "restore_fail", "service_silent", "ai_broken", "cred_bad", "deploy_fail"})


KEYS_OR_KIND = {**KIND_TOPIC, **{k: k for k in KEYS}}


def topic_for_signal(signal, resolved=False) -> str:
    return HE_THONG if resolved and signal in SYSTEM_SIGNALS else CAN_XU_LY


# ------------------------------------------------------------------ tep trang thai

def _path() -> Path:
    """TGFIX 07/12: OPS_TOPICS_FILE first. web/bot/renter run in a sandbox where /var/lib/truenest/ops is hidden and
    OPS_ALERT_DIR is not set (their markers stay in their own env dir), so their unit binds the alert dir read-only
    and points here; otherwise every message they send had no topic (fell into the main chat)."""
    explicit = os.environ.get("OPS_TOPICS_FILE", "").strip()
    if explicit:
        return Path(explicit)
    from tgkit import admin_notify
    return admin_notify._alert_dir() / "ops_topics.json"


def _off() -> bool:
    return os.environ.get("OPS_TOPICS", "").strip() == "0"


def load() -> dict:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _save(data: dict) -> None:
    path = _path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, path)
    except OSError as exc:
        log.warning("ops_topics: could not save (%s)", type(exc).__name__)


def thread_id(topic) -> int | None:
    """message_thread_id of a topic, or None when topics are not on. Reads the file only, no network."""
    key = KEYS_OR_KIND.get(topic)
    if key is None or _off():
        return None
    data = load()
    if data.get("enabled") is not True:
        return None
    value = (data.get("topics") or {}).get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else None


def topic_of_thread(tid) -> str | None:
    for key, value in ((load().get("topics")) or {}).items():
        if value == tid:
            return key
    return None


# ------------------------------------------------------------------ HTTP tho

def _api(token, method, payload=None) -> dict:
    """Raw Bot API call. A Telegram 4xx answer is returned as its JSON body (ok false), never raised."""
    data = json.dumps(payload or {}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/{method}", data=data,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        try:
            return json.loads(exc.read().decode("utf-8"))
        except (ValueError, OSError):
            return {"ok": False, "description": f"HTTP {exc.code}"}


def is_thread_missing(error) -> bool:
    """True for a Telegram answer (dict) or an exception that says the thread no longer exists."""
    text = ""
    if isinstance(error, dict):
        text = str(error.get("description") or "")
    elif isinstance(error, urllib.error.HTTPError):
        try:
            text = error.read().decode("utf-8", "replace")
        except (OSError, ValueError):
            text = ""
        error.read = lambda *a, **k: text.encode("utf-8")       # the body can be read again by the caller
    else:
        text = str(error)
    text = text.lower()
    return "thread not found" in text or "topic_id_invalid" in text or "topic_deleted" in text


def topics_enabled(token) -> bool | None:
    """getMe.has_topics_enabled: True/False, or None when the call failed."""
    try:
        result = _api(token, "getMe")
    except Exception:
        return None
    if not result.get("ok"):
        return None
    return bool((result.get("result") or {}).get("has_topics_enabled"))


def create(token, chat_id, key) -> int | None:
    try:
        result = _api(token, "createForumTopic", {"chat_id": chat_id, "name": NAMES[key],
                                                  "icon_color": ICON_COLORS[key]})
    except Exception as exc:
        log.warning("ops_topics: createForumTopic failed (%s)", type(exc).__name__)
        return None
    tid = (result.get("result") or {}).get("message_thread_id") if result.get("ok") else None
    return tid if isinstance(tid, int) and not isinstance(tid, bool) and tid > 0 else None


def recreate(topic, token=None) -> int | None:
    """Thread not found: make the topic again, store it, return the new id (None when it cannot be made)."""
    from tgkit import admin_notify
    key = KEYS_OR_KIND.get(topic)
    token = token or os.environ.get("OPS_BOT_TOKEN", "").strip()
    chat_id = admin_notify.admin_id()
    if key is None or not token or not chat_id:
        return None
    new = create(token, chat_id, key)
    data = load()
    topics = dict(data.get("topics") or {})
    if new:
        topics[key] = new
    else:
        topics.pop(key, None)
    data["topics"] = topics
    data.setdefault("enabled", True)
    _save(data)
    return new


def ensure(token, chat_id) -> dict:
    """Check the bot has Threaded mode and make every missing topic. Returns the saved state."""
    enabled = topics_enabled(token)
    data = load()
    topics = dict(data.get("topics") or {})
    if enabled is not True:
        _save({"enabled": False, "topics": topics, "checked": enabled is False})
        return load()
    for key in KEYS:
        if not isinstance(topics.get(key), int):
            new = create(token, chat_id, key)
            if new:
                topics[key] = new
    _save({"enabled": True, "topics": topics})
    return load()


def ensure_missing(token, chat_id) -> list:
    """TGFIX 07/12: when topics are already ON, make only the topics missing from the file (a key added to KEYS after the
    first `ensure`, e.g. ho_tro). No getMe: a failed check must never switch every topic off (ensure() writes
    enabled False). Topics off / OPS_TOPICS=0 / no file -> nothing. Returns the keys made."""
    data = load()
    if _off() or data.get("enabled") is not True or not token or not chat_id:
        return []
    have = data.get("topics") or {}
    made = {}
    for key in KEYS:
        if not isinstance(have.get(key), int):
            new = create(token, chat_id, key)
            if new:
                made[key] = new
    if made:
        fresh = load()                                    # re-read: a send may have recreated a topic meanwhile
        topics = dict(fresh.get("topics") or {})
        topics.update({k: v for k, v in made.items() if not isinstance(topics.get(k), int)})
        fresh["topics"] = topics
        fresh.setdefault("enabled", True)
        _save(fresh)
    return sorted(made)


def env_lines(state=None) -> list:
    """Lines for the Radar side: the thread ids of He thong and Sweep (no token)."""
    topics = (state if state is not None else load()).get("topics") or {}
    return [f"OPS_TOPIC_HE_THONG={topics.get(HE_THONG, '')}", f"OPS_TOPIC_SWEEP={topics.get(SWEEP, '')}"]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="ops_topics")
    parser.add_argument("--env-file", action="append", default=[])
    parser.add_argument("command", choices=("ensure", "ensure-missing", "show"))
    args = parser.parse_args(argv)
    from tgkit import admin_notify
    for path in args.env_file:
        admin_notify._load_env(path)
    if args.command == "show":
        state = load()
    elif args.command == "ensure-missing":
        made = ensure_missing(os.environ.get("OPS_BOT_TOKEN", "").strip(), admin_notify.admin_id())
        print("Đã tạo chủ đề: " + ", ".join(NAMES[k] for k in made) if made else "Không thiếu chủ đề nào (hoặc chưa bật chủ đề).")
        return 0
    else:
        token = os.environ.get("OPS_BOT_TOKEN", "").strip()
        chat_id = admin_notify.admin_id()
        if not token or not chat_id:
            print("Thiếu OPS_BOT_TOKEN hoặc ADMIN_TELEGRAM_ID (nạp --env-file).")
            return 2
        state = ensure(token, chat_id)
        if state.get("enabled") is not True:
            print("Bot ops chưa bật Threaded mode (BotFather > bot > Bot Settings > Threaded mode), chưa tạo chủ đề.")
            return 1
    for line in env_lines(state):
        print(line)
    missing = [NAMES[k] for k in KEYS if not (state.get("topics") or {}).get(k)]
    if missing:
        print("Chưa có chủ đề: " + ", ".join(missing))
    return 0 if not missing else 1


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    raise SystemExit(main())
