"""Builds the demo database demo.sqlite3 from the seeded laptop database while the image is built: admin can no
longer log in, the demo manager may use the management only and has a dashboard about sales, and direct debit (which
asks for bank details) is off. Run with DJANGO_SETTINGS_MODULE=demo.settings after seed.py."""

import os
import shutil
from pathlib import Path

app = Path(__file__).resolve().parent.parent
shutil.copyfile(app / "db.sqlite3", app / "demo.sqlite3")

import django  # noqa: E402

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "demo.settings")
django.setup()

from django.conf import settings  # noqa: E402
from django.contrib.auth.models import Permission, User  # noqa: E402

from lfs.manage.dashboard.tiles import get_layout, resize_tile, switch_tiles  # noqa: E402
from lfs.payment.models import PaymentMethod  # noqa: E402

admin = User.objects.get(username="admin")
admin.set_unusable_password()
admin.is_active = False
admin.save()

manager = User.objects.create_user(settings.DEMO_LOGIN, settings.DEMO_LOGIN, settings.DEMO_PASSWORD)
manager.user_permissions.add(Permission.objects.get(codename="manage_shop", content_type__app_label="core"))

# The demo manager's dashboard, on a grid of four columns:
#   greeting | revenue today | this month | this year
#   revenue per day (2 x 2)  | revenue per month (2 x 2)
#   top products (2 x 2)     | latest orders (2 x 2)
#   open orders | low stock  | latest reviews (2 x 2)
# Each tile added on its own goes into the first free cells, so the order of this list is the order on the page;
# a size (columns, rows) replaces the tile's default size. Only lfs.manage.dashboard.tiles' public functions are used.
shown: list[str] = []
for key, size in [
    ("greeting", (1, 1)),
    ("revenue-today", None),
    ("revenue-month", None),
    ("revenue-year", None),
    ("revenue-per-day", None),
    ("revenue-per-month", None),
    ("top-products", None),
    ("latest-orders", None),
    ("open-orders", None),
    ("low-stock", (1, 2)),
    ("latest-reviews", None),
]:
    shown.append(key)
    switch_tiles(manager, shown)
    if size:
        placement = next(p for p in get_layout(manager) if p.tile.key == key)
        resize_tile(manager, key, placement.col, *size)

PaymentMethod.objects.filter(name="Direct debit").update(active=False)
print("demo database prepared")
