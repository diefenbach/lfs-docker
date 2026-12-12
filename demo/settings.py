"""Settings of the public demo: the shop's settings (``project.settings``) with debug off, a separate database
without the known admin password, the carousel add-on, no outgoing mail, static files served by WhiteNoise, and the
demo middleware (banner, upload limit, blocked account changes, noindex). Start it with ``demo/start.sh``; laptop use
(``docker run`` without a command) keeps ``project.settings``.

Environment: ``DJANGO_ALLOWED_HOSTS``, ``DJANGO_CSRF_TRUSTED_ORIGINS``, ``DJANGO_BEHIND_PROXY`` as in
``project.settings``; ``DJANGO_SECRET_KEY`` (``demo/start.sh`` generates one per container when unset);
``DEMO_RESET_INTERVAL`` for the banner text (default "every hour"); ``EMAIL_HOST`` and ``EMAIL_PORT`` (default 1025)
of the demo's Mailpit.
"""

import os

# The image sets DJANGO_DEBUG=true for laptops; a public demo must never show debug pages.
os.environ["DJANGO_DEBUG"] = "false"

from project.settings import *  # noqa: E402, F403
from project.settings import BASE_DIR, INSTALLED_APPS, MIDDLEWARE  # noqa: E402

# Built by demo/prepare.py from the laptop database: admin cannot log in, the demo manager can.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "demo.sqlite3",
        # Several gunicorn workers write to one SQLite file; wait for a lock instead of failing at once.
        "OPTIONS": {"timeout": 20},
    }
}

ROOT_URLCONF = "demo.urls"

# The carousel add-on, so visitors see it on the home page and the demo manager can edit it (Shop > Carousel).
INSTALLED_APPS = [*INSTALLED_APPS, "lfs_carousel"]

# Visitors enter any address at checkout, registration, and the contact form: no mail may reach a real mail server,
# or the demo is a spam relay. The mails go to the demo's Mailpit (EMAIL_HOST, EMAIL_PORT), whose inbox is public at
# /mails/ and which sends nothing on; without EMAIL_HOST the dummy backend drops them. Never TLS or a login, so a
# real mail server configured by mistake refuses them.
if os.environ.get("EMAIL_HOST"):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = os.environ["EMAIL_HOST"]
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "1025"))
    EMAIL_USE_TLS = False
    EMAIL_HOST_USER = ""
    EMAIL_HOST_PASSWORD = ""  # noqa: S105 - no login on purpose
    EMAIL_TIMEOUT = 5
else:
    EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"

MIDDLEWARE = [
    MIDDLEWARE[0],  # SecurityMiddleware
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "demo.middleware.DemoMiddleware",
    *MIDDLEWARE[1:],
]

# The footer links to LFS on GitHub: a star, and where to report a bug found in the demo (the theme hides both by
# default).
LFS_SHOW_GITHUB_STAR = True
LFS_SHOW_BUG_REPORT_LINK = True

DEMO_MAX_REQUEST_BYTES = 2 * 1024 * 1024
DEMO_RESET_INTERVAL = os.environ.get("DEMO_RESET_INTERVAL", "every hour")
DEMO_LOGIN = "demo@example.com"
DEMO_PASSWORD = "demo"  # noqa: S105 - public on purpose, shown in the banner
