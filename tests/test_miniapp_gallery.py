"""Kiểm tra tĩnh cho gallery chi tiết căn và fullscreen Telegram."""
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"


def source(name):
    return (V2 / name).read_text(encoding="utf-8")


class TestMiniappGallery(unittest.TestCase):
    def assert_red_when_removed(self, text, needle):
        """Mutation trong bộ nhớ: quy tắc phải đỏ khi mảnh bắt buộc bị bỏ."""
        self.assertIn(needle, text)
        with self.assertRaises(AssertionError):
            self.assertIn(needle, text.replace(needle, ""))

    def test_detail_gallery_renders_all_urls_with_live_counter(self):
        ui = source("ui2.js")
        page = source("pages-listings.js")
        self.assert_red_when_removed(ui, "function listingGallery(")
        self.assert_red_when_removed(ui, "(l.photo_urls || []).filter")
        self.assert_red_when_removed(ui, "photos.map(function (url, i)")
        self.assert_red_when_removed(ui, "tn-gallery__count")
        self.assertIn("UI.listingGallery(d, 'tn-hero', st)", page)
        self.assertIn("bindGalleryCounters(body)", page)
        self.assertIn("count.textContent", page)
        # Danh sách vẫn chỉ dùng ảnh đầu tiên qua component cũ.
        self.assertIn("listingPhoto(l, 'tn-ph', st)", ui)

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
        page = source("pages-listings.js")
        edit = "data-go=\"/listings/' + eid + '/edit\""
        self.assert_red_when_removed(page, edit)
        self.assertLess(page.index(edit), page.index("UI.sec('Bài đăng')"))
        self.assertNotIn("label: 'Sửa thông tin căn'", page)


if __name__ == "__main__":
    unittest.main()
