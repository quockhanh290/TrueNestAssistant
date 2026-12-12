"""OPSACT signals and report lines for the Zalo and WhatsApp bridges."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

from core import config
from db import vntime
from tgkit import admin_notify

VERIFY_NOTICE = (
    "Zalo yêu cầu xác thực tài khoản phụ: mở app Zalo trên điện thoại hoàn tất xác thực rồi quét QR lại."
)
_BRIDGES = {"zalo": "Zalo", "wa": "WhatsApp"}
_SHOW = ("UnitFileState", "ActiveState", "SubState", "NRestarts", "StateChangeTimestampMonotonic")


def _env():
    return os.environ.get("TRUENEST_ENV", "").strip()


def _bridge_dir(env):
    explicit = os.environ.get("OPS_BRIDGE_DIR", "").strip()
    return Path(explicit) if explicit else Path("/var/lib/truenest") / env / "bridge"


def _registry_path(registry=None):
    return registry or os.environ.get("OPS_REGISTRY", "/etc/truenest/registry.toml")


def _units(env, registry=None):
    try:
        import tomllib
        with open(_registry_path(registry), "rb") as stream:
            services = tomllib.load(stream).get("service", [])
    except (OSError, ValueError, ImportError, AttributeError):
        return {}
    wanted = {f"zalo-{env}": "zalo", f"wa-{env}": "wa"}
    return {wanted[item.get("name")]: str(item["unit"])
            for item in services
            if item.get("env") == env and item.get("name") in wanted and item.get("unit")}


def _run(argv):
    return subprocess.run(list(argv), capture_output=True, text=True, timeout=10,
                          stdin=subprocess.DEVNULL)


def _unit(unit):
    argv = ["systemctl", "show"]
    for name in _SHOW:
        argv += ["-p", name]
    proc = _run(argv + [unit])
    if proc.returncode != 0:
        return {}
    return {key: value for line in (proc.stdout or "").splitlines()
            if "=" in line for key, value in [line.split("=", 1)]}


def _enabled(props):
    return props.get("UnitFileState") == "enabled"


def _status(env):
    raw = (_bridge_dir(env) / "zalo" / "status.json").read_text(encoding="utf-8")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("bad bridge status")
    return data


def _data(bridge, env, state, **values):
    data = {"bridge": bridge, "env": env, "state": state}
    for key in ("since", "min", "code", "tag", "n", "url"):
        if key in values:
            data[key] = values[key]
    return data


def _zalo_measurement():
    env = _env()
    unit = _units(env).get("zalo")
    if not unit:
        return env, None, None
    props = _unit(unit)
    if not _enabled(props):
        return env, props, None
    return env, props, _status(env)


def bridge_conn(now, path=None):
    env, props, status = _zalo_measurement()
    if status is None:
        return []
    state = status.get("state")
    since = int(status.get("since") or 0)
    if state not in ("connecting", "retrying") or now - since <= 120:
        return []
    data = _data("zalo", env, state, since=since, min=max(0, int((now - since) // 60)),
                 code=status.get("code"), tag=status.get("tag"))
    return [{"key": f"bridge_conn:zalo:{since}", "signal": "bridge_conn", "target": env, "data": data}]


def bridge_session(now, path=None):
    env, props, status = _zalo_measurement()
    if status is None:
        return []
    state = status.get("state")
    if state not in ("lost", "verify", "kicked", "unpaired"):
        return []
    since = int(status.get("since") or 0)
    data = _data("zalo", env, state, since=since, code=status.get("code"), tag=status.get("tag"))
    key = f"bridge_session:zalo:{state}:{since}"
    if state in ("kicked", "verify"):
        # CREDPROBE 02/12: a kicked / verify session is announced again once an hour while it lasts (hour 0 keeps the old key)
        bucket = max(0, int((now - since) // 3600))
        key += f":{bucket}" if bucket else ""
    return [{"key": key, "signal": "bridge_session",
             "target": env, "data": data}]


def _restart_path(env):
    return admin_notify._alert_dir() / f"bridge-restarts-{env}.json"


def _read_restart_state(env):
    try:
        value = json.loads(_restart_path(env).read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _write_restart_state(env, state):
    target = _restart_path(env)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(target.suffix + ".tmp")
        temporary.write_text(json.dumps(state, separators=(",", ":")), encoding="utf-8")
        temporary.replace(target)
    except OSError:
        pass


def _restart_loop(saved, bridge, now, count):
    state = saved.get(bridge)
    if not isinstance(state, dict):
        state = {}
    samples = [[float(row[0]), int(row[1])] for row in state.get("samples", [])
               if isinstance(row, list) and len(row) == 2]
    if samples and count < samples[-1][1]:
        samples, state = [], {}
    previous = samples[-1][1] if samples else count
    if count > previous:
        state["last_increase"] = now
    samples.append([now, count])
    samples = [row for row in samples if now - row[0] <= 1800]
    loop_since = state.get("loop_since")
    last_increase = state.get("last_increase")
    if loop_since is not None and (last_increase is None or now - float(last_increase) > 900):
        loop_since, samples = None, [[now, count]]
    if loop_since is None:
        recent = [row for row in samples if now - row[0] <= 900]
        if recent:
            minimum = min(row[1] for row in recent)
            if count - minimum >= 3:
                loop_since = next(row[0] for row in recent if row[1] == minimum)
    state["samples"] = samples
    if loop_since is None:
        state.pop("loop_since", None)
    else:
        state["loop_since"] = loop_since
    saved[bridge] = state
    return loop_since


DEPLOY_GRACE = 300


def _recent_deploy(env, now):
    """OPSNOISE 12/12: deploy.sh restarts the bridge units; the checker (every 2 min) saw the stop and said «đã dừng»
    although the unit was back ~15 s later. A deploy stamp (deploy-start-<env>, written before the stop; deploy-<env>.json
    "at", written when it ends) within 5 min means the stop is the deploy's own. A bridge that stays dead past
    the window still alerts."""
    folder = admin_notify._alert_dir()
    stamps = []
    try:
        stamps.append(float((folder / f"deploy-start-{env}").read_text(encoding="utf-8").strip()))
    except (OSError, ValueError):
        pass
    try:
        stamps.append(float(json.loads((folder / f"deploy-{env}.json").read_text(encoding="utf-8")).get("at")))
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return any(0 <= now - stamp <= DEPLOY_GRACE for stamp in stamps)


def bridge_service(now, path=None):
    env = _env()
    units = _units(env)
    saved = _read_restart_state(env)
    found = []
    for bridge in ("zalo", "wa"):
        unit = units.get(bridge)
        if not unit:
            continue
        props = _unit(unit)
        if not _enabled(props):
            continue
        active = props.get("ActiveState") or ""
        try:
            restarts = int(props.get("NRestarts") or 0)
        except ValueError:
            restarts = 0
        loop_since = _restart_loop(saved, bridge, now, restarts)
        if active in ("failed", "inactive") and not _recent_deploy(env, now):
            stamp = props.get("StateChangeTimestampMonotonic") or "0"
            data = _data(bridge, env, "dead", since=int(now), n=restarts)
            found.append({"key": f"bridge_service:{bridge}:dead:{stamp}", "signal": "bridge_service",
                          "target": env, "data": data})
        if bridge == "zalo" and active == "active":
            try:
                status = _status(env)
            except (OSError, ValueError, TypeError):
                status = None
            if status is not None:
                updated = int(status.get("updated_at") or 0)
                if now - updated > 180:
                    data = _data("zalo", env, "hung", since=updated,
                                 min=max(0, int((now - updated) // 60)), n=restarts)
                    found.append({"key": f"bridge_service:zalo:hung:{updated}", "signal": "bridge_service",
                                  "target": env, "data": data})
        if loop_since is not None:
            recent = [row for row in saved[bridge]["samples"] if now - row[0] <= 900]
            minimum = min((row[1] for row in recent), default=restarts)
            data = _data(bridge, env, "loop", since=int(loop_since), n=restarts - minimum)
            found.append({"key": f"bridge_service:{bridge}:loop:{int(loop_since)}",
                          "signal": "bridge_service", "target": env, "data": data})
    _write_restart_state(env, saved)
    return found


def bridge_tunnel(now, path=None):
    env = _env()
    if "wa" not in _units(env):
        return []
    try:
        url = (_bridge_dir(env) / "wa" / "tunnel_url").read_text(encoding="utf-8").strip().rstrip("/")
    except OSError:
        return []
    if not url:
        return []
    digest = hashlib.sha256(url.encode()).hexdigest()[:12]
    data = _data("wa", env, "tunnel", url=url)
    return [{"key": f"bridge_tunnel:wa:{digest}", "signal": "bridge_tunnel", "target": env, "data": data}]


READERS = (bridge_conn, bridge_session, bridge_service, bridge_tunnel)


def _parts(first, ignored, todo):
    return f"{first}\n\n{ignored}\n\n{todo}"


def _text_conn(data):
    return _parts(f"🔌 Cầu Zalo mất kết nối tới Zalo {int(data.get('min') or 0)} phút ở {data.get('env') or ''} "
                  f"(mã {data.get('code') or 'none'}).",
                  "Nếu bỏ mặc: tin Zalo sẽ không được chuyển tiếp.",
                  "Nên làm: khởi động lại cầu rồi xem log.")


def _text_session(data):
    state, env = data.get("state"), data.get("env") or ""
    if state == "lost":
        # ZALOKICK 09/12: the bridge's internal tag "listener flapping" is shown as the sentence Khanh approved
        shown = "nối rồi rớt liên tục" if data.get("tag") == "listener flapping" else (data.get("tag") or "none")
        first, todo = f"Cầu Zalo mất phiên đăng nhập ({shown}) ở {env}.", "Nên làm: quét mã mới."
    elif state == "verify":
        first, todo = VERIFY_NOTICE, "Nên làm: xác thực trên điện thoại rồi quét QR lại."
    elif state == "kicked":
        first, todo = f"Cầu Zalo bị ngắt (đăng nhập Zalo Web ở nơi khác?) — mã {data.get('code') or 'none'}.", "Nên làm: khởi động lại cầu (cầu không tự nối lại để khỏi đá Zalo Web đang mở nơi khác); ghép lại nếu cần."
    else:
        first, todo = f"Cầu Zalo chưa ghép tài khoản ở {env}.", "Nên làm: quét mã để ghép tài khoản."
    return _parts(first, "Nếu bỏ mặc: tin Zalo sẽ không được chuyển tiếp.", todo)


def _text_service(data):
    name, env, state = _BRIDGES.get(data.get("bridge"), "Cầu"), data.get("env") or "", data.get("state")
    if state == "dead":
        first = f"Cầu {name} ở {env} đã dừng."
    elif state == "hung":
        first = f"Cầu Zalo ở {env} không ghi trạng thái {int(data.get('min') or 0)} phút (treo?)."
    else:
        first = f"Cầu {name} ở {env} khởi động lại {int(data.get('n') or 0)} lần trong 15 phút."
    return _parts(first, "Nếu bỏ mặc: tin có thể không được chuyển tiếp.",
                  "Nên làm: khởi động lại cầu rồi xem log.")


def _text_tunnel(data):
    url = data.get("url") or ""
    return (f"Đường hầm WhatsApp bản thử đổi địa chỉ: {url}/wa-webhook\n"
            "Vào Meta › WhatsApp › Configuration › Webhook, sửa Callback URL thành địa chỉ trên rồi bấm Verify and save.")


TEXTS = {"bridge_conn": _text_conn, "bridge_session": _text_session,
         "bridge_service": _text_service, "bridge_tunnel": _text_tunnel}


def _labels(data):
    labels = [("Khởi động lại cầu", "restart"), ("Xem log", "logs")]
    url = str(getattr(config, "WEBAPP_URL", "") or "")
    if data.get("bridge") == "zalo" and url.startswith("https://"):
        labels.append(("Mở Quản trị › Cầu Zalo", {"web_app": {"url": url.rstrip("/") + "/v3/admin/zalo"}}))
    return labels


LABELS = {"bridge_conn": _labels, "bridge_session": _labels, "bridge_service": _labels,
          "bridge_tunnel": lambda data: [("Đã sửa trên Meta", "done")]}


def _target(signal, data):
    if signal not in ("bridge_conn", "bridge_session", "bridge_service"):
        return None
    return {"zalo": "zalo", "wa": "wa"}.get(data.get("bridge"))


def _bad():
    return {"ok": False, "kind": "failed", "text": "Chưa làm được"}


def _command(op, text, signal):
    def run(data, actor, now, path):
        target = _target(signal, data)
        if target is None:
            return _bad()
        return {"ok": True, "kind": "run", "text": text, "run": {"op": op, "target": target}}
    return run


def _done(data, actor, now, path):
    return {"ok": True, "kind": "done", "text": "Đã ghi nhận, đóng tin"}


def _action(run, confirm, keep=True):
    action = {"run": run, "confirm": confirm, "undo": None, "undo_label": None}
    if keep:
        action["keep"] = True
    return action


ACTIONS = {
    (signal, op): _action(_command(op, "Đã gửi lệnh khởi động lại" if op == "restart" else "Đã lấy log", signal),
                          op == "restart")
    for signal in ("bridge_conn", "bridge_session", "bridge_service") for op in ("restart", "logs")
}
# BRIDGEFIX 09/12 (cau moi, cho Khanh duyet): Zalo chi cho MOT phien web; khoi dong lai cau nối lai phien do va da Zalo Web
# dang mo noi khac. Hai tin Zalo (mat ket noi, mat phien/bi da) hoi lai voi cau nay truoc khi chay.
ZALO_RESTART_TAIL = "Zalo chỉ cho một phiên web: nếu Zalo Web đang mở ở nơi khác, phiên đó sẽ bị đăng xuất. Không hoàn tác được."
for _signal in ("bridge_conn", "bridge_session"):
    ACTIONS[(_signal, "restart")]["confirm_tail"] = ZALO_RESTART_TAIL
ACTIONS[("bridge_tunnel", "done")] = _action(_done, False, keep=False)


def _resolved(data, now, path):
    bridge, env = data.get("bridge"), data.get("env") or _env()
    unit = _units(env).get(bridge)
    if not unit or _unit(unit).get("ActiveState") != "active":
        return None
    if bridge == "zalo":
        try:
            if _status(env).get("state") != "connected":
                return None
        except (OSError, ValueError, TypeError):
            return None
    since = float(data.get("since") or now)
    minutes = max(0, int((now - since) // 60))
    return f"✅ Cầu {_BRIDGES.get(bridge, 'Cầu')} ở {env} đã nối lại (gián đoạn {minutes} phút)."


RESOLVED = {"bridge_conn": _resolved, "bridge_session": _resolved, "bridge_service": _resolved}


def bridge_lines(env, now, registry=None):
    units = _units(env, registry)
    if not units:
        return [f"Không có cầu nào ở {env}."]
    lines = []
    for bridge in ("zalo", "wa"):
        unit = units.get(bridge)
        if not unit:
            continue
        props = _unit(unit)
        prefix = f"{_BRIDGES[bridge]} ({env}): "
        if not _enabled(props):
            lines.append(prefix + "chưa bật")
            continue
        if props.get("ActiveState") in ("failed", "inactive"):
            lines.append(prefix + "dịch vụ dừng")
            continue
        if bridge == "wa":
            lines.append(prefix + "đang chạy")
            continue
        try:
            status = _status(env)
        except (OSError, ValueError, TypeError):
            lines.append(prefix + "chưa có trạng thái")
            continue
        state = status.get("state")
        since = int(status.get("since") or now)
        if state == "connected":
            shown = vntime.fmt(since, "%H:%M")
            lines.append(prefix + f"đã nối từ {shown}")
        elif state in ("connecting", "retrying"):
            code = status.get("code") or "none"
            lines.append(prefix + f"mất kết nối {max(0, int((now - since) // 60))} phút (mã {code})")
        elif state in ("lost", "unpaired", "kicked"):
            lines.append(prefix + "mất phiên, cần quét QR")
        elif state == "verify":
            lines.append(prefix + "Zalo đòi xác thực")
        else:
            lines.append(prefix + "chưa có trạng thái")
    return lines
