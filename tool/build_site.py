#!/usr/bin/env python3
"""Regenerate the Feelings Friend site from the app repo.

Usage: python3 tool/build_site.py /path/to/feelings-friend

Reads from the app repo (working tree as given; run it on a clean checkout of
the release branch):
  assets/content/privacy_policy.md, terms_of_use.md
  lib/core/credits.dart   (the 'Credits and licences' on the terms page)
and writes index.html, privacy.html, terms.html, support.html next to this
repo's root. Nothing is reworded: the policy and terms text is rendered as is.
"""
import html
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
EMAIL = "feelingsfriend.support@gmail.com"
NO_TRACKING = "This website uses no cookies, no analytics and no tracking."
EMAIL_RE = re.compile(re.escape(EMAIL))


def inline(text: str) -> str:
    """Escape text, turn the support email into a mailto link."""
    out = html.escape(text, quote=False)
    return EMAIL_RE.sub(f'<a href="mailto:{EMAIL}">{EMAIL}</a>', out)


# Launch switch: leave empty until the app is live (badge greyed, "Coming soon").
# At launch set the App Store link here, e.g.
#   APP_STORE_URL = "https://apps.apple.com/app/idXXXXXXXXXX"
# and rebuild: the badge becomes a real link at full colour.
APP_STORE_URL = ""
BADGE_FILE = "app-store-badge.svg"  # Apple's official black badge, saved unchanged
BADGE_IMG = f'<img src="{BADGE_FILE}" width="150" height="50" alt="{{alt}}">'


def badge_html(url: str) -> str:
    if url:
        img = BADGE_IMG.format(alt="Download on the App Store")
        return (f'<p class="badge-row"><a class="badge" href="{html.escape(url, quote=True)}">'
                f"{img}</a></p>")
    img = BADGE_IMG.format(alt="")
    return ('<!-- At launch: set APP_STORE_URL in tool/build_site.py and rebuild. -->\n'
            '<div class="badge-row">\n'
            '<span class="badge soon" role="img" aria-disabled="true" '
            f'aria-label="Download on the App Store, coming soon">{img}</span>\n'
            '<p class="soon-label">Coming soon</p>\n</div>')


INDEX_TITLE = "Feelings Friend: help your child find the right feeling"
INDEX_DESC = ("Feelings Friend is a gentle play app that helps children aged 3 to 6 name their "
              "feelings, with Luna the lamb. No ads, no account, no tracking.")
INDEX_BODY = """<h1>Help your child find the right feeling</h1>
<p>Feelings Friend is a gentle play app for children aged 3 to 6. Meet Luna, a mint-green wool lamb who helps children name their feelings.</p>
<h2>How it works</h2>
<ol>
<li>Your child picks a feeling by tapping the Luna face that shows it. No reading needed.</li>
<li>Luna listens and lets your child know every feeling is welcome.</li>
<li>Together they do a short activity that fits the feeling, like dancing when happy, stomping it out when angry, counting sleepy stars when tired, or watching a rainbow appear when sad.</li>
</ol>
<h2>For parents</h2>
<p>Parents get a private space, opened with a simple question, with a report for every check-in, ideas for talking about it, and patterns over time.</p>
<h2>Private by design</h2>
<p>What your child does stays on your phone. We have no account, no ads and no tracking.</p>
<h2>Free to try</h2>
<p>Download for free and enjoy 3 free check-ins. Then start a 7-day free trial of the subscription, monthly or yearly.</p>
"""


def index_body() -> str:
    return INDEX_BODY + badge_html(APP_STORE_URL)


PRIVACY_SENTENCE = "See the Privacy Policy."


def link_privacy_sentence(body: str) -> str:
    """Terms: the words 'Privacy Policy' in 'See the Privacy Policy.' link to privacy.html."""
    return body.replace(PRIVACY_SENTENCE, 'See the <a href="privacy.html">Privacy Policy</a>.')


URL_RE = re.compile(r"https?://[^\s<>\"]+")


def credit_inline(text: str) -> str:
    """Like inline(), but also turns a URL in a credit into a link (attribution
    needs the licence/source link). Trailing punctuation stays outside."""
    out = inline(text)

    def link(m):
        url = m.group(0)
        tail = ""
        while url and url[-1] in ".,;)":
            tail, url = url[-1] + tail, url[:-1]
        return f'<a href="{url}" rel="noopener">{url}</a>{tail}'
    return URL_RE.sub(link, out)


def render_md(md: str) -> str:
    """Tiny renderer for the subset the app content uses: # / ## headings,
    paragraphs, '- ' bullet lists."""
    out, para, items = [], [], []

    def flush():
        nonlocal para, items
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []
        if items:
            out.append("<ul>\n" + "\n".join(f"<li>{inline(i)}</li>" for i in items) + "\n</ul>")
            items = []

    for line in md.splitlines():
        s = line.rstrip()
        if not s.strip():
            flush()
        elif s.startswith("## "):
            flush()
            out.append(f"<h2>{inline(s[3:])}</h2>")
        elif s.startswith("# "):
            flush()
            out.append(f"<h1>{inline(s[2:])}</h1>")
        elif s.startswith("- "):
            if para:
                flush()
            items.append(s[2:])
        else:
            if items:
                flush()
            para.append(s)
    flush()
    return "\n".join(out)


