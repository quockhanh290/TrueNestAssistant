"""LF0d: build the label page as a claude.ai Artifact (private) from pairs.jsonl.

Usage:  python tools/kho_label/build_artifact.py --out OUTDIR [--pairs PATH] [--data-root DIR]
Writes OUTDIR/index.html (page + embedded pair data) and OUTDIR/img/<safe_uid>/c.jpg: the first photo (720 px wide)
with a contact sheet of the next photos under it (3 columns, 240x180 cells), one file per card.
Nha Tot photos come from the local copies (image_store); Facebook photos are downloaded once into
<data-root>/fb_images/ (GET works, HEAD answers 403) and resized. Nothing here talks to a database.
Phones are masked in all text (the old page showed the seller id; this one never shows it).
"""
import argparse
import io
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
from tools.kho_label import image_store  # noqa: E402

from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HERO_W, CELL_W, CELL_H, COLS, MAX_SHEET = 720, 240, 180, 3, 6
PHONE = re.compile(r"(?<![\d.,])(?:\+?84|0)[\s.\-]?\d(?:[\s.\-]?\d){7,9}(?![\d.,])")


def mask_phone(text):
    return PHONE.sub("•••", text or "")


def read_pairs(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def photo_bytes(card, index, root):
    """Bytes of photo `index` of a card (local copy for Nha Tot, cached download for Facebook) or None."""
    uid = card["id"]
    if card.get("source") == "nhatot":
        path = image_store.local_file(uid, index, root)
        if path:
            with open(path, "rb") as fh:
                return fh.read()
        return None
    folder = os.path.join(root or image_store.DATA_ROOT, "fb_images", image_store.safe_uid(uid))
    cached = os.path.join(folder, f"{index}.bin")
    if os.path.isfile(cached):
        with open(cached, "rb") as fh:
            return fh.read()
    data = image_store.fetch_one(card["urls"][index])
    time.sleep(image_store.PAUSE)
    if data:
        os.makedirs(folder, exist_ok=True)
        with open(cached, "wb") as fh:
            fh.write(data)
    return data


def _open(data):
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
        return img.convert("RGB")
    except Exception:  # noqa: BLE001  (a broken photo is skipped, never fatal)
        return None


def _cover(img, w, h):
    scale = max(w / img.width, h / img.height)
    img = img.resize((max(w, round(img.width * scale)), max(h, round(img.height * scale))), Image.LANCZOS)
    left, top = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((left, top, left + w, top + h))


def build_card_images(card, out_dir, root):
    """Write c.jpg for a card. Returns {'hero': bool (any photo), 'n': photos used}."""
    imgs = []
    for i in range(min(len(card.get("urls") or []), image_store.MAX_PHOTOS)):
        data = photo_bytes(card, i, root)
        img = _open(data) if data else None
        if img is not None:
            imgs.append(img)
    folder = os.path.join(out_dir, "img", image_store.safe_uid(card["id"]))
    os.makedirs(folder, exist_ok=True)
    res = {"hero": bool(imgs), "n": len(imgs)}
    if not imgs:
        return res
    hero = imgs[0]
    hero = hero.resize((HERO_W, max(1, round(hero.height * HERO_W / hero.width))), Image.LANCZOS)
    rest = imgs[1:1 + MAX_SHEET]
    rows = (len(rest) + COLS - 1) // COLS
    sheet_h = CELL_H * rows
    out = Image.new("RGB", (CELL_W * COLS, hero.height + (4 + sheet_h if rest else 0)), (128, 128, 128))
    out.paste(hero, (0, 0))
    for k, img in enumerate(rest):
        out.paste(_cover(img, CELL_W, CELL_H), ((k % COLS) * CELL_W, hero.height + 4 + (k // COLS) * CELL_H))
    out.save(os.path.join(folder, "c.jpg"), "JPEG", quality=62, optimize=True)
    return res


def money(value):
    try:
        return f"{float(value) / 1e6:g} triệu/tháng"
    except (TypeError, ValueError):
        return "chưa có giá"


def card_view(card, res):
    """Public shape of a card in the page. No seller id, no phone."""
    facts = " · ".join(str(x) for x in (
        card.get("district") or "?", f'{card.get("bedrooms") if card.get("bedrooms") is not None else "?"} PN',
        f'{card.get("area_m2") if card.get("area_m2") is not None else "?"} m²', card.get("street") or "") if x != "")
    text = (card["title"] + " - " if card.get("title") else "") + (card.get("text") or "")
    return {"id": card["id"], "source": {"nhatot": "Nhà Tốt", "facebook": "Facebook"}.get(card.get("source"), ""),
            "price": money(card.get("price_vnd")), "facts": facts, "text": mask_phone(text)[:400],
            "link": card.get("url") if str(card.get("url") or "").startswith("https://") else "",
            "dir": image_store.safe_uid(card["id"]), "img": res["hero"]}


def build(pairs_path, out_dir, root=None):
    pairs = read_pairs(pairs_path)
    results, views = {}, []
    for pair in pairs:
        for side in ("a", "b"):
            card = pair["cards"][side]
            if card["id"] not in results:
                results[card["id"]] = build_card_images(card, out_dir, root)
    for n, pair in enumerate(pairs, 1):
        views.append({"n": n, "doc": f"p{n:03d}", "pair_id": pair["pair_id"], "a_id": pair["a"], "b_id": pair["b"],
                      "same_broker": bool(pair.get("same_broker")), "group": pair.get("group"),
                      "split": pair.get("split"), "reason": mask_phone(pair.get("reason") or ""),
                      "a": card_view(pair["cards"]["a"], results[pair["a"]]),
                      "b": card_view(pair["cards"]["b"], results[pair["b"]])})
    with open(os.path.join(HERE, "artifact_template.html"), encoding="utf-8") as fh:
        page = fh.read()
    data = json.dumps(views, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page.replace("__PAIRS__", data))
    files = sum(len(fs) for _, _, fs in os.walk(os.path.join(out_dir, "img")))
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(out_dir) for f in fs)
    return {"pairs": len(pairs), "cards": len(results), "files": files, "bytes": size,
            "no_hero": [k for k, v in results.items() if not v["hero"]]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--pairs", default=os.path.join(HERE, "pairs.jsonl"))
    ap.add_argument("--data-root", default=None)
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)
    print(json.dumps(build(args.pairs, args.out, args.data_root), ensure_ascii=False))


if __name__ == "__main__":
    main()
