"""Kiểm tra tĩnh cho gallery chi tiết căn và fullscreen Telegram."""
import unittest
from pathlib import Path

from test_listing_detail_layout import node_detail
import json
import subprocess


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"


def source(name):
    return (V2 / name).read_text(encoding="utf-8")


def node_card(row):
    script = r'''
const fs=require('fs'), vm=require('vm'); global.window={};
vm.runInThisContext(fs.readFileSync(process.argv[1], 'utf8'));
console.log(window.TrueNestUI.listingCard(JSON.parse(process.argv[2])));
'''
    return subprocess.run(["node", "-e", script, str(V2 / "ui2.js"), json.dumps(row)],
                          check=True, capture_output=True, text=True, encoding="utf-8").stdout


class TestMiniappGallery(unittest.TestCase):
    def assert_red_when_removed(self, text, needle):
        """Mutation trong bộ nhớ: quy tắc phải đỏ khi mảnh bắt buộc bị bỏ."""
        self.assertIn(needle, text)
        with self.assertRaises(AssertionError):
            self.assertIn(needle, text.replace(needle, ""))

    def test_detail_gallery_renders_all_urls_with_live_counter(self):
        urls = ["https://img.example/a.jpg", "https://img.example/b.jpg", "https://img.example/c.jpg"]
        photos = [{"id": "p" + str(i), "web_url": url}
                  for i, url in enumerate(urls)]
        detail = node_detail({"id": "tg:gallery", "photos": photos,
                              "description": "Mô tả", "quality_rows": [{"field": "description", "label": "Mô tả chi tiết", "earned": 2, "max": 2, "ok": True, "reason": ""}],
                              "quality_score": 0, "status": "submitted"})["detail"]
        for url in urls:
            self.assertIn('src="' + url + '"', detail)
        self.assertIn('class="tn-gallery__count" aria-live="polite">1/3</span>', detail)
        with self.assertRaises(AssertionError):
            self.assertIn('src="' + urls[-1] + '"', detail.replace('src="' + urls[-1] + '"', ''))
        ui = source("ui2.js")
        page = source("pages-listings.js")
        self.assert_red_when_removed(ui, "function listingGallery(")
        self.assert_red_when_removed(ui, "(l.photos || []).map")
        self.assert_red_when_removed(ui, "photos.map(function (url, i)")
        self.assert_red_when_removed(ui, "tn-gallery__count")
        self.assertIn("bindGalleryCounters(body)", page)
        self.assertIn("count.textContent", page)
        # Card thật chỉ in ảnh đầu, còn gallery chi tiết in đủ mọi URL.
        card = node_card({"id": "tg:card-gallery", "status": "submitted",
                          "photos": photos, "photo_count": 3})
        self.assertIn('src="' + urls[0] + '"', card)
        self.assertNotIn('src="' + urls[1] + '"', card)
        with self.assertRaises(AssertionError):
            self.assertIn('src="' + urls[1] + '"', card)

    def test_snap_css_and_fullscreen_viewer_lock_swipe_and_backbutton(self):
        css = source("app2.css")
        page = source("pages-listings.js")
        self.assert_red_when_removed(css, "scroll-snap-type: x mandatory")
        self.assert_red_when_removed(css, "scroll-snap-align: start")
        self.assert_red_when_removed(page, "PF.lockSwipe(true)")
        self.assert_red_when_removed(page, "PF.lockSwipe(false)")
        self.assert_red_when_removed(page, "PF.setBack(closeViewer)")
        self.assertIn("viewer.addEventListener('click'", page)

    def test_viewer_images_contain_while_detail_gallery_stays_cover(self):
        css = source("app2.css")
        self.assertIn(".tn-gallery__track img { position: relative; inset: auto; flex: 0 0 100%; width: 100%; height: 100%; object-fit: cover; scroll-snap-align: start; scroll-snap-stop: always; }", css)
        self.assert_red_when_removed(css, ".tn-viewer__gallery .tn-gallery__track img { object-fit: contain; object-position: center; }")

    def test_fullscreen_version_guard_events_and_safe_area_updates(self):
        platform = source("platform.js")
        self.assert_red_when_removed(platform, "if (since('8.0')) safe(function () { t.requestFullscreen(); });")
        self.assert_red_when_removed(platform, "else safe(function () { t.expand(); });")
        self.assertLess(platform.index("if (since('8.0'))"), platform.index("t.requestFullscreen()"))
        for event in ("fullscreenChanged", "safeAreaChanged", "contentSafeAreaChanged"):
            self.assert_red_when_removed(platform, event)
        self.assert_red_when_removed(platform, "fullscreenFailed")
        self.assert_red_when_removed(platform, "t.safeAreaInset")
        self.assert_red_when_removed(platform, "t.contentSafeAreaInset")
        self.assertIn("padding: var(--safe-top)", source("app2.css"))

    def test_sua_link_is_before_bai_dang_without_duplicate_row(self):
        detail = node_detail({"id": "tg:gallery", "description": "Mô tả",
                              "quality_rows": [{"field": "description", "label": "Mô tả chi tiết", "earned": 2, "max": 2, "ok": True, "reason": ""}],
                              "quality_score": 0, "status": "submitted"})["detail"]
        edit_href = 'data-go="/listings/tg%3Agallery/edit"'
        post_href = 'data-go="/listings/tg%3Agallery/post"'
        self.assertIn(edit_href, detail)
        self.assertIn(post_href, detail)
        self.assertLess(detail.index(edit_href), detail.index(post_href))
        self.assertEqual(detail.count(edit_href), 1)
        with self.assertRaises(AssertionError):
            self.assertEqual((detail + edit_href).count(edit_href), 1)


if __name__ == "__main__":
    unittest.main()
