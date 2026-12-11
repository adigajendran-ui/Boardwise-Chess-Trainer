from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AssetParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.assets = []
    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if "id" in values:
            self.ids.append(values["id"])
        if tag == "script" and values.get("src"):
            self.assets.append(values["src"])
        if tag == "link" and values.get("rel") == "stylesheet" and values.get("href"):
            self.assets.append(values["href"])


def test_html_ids_are_unique_and_static_assets_exist():
    parser = AssetParser()
    parser.feed((ROOT / "static" / "index.html").read_text(encoding="utf-8"))
    assert len(parser.ids) == len(set(parser.ids))
    assert {"chessboard", "new-game", "move-list", "promotion-dialog"}.issubset(parser.ids)
    for asset in parser.assets:
        target = ROOT / asset.lstrip("/")
        assert target.is_file(), asset


def test_frontend_uses_text_nodes_not_html_injection_sinks():
    source = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert "innerHTML" not in source
    assert "insertAdjacentHTML" not in source
    assert "textContent" in source
    assert "fetch(" in source


def test_board_orientation_places_white_at_bottom_and_flips_180_degrees():
    source = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert "const ranks = state.flipped ? [...Array(8).keys()].reverse() : [...Array(8).keys()];" in source
    assert "rowIndex === (state.flipped ? 0 : 7)" in source
    assert "const files = state.flipped ? [...Array(8).keys()].reverse() : [...Array(8).keys()];" in source


def test_stylesheet_has_mobile_and_reduced_motion_rules():
    source = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
    assert "@media (max-width: 760px)" in source
    assert "@media (max-width: 480px)" in source
    assert "prefers-reduced-motion: reduce" in source