def dart_strings(src: str, name: str):
    """String literals (single-quoted) of `const name = ...;` as a list."""
    m = re.search(r"const\s+(?:<String>\s*)?" + re.escape(name) + r"\s*=\s*(.*?);\s*(?:\n|$)", src, re.S)
    if not m:
        raise SystemExit(f"credits.dart: {name} not found")
    body = m.group(1)
    return [s.replace("\\'", "'") for s in re.findall(r"'((?:[^'\\]|\\.)*)'", body)]


def credits_html(dart: str) -> str:
    voice = "".join(dart_strings(dart, "narrationVoiceCredit"))
    font = "".join(dart_strings(dart, "fontCredit"))
    music = dart_strings(dart, "musicCredits")
    if not (voice and font and music):
        raise SystemExit("credits.dart: empty credits")
    paras = [voice, font] + music
    body = "\n".join(f'<p class="credit">{credit_inline(p)}</p>' for p in paras)
    return f"<h2>Credits and licences</h2>\n{body}"


def updated_date(md: str) -> str:
    m = re.search(r"^Last updated:\s*(.+)$", md, re.M)
    if not m:
        raise SystemExit("no 'Last updated:' line in policy")
    return m.group(1).strip()


NAV = [("index.html", "Home"), ("privacy.html", "Privacy Policy"),
       ("terms.html", "Terms of Use"), ("support.html", "Support")]


def page(fname: str, title: str, desc: str, body: str, updated: str) -> str:
    nav = "\n".join(
        f'<a href="{h}"' + (' aria-current="page"' if h == fname else "") + f">{t}</a>"
        for h, t in NAV)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="site">
<a class="brand" href="index.html"><img src="logo-96.png" srcset="logo-96.png 1x, logo-192.png 2x" width="56" height="56" alt="Feelings Friend app icon, Luna the mint wool lamb"><span>Feelings Friend</span></a>
<nav aria-label="Main">
{nav}
</nav>
</header>
<main>
{body}
</main>
<footer class="site">
<p><strong>Feelings Friend</strong> &middot; Policy last updated: {html.escape(updated)}</p>
<p>Contact: <a href="mailto:{EMAIL}">{EMAIL}</a></p>
<p class="links"><a href="index.html">Home</a> &middot; <a href="privacy.html">Privacy Policy</a> &middot; <a href="terms.html">Terms of Use</a> &middot; <a href="support.html">Support</a></p>
<p class="small">{NO_TRACKING}</p>
</footer>
</body>
</html>
"""


SUPPORT_BODY = f"""<h1>Support</h1>
<p>Write to us at <a href="mailto:{EMAIL}">{EMAIL}</a>. We read every message.</p>
<h2>How do I reach the Parent Area?</h2>
<p>On a child screen, hold the lock in the top-left corner for 5 seconds. Then answer the question. The question is there to keep young children out.</p>
<h2>How do I cancel the subscription?</h2>
<p>Open Settings on your phone, tap your name, then Subscriptions. Apple manages subscriptions, so this is the only place to cancel. Deleting the app does not cancel it.</p>
<h2>How do I restore a purchase?</h2>
<p>If you already subscribed, open the Parent Area and choose Restore purchase.</p>
<h2>How do I delete everything?</h2>
<p>In the Parent Area, open Settings, then Start over. This erases your child's details, all reports and paintings, and your settings and reminders. Deleting the app from your phone also removes everything.</p>
<h2>Where is my child's data?</h2>
<p>Only on your phone. We have no account and no server, so we cannot see it. Read more in the <a href="privacy.html">Privacy Policy</a>.</p>
<p class="note">{NO_TRACKING}</p>"""


def main(argv):
    if len(argv) != 2:
        raise SystemExit(__doc__)
    app = Path(argv[1]).expanduser()
    content = app / "assets" / "content"
    privacy = (content / "privacy_policy.md").read_text(encoding="utf-8")
    terms = (content / "terms_of_use.md").read_text(encoding="utf-8")
    dart = (app / "lib" / "core" / "credits.dart").read_text(encoding="utf-8")
    updated = updated_date(privacy)

    pages = {
        "index.html": (INDEX_TITLE, INDEX_DESC, index_body()),
        "privacy.html": ("Privacy Policy | Feelings Friend",
                         "The Feelings Friend privacy policy: what your child does stays on your "
                         "phone. No server, no account, no ads, no tracking.", render_md(privacy)),
        "terms.html": ("Terms of Use | Feelings Friend",
                       "The Feelings Friend terms of use, written in plain words for a parent "
                       "or guardian, with credits and licences.",
                       link_privacy_sentence(render_md(terms)) + "\n" + credits_html(dart)),
        "support.html": ("Support | Feelings Friend",
                         "Help for Feelings Friend: reach the Parent Area, cancel or restore a "
                         "subscription, delete everything, and where your data is.", SUPPORT_BODY),
    }
    for fname, (title, desc, body) in pages.items():
        (SITE / fname).write_text(page(fname, title, desc, body, updated), encoding="utf-8")
        print("wrote", fname)


if __name__ == "__main__":
    main(sys.argv)
