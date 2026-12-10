"""LANDING-EN 10/12/2026: dong goi anh chup -> landing/static/img/<sha1[:12]>.webp (WebP q82 method 6, nhu build_web.py) va
(neu co ten khoa) them vao window.TN_IMG trong landing/src/js/home-1.js.
  python pack_img.py hero      -> doc kiem/hero/*.png, in ban do <ten>-<sang|toi> -> img/<hash>.webp (chen vao index.html bang tay/script khac)
  python pack_img.py dash      -> doc ui/mock-landing-2026-11-29/v8/shots_dash/dash-en(.jpg|-toi.jpg), them TN_IMG 'dash-en.jpg', 'dash-en-toi.jpg'
Khong xoa tep cu (viec don tep khong dung do buoc khac lam sau khi kiem)."""
import hashlib, io, json, sys
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMG = ROOT / "landing" / "static" / "img"
H1 = ROOT / "landing" / "src" / "js" / "home-1.js"


def webp(path):
    im = Image.open(path).convert("RGB")
    b = io.BytesIO(); im.save(b, "WEBP", quality=82, method=6)
    data = b.getvalue(); h = hashlib.sha1(data).hexdigest()[:12]
    (IMG / (h + ".webp")).write_bytes(data)
    return "img/%s.webp" % h, im.size, len(data)


def add_tn_img(pairs):
    t = open(H1, encoding="utf-8", newline="").read()
    i = t.index("{"); o, e = json.JSONDecoder().raw_decode(t[i:])
    assert json.dumps(o, ensure_ascii=False) == t[i:i + e]
    o.update(pairs)
    open(H1, "w", encoding="utf-8", newline="").write(t[:i] + json.dumps(o, ensure_ascii=False) + t[i + e:])


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "hero":
        out = {}
        for p in sorted((HERE / "kiem" / "hero").glob("*.png")):
            out[p.stem] = webp(p); print(p.stem, *out[p.stem])
        (HERE / "kiem" / "hero" / "map.json").write_text(json.dumps({k: v[0] for k, v in out.items()}, indent=1), encoding="utf-8")
    elif what == "mini":
        V8 = ROOT / "ui" / "mock-landing-2026-11-29" / "v8"
        NEED = ("mg-listings mg-listings-detail mg-clients mg-clients-detail m2-clients m2-review m2-sent m4s-list m5s-detail m5s-form m5s-done "
                "b4-detail b4-sheet b4-done m3d-pick m3d-done m5x-post m5x-board m5x-picked m5x-open").split()
        pairs, taps = {}, {}
        for n in NEED:
            for sfx in ("", "-toi"):
                f = next(V8.glob("shots_*/%s-en%s.jpg" % (n, sfx)), None)
                assert f, "thieu anh %s-en%s" % (n, sfx)
                pairs["%s-en%s.jpg" % (n, sfx)] = webp(f)[0]
        for d in V8.glob("shots_*"):
            a, b = d / "taps.json", d / "taps-en.json"
            if a.is_file() and b.is_file():
                va, vb = json.loads(a.read_text(encoding="utf-8")), json.loads(b.read_text(encoding="utf-8"))
                taps.update({k: [va[k], vb[k]] for k in vb if k in va})
        (HERE / "taps-en.json").write_text(json.dumps(taps, indent=1), encoding="utf-8")
        add_tn_img(pairs); print(len(pairs), "anh,", len(taps), "toa do cham")
    elif what == "dash":
        d = ROOT / "ui" / "mock-landing-2026-11-29" / "v8" / "shots_dash"
        pairs = {}
        for key, f in (("dash-en.jpg", "dash-en.jpg"), ("dash-en-toi.jpg", "dash-en-toi.jpg")):
            pairs[key] = webp(d / f)[0]; print(key, pairs[key])
        add_tn_img(pairs)
