"""End-to-end checks for the PEACOCK-authored static website export."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import shutil
import tempfile
import unittest

from tests.integration.test_cli import run_cli
from tests.support import REPO_ROOT


ROUTES = {
    "index.html",
    "language.html",
    "compiler.html",
    "ai-engine.html",
    "frontend-studio.html",
    "docs.html",
    "examples.html",
    "playground.html",
    "research.html",
    "roadmap.html",
    "security.html",
    "download.html",
    "community.html",
}


class PageAudit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.ids: set[str] = set()
        self.title_parts: list[str] = []
        self.title_count = 0
        self.h1_count = 0
        self.main_ids: list[str] = []
        self.nav_labels: list[str] = []
        self.current_routes = 0
        self.nav_link_count = 0
        self.script_count = 0
        self.images_have_alt = True
        self.code_parts: list[str] = []
        self._in_title = False
        self._in_code = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
            if "nav-link" in attrs.get("class", "").split():
                self.nav_link_count += 1
                if attrs.get("aria-current") == "page":
                    self.current_routes += 1
        if tag == "title":
            self.title_count += 1
            self._in_title = True
        if tag == "h1":
            self.h1_count += 1
        if tag == "main":
            self.main_ids.append(attrs.get("id", ""))
        if tag == "nav":
            self.nav_labels.append(attrs.get("aria-label", ""))
        if tag == "script":
            self.script_count += 1
        if tag == "img" and "alt" not in attrs:
            self.images_have_alt = False
        if tag == "code":
            self._in_code += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "code" and self._in_code:
            self._in_code -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title_parts.append(data)
        if self._in_code:
            self.code_parts.append(data)


class PeacockWebsiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._temp = tempfile.TemporaryDirectory(prefix=".website-test-", dir=REPO_ROOT)
        relative_temp = Path(cls._temp.name).relative_to(REPO_ROOT)
        cls.output_dir = REPO_ROOT / relative_temp / "site"
        result = run_cli(
            "run",
            "website/site.सूत्र",
            "--grant",
            "सञ्चय",
            "--root",
            str(REPO_ROOT),
            "--max-steps",
            "10000000",
            "--",
            str(relative_temp / "site"),
            timeout=180,
        )
        if result.returncode != 0:
            cls._temp.cleanup()
            raise AssertionError(f"PEACOCK website build failed:\n{result.stderr}\n{result.stdout}")
        cls.build_output = result.stdout
        # Plan F: the playground runner is a separate document with a binary
        # WebAssembly package; site.सूत्र writes text only, so the export copies
        # the runner as a documented build step (see website/README.md).
        runner_src = REPO_ROOT / "docs" / "playground"
        runner_dst = cls.output_dir / "playground"
        runner_dst.mkdir(parents=True, exist_ok=True)
        shutil.copy(runner_src / "index.html", runner_dst / "index.html")
        shutil.copy(runner_src / "peacock-pkg.zip", runner_dst / "peacock-pkg.zip")

    @classmethod
    def tearDownClass(cls):
        cls._temp.cleanup()

    def test_site_source_is_genuine_sutra_and_builds_thirteen_routes(self):
        source = (REPO_ROOT / "website/site.सूत्र").read_text(encoding="utf-8")
        self.assertIn("कार्य प्रस्तुति_पृष्ठ(", source)
        self.assertIn("कार्य जालस्थल_पृष्ठानि(", source)
        self.assertIn("कार्य शैलीक(", source)
        self.assertIn("प्रस्तोता_स्व_परीक्षण();", source)
        pages = {path.name for path in self.output_dir.glob("*.html")}
        self.assertEqual(pages, ROUTES)
        self.assertTrue((self.output_dir / "styles.css").is_file())
        self.assertEqual(
            (self.output_dir / "assets/peacock.svg").read_bytes(),
            (REPO_ROOT / "assets/peacock.svg").read_bytes(),
        )
        self.assertIn("Built 13 PEACOCK-authored pages", self.build_output)
        self.assertFalse(list(self.output_dir.rglob("*.js")))

    def test_all_routes_have_accessible_navigation_and_no_broken_internal_links(self):
        for route in sorted(ROUTES):
            path = self.output_dir / route
            parser = PageAudit()
            parser.feed(path.read_text(encoding="utf-8"))
            with self.subTest(route=route):
                self.assertEqual(parser.title_count, 1)
                self.assertTrue("".join(parser.title_parts).strip())
                self.assertEqual(parser.h1_count, 1)
                self.assertEqual(parser.main_ids, ["main"])
                self.assertEqual(parser.nav_labels, ["Primary"])
                self.assertEqual(parser.current_routes, 1)
                self.assertEqual(parser.nav_link_count, 13)
                self.assertEqual(parser.script_count, 0)
                self.assertTrue(parser.images_have_alt)
                html = path.read_text(encoding="utf-8")
                self.assertIn('src="assets/peacock.svg"', html)
                self.assertIn('rel="icon" type="image/svg+xml" href="assets/peacock.svg"', html)
                for href in parser.links:
                    if href.startswith(("https://", "http://", "mailto:")):
                        continue
                    route_part, separator, fragment = href.partition("#")
                    if route_part:
                        target = self.output_dir / route_part
                        self.assertTrue(target.is_file(), f"{route}: broken link {href}")
                    else:
                        target = path
                    if separator and fragment:
                        target_parser = PageAudit()
                        target_parser.feed(target.read_text(encoding="utf-8"))
                        self.assertIn(fragment, target_parser.ids, f"{route}: broken fragment {href}")

    def test_real_sutra_examples_are_embedded_as_selectable_text(self):
        source = (REPO_ROOT / "examples/hello.सूत्र").read_text(encoding="utf-8")
        parser = PageAudit()
        parser.feed((self.output_dir / "language.html").read_text(encoding="utf-8"))
        rendered_code = "".join(parser.code_parts)
        self.assertIn("मुद्रय(\"Hello from PEACOCK\")", rendered_code)
        self.assertIn("कार्य मुख्य()", rendered_code)
        self.assertIn("Selectable source", (self.output_dir / "language.html").read_text())
        self.assertIn("Hello from PEACOCK", source)

    def test_responsive_accessible_css_includes_reduced_motion_and_focus_states(self):
        css = (self.output_dir / "styles.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 1050px)", css)
        self.assertIn("@media (max-width: 680px)", css)
        self.assertIn("prefers-reduced-motion: reduce", css)
        self.assertIn(":focus-visible", css)
        self.assertIn("scrollbar-width: thin", css)

    def test_light_coral_brand_is_used_in_site_and_exported_playground(self):
        css = (self.output_dir / "styles.css").read_text(encoding="utf-8")
        for token in ("color-scheme: light", "#ff485a", "#fff5f6", "#48202a", "#b42340"):
            self.assertIn(token, css)
        self.assertNotIn("color-scheme: dark", css)
        playground = (self.output_dir / "playground/index.html").read_text(encoding="utf-8")
        self.assertIn('src="../assets/peacock.svg"', playground)
        self.assertIn('href="../assets/peacock.svg"', playground)
        self.assertTrue((self.output_dir / "playground/../assets/peacock.svg").is_file())


if __name__ == "__main__":
    unittest.main()
