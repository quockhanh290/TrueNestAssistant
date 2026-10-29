"""Local-only mini-app client with Telegram-compatible signed initData."""
import hashlib
import hmac
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def signed_init_data(uid, token, auth_date):
    fields = {"auth_date": str(int(auth_date)), "query_id": "SIM-QUERY",
              "user": json.dumps({"id": uid, "first_name": "Synthetic",
                                   "language_code": "vi"}, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


class MiniAppClient:
    def __init__(self, base, token="123456:SIMULATION-ONLY", clock=None):
        self.base, self.token, self.clock = base.rstrip("/"), token, clock

    def get(self, path, uid=880001, expired=False):
        age = -3 * 86400 if expired else 0
        now = self.clock.epoch() if self.clock else 0
        init = signed_init_data(uid, self.token, now + age)
        req = Request(self.base + path, headers={"X-Telegram-Init-Data": init})
        try:
            with urlopen(req, timeout=5) as response:
                return response.status, response.read().decode("utf-8")
        except Exception as exc:  # the runner records the real response/error
            return getattr(exc, "code", 0), str(exc)

    def public_get(self, path):
        try:
            with urlopen(self.base + path, timeout=5) as response:
                return response.status, response.read().decode("utf-8")
        except Exception as exc:
            return getattr(exc, "code", 0), str(exc)
