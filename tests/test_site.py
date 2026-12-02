"""Check the links readers use in the generated English and Russian sites."""

from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urljoin, urlsplit

from mkdocs.config import load_config


ROOT = Path(__file__).resolve().parents[1]


class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.anchors = set()
        self.languages = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.anchors.add(attrs["id"])
        if tag in {"a", "link", "img", "script"}:
            self.urls.extend(attrs[key] for key in ("href", "src") if attrs.get(key))
        if tag == "a" and "hreflang" in attrs:
            self.languages[attrs["hreflang"]] = attrs["href"]


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.output = Path(temp.name)
        cls.site_url = load_config(str(ROOT / "mkdocs.yml")).site_url.rstrip("/") + "/"
        subprocess.run(
            [sys.executable, "-m", "mkdocs", "build", "--strict", "--site-dir", temp.name],
            cwd=ROOT, check=True,
        )
        cls.pages = {}
        for file in cls.output.rglob("*.html"):
            url = file.relative_to(cls.output).as_posix().removesuffix("index.html")
            page = PageLinks()
            page.feed(file.read_text(encoding="utf-8"))
            cls.pages[urljoin(cls.site_url, url)] = page

    def test_internal_links_and_assets(self):
        for url, page in self.pages.items():
            for href in page.urls:
                target = urlsplit(urljoin(url, href))
                if target.netloc != urlsplit(self.site_url).netloc:
                    continue
                address = target._replace(query="", fragment="").geturl()
                self.assertTrue(address.startswith(self.site_url), (url, href))
                file = self.output / unquote(address.removeprefix(self.site_url))
                if file.is_dir():
                    file = file / "index.html"
                self.assertTrue(file.is_file(), (url, href))
                if target.fragment and address in self.pages:
                    self.assertIn(unquote(target.fragment), self.pages[address].anchors, (url, href))

    def test_language_switch_preserves_page(self):
        for url, page in self.pages.items():
            relative = url.removeprefix(self.site_url)
            if relative == "404.html":
                continue
            topic = relative.removeprefix("ru/")
            for lang, path in (("en", topic), ("ru", "ru/" + topic)):
                actual = urljoin(url, page.languages[lang])
                self.assertEqual(actual, urljoin(self.site_url, path), (url, lang))
