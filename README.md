# Feelings Friend site

Static site (privacy, terms, support). No JS, no cookies, no analytics.

Rebuild from the app repo (never edit privacy.html / terms.html by hand):

    python3 tool/build_site.py ~/git/feelings-friend
    python3 -m unittest discover -s tests -v   # APP_REPO env overrides the app repo path

## App Store badge (switch on at launch)

The home page shows Apple's official black 'Download on the App Store' badge
(`app-store-badge.svg`, saved unchanged from Apple's badge tool), greyed with
'Coming soon' until the app is live. At launch, set one variable in
`tool/build_site.py`:

    APP_STORE_URL = "https://apps.apple.com/app/idXXXXXXXXXX"

then rebuild. The badge becomes a link at full colour and 'Coming soon' goes away.
