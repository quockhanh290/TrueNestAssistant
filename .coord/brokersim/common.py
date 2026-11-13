"""Hạ tầng chung của bài giả lập môi giới. Không sửa mã sản phẩm; chỉ nạp cây code qua sys.path.

Mọi thứ ghi dưới C:\\tmp\\brokersim (DB tạm). Không gọi Telegram thật, không gọi API AI.
"""
import json
import os
import sys
import threading
import http.client
import uuid

RUN = r"C:\tmp\brokersim"
HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS = os.path.join(HERE, "..", "fwdfix", "sim", "corpus.json")
GOLD_DIR = r"D:\TrueNest\TrueNestPARSEGOLD"


def boot(tree):
    """Nạp cây code `tree`; trả về đường dẫn tuyệt đối. Tắt AI và mọi mạng."""
    tree = os.path.abspath(tree)
    os.makedirs(RUN, exist_ok=True)
    os.environ.update({"E2E_RUN_DIR": RUN, "TRANSLATION_ENABLED": "0", "LISTING_AI": "0",
                       "TELEGRAM_BOT_TOKEN": "123456:SIMULATION-ONLY", "WEBAPP_DEV": "0",
                       "NO_PROXY": "127.0.0.1,localhost"})
    os.environ.pop("ANTHROPIC_API_KEY", None)           # đảm bảo không thể gọi AI thật
    os.environ["BOT_DB_PATH"] = os.path.join(RUN, f"boot_{os.getpid()}.sqlite")
    for p in (os.path.join(tree, "webapp"), tree):
        if p not in sys.path:
            sys.path.insert(0, p)
    os.chdir(tree)
    return tree


def load_corpus():
    with open(CORPUS, encoding="utf-8") as f:
        return json.load(f)


def load_gold():
    with open(os.path.join(GOLD_DIR, "gold_labels.json"), encoding="utf-8") as f:
        return json.load(f)


def new_sim():
    from scripts.e2e import runner
    sim = runner.Simulation()
    assert os.environ["BOT_DB_PATH"].lower().startswith(RUN.lower()), "DB không nằm dưới C:\\tmp\\brokersim"
    assert "broker_bot.db" not in os.environ["BOT_DB_PATH"].lower()
    return sim


class Web:
    """Máy chủ mini app thật (webapp/server.py) trên cổng tạm, xác thực demo. Dùng trong một tiến trình."""

    def __init__(self):
        import server
        import config
        config.WEBAPP_URL = "https://share.example.test"      # để /api/share sinh được liên kết
        os.environ["WEBAPP_URL"] = config.WEBAPP_URL
        server.DEV_MODE = True
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:%s" % self.srv.server_address[1]

    def call(self, method, path, body, uid, idem=None, public=False):
        if not public:
            path += ("&" if "?" in path else "?") + f"demo=1&broker_id={uid}"
        conn = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=20)
        try:
            headers = {"Content-Type": "application/json"}
            if method in ("POST", "PUT", "DELETE") and not public:
                headers["Idempotency-Key"] = idem or uuid.uuid4().hex
            conn.request(method, path, body=None if body is None else json.dumps(body).encode(), headers=headers)
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8", "replace")
        finally:
            conn.close()
        try:
            return resp.status, json.loads(raw)
        except ValueError:
            return resp.status, raw

    def upload(self, uid, data=None):
        """POST /api/photos với một ảnh PNG 1x1 (đường tải ảnh thật của mini app)."""
        import base64
        data = data or base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
        conn = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=30)
        try:
            conn.request("POST", f"/api/photos?demo=1&broker_id={uid}", body=data,
                         headers={"Content-Type": "image/png", "Idempotency-Key": uuid.uuid4().hex})
            r = conn.getresponse(); raw = r.read().decode("utf-8", "replace")
        finally:
            conn.close()
        try:
            return r.status, json.loads(raw)
        except ValueError:
            return r.status, raw

    def close(self):
        self.srv.shutdown()
        self.srv.server_close()


def tidy(s, n=90):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[:n - 1] + "…"
