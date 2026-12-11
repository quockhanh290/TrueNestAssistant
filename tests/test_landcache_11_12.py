"""LANDCACHE 11/12: HTML build ra chi tham chieu tai nguyen css/js/json co ?v=<sha256 8 ky tu>,
v doi khi noi dung doi (trinh duyet giu site.css cu khong the ghep voi HTML moi)."""
import hashlib
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "landing"))
import build  # noqa: E402

REF = re.compile(r'(?:href|src)="([^"#]+\.(?:css|js|json|mjs))([^"]*)"')


def test_every_linked_asset_is_versioned_by_content(tmp_path):
    out = tmp_path / "o"
    build.build(out)
    seen = 0
    for name in build.PAGES:
        html = (out / name).read_text(encoding="utf-8")
        for path, rest in REF.findall(html):
            seen += 1
            want = hashlib.sha256((out / path).read_bytes()).hexdigest()[:8]
            assert rest == "?v=" + want, (name, path, rest)
    assert seen >= len(build.PAGES)          # at least site.css on every page


def test_version_changes_when_content_changes(tmp_path):
    (tmp_path / "site.css").write_text("a{}", encoding="utf-8")
    h = '<link rel="stylesheet" href="site.css">'
    v1 = build.version_assets(h, tmp_path)
    (tmp_path / "site.css").write_text("a{color:red}", encoding="utf-8")
    v2 = build.version_assets(h, tmp_path)
    assert v1 != v2 and re.search(r'site\.css\?v=[0-9a-f]{8}"', v1)


def _js():
    return (pathlib.Path(build.__file__).parent / "src" / "js" / "home-4.js").read_text(encoding="utf-8")


def test_mkscroll_images_not_lazy_when_active_scheme():
    js = _js()
    seg = js[js.index("['mk-full', 'mk-full-en']"):js.index("function thumbs(s)")]
    assert "fetchpriority=\"high\"" in seg            # the image of the scheme in use loads at once
    assert "shot2" not in seg.split("function mkAuto")[0]   # no shot2() (always loading="lazy") for the scroll frame


def test_mkauto_waits_for_image_load():
    js = _js()
    seg = js[js.index("function mkAuto"):js.index("function thumbs(s)")]
    assert "naturalHeight > 0" in seg and "complete" in seg      # starts only when the shown image is loaded
    assert "addEventListener('load'" in seg                      # restarts the clock when an image arrives late
