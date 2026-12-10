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
        self.assertIn("<h1>Help your child find the right feeling</h1>", raw)
        self.assertIn("<title>Feelings Friend: help your child find the right feeling</title>", raw)
        self.assertIn('<meta name="description" content="Feelings Friend is a gentle play app that helps '
                      'children aged 3 to 6 name their feelings, with Luna the lamb. '
                      'No ads, no account, no tracking.">', raw)
        for step in ("Your child picks a feeling by tapping the Luna face that shows it. No reading needed.",
                     "Luna listens and lets your child know every feeling is welcome.",
                     "Together they do a short activity that fits the feeling, like dancing when happy, stomping it out when angry, counting sleepy stars when tired, or watching a rainbow appear when sad."):
            self.assertIn(f"<li>{step}</li>", raw)
        self.assertEqual(raw.count("<ol>"), 1)
        for h in ("How it works", "For parents", "Private by design", "Free to try"):
            self.assertIn(f"<h2>{h}</h2>", raw)
        self.assertNotIn("Made by", t)
        self.assertNotIn("underline", raw.lower())
        self.assertNotIn("a little friend who wants", raw)
        self.assertNotIn("Terms of Use</a> <a", raw)  # no Terms button
        self.assertIn("Meet Luna, a mint-green wool lamb who helps children name their feelings.</p>", raw)
        self.assertIn("<p>Parents get a private space, opened with a simple question, with a report for every "
                      "check-in, ideas for talking about it, and patterns over time.</p>", raw)

    def test_home_badge_coming_soon(self):
        raw = (SITE / "index.html").read_text(encoding="utf-8")
        after = raw.split("<h2>Free to try</h2>")[1].split("</main>")[0]
        self.assertNotRegex(after, r'<a class="button"')
        self.assertNotIn("Privacy Policy", after.replace("<!--", "\0").split("\0")[0])
        self.assertNotIn(">Support<", after)
        self.assertTrue((SITE / "app-store-badge.svg").exists())
        svg = (SITE / "app-store-badge.svg").read_text(encoding="utf-8")
        self.assertIn("Download_on_the_App_Store_Badge_US-UK_RGB_blk", svg)  # Apple's file, unaltered
        self.assertIn('src="app-store-badge.svg"', after)
        self.assertIn('class="badge soon"', after)
        self.assertIn('aria-disabled="true"', after)
        self.assertIn('aria-label="Download on the App Store, coming soon"', after)
        self.assertIn('<p class="soon-label">Coming soon</p>', after)
        self.assertNotRegex(after, r"<a [^>]*>\s*<img")  # no link around the badge yet
        self.assertIn("<!--", after)  # future link comment
        self.assertIn("APP_STORE_URL", (SITE / "tool" / "build_site.py").read_text(encoding="utf-8"))
        self.assertIn("APP_STORE_URL", (SITE / "README.md").read_text(encoding="utf-8"))
        css = (SITE / "style.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"\.badge\.soon[^}]*opacity:\s*\.45")

    def test_badge_live_state(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("bs", SITE / "tool" / "build_site.py")
        bs = importlib.util.module_from_spec(spec); spec.loader.exec_module(bs)
        live = bs.badge_html("https://apps.apple.com/app/id123")
        self.assertIn('<a class="badge" href="https://apps.apple.com/app/id123"', live)
        self.assertNotIn("soon", live.lower())
        self.assertNotIn("aria-disabled", live)

    def test_terms_privacy_link(self):
        raw = (SITE / "terms.html").read_text(encoding="utf-8")
        self.assertIn('See the <a href="privacy.html">Privacy Policy</a>.', raw)
        self.assertNotIn('See the Privacy Policy.', raw)  # every occurrence is linked
        self.assertEqual(raw.count('See the <a href="privacy.html">Privacy Policy</a>.'), 2)
        self.assertIn("Credits and licences", raw)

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

    def test_body_and_footer_links_normal_weight(self):
        css = (SITE / "style.css").read_text(encoding="utf-8")
        m = re.search(r"^a, a:visited \{([^}]*)\}", css, re.M)
        self.assertRegex(m.group(1), r"font-weight:\s*400")
        for rule in re.findall(r"([^{}]+)\{([^}]*)\}", css):
            sel, body = rule
            if re.search(r"font-weight:\s*(6|7|8|9)00", body):
                for part in sel.split(","):
                    part = part.strip()
                    self.assertFalse(re.match(r"^(main|footer(\.site)?)\s+a\b", part), part)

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
