# Feelings Friend site

Static site (privacy, terms, support). No JS, no cookies, no analytics.

Rebuild from the app repo (never edit privacy.html / terms.html by hand):

    python3 tool/build_site.py ~/git/feelings-friend
    python3 -m unittest discover -s tests -v   # APP_REPO env overrides the app repo path
