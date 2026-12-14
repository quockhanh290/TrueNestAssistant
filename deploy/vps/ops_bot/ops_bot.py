"""Bot dieu hanh TrueNest (dich vu systemd `truenest-ops`).

Mot bot Telegram rieng, chi nhan lenh tu ADMIN_TELEGRAM_ID. KHONG co shell:
moi viec la mot subprocess voi DANH SACH tham so (khong shell=True, khong ghep chuoi),
goi `opsctl` (allow-list tu registry.toml) hoac script deploy/backup/restore co dinh.

Bien moi truong:
  OPS_BOT_TOKEN       token bot dieu hanh (bat buoc, KHONG bao gio in ra)
  ADMIN_TELEGRAM_ID   so nguyen, nguoi duy nhat duoc dieu khien (bat buoc, thieu -> tu choi khoi dong)
  OPSCTL_PATH         mac dinh /opt/truenest/bin/opsctl
  OPS_BIN_DIR         mac dinh /opt/truenest/bin  (deploy.sh, backup_r2.sh, restore_r2.sh, opsreport)
  OPSREPORT_PATH      mac dinh <OPS_BIN_DIR>/opsreport (so lieu /metrics, /baocao)
  OPS_DEFAULT_ENV     moi truong mac dinh cua /metrics, /baocao (mac dinh prod)
  TN_ROOT / TN_VAR    mac dinh /opt/truenest, /var/lib/truenest
  OPS_CGROUP_ROOT     mac dinh /sys/fs/cgroup (doc RAM theo slice)
  OPS_LOG_FILE        tep nhat ky tuy chon (mac dinh <TN_VAR>/ops/logs/ops_bot.log neu ghi duoc)

TODO (can phien Radar dong y, CHUA lam): /radar ... (radar-*, gap-fwd). Bot nay khong dung toi
radar-*, gap-fwd, watchdog/deadman, Chrome; opsctl cung tu choi cac ten do.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger("ops_bot")

MAX_REPLY = 3500
CONFIRM_TTL = 60.0
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
ENV_RE = re.compile(r"^[a-z][a-z0-9]{0,20}$")
ACT_RE = re.compile(r"^act:([a-z][a-z0-9]{0,20}):(\d{1,12}):([a-z0-9_.]{1,20})$")
REF_RE = re.compile(r"^[A-Za-z0-9._/][A-Za-z0-9._/-]{0,99}$")
HEX_RE = re.compile(r"^[0-9a-f]{7,40}$")
FORBIDDEN_PREFIXES = ("radar", "gap-fwd", "watchdog", "deadman", "chrome")

# Cac bot Telegram cua he thong (thong tin tinh; trang thai bot TrueNest lay tu opsctl).
# Bot cua Radar chi duoc LIET KE, khong dieu khien, khong doc token (TODO: cho phien Radar dong y).
KNOWN_BOTS = (
    ("Bot moi gioi", "TrueNest", "kind=broker"),
    ("Bot khach thue", "TrueNest", "kind=renter"),
    ("Bot dieu hanh", "TrueNest", "kind=ops"),
    ("Bot leads", "Radar", None),
    ("Bot insights", "Radar", None),
)

# ---------------------------------------------------------------- che token

_REDACT = [
    (re.compile(r"[0-9]{8,}:[A-Za-z0-9_-]{30,}"), "***"),
    (re.compile(r"(?i)(bot)[0-9]{6,}:[^/\s\"]+"), r"\1***"),
    (re.compile(r"(?i)((?:token|key|secret|password|passwd)[A-Za-z0-9_]*[\"']?\s*[=:]\s*[\"']?)[^\s\"',;&]+"), r"\1***"),
    (re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._~+/=-]{8,}"), r"\1***"),
]


def redact(text: str) -> str:
    for rx, rep in _REDACT:
        text = rx.sub(rep, text)
    return text


def clip(text: str, limit: int = MAX_REPLY) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... (cat bot, {len(text) - limit} ky tu nua)"


def clean(text: str) -> str:
    # che truoc khi cat de khong cat doi mot token roi lot ra
    return clip(redact(text.strip() or "(khong co dau ra)"))


class _RedactFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact(record.getMessage())
        record.args = ()
        return True


# ---------------------------------------------------------------- cau hinh


@dataclass
class Config:
    admin_id: int
    opsctl: list
    deploy: list
    backup: list
    restore: list
    opsreport: list = field(default_factory=list)
    default_env: str = "prod"
    tn_root: str = "/opt/truenest"
    tn_var: str = "/var/lib/truenest"
    cgroup_root: str = "/sys/fs/cgroup"
    proc_dir: str = "/proc"
    timeout: float = 60.0
    long_timeout: float = 900.0
    ttl: float = CONFIRM_TTL
    slices: tuple = ("truenest.slice", "truenest-prod.slice", "truenest-staging.slice")
    admin_urls: tuple = ()


class ConfigError(RuntimeError):
    pass


def load_config(environ=None) -> Config:
    env = os.environ if environ is None else environ
    raw = (env.get("ADMIN_TELEGRAM_ID") or "").strip()
    if not raw:
        raise ConfigError("thieu ADMIN_TELEGRAM_ID: bot dieu hanh tu choi khoi dong")
    try:
        admin = int(raw)
    except ValueError:
        raise ConfigError("ADMIN_TELEGRAM_ID phai la so nguyen") from None
    if admin <= 0:
        raise ConfigError("ADMIN_TELEGRAM_ID phai la so nguyen duong")
    root = env.get("TN_ROOT", "/opt/truenest")
    bindir = env.get("OPS_BIN_DIR", f"{root}/bin")
    urls = []
    for key, label in (("OPS_ADMIN_URL", "Quản trị"),
                       ("OPS_ADMIN_URL_STAGING", "Quản trị bản thử")):
        url = (env.get(key) or "").strip()
        if url.startswith("https://"):
            urls.append((label, url))
    return Config(
        admin_id=admin,
        opsctl=[env.get("OPSCTL_PATH", f"{bindir}/opsctl")],
        deploy=[f"{bindir}/deploy.sh"],
        backup=[f"{bindir}/backup_r2.sh"],
        restore=[f"{bindir}/restore_r2.sh"],
        opsreport=[env.get("OPSREPORT_PATH", f"{bindir}/opsreport")],
        default_env=(env.get("OPS_DEFAULT_ENV") or "prod").strip() or "prod",
        tn_root=root,
        tn_var=env.get("TN_VAR", "/var/lib/truenest"),
        cgroup_root=env.get("OPS_CGROUP_ROOT", "/sys/fs/cgroup"),
        admin_urls=tuple(urls),
    )


CFG: Config | None = None


def cfg() -> Config:
    if CFG is None:
        raise ConfigError("chua cau hinh")
    return CFG


# ---------------------------------------------------------------- chay lenh


def run_cmd(argv: list, timeout: float | None = None) -> tuple[int, str]:
    """Chay mot lenh bang danh sach tham so. Khong shell. Tra ve (ma thoat, dau ra da che + cat)."""
    assert isinstance(argv, list) and all(isinstance(a, str) for a in argv)
    t = cfg().timeout if timeout is None else timeout
    try:
        p = subprocess.run(
            argv, capture_output=True, text=True, timeout=t,
            stdin=subprocess.DEVNULL, errors="replace",
        )
    except subprocess.TimeoutExpired:
        return 124, f"het gio sau {int(t)}s"
    except OSError as e:
        return 127, f"khong chay duoc: {type(e).__name__}"
    out = (p.stdout or "") + (("\n" + p.stderr) if p.stderr else "")
    return p.returncode, clean(out)


def run_act(argv: list, timeout: float | None = None, stdin_text: str | None = None) -> tuple[int, str]:
    """Run an OPSACT command and preserve stdout for JSON decoding. stdin_text (HOTRO support-reply): the free text
    goes through stdin, never on the command line."""
    assert isinstance(argv, list) and all(isinstance(a, str) for a in argv)
    t = cfg().timeout if timeout is None else timeout
    feed = {"input": stdin_text, "encoding": "utf-8"} if stdin_text is not None else {"stdin": subprocess.DEVNULL}
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=t, errors="replace", **feed)
    except subprocess.TimeoutExpired:
        return 124, ""
    except OSError:
        return 127, ""
    return p.returncode, p.stdout or ""


def opsctl(*args: str, timeout: float | None = None) -> tuple[int, str]:
    return run_cmd(cfg().opsctl + list(args), timeout)


def registry_services() -> dict:
    """{name: {'kind':..., 'unit':..., 'env':...}} tu `opsctl list`; rong neu loi."""
    rc, out = opsctl("list")
    res = {}
    if rc != 0:
        return res
    for line in out.splitlines():
        m = re.match(r"^(\S+)\s+(\S+)\s+(\S+)\s+env=(\S+)", line)
        if m:
            res[m.group(1)] = {"kind": m.group(2), "unit": m.group(3), "env": m.group(4)}
    return res


def valid_unit(name: str) -> str | None:
    """Tra ve ten hop le (co trong registry, khong phai radar...) hoac None."""
    if not NAME_RE.match(name or ""):
        return None
    if name.startswith(FORBIDDEN_PREFIXES):
        return None
    return name if name in registry_services() else None


def valid_env(name: str) -> str | None:
    if not ENV_RE.match(name or "") or name == "ops":
        return None
    envs = {s["env"] for s in registry_services().values()}
    return name if name in envs else None


# ---------------------------------------------------------------- xac thuc


def is_admin(update) -> bool:
    u = getattr(update, "effective_user", None)
    return u is not None and getattr(u, "id", None) == cfg().admin_id


def admin_only(fn):
    async def wrapper(update, context):
        if not is_admin(update):
            u = getattr(update, "effective_user", None)
            log.warning("bo qua nguoi la id=%s", getattr(u, "id", None))
            return None
        return await fn(update, context)
    wrapper.__name__ = fn.__name__
    return wrapper


def audit(update, text: str) -> None:
    u = getattr(update, "effective_user", None)
    log.info("admin=%s %s", getattr(u, "id", "?"), text)


# ---------------------------------------------------------------- xac nhan

PENDING: dict = {}   # nonce -> {"uid", "label", "argv", "timeout", "exp"}


def _now() -> float:
    return time.monotonic()


def _sweep() -> None:
    now = _now()
    for k in [k for k, v in PENDING.items() if v["exp"] <= now]:
        PENDING.pop(k, None)


def make_pending(uid: int, label: str, argv: list, timeout: float) -> str:
    _sweep()
    nonce = secrets.token_hex(6)
    PENDING[nonce] = {"uid": uid, "label": label, "argv": argv, "timeout": timeout, "exp": _now() + cfg().ttl}
    return nonce


def take_pending(nonce: str, uid: int) -> dict | None:
    """Lay va xoa mot yeu cau cho xac nhan; None neu het han / sai nguoi / khong co."""
    _sweep()
    item = PENDING.pop(nonce, None)
    if item is None or item["uid"] != uid:
        return None
    return item


def _thread_kw(message) -> dict:
    """OPSTHREAD: a command typed in a topic is answered in that topic (message_thread_id of the incoming message).
    Set explicitly because reply_text only copies it when Telegram marks the message as a topic message."""
    thread = getattr(message, "message_thread_id", None)
    return {"message_thread_id": thread} if isinstance(thread, int) and not isinstance(thread, bool) and thread > 0 else {}


async def _rt(message, text, **kw):
    for key, value in _thread_kw(message).items():
        kw.setdefault(key, value)
    return await message.reply_text(text, **kw)



async def ask_confirm(update, label: str, argv: list, timeout: float):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    nonce = make_pending(update.effective_user.id, label, argv, timeout)
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("Xac nhan", callback_data=f"ok:{nonce}"),
        InlineKeyboardButton("Huy", callback_data=f"no:{nonce}"),
    ]])
    audit(update, f"hoi xac nhan: {label}")
    await _rt(update.message, 
        f"Xac nhan chay: {label}\n(het han sau {int(cfg().ttl)} giay)", reply_markup=kb)


@admin_only
async def on_callback(update, context):
    q = update.callback_query
    action, _, nonce = (q.data or "").partition(":")
    item = take_pending(nonce, update.effective_user.id) if action in ("ok", "no") else None
    if item is None:
        await q.answer("Het han hoac khong hop le")
        await q.edit_message_text("Het han hoac khong hop le, gui lai lenh.")
        return
    if action == "no":
        await q.answer("Da huy")
        await q.edit_message_text(f"Da huy: {item['label']}")
        return
    await q.answer("Dang chay")
    audit(update, f"xac nhan, chay: {item['label']}")
    await q.edit_message_text(f"Dang chay: {item['label']} ...")
    rc, out = await asyncio.to_thread(run_cmd, item["argv"], item["timeout"])
    audit(update, f"ket qua {item['label']}: ma={rc}")
    await q.edit_message_text(clip(f"{item['label']} -> ma {rc}\n{out}"))


# ---------------------------------------------------------------- doc he thong


def _read(path: str) -> str | None:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def system_summary() -> str:
    c = cfg()
    parts = []
    la = _read(f"{c.proc_dir}/loadavg")
    parts.append("tai: " + (" ".join(la.split()[:3]) if la else "n/a"))
    mi = _read(f"{c.proc_dir}/meminfo")
    if mi:
        kv = dict(re.findall(r"^(\w+):\s+(\d+)", mi, re.M))
        tot, av = int(kv.get("MemTotal", 0)), int(kv.get("MemAvailable", 0))
        parts.append(f"RAM: {(tot - av) // 1024} / {tot // 1024} MB")
    else:
        parts.append("RAM: n/a")
    try:
        du = shutil.disk_usage(c.tn_var if os.path.isdir(c.tn_var) else os.path.abspath(os.sep))
        parts.append(f"dia: con {du.free // 2**30} GB / {du.total // 2**30} GB")
    except OSError:
        parts.append("dia: n/a")
    return "\n".join(parts)


def last_backup() -> str:
    c = cfg()
    lines = []
    for env in sorted({s["env"] for s in registry_services().values() if s["kind"] != "ops"}):
        txt = _read(f"{c.tn_var}/{env}/logs/backup_r2.last_ok")
        first = txt.splitlines()[0].strip() if txt and txt.strip() else "chua co"
        lines.append(f"sao luu {env}: {first}")
    return "\n".join(lines) or "sao luu: n/a"


def slice_usage() -> str:
    c = cfg()
    lines = []
    for sl in c.slices:
        cand = [f"{c.cgroup_root}/{sl}/memory.current"]
        if sl != "truenest.slice":
            cand.insert(0, f"{c.cgroup_root}/truenest.slice/{sl}/memory.current")
        val = None
        for p in cand:
            t = _read(p)
            if t and t.strip().isdigit():
                val = int(t.strip()) // 1048576
                break
        lines.append(f"{sl}: {val} MB" if val is not None else f"{sl}: n/a")
    return "\n".join(lines)


# ---------------------------------------------------------------- lenh doc


async def _reply(update, text: str):
    await _rt(update.message, clean(text))


@admin_only
async def cmd_status(update, context):
    audit(update, "/status")
    rc, out = await asyncio.to_thread(opsctl, "status", "all")
    text = f"{out}\n\n{system_summary()}\n{last_backup()}"
    await _reply(update, text)


@admin_only
async def cmd_logs(update, context):
    args = list(context.args or [])
    audit(update, "/logs " + " ".join(a[:30] for a in args[:2]))
    if not 1 <= len(args) <= 2:
        return await _reply(update, "Dung: /logs <don vi> [so dong 1-500]")
    unit = await asyncio.to_thread(valid_unit, args[0])
    if unit is None:
        return await _reply(update, "Don vi khong hop le hoac khong co trong registry (xem /bots).")
    n = "50"
    if len(args) == 2:
        if not (args[1].isdigit() and 1 <= int(args[1]) <= 500):
            return await _reply(update, "So dong phai tu 1 den 500.")
        n = str(int(args[1]))
    rc, out = await asyncio.to_thread(opsctl, "logs", unit, n)
    await _reply(update, out)


@admin_only
async def cmd_usage(update, context):
    audit(update, "/usage")
    await _reply(update, "RAM theo slice:\n" + slice_usage())


@admin_only
async def cmd_bots(update, context):
    audit(update, "/bots")
    rc, out = await asyncio.to_thread(opsctl, "status", "all")
    lines = ["Bot Telegram cua he thong:"]
    status_lines = out.splitlines() if rc == 0 else []
    for name, system, kind in KNOWN_BOTS:
        if kind is None:
            lines.append(f"- {name} ({system}): chi liet ke, khong dieu khien tu day")
            continue
        found = [ln for ln in status_lines if kind in ln]
        lines.append(f"- {name} ({system}):" + ("" if found else " khong co trong registry"))
        lines.extend("    " + ln for ln in found)
    await _reply(update, "\n".join(lines))


# ---------------------------------------------------------------- lenh co hau qua


@admin_only
async def cmd_restart(update, context):
    args = list(context.args or [])
    audit(update, "/restart " + " ".join(a[:30] for a in args[:1]))
    if len(args) != 1:
        return await _reply(update, "Dung: /restart <don vi>")
    unit = await asyncio.to_thread(valid_unit, args[0])
    if unit is None:
        return await _reply(update, "Don vi khong hop le hoac khong co trong registry (xem /bots).")
    await ask_confirm(update, f"restart {unit}", cfg().opsctl + ["restart", unit], 120.0)


@admin_only
async def cmd_deploy(update, context):
    args = list(context.args or [])
    audit(update, "/deploy " + " ".join(a[:30] for a in args[:2]))
    if not 1 <= len(args) <= 2:
        return await _reply(update, "Dung: /deploy <env> [ref]  (ref mac dinh main; nen thu staging truoc)")
    env = await asyncio.to_thread(valid_env, args[0])
    ref = args[1] if len(args) == 2 else "main"
    if env is None or not REF_RE.match(ref):
        return await _reply(update, "Env hoac ref khong hop le.")
    await ask_confirm(update, f"deploy {env} <- {ref}", cfg().deploy + [ref, env], cfg().long_timeout)


def previous_release(env: str) -> str | None:
    """Ban phat hanh ngay truoc ban dang tro boi current/<env> (theo mtime). Chi doc thu muc."""
    c = cfg()
    cur = Path(c.tn_root) / "app" / "current" / env
    rel = Path(c.tn_root) / "releases"
    try:
        now_name = os.path.basename(os.path.realpath(cur))
        items = sorted((p for p in rel.iterdir() if p.is_dir() and HEX_RE.match(p.name)),
                       key=lambda p: p.stat().st_mtime, reverse=True)
    except OSError:
        return None
    names = [p.name for p in items]
    if now_name not in names:
        return None
    i = names.index(now_name)
    return names[i + 1] if i + 1 < len(names) else None


@admin_only
async def cmd_rollback(update, context):
    args = list(context.args or [])
    audit(update, "/rollback " + " ".join(a[:30] for a in args[:1]))
    if len(args) != 1:
        return await _reply(update, "Dung: /rollback <env>")
    env = await asyncio.to_thread(valid_env, args[0])
    if env is None:
        return await _reply(update, "Env khong hop le.")
    prev = await asyncio.to_thread(previous_release, env)
    if prev is None:
        return await _reply(update, f"Khong tim thay ban truoc cua {env}.")
    await ask_confirm(update, f"rollback {env} -> {prev}", cfg().deploy + [prev, env], cfg().long_timeout)


@admin_only
async def cmd_backup(update, context):
    args = list(context.args or [])
    audit(update, "/backup")
    env = await asyncio.to_thread(valid_env, args[0] if args else "prod")
    if env is None:
        return await _reply(update, "Dung: /backup [env] (mac dinh prod)")
    await _reply(update, f"Dang sao luu {env} ...")
    rc, out = await asyncio.to_thread(run_cmd, cfg().backup + [env], cfg().long_timeout)
    audit(update, f"backup {env} ma={rc}")
    await _reply(update, f"sao luu {env} -> ma {rc}\n{out}")


@admin_only
async def cmd_restore_test(update, context):
    args = list(context.args or [])
    audit(update, "/restore_test")
    env = await asyncio.to_thread(valid_env, args[0] if args else "prod")
    if env is None:
        return await _reply(update, "Dung: /restore_test [env] (mac dinh prod)")
    # restore_r2.sh mac dinh giai vao thu muc TAM, khong ghi de DB dang chay.
    await ask_confirm(update, f"restore_test {env} (giai vao thu muc tam)",
                      cfg().restore + [env, "--latest"], cfg().long_timeout)


# ---------------------------------------------------------------- /metrics, /baocao (OPSBOT2a)
# Bot nay khong mo DB: moi so lieu den tu `opsreport <env> ...` (tgkit.ops_report), khong giu trang thai trong RAM.

RPT_RE = re.compile(r"^rpt:([a-z][a-z0-9]{0,20}):(pen|dismiss|unpen|page):(\d{1,9})$")


def _report_env(context):
    args = list(getattr(context, "args", None) or [])
    env = args[0] if args else cfg().default_env
    return env, bool(ENV_RE.match(env)) and env != "ops"


def _report_keyboard(env, buttons):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    rows = [[InlineKeyboardButton(b["text"], callback_data=f"rpt:{env}:{b['action']}:{b['id']}") for b in row]
            for row in buttons]
    return InlineKeyboardMarkup(rows) if rows else None


def _report_page(env, page):
    """(rc, text, markup); text is None when the tool failed or printed something that is not the page JSON."""
    rc, out = run_cmd(cfg().opsreport + [env, "reports", "--page", str(page)])
    if rc != 0:
        return rc, None, None
    try:
        data = json.loads(out)
        return rc, str(data["text"]), _report_keyboard(env, data.get("buttons") or [])
    except (ValueError, KeyError, TypeError, AttributeError):
        return rc, None, None


@admin_only
async def cmd_metrics(update, context):
    env, valid = _report_env(context)
    if not valid:
        return await _rt(update.message, f"Môi trường không hợp lệ: {env}")
    audit(update, f"/metrics {env}")
    rc, out = await asyncio.to_thread(run_cmd, cfg().opsreport + [env, "metrics"])
    if rc == 0:
        return await _rt(update.message, out)
    await _rt(update.message, f"Không lấy được số liệu ({env}), mã {rc}.\n{out}")


@admin_only
async def cmd_baocao(update, context):
    env, valid = _report_env(context)
    if not valid:
        return await _rt(update.message, f"Môi trường không hợp lệ: {env}")
    audit(update, f"/baocao {env}")
    rc, text, markup = await asyncio.to_thread(_report_page, env, 0)
    if text is None:
        return await _rt(update.message, f"Không lấy được báo cáo ({env}), mã {rc}.")
    await _rt(update.message, text, reply_markup=markup)


@admin_only
async def cmd_cau(update, context):
    env, valid = _report_env(context)
    if not valid:
        return await _rt(update.message, f"Môi trường không hợp lệ: {env}")
    audit(update, f"/cau {env}")
    rc, out = await asyncio.to_thread(run_cmd, cfg().opsreport + [env, "bridges"])
    if rc == 0:
        return await _rt(update.message, clip(redact(out)))
    await _rt(update.message, clip(redact(f"Không lấy được trạng thái cầu ({env}), mã {rc}.\n{out}")))


@admin_only
async def on_report_callback(update, context):
    q = update.callback_query
    m = RPT_RE.match(q.data or "")
    if not m or m.group(1) == "ops":
        return await q.answer("Nút không hợp lệ.")
    env, action, rid = m.groups()
    audit(update, f"rpt {env} {action} {rid}")
    if action == "page":
        await q.answer()
        rc, text, markup = await asyncio.to_thread(_report_page, env, int(rid))
    else:
        rc, out = await asyncio.to_thread(run_cmd, cfg().opsreport + [env, "report-action", action, rid])
        try:
            data = json.loads(out)
            done, note = bool(data["ok"]), str(data["text"])
        except (ValueError, KeyError, TypeError):
            done, note = False, f"Không chạy được, mã {rc}."
        await q.answer(note, show_alert=not done)
        rc, text, markup = await asyncio.to_thread(_report_page, env, 0)
    if text is not None:
        await q.edit_message_text(text, reply_markup=markup)


# ---------------------------------------------------------------- /approve, /reject, /deallog, nut bill (OPSBOT2b)
# Van khong mo DB, khong giu trang thai: moi lan bam la mot tien trinh `opsreport`, quyet dinh "dung mot lan" nam o DB.

BILL_RE = re.compile(
    r"bill:([a-z][a-z0-9]{0,20}):(confirm|reject):([A-Za-z0-9:_-]{1,48})(?:\.([0-9a-z]{1,10}))?")
TELEGRAM_ID_RE = re.compile(r"^\d{1,15}$")
TIER_RE = re.compile(r"^[a-z]{1,20}$")


def _split_env(context):
    """(env, rest, valid): an optional first argument that looks like an env name selects the env."""
    args = list(getattr(context, "args", None) or [])
    if args and ENV_RE.match(args[0]):
        env, args = args[0], args[1:]
    else:
        env = cfg().default_env
    return env, args, env != "ops"


def _tool_text(out, rc, env):
    try:
        return str(json.loads(out)["text"])
    except (ValueError, KeyError, TypeError):
        return f"Không chạy được ({env}), mã {rc}."


@admin_only
async def cmd_approve(update, context):
    env, args, valid = _split_env(context)
    if not valid:
        return await _rt(update.message, f"Môi trường không hợp lệ: {env}")
    audit(update, f"/approve {env} " + " ".join(a[:20] for a in args[:2]))
    if not args:
        rc, out = await asyncio.to_thread(run_cmd, cfg().opsreport + [env, "premium-list"])
        return await _rt(update.message, out)
    if not TELEGRAM_ID_RE.match(args[0]):
        return await _rt(update.message, "ID không hợp lệ.")
    tier = args[1] if len(args) > 1 else "premium"
    if not TIER_RE.match(tier):
        return await _rt(update.message, "Gói phải là Premium.")
    rc, out = await asyncio.to_thread(run_cmd, cfg().opsreport + [env, "premium-approve", args[0], tier])
    await _rt(update.message, _tool_text(out, rc, env))


@admin_only
async def cmd_reject(update, context):
    env, args, valid = _split_env(context)
    if not valid:
        return await _rt(update.message, f"Môi trường không hợp lệ: {env}")
    audit(update, f"/reject {env} " + " ".join(a[:20] for a in args[:1]))
    if not args or not TELEGRAM_ID_RE.match(args[0]):
        return await _rt(update.message, "ID không hợp lệ.")
    rc, out = await asyncio.to_thread(run_cmd, cfg().opsreport + [env, "premium-reject", args[0]])
    await _rt(update.message, _tool_text(out, rc, env))


@admin_only
async def cmd_deallog(update, context):
    env, valid = _report_env(context)
    if not valid:
        return await _rt(update.message, f"Môi trường không hợp lệ: {env}")
    audit(update, f"/deallog {env}")
    rc, out = await asyncio.to_thread(run_cmd, cfg().opsreport + [env, "deallog"])
    if rc == 0:
        return await _rt(update.message, out)
    await _rt(update.message, f"Không lấy được nhật ký deal ({env}), mã {rc}.\n{out}")


@admin_only
async def on_bill_callback(update, context):
    q = update.callback_query
    m = BILL_RE.fullmatch(q.data or "")
    if not m or m.group(1) == "ops":
        return await q.answer("Nút không hợp lệ.")
    env, action, deal, token = m.groups()
    audit(update, f"bill {env} {action} {deal}")
    tool = "bill-confirm" if action == "confirm" else "bill-reject"
    argv = cfg().opsreport + [env, tool, deal] + ([token] if token else [])
    rc, out = await asyncio.to_thread(run_cmd, argv)
    try:
        data = json.loads(out)
        ok, text = bool(data["ok"]), str(data["text"])
    except (ValueError, KeyError, TypeError):
        return await q.answer(f"Không chạy được, mã {rc}.", show_alert=True)
    await q.answer(text, show_alert=not ok)
    if ok:
        mark = "\n\n✅ Đã xác nhận nhận tiền" if action == "confirm" else "\n\n❌ Chưa thấy tiền về"
        await q.edit_message_caption(caption=(q.message.caption or "") + mark, reply_markup=None)


RUN_TARGETS = {"restart": ("web", "broker", "renter", "zalo", "wa"),
               "logs": ("web", "broker", "renter", "zalo", "wa"),
               "rollback": (None,), "restore_test": (None,)}
RUN_NEEDS_OK = ("restart", "rollback", "restore_test")


def _run_allowed(run, code, op) -> bool:
    """The `run` of an act result is accepted only if it is exactly {op, target} from the whitelist and the
    pressed code names the same op (consequence ops: the code that ends with .ok)."""
    if not isinstance(run, dict) or set(run) != {"op", "target"} or op not in RUN_TARGETS:
        return False
    if run["target"] not in RUN_TARGETS[op]:
        return False
    if op in RUN_NEEDS_OK:
        return code == op + ".ok"
    return code == op


def _act_button(button_cls, label, value):
    """A callback button, a web_app button for {"web_app": {"url": ...}}, or a link button for {"url": ...}."""
    if isinstance(value, dict):
        if "web_app" not in value:
            return button_cls(str(label), url=str(value["url"]))
        from telegram import WebAppInfo
        return button_cls(str(label), web_app=WebAppInfo(url=str(value["web_app"]["url"])))
    return button_cls(str(label), callback_data=str(value))


@admin_only
async def on_act_callback(update, context):
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    from telegram.error import BadRequest
    q = update.callback_query
    match = ACT_RE.fullmatch(q.data or "")
    if not match or match.group(1) == "ops":
        return await q.answer("Nút không hợp lệ.")
    env, alert_id, code = match.groups()
    audit(update, f"act {env} {alert_id} {code}")
    argv = cfg().opsreport + [env, "act", alert_id, code, "--actor", str(update.effective_user.id)]
    rc, out = await asyncio.to_thread(run_act, argv)
    try:
        data = json.loads(out)
        keys = {"ok", "kind", "text", "buttons"}
        if rc != 0 or set(data) not in (keys, keys | {"run"}):
            raise ValueError("bad result")
        rows = [[_act_button(InlineKeyboardButton, label, value) for label, value in row]
                for row in data["buttons"]]
        markup = InlineKeyboardMarkup(rows) if rows else None
    except (ValueError, TypeError, KeyError):
        return await q.answer(f"Không chạy được ({env}), mã {rc}.", show_alert=True)
    alerts = {
        "failed": "Chưa làm được, việc vẫn còn. Thử lại sau.",
        "stale": "Việc này không còn đúng nữa, chưa làm gì.",
        "already": "Việc này đã hoặc đang được xử lý.",
        "expired": "Quá 60 giây, chưa làm gì. Bấm lại.",
        "bad_action": "Nút không hợp lệ.",
        "not_found": "Việc này không còn nữa.",
        "not_admin": "Chỉ quản trị mới dùng được nút này.",
    }
    argv, label, wait = None, "", None
    if data["ok"] and data["kind"] == "run":
        # Only a `run` result that matches the pressed button starts a command; the argv is built here from the
        # configuration and the callback, never from a string in the JSON.
        run = data.get("run")
        op = run.get("op") if isinstance(run, dict) else None
        if not _run_allowed(run, code, op):
            return await q.answer("Nút không hợp lệ.", show_alert=True)
        target = run["target"]
        if op in ("restart", "logs"):
            unit = await asyncio.to_thread(valid_unit, f"{target}-{env}")
            if unit is None:
                return await q.answer("Nút không hợp lệ.", show_alert=True)
            argv = cfg().opsctl + ([op, unit] if op == "restart" else [op, unit, "50"])
            wait = 120.0 if op == "restart" else None
        elif op == "rollback":
            prev = await asyncio.to_thread(previous_release, env)
            if prev is None:
                return await q.answer(f"Không tìm thấy bản trước của {env}, chưa chạy gì.", show_alert=True)
            argv, wait = cfg().deploy + [prev, env], cfg().long_timeout
        else:
            argv, wait = cfg().restore + [env, "--latest"], cfg().long_timeout
        label = f"{op} {target or '-'}"
    if data["ok"]:
        await q.answer()
    else:
        await q.answer(alerts.get(data["kind"], alerts["failed"]), show_alert=True)
    if data["ok"] and data["kind"] == "force_reply":
        # HOTRO O2: a NEW message Khanh answers by replying to it; the O1 message keeps its text and buttons.
        from telegram import ForceReply
        return await _rt(q.message, clip(redact(str(data["text"]))), reply_markup=ForceReply(selective=True))
    try:
        await q.edit_message_text(text=clip(redact(str(data["text"]))), parse_mode=None, reply_markup=markup)
    except BadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            raise
    if argv is None:
        return None
    rc, result = await asyncio.to_thread(run_cmd, argv, wait)
    audit(update, f"act-run {env} {alert_id} {label} ma={rc}")
    if op == "logs":
        return await _rt(q.message, clip(redact(result)))
    await _rt(q.message, clip(redact(f"{label} -> ma {rc}\n{result}")))


async def _send_act_result(update, out):
    """Show an {ok, kind, text, buttons} answer of `opsreport ... act-command / act-text` as a new message."""
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    data = json.loads(out)
    if data.get("kind") == "none":
        return None
    rows = [[_act_button(InlineKeyboardButton, label, value) for label, value in row] for row in data["buttons"]]
    return await _rt(update.message, clip(redact(str(data["text"]))), reply_markup=InlineKeyboardMarkup(rows) if rows else None)


@admin_only
async def cmd_thongbao(update, context):
    """PILOTBUG G2: /thongbao <noi dung> -> ban nhap tin cho nhom thu nghiem (Khanh bam Gui vao nhom / Sua chu / Bo)."""
    env = cfg().default_env
    body = " ".join(getattr(context, "args", None) or [])[:3000]
    audit(update, f"/thongbao {env} ({len(body)} ky tu)")
    argv = cfg().opsreport + [env, "act-command", "thongbao", "--actor", str(update.effective_user.id), "--text=" + body]
    rc, out = await asyncio.to_thread(run_act, argv)
    try:
        await _send_act_result(update, out)
    except (ValueError, TypeError, KeyError):
        await _rt(update.message, f"Không chạy được ({env}), mã {rc}.")


SUPPORT_O2_RE = re.compile(r"^Trả lời yêu cầu #(\d+):")


async def on_support_reply(update, context):
    """HOTRO 2.3: a reply to an O2 message is the answer to that ticket (opsreport support-reply, text via stdin).
    A non-admin reply is ignored and audited. Any other text falls through to on_free_text."""
    msg = update.message
    parent = getattr(msg, "reply_to_message", None)
    match = SUPPORT_O2_RE.match(getattr(parent, "text", None) or "") if parent is not None else None
    if not match:
        if is_admin(update):
            return await on_free_text(update, context)
        return None
    if not is_admin(update):
        audit(update, f"support-reply bo qua (khong phai admin) phieu {match.group(1)}")
        return None
    env = cfg().default_env
    body = (msg.text or "")[:4000]
    audit(update, f"support-reply {env} phieu {match.group(1)} ({len(body)} ky tu)")
    argv = cfg().opsreport + [env, "support-reply", match.group(1), "--actor", str(update.effective_user.id)]
    rc, out = await asyncio.to_thread(run_act, argv, None, body)
    try:
        await _send_act_result(update, out)
    except (ValueError, TypeError, KeyError):
        log.warning("support-reply failed rc=%s", rc)
        await _rt(msg, f"Không chạy được ({env}), mã {rc}.")


@admin_only
async def on_free_text(update, context):
    """PILOTBUG G3: the next typed message after «Sua chu» replaces the draft; any other text is ignored."""
    env = cfg().default_env
    body = (update.message.text or "")[:3000]
    argv = cfg().opsreport + [env, "act-text", "--actor", str(update.effective_user.id), "--text=" + body]
    rc, out = await asyncio.to_thread(run_act, argv)
    try:
        await _send_act_result(update, out)
    except (ValueError, TypeError, KeyError):
        log.warning("act-text failed rc=%s", rc)


@admin_only
async def cmd_admin(update, context):
    if not cfg().admin_urls:
        return await _rt(update.message, 
            "Chưa cấu hình địa chỉ trang Quản trị (OPS_ADMIN_URL).")
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
    rows = [[InlineKeyboardButton(label, web_app=WebAppInfo(url=url))]
            for label, url in cfg().admin_urls]
    await _rt(update.message, "Mở trang Quản trị:", reply_markup=InlineKeyboardMarkup(rows))


@admin_only
async def cmd_help(update, context):
    await _reply(update, "/status /logs <don vi> [n] /restart <don vi> /deploy <env> [ref] /rollback <env> "
                         "/backup [env] /restore_test [env] /usage /bots /admin /metrics [env] /baocao [env] "
                         "/cau [env] /approve [env] <id> premium /reject [env] <id> /deallog [env]")

# TODO (can phien Radar dong y): /radar ... -- chua lam, khong dua vao day.


# ---------------------------------------------------------------- khoi dong


def build_app(token: str):
    from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, filters
    app = Application.builder().token(token).build()
    for name, fn in (("status", cmd_status), ("logs", cmd_logs), ("restart", cmd_restart),
                     ("deploy", cmd_deploy), ("rollback", cmd_rollback), ("backup", cmd_backup),
                     ("restore_test", cmd_restore_test), ("usage", cmd_usage), ("bots", cmd_bots),
                     ("admin", cmd_admin), ("metrics", cmd_metrics), ("baocao", cmd_baocao), ("cau", cmd_cau),
                     ("approve", cmd_approve), ("reject", cmd_reject), ("deallog", cmd_deallog),
                     ("thongbao", cmd_thongbao),
                     ("help", cmd_help), ("start", cmd_help)):
        app.add_handler(CommandHandler(name, fn))
    app.add_handler(CallbackQueryHandler(on_report_callback, pattern=r"^rpt:"))
    app.add_handler(CallbackQueryHandler(on_bill_callback, pattern=r"^bill:"))
    app.add_handler(CallbackQueryHandler(on_act_callback, pattern=r"^act:"))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.REPLY & filters.TEXT & ~filters.COMMAND, on_support_reply))   # HOTRO O2
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_free_text))
    return app


def setup_logging(tn_var: str) -> None:
    handlers: list = [logging.StreamHandler(sys.stdout)]
    path = os.environ.get("OPS_LOG_FILE") or f"{tn_var}/ops/logs/ops_bot.log"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        handlers.append(logging.FileHandler(path, encoding="utf-8"))
    except OSError:
        pass
    logging.basicConfig(level=logging.INFO, handlers=handlers,
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")
    flt = _RedactFilter()
    for h in logging.getLogger().handlers:
        h.addFilter(flt)
    # httpx ghi URL co token Telegram: ha muc.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("telegram").setLevel(logging.WARNING)


def ensure_topics(run=subprocess.run) -> int | None:
    """TGFIX 07/12: chu de moi them vao tgkit.ops_topics.KEYS (vd «Hỗ trợ») chi duoc tao khi ai do chay `ensure` bang
    tay, nen tin cua no roi vao dong chung. Luc khoi dong (deploy.sh khoi dong lai bot nay) goi `ensure-missing` trong
    release dang chay (cwd = WorkingDirectory): chi tao chu de con thieu khi chu de DA bat. Loi gi cung chi ghi log."""
    try:
        done = run([sys.executable, "-m", "tgkit.ops_topics", "ensure-missing"], cwd=os.getcwd(),
                   capture_output=True, text=True, timeout=60)
        log.info("ops_topics ensure-missing: rc=%s %s", done.returncode, (done.stdout or "").strip()[:200])
        return done.returncode
    except Exception as exc:  # noqa: BLE001 - never blocks the bot start
        log.warning("ops_topics ensure-missing failed (%s)", type(exc).__name__)
        return None


def main() -> int:
    global CFG
    try:
        CFG = load_config()
    except ConfigError as e:
        print(f"ops_bot: {e}", file=sys.stderr)
        return 2
    token = (os.environ.get("OPS_BOT_TOKEN") or "").strip()
    if not token:
        print("ops_bot: thieu OPS_BOT_TOKEN", file=sys.stderr)
        return 2
    setup_logging(CFG.tn_var)
    log.info("khoi dong bot dieu hanh, admin=%s", CFG.admin_id)
    ensure_topics()
    return run_with_retry(token)


START_RETRY_DELAYS = (2, 5, 10, 20, 30)
# OPSRETRY 14/12: PTB retries the first getMe by itself (bootstrap_retries, pauses 1 -> 1.5 -> 2.3 -> ... s, about 30 s
# in total for 6 tries). InvalidToken is never retried by that loop, so a wrong token still ends the process at once.
BOOTSTRAP_RETRIES = 6


def run_with_retry(token, delays=START_RETRY_DELAYS, sleep=time.sleep, build=None) -> int:
    """OPSNOISE 12/12 + OPSRETRY 14/12: a Telegram ConnectError at start (network blip) must not kill the bot.
    Layer 1: PTB's own bootstrap_retries. Layer 2: restart the whole run_polling with growing pauses (2-30 s).
    14/12 17:10 VN the layer 2 alone failed: run_polling closes the event loop when it raises, so the second attempt
    died with 'Event loop is closed' (RuntimeError, not retried) and deploy.sh rolled the release back. Each attempt
    now gets a fresh event loop. Any other error (InvalidToken, ValueError...) still ends the process at once."""
    import asyncio
    from telegram.error import NetworkError, TimedOut
    build = build or build_app
    attempt = 0
    while True:
        try:
            asyncio.set_event_loop(asyncio.new_event_loop())
            build(token).run_polling(allowed_updates=["message", "callback_query"],
                                     bootstrap_retries=BOOTSTRAP_RETRIES)
            return 0
        except (NetworkError, TimedOut) as exc:
            if attempt >= len(delays):
                log.error("khong ket noi duoc Telegram sau %d lan thu: %s", attempt + 1, type(exc).__name__)
                raise
            log.warning("loi mang luc khoi dong (%s), thu lai sau %ss", type(exc).__name__, delays[attempt])
            sleep(delays[attempt])
            attempt += 1


if __name__ == "__main__":
    sys.exit(main())
