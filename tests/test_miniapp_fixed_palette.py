"""Gates for the fixed BotFather-like Mini App palette (18/10/2026)."""
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
V2 = ROOT / "webapp" / "static" / "v2"


def _src(name):
    return (V2 / name).read_text(encoding="utf-8")


def _scheme_declarations(source, scheme):
    if scheme == "dark":
        match = re.search(r":root \{\n  color-scheme: dark;(?P<body>.*?)\n\}", source, re.S)
    else:
        match = re.search(r':root\[data-scheme="light"\] \{\n  color-scheme:light;(?P<body>.*?)\n\}', source, re.S)
    if not match:
        raise AssertionError(f"missing {scheme} palette block")
    return dict(re.findall(r"(--[\w-]+):([^;]+);", match.group("body")))


class TestFixedPalette(unittest.TestCase):
    def test_semantic_tokens_are_fixed_and_measured(self):
        source = _src("tokens.css")
        self.assertNotIn("var(--tg-theme-", source)
        expected = {
            "dark": {
                "--c-bg": "#1a2026", "--c-surface": "#202931", "--c-surface-quiet": "#1a2026",
                "--c-header-bg": "#1a2026", "--c-border": "#191f24", "--c-section-title": "#ffffff",
                "--c-text": "#ffffff", "--c-text-3": "#9fadbc", "--c-muted": "#9fadbc",
                "--c-chevron": "#5a6874", "--c-accent": "#4cb3ff", "--c-accent-text": "#4cb3ff",
                "--c-primary": "#248bda", "--c-on-primary": "#ffffff", "--c-bad": "#e3695d",
                "--c-field": "#2b3642",
            },
            "light": {
                "--c-bg": "#edf1f5", "--c-surface": "#ffffff", "--c-surface-quiet": "#edf1f5",
                "--c-header-bg": "#edf1f5", "--c-border": "#e2e8ee", "--c-section-title": "#121c26",
                "--c-text": "#121c26", "--c-text-3": "#5c6b7a", "--c-muted": "#5c6b7a",
                "--c-chevron": "#7d8b99", "--c-accent": "#1c74bb", "--c-accent-text": "#1c74bb",
                "--c-primary": "#1d78c2", "--c-on-primary": "#ffffff", "--c-bad": "#c8382c",
                "--c-field": "#e8edf2",
            },
        }
        for scheme, values in expected.items():
            actual = _scheme_declarations(source, scheme)
            for name, value in values.items():
                self.assertEqual(actual.get(name), value, f"{scheme} {name}")

    def test_platform_passes_computed_page_token_not_telegram_theme_keys(self):
        source = _src("platform.js")
        self.assertIn("getComputedStyle(el).getPropertyValue('--c-bg').trim()", source)
        for method in ("setHeaderColor", "setBackgroundColor", "setBottomBarColor"):
            self.assertRegex(source, rf"{method}\(bg\)")
            self.assertNotRegex(source, rf"{method}\(\s*['\"](?:secondary_bg_color|bg_color)['\"]")

    def test_only_tokens_css_contains_hex_and_new_roles_are_used(self):
        for path in V2.iterdir():
            if path.suffix in {".js", ".css"} and path.name != "tokens.css":
                self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", path.read_text(encoding="utf-8")), path.name)
        css = _src("app2.css")
        self.assertIn("background: var(--c-field)", css)
        self.assertIn(".tn-row__chev { color: var(--c-chevron);", css)


if __name__ == "__main__":
    unittest.main()
