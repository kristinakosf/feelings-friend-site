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

UPDATED = re.search(r"^Last updated:\s*(.+)$", (CONTENT / "privacy_policy.md").read_text(encoding="utf-8"), re.M).group(1).strip()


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
        for md, page in (("privacy_policy.md", "privacy.html"), ("terms_of_use.md", "terms.html")):
            t = text_of(page)
            for l in (CONTENT / md).read_text(encoding="utf-8").splitlines():
                l = re.sub(r"^(#+|-)\s+", "", l.strip())
                if l:
                    self.assertIn(l, t, f"{page}: missing {l[:50]!r}")

    def test_home_page_text(self):
        raw = (SITE / "index.html").read_text(encoding="utf-8")
        t = text_of("index.html")
        self.assertIn("<h1>Help your child find their feeling</h1>", raw)
        self.assertIn("<title>Feelings Friend: help your child find their feeling</title>", raw)
        self.assertIn('<meta name="description" content="Feelings Friend is a gentle play app that helps '
                      'children aged 3 to 6 find the feeling that fits them, with Luna the lamb. '
                      'No ads, no account, no tracking.">', raw)
        for step in ("Your child picks the little Luna that feels like them. No reading needed.",
                     "Luna listens and lets them know every feeling is welcome.",
                     "Together they do a short, calming exercise, like slow breaths, a dance or a rainbow in the rain."):
            self.assertIn(f"<li>{step}</li>", raw)
        self.assertEqual(raw.count("<ol>"), 1)
        for h in ("How it works", "For parents", "Private by design", "Free to try"):
            self.assertIn(f"<h2>{h}</h2>", raw)
        self.assertNotIn("Made by", t)
        self.assertNotIn("underline", raw.lower())
        self.assertNotIn("a little friend who wants", raw)
        self.assertNotIn("Terms of Use</a> <a", raw)  # no Terms button
        self.assertNotIn("App Store", raw)

    def test_terms_credits(self):
        t = text_of("terms.html")
        for needle in ("Credits and licences", "Kevin MacLeod", "Chatterbox", "Quicksand"):
            self.assertIn(needle, t)
        self.assertGreater(t.rfind("Credits and licences"), t.find("Questions about these terms"))
        self.assertGreater(t.find("Kevin MacLeod"), t.rfind("Credits and licences"))

    def test_credit_links_and_new_sections(self):
        raw = (SITE / "terms.html").read_text(encoding="utf-8")
        self.assertIn('href="http://creativecommons.org/licenses/by/4.0/"', raw)
        self.assertIn("incompetech.com", raw)
        self.assertGreaterEqual(raw.count("Kevin MacLeod"), 10)
        self.assertIn("Kristina Kovalchuk", text_of("privacy.html"))
        self.assertIn("If you write to us", text_of("privacy.html"))
        self.assertIn(UPDATED, text_of("terms.html"))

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
            self.assertIn(UPDATED, raw)
            self.assertIn("mailto:feelingsfriend.support@gmail.com", raw)
            self.assertIn("This website uses no cookies, no analytics and no tracking.", raw)
            self.assertNotIn("<script", raw)
        s = text_of("support.html")
        for needle in ("5 seconds", "Subscriptions", "Restore purchase", "Start over", "Only on your phone"):
            self.assertIn(needle, s)

    def test_no_underlines_and_contact_plain(self):
        css = (SITE / "style.css").read_text(encoding="utf-8")
        self.assertNotIn("underline", css.lower())
        for p in ("index.html", "privacy.html", "terms.html", "support.html"):
            raw = (SITE / p).read_text(encoding="utf-8")
            self.assertNotRegex(raw.lower(), r"underline|<u>")
            self.assertNotRegex(raw, r"<a [^>]*>[^<]*Contact:")
            self.assertIn('Contact: <a href="mailto:feelingsfriend.support@gmail.com">feelingsfriend.support@gmail.com</a>', raw)

    def test_link_contrast(self):
        def lum(c):
            f = lambda v: v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
            r, g, b = (f(x / 255) for x in c)
            return .2126 * r + .7152 * g + .0722 * b
        def ratio(a, b):
            hi, lo = sorted((lum(a), lum(b)), reverse=True)
            return (hi + .05) / (lo + .05)
        css = (SITE / "style.css").read_text(encoding="utf-8")
        link = tuple(int(x) for x in re.search(r"--link:\s*rgb\((\d+),\s*(\d+),\s*(\d+)\)", css).groups())
        bg = tuple(int(x) for x in re.search(r"--bg:\s*rgb\((\d+),\s*(\d+),\s*(\d+)\)", css).groups())
        self.assertGreaterEqual(ratio(link, (255, 255, 255)), 4.5)
        self.assertGreaterEqual(ratio(link, bg), 4.5)

    def test_links_relative_and_resolve(self):
        for p in ("index.html", "privacy.html", "terms.html", "support.html"):
            raw = (SITE / p).read_text(encoding="utf-8")
            for attr, url in re.findall(r'(href|src)="([^"]*)"', raw):
                if url.startswith("mailto:"):
                    continue
                if p == "terms.html" and url.startswith("http"):
                    continue  # licence/source links in the credits
                self.assertNotRegex(url, r"^(https?:)?//", f"{p}: external {url}")
                self.assertTrue((SITE / url).exists(), f"{p}: broken {url}")
        # no external URLs in markup at all
        for p in ("index.html", "privacy.html", "terms.html", "support.html", "style.css"):
            raw = (SITE / p).read_text(encoding="utf-8")
            if p == "terms.html":
                continue  # credits link to licences and sources
            marked = re.findall(r'(?:href|src)="(https?:[^"]*)"|url\((https?:[^)]*)\)', raw)
            self.assertEqual(marked, [], p)


if __name__ == "__main__":
    unittest.main()
