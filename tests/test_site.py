"""Run: python3 -m unittest discover -s tests -v

APP_REPO env var (default ~/git/feelings-friend) is where the .md files live.
"""
import html
import os
import re
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
APP = Path(os.environ.get("APP_REPO", "~/git/feelings-friend")).expanduser()
CONTENT = APP / "assets" / "content"


def text_of(fname):
    raw = (SITE / fname).read_text(encoding="utf-8")
    raw = re.sub(r"<[^>]+>", "", raw)
    return " ".join(html.unescape(raw).split())


def md_edges(name):
    lines = [l.strip() for l in (CONTENT / name).read_text(encoding="utf-8").splitlines() if l.strip()]
    strip = lambda l: re.sub(r"^(#+|-)\s+", "", l)
    return strip(lines[0]), strip(lines[-1])


class SiteTests(unittest.TestCase):
    def test_policy_and_terms_contain_first_and_last_line(self):
        for md, page in (("privacy_policy.md", "privacy.html"), ("terms_of_use.md", "terms.html")):
            first, last = md_edges(md)
            t = text_of(page)
            self.assertIn(first, t, page)
            if page == "privacy.html":
                self.assertIn(last, t, page)
            else:  # the terms end with the credits; their md last line must still be present
                self.assertIn(last, t, page)

    def test_every_md_line_is_present(self):
        for md, page in (("privacy_policy.md", "privacy.html"), ("terms_of_use.md", "terms.html"),
                         ("about.md", "index.html")):
            t = text_of(page)
            for l in (CONTENT / md).read_text(encoding="utf-8").splitlines():
                l = re.sub(r"^(#+|-)\s+", "", l.strip())
                if l:
                    self.assertIn(l, t, f"{page}: missing {l[:50]!r}")

    def test_terms_credits(self):
        t = text_of("terms.html")
        for needle in ("Credits and licences", "Kevin MacLeod", "Chatterbox", "Quicksand"):
            self.assertIn(needle, t)
        self.assertGreater(t.rfind("Credits and licences"), t.find("Questions about these terms"))
        self.assertGreater(t.find("Kevin MacLeod"), t.rfind("Credits and licences"))

    def test_no_forbidden_strings(self):
        for p in ("index.html", "privacy.html", "terms.html", "support.html"):
            raw = (SITE / p).read_text(encoding="utf-8")
            body = re.sub(r"<[^>]+>", "", raw)
            for bad in ("DRAFT", "[", "RevenueCat"):
                self.assertNotIn(bad, body, f"{p} contains {bad!r}")
                self.assertNotIn(bad, raw, f"{p} source contains {bad!r}")

    def test_support_and_footer(self):
        for p in ("index.html", "privacy.html", "terms.html", "support.html"):
            raw = (SITE / p).read_text(encoding="utf-8")
            self.assertIn('lang="en"', raw)
            self.assertIn("<title>", raw)
            self.assertIn('name="description"', raw)
            self.assertIn("December 4, 2026", raw)
            self.assertIn("mailto:feelingsfriend.support@gmail.com", raw)
            self.assertIn("This website uses no cookies, no analytics and no tracking.", raw)
            self.assertNotIn("<script", raw)
        s = text_of("support.html")
        for needle in ("5 seconds", "Subscriptions", "Restore purchase", "Start over", "Only on your phone"):
            self.assertIn(needle, s)

    def test_links_relative_and_resolve(self):
        for p in ("index.html", "privacy.html", "terms.html", "support.html"):
            raw = (SITE / p).read_text(encoding="utf-8")
            for attr, url in re.findall(r'(href|src)="([^"]*)"', raw):
                if url.startswith("mailto:"):
                    continue
                self.assertNotRegex(url, r"^(https?:)?//", f"{p}: external {url}")
                self.assertTrue((SITE / url).exists(), f"{p}: broken {url}")
        # no external URLs in markup at all
        for p in ("index.html", "privacy.html", "terms.html", "support.html", "style.css"):
            raw = (SITE / p).read_text(encoding="utf-8")
            marked = re.findall(r'(?:href|src)="(https?:[^"]*)"|url\((https?:[^)]*)\)', raw)
            self.assertEqual(marked, [], p)


if __name__ == "__main__":
    unittest.main()
