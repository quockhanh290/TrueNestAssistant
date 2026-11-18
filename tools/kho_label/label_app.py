"""LF0: internal page for Khanh to label pairs (same home / different home). Standard library only, 127.0.0.1 only.

Run:  python tools/kho_label/label_app.py [--db PATH] [--pairs PATH] [--labels PATH] [--port 8765]
Then open http://127.0.0.1:8765/ (phone: same machine only; this tool never listens on another address).
The database is opened read-only. Labels are appended to labels.jsonl (the last line for a pair wins).
"""
import argparse
import html
import json
import os
import sqlite3
import sys
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
from tools.kho_label import image_store  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PAIRS = os.path.join(HERE, "pairs.jsonl")
DEFAULT_LABELS = os.path.join(HERE, "labels.jsonl")
LABELS = ("same", "different", "skip")

CSS = """
:root{--bg:#f4f5f7;--card:#fff;--text:#1c1e21;--muted:#6b7280;--line:#d9dce1;
--yes:#1f9d55;--no:#d64545;--skip:#6b7280;--accent:#2f6fed;--on-color:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#14161a;--card:#1f2228;--text:#eceef2;--muted:#9aa1ad;--line:#33373f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.4 system-ui,sans-serif}
main{max-width:980px;margin:0 auto;padding:12px 16px 120px}
.bar{display:flex;justify-content:space-between;color:var(--muted);font-size:13px;margin:4px 0 8px}
.why{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 12px;margin-bottom:10px;font-size:14px}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px;min-width:0}
.card img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:6px;background:var(--line);display:block}
.thumbs{display:flex;gap:4px;margin-top:4px;overflow-x:auto}.thumbs img{width:56px;aspect-ratio:1;flex:none}
.price{font-size:18px;font-weight:700;margin:6px 0 2px}.facts{color:var(--muted);font-size:13px}
.desc{font-size:13px;margin-top:6px;word-break:break-word;max-height:7.5em;overflow:hidden}
.id{font-size:11px;color:var(--muted);word-break:break-all}
.btns{position:fixed;left:0;right:0;bottom:0;background:var(--bg);border-top:1px solid var(--line);
display:flex;gap:8px;padding:10px 12px calc(10px + env(safe-area-inset-bottom))}
.btns form{flex:1;margin:0}.btns button{width:100%;padding:14px 4px;border:0;border-radius:10px;
font-size:15px;font-weight:600;color:var(--on-color)}
.same{background:var(--yes)}.different{background:var(--no)}.skip{background:var(--skip)}
@media(max-width:520px){.cols{gap:6px}.price{font-size:15px}.card{padding:6px}}
"""


def read_jsonl(path):
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        out.append(json.loads(line))
                    except ValueError:
                        pass
    except FileNotFoundError:
        pass
    return out


def load_state(pairs_path, labels_path):
    pairs = read_jsonl(pairs_path)
    done = {row["pair_id"]: row["label"] for row in read_jsonl(labels_path) if row.get("pair_id")}
    return pairs, done


def next_pair(pairs, done):
    for pair in pairs:
        if pair["pair_id"] not in done:
            return pair
    return None


def _iso(epoch):
    return datetime.fromtimestamp(epoch).astimezone().isoformat(timespec="seconds")


