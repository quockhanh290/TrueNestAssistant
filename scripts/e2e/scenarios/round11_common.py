"""Small, real-path helpers for round-11 scenario families."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import _layout  # noqa: E402,F401
from scripts.e2e.scenario_support import api_json, check, counters, result, run_server, stop_server


def api(sim, method, path, body=None, *, public=False):
    srv, thread, base = run_server()
    try:
        import config, os
        # The product intentionally suppresses public links for localhost; use
        # a synthetic HTTPS origin while still driving the local HTTP server.
        config.WEBAPP_URL = "https://e2e.local"
        os.environ["WEBAPP_URL"] = base
        if public:
            import urllib.request
            req = urllib.request.Request(base + path, data=None if body is None else __import__("json").dumps(body).encode(), method=method,
                                         headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status, __import__("json").loads(r.read().decode())
            except Exception as exc:
                raw = exc.read().decode() if hasattr(exc, "read") else "{}"
                return getattr(exc, "code", 0), __import__("json").loads(raw or "{}")
        return api_json(base, method, path, body, sim.seed["broker_id"])
    finally:
        stop_server(srv, thread)


def listing_fields(sim, code, **extra):
    fields = {"price_vnd": 12_500_000, "area_m2": 61, "building_name": f"SIM-{code}"}
    fields.update(extra)
    return fields


def finish(sim, code, start, checks):
    return result(code, checks, sim, start)


def update(sim, lid, fields):
    return api(sim, "PUT", f"/api/listing/{lid}", {"fields": fields})


def make_viewing(sim, *, listing_ids=None, date="2026-10-27", time="10:00"):
    return api(sim, "POST", "/api/viewings", {"client_id": sim.seed["client"],
        "listing_ids": listing_ids or [sim.seed["listings"][0]], "date": date, "time": time})
