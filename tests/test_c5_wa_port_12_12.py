from __future__ import annotations

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
VPS = ROOT / "deploy" / "vps"


def _text(name: str) -> str:
    return (VPS / name).read_text(encoding="utf-8")


def _directive_lines(unit: str) -> list[str]:
    return [line.strip() for line in _text(unit).splitlines() if line.strip() and not line.startswith("#")]


def test_c5_units_use_staging_safe_defaults_then_per_environment_override():
    bridge = _directive_lines("truenest-wa@.service")
    tunnel = _directive_lines("truenest-tunnel-wa@.service")
    env_file = "EnvironmentFile=/etc/truenest/%i.env"

    bridge_default = "Environment=BRIDGE_HOST=127.0.0.1 BRIDGE_PORT=18090"
    assert bridge_default in bridge
    assert bridge.index(bridge_default) < bridge.index(env_file)

    tunnel_default = next(line for line in tunnel if line.startswith("Environment=HOME="))
    assert "WA_TUNNEL_TARGET=http://127.0.0.1:18090" in tunnel_default
    assert tunnel.index(tunnel_default) < tunnel.index(env_file)


def test_c5_prod_configuration_and_tunnel_routes_use_18091():
    example = _text("env.example")
    assert re.search(r"^BRIDGE_PORT=18090$", example, re.MULTILINE)
    assert re.search(r"^WA_TUNNEL_TARGET=http://127\.0\.0\.1:18090$", example, re.MULTILINE)
    assert "prod.env doi ca hai dong thanh 18091" in example

    for name in ("truenest-tunnel-named-prod.service", "truenest-tunnel-named-prod-b.service"):
        unit = _text(name)
        assert "path wa-webhook.* -> http://127.0.0.1:18091" in unit
        assert "KHAC 18090" not in unit

    readme = _text("README.md")
    assert "`BRIDGE_PORT=18091`" in readme
    assert "`WA_TUNNEL_TARGET=http://127.0.0.1:18091`" in readme
    assert "route `wa-webhook.*` của hầm prod trỏ `http://127.0.0.1:18091`" in readme


def test_c5_bridge_code_has_only_documented_fallbacks_not_vps_instance_ports():
    wa = (ROOT / "whatsapp_bridge" / "bridge.py").read_text(encoding="utf-8")
    zalo = (ROOT / "zalo_bridge" / "bridge.js").read_text(encoding="utf-8")
    assert 'os.environ.get("BRIDGE_PORT", "8090")' in wa
    assert "18090" not in wa and "18091" not in wa
    assert "process.env.ZALO_BRIDGE_PORT" in zalo
    assert "|| 8797" in zalo