def append_label(labels_path, pair, label, started=None, ended=None):
    """started/ended = epoch seconds: when the pair appeared / when the label was clicked (seconds measured per pair)."""
    if label not in LABELS:
        raise ValueError("bad label")
    ended = time.time() if ended is None else ended
    row = {"pair_id": pair["pair_id"], "a": pair["a"], "b": pair["b"], "label": label,
           "group": pair.get("group"), "split": pair.get("split"), "ts": round(ended, 3),
           "started_at": _iso(started) if started is not None else None, "ended_at": _iso(ended),
           "seconds": round(ended - started, 1) if started is not None else None}
    with open(labels_path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _loads(value, default):
    try:
        data = json.loads(value) if isinstance(value, str) else value
    except (TypeError, ValueError):
        return default
    return data if isinstance(data, type(default)) else default


def fetch_listing(db_path, listing_id):
    conn = sqlite3.connect("file:" + os.path.abspath(db_path).replace("\\", "/") + "?mode=ro", uri=True)
    try:
        row = conn.execute("SELECT id, broker_id, raw_text, photos, parsed FROM tg_listings WHERE id=?",
                           (listing_id,)).fetchone()
    finally:
        conn.close()
    if not row:
        return None
    parsed = _loads(row[4], {})
    urls = [e.get("web_url") for e in _loads(row[3], []) if isinstance(e, dict) and e.get("web_url")]
    text = parsed.get("description") or row[2] or ""
    return {"id": row[0], "broker": row[1], "parsed": parsed, "urls": urls, "text": str(text)[:400]}


def _money(value):
    try:
        return f"{float(value) / 1e6:g} triệu/tháng"
    except (TypeError, ValueError):
        return "chưa có giá"


SOURCE_NAMES = {"nhatot": "Nhà Tốt", "facebook": "Facebook"}


def item_from_card(card):
    """Listing item built from a card embedded in a pair row (RID pairs: no DB lookup, links only)."""
    parsed = {"price_vnd": card.get("price_vnd"), "district": card.get("district"), "bedrooms": card.get("bedrooms"),
              "area_m2": card.get("area_m2"), "street": card.get("street")}
    text = (str(card.get("title")) + " - " if card.get("title") else "") + (card.get("text") or "")
    return {"id": card.get("id"), "broker": card.get("seller"), "parsed": parsed, "urls": card.get("urls") or [],
            "text": text[:400], "source": card.get("source"), "link": card.get("url"), "status": card.get("status")}


def photo_sources(item, data_root=None):
    """(srcs, local): local copies first (served by /img/), else the original links. A Nha Tot ad with a local copy
    shows only the copies (the rest of its links are dead)."""
    uid = item.get("id")
    local = []
    for i in range(len(item["urls"][:image_store.MAX_PHOTOS])):
        path = image_store.local_file(uid, i, data_root) if uid and item.get("source") == "nhatot" else None
        if path:
            local.append(f"/img/{image_store.safe_uid(uid)}/{i}{os.path.splitext(path)[1]}")
    if local:
        return local, True
    return [u for u in item["urls"] if u.startswith("https://")], False


def render_listing(item, data_root=None):
    esc = html.escape
    if not item:
        return '<div class="card">Tin không còn trong DB</div>'
    p = item["parsed"]
    safe, local = photo_sources(item, data_root)
    hero_err = "this.style.visibility=\'hidden\'" if local else "this.alt=\'ảnh hết hạn\'"
    hero = (f'<img src="{esc(safe[0], quote=True)}" alt="" loading="lazy" referrerpolicy="no-referrer"'
            f' onerror="{hero_err}">') if safe else '<div class="id">Không có ảnh web</div>'
    thumbs = "".join(f'<img src="{esc(u, quote=True)}" alt="" loading="lazy" referrerpolicy="no-referrer"'
                     f' onerror="this.style.visibility=\'hidden\'">' for u in safe[1:7])
    thumbs = f'<div class="thumbs">{thumbs}</div>' if thumbs else ""
    facts = " · ".join(esc(str(x)) for x in (
        p.get("district") or "?", f'{p.get("bedrooms", "?")} PN',
        f'{p.get("area_m2", "?")} m²', p.get("building_name") or p.get("street") or "") if x != "")
    source = SOURCE_NAMES.get(item.get("source"))
    badge = f'<div class="facts"><b>{esc(source)}</b></div>' if source else ""
    link = item.get("link")
    link_html = (f'<div class="id"><a href="{esc(link, quote=True)}" target="_blank" rel="noreferrer noopener">'
                 f'Mở tin gốc</a></div>') if isinstance(link, str) and link.startswith("https://") else ""
    seller_word = "Người bán" if source else "Môi giới"
    return (f'<div class="card">{badge}{hero}{thumbs}<div class="price">{esc(_money(p.get("price_vnd")))}</div>'
            f'<div class="facts">{facts}</div><div class="facts">{seller_word} {esc(str(item["broker"]))}</div>'
            f'<div class="desc">{esc(item["text"])}</div><div class="id">{esc(item["id"])}</div>{link_html}</div>')


def render_page(db_path, pairs, done, pair, data_root=None):
    left = len(pairs) - len(done)
    head = f'<div class="bar"><span>Đã gán {len(done)}/{len(pairs)}</span><span>Còn {left}</span></div>'
    if pair is None:
        body = "<p>Hết cặp để gán. Cảm ơn Khanh.</p>"
        buttons = ""
    else:
        cards = pair.get("cards")
        if cards:
            a, b = item_from_card(cards["a"]), item_from_card(cards["b"])
        else:
            a, b = fetch_listing(db_path, pair["a"]), fetch_listing(db_path, pair["b"])
        who = "cùng người bán" if pair.get("same_broker") else "khác người bán"
        body = (f'<div class="why">Gợi ý ({who}): {html.escape(pair.get("reason", ""))}</div>'
                f'<div class="cols">{render_listing(a, data_root)}{render_listing(b, data_root)}</div>')
        pid = html.escape(pair["pair_id"], quote=True)
        buttons = '<div class="btns">' + "".join(
            f'<form method="post" action="/label"><input type="hidden" name="pair_id" value="{pid}">'
            f'<input type="hidden" name="label" value="{label}"><button class="{label}">{text}</button></form>'
            for label, text in (("same", "Đúng cùng căn"), ("different", "Khác căn"), ("skip", "Bỏ qua"))) + "</div>"
    return ('<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Gán nhãn cặp tin</title><style>{CSS}</style></head><body><main>{head}{body}</main>{buttons}'
            '</body></html>')


def make_handler(db_path, pairs_path, labels_path, data_root=None):
    shown = {}  # pair_id -> epoch when the pair first appeared (kept across reloads)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, body, ctype="text/html; charset=utf-8", extra=None):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            for key, value in (extra or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path.startswith("/img/"):
                file = image_store.resolve(path[5:], data_root)
                if not file:
                    return self._send(404, "Không có ảnh")
                with open(file, "rb") as fh:
                    data = fh.read()
                self.send_response(200)
                self.send_header("Content-Type", image_store.CTYPE.get(os.path.splitext(file)[1][1:], "application/octet-stream"))
                self.send_header("Content-Length", str(len(data)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Cache-Control", "private, max-age=3600")
                self.end_headers()
                return self.wfile.write(data)
            if path != "/":
                return self._send(404, "Không có trang này")
            pairs, done = load_state(pairs_path, labels_path)
            pair = next_pair(pairs, done)
            if pair is not None:
                shown.setdefault(pair["pair_id"], time.time())
            self._send(200, render_page(db_path, pairs, done, pair, data_root))

        def do_POST(self):
            if self.path != "/label":
                return self._send(404, "Không có trang này")
            length = min(int(self.headers.get("Content-Length") or 0), 4096)
            form = parse_qs(self.rfile.read(length).decode("utf-8", "replace"))
            pair_id, label = (form.get("pair_id") or [""])[0], (form.get("label") or [""])[0]
            pairs, _ = load_state(pairs_path, labels_path)
            pair = next((p for p in pairs if p["pair_id"] == pair_id), None)
            if pair is None or label not in LABELS:
                return self._send(400, "Cặp hoặc nhãn không hợp lệ")
            append_label(labels_path, pair, label, shown.pop(pair_id, None))
            self._send(303, "", extra={"Location": "/"})

    return Handler


def serve(db_path, pairs_path=DEFAULT_PAIRS, labels_path=DEFAULT_LABELS, port=8765, data_root=None):
    server = HTTPServer(("127.0.0.1", port), make_handler(db_path, pairs_path, labels_path, data_root))
    print(f"Mở http://127.0.0.1:{port}/  (Ctrl+C để dừng)")
    server.serve_forever()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=None)
    ap.add_argument("--pairs", default=DEFAULT_PAIRS)
    ap.add_argument("--labels", default=DEFAULT_LABELS)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--data-root", default=None, help="folder with images/ (default D:\\TrueNest\\kho_label_data)")
    args = ap.parse_args(argv)
    db = args.db
    if not db:
        sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
        from core import config
        db = config.DB_PATH
    serve(db, args.pairs, args.labels, args.port, args.data_root)


if __name__ == "__main__":
    main()
