"""Settings of the public demo: the lfs-starter settings with debug off, a separate database without the known
admin password, no outgoing mail, static files served by WhiteNoise, and the demo middleware (banner, upload limit,
blocked account changes, noindex). Start it with ``demo/start.sh``; laptop use (``docker run`` without a command)
keeps ``project.settings``.

Environment: ``DJANGO_ALLOWED_HOSTS``, ``DJANGO_CSRF_TRUSTED_ORIGINS``, ``DJANGO_BEHIND_PROXY`` as in lfs-starter;
``DJANGO_SECRET_KEY`` (``demo/start.sh`` generates one per container when unset); ``DEMO_RESET_INTERVAL`` for the
banner text (default "every hour").
"""

import os

# The image sets DJANGO_DEBUG=true for laptops; a public demo must never show debug pages.
os.environ["DJANGO_DEBUG"] = "false"

from project.settings import *  # noqa: E402, F403
from project.settings import BASE_DIR, MIDDLEWARE  # noqa: E402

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

# Visitors enter any address at checkout, registration, and the contact form: no mail may leave the demo, or it is
# a spam relay. The dummy backend drops every message (console would put visitors' data into the server log).
EMAIL_BACKEND = "django.core.mail.backends.dummy.EmailBackend"

MIDDLEWARE = [
    MIDDLEWARE[0],  # SecurityMiddleware
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "demo.middleware.DemoMiddleware",
    *MIDDLEWARE[1:],
]

DEMO_MAX_REQUEST_BYTES = 2 * 1024 * 1024
DEMO_RESET_INTERVAL = os.environ.get("DEMO_RESET_INTERVAL", "every hour")
DEMO_LOGIN = "demo@example.com"
DEMO_PASSWORD = "demo"  # noqa: S105 - public on purpose, shown in the banner
