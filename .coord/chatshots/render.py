"""Biến JSON hội thoại thành HTML chat kiểu Telegram, chụp PNG 390px, ghi index.html."""
import html, json, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT = Path(__file__).resolve().parent
(OUT / "img").mkdir(exist_ok=True)

CSS = """
:root{color-scheme:light}
*{box-sizing:border-box}
body{margin:0;width:390px;background:#c9d9e6;font:15px/1.38 "Be Vietnam Pro","Segoe UI","Segoe UI Emoji",Arial,sans-serif;color:#111}
.head{background:#517da2;color:#fff;padding:10px 14px;font-weight:600}
.head small{display:block;font-weight:400;opacity:.8;font-size:12px}
.chat{padding:10px 8px 14px}
.row{display:flex;flex-direction:column;margin:6px 0}
.row.me{align-items:flex-end}.row.bot{align-items:flex-start}
.b{max-width:84%;padding:7px 10px 6px;border-radius:14px;white-space:pre-wrap;word-wrap:break-word;overflow-wrap:anywhere;box-shadow:0 1px 1px rgba(0,0,0,.12)}
.me .b{background:#e1ffc7;border-bottom-right-radius:4px}
.bot .b{background:#fff;border-bottom-left-radius:4px}
.tag{font-size:11px;color:#6b7c8a;margin:0 4px 2px}
.fwd{font-size:12.5px;color:#3a7ab8;border-left:3px solid #3a7ab8;padding-left:6px;margin-bottom:4px;white-space:normal}
.img{background:#9aa5ae;color:#fff;border-radius:8px;height:110px;display:flex;align-items:center;justify-content:center;font-weight:600;margin-bottom:5px;white-space:normal;min-width:200px}
.kb{display:flex;flex-direction:column;gap:3px;margin-top:3px;width:84%}
.kr{display:flex;gap:3px}
.kb span{flex:1;background:rgba(60,90,120,.55);color:#fff;text-align:center;border-radius:8px;padding:6px 4px;font-size:13.5px;min-width:0;overflow-wrap:anywhere}
.me.row .kb{display:none}
.tap{align-self:center;background:rgba(40,60,80,.55);color:#fff;font-size:12.5px;padding:3px 10px;border-radius:12px;margin:5px 0;max-width:92%;text-align:center}
.note{align-self:center;background:rgba(255,255,255,.7);color:#334;font-size:12.5px;font-style:italic;padding:4px 10px;border-radius:10px;margin:8px 0;max-width:92%;text-align:center}
.alert{align-self:center;background:#fff3c4;font-size:12.5px;padding:4px 10px;border-radius:10px;margin:5px 0}
"""
ALLOWED = r"(b|i|u|s|code|pre|a|strong|em)"

def fmt(text):
    t = re.sub(r"<(?!/?" + ALLOWED + r"[\s>])", "&lt;", text)
    t = re.sub(r"<a [^>]*>", "<u>", t); t = t.replace("</a>", "</u>")
    t = re.sub(r"&(?!(lt|gt|amp|quot|#\d+);)", "&amp;", t)
    return t

def build(d):
    parts = []
    for e in d["events"]:
        w = e["d"]
        if w == "note":
            parts.append(f'<div class="row" data-ev><div class="note">{html.escape(e["text"])}</div></div>'); continue
        if w == "me" and e["kind"] == "tap":
            parts.append(f'<div class="row" data-ev><div class="tap">Môi giới bấm nút: {html.escape(e["text"])}</div></div>'); continue
        if e.get("kind") == "alert":
            parts.append(f'<div class="row" data-ev><div class="alert">(thông báo nhỏ) {fmt(e["text"])}</div></div>'); continue
        inner = ""
        if e.get("fwd"):
            inner += f'<div class="fwd">Chuyển tiếp từ<br><b>{html.escape(e["fwd"])}</b></div>'
        if e.get("kind") == "photo":
            n = e.get("count", 1)
            inner += f'<div class="img">ảnh{" x " + str(n) if n > 1 else ""}</div>'
        inner += fmt(e["text"]) if e["text"] else ""
        tag = ""
        if e["d"] == "bot":
            tag = '<div class="tag">Bot Linh' + (" (sửa tin)" if e["kind"] == "edit" else "") + "</div>"
        else:
            tag = '<div class="tag">Môi giới</div>'
        kb = ""
        if e.get("rows"):
            kb = '<div class="kb">' + "".join('<div class="kr">' + "".join(f"<span>{html.escape(b)}</span>" for b in row) + "</div>" for row in e["rows"]) + "</div>"
        parts.append(f'<div class="row {w}" data-ev>{tag}<div class="b">{inner}</div>{kb}</div>')
    return (f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><div class="head">Bot Linh (môi giới)<small>{html.escape(d["title"])}</small></div>'
            f'<div class="chat">{"".join(parts)}</div>')

def main():
    cases = sorted(OUT.glob("c[0-9][0-9].json"))
    table = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        for f in cases:
            d = json.loads(f.read_text(encoding="utf-8"))
            h = build(d)
            hp = OUT / "img" / f"{d['id']}.html"
            hp.write_text(h, encoding="utf-8")
            pg = br.new_page(viewport={"width": 390, "height": 800}, device_scale_factor=2)
            pg.goto(hp.as_uri()); pg.wait_for_timeout(150)
            n_dom = pg.evaluate("document.querySelectorAll('[data-ev]').length")
            n_json = len(d["events"])
            assert n_dom == n_json, (d["id"], n_dom, n_json)
            pg.screenshot(path=str(OUT / "img" / f"{d['id']}.png"), full_page=True)
            pg.close()
            hp.unlink()
            me = sum(1 for e in d["events"] if e["d"] == "me"); bot = sum(1 for e in d["events"] if e["d"] == "bot")
            table.append((d, n_json, me, bot))
            print(d["id"], d["status"], "tin", n_json, "vào", me, "bot", bot, "dom", n_dom)
        br.close()
    items = "".join(
        f'<section><h2>{html.escape(d["id"])} - {html.escape(d["title"])}</h2><p>{html.escape(d["desc"])} ({n} mục: {me} vào, {bot} bot)'
        + (f' <b style="color:#b00">LỖI DỰNG: {html.escape(d["error"][-200:])}</b>' if d["status"] != "ok" else "")
        + f'</p><a href="img/{d["id"]}.png"><img src="img/{d["id"]}.png" width="390"></a></section>' for d, n, me, bot in table)
    (OUT / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Hội thoại bot môi giới</title>'
        '<style>body{font-family:Segoe UI,Arial,sans-serif;margin:16px;background:#f4f6f8}section{display:inline-block;vertical-align:top;margin:0 16px 24px 0;width:390px}h2{font-size:16px}p{font-size:13px;color:#333}img{border:1px solid #bbb}</style>'
        f'<h1>Hội thoại bot môi giới theo trường hợp</h1><p>Hội thoại thật từ bot (DB tạm, bộ e2e), dựng lại như khung chat Telegram.</p>{items}', encoding="utf-8")
if __name__ == "__main__":
    main()
