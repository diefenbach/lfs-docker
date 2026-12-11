"""Builds the demo database demo.sqlite3 from the seeded laptop database while the image is built: admin can no
longer log in, the demo manager may use the management only, and direct debit (which asks for bank details) is
off. Run with DJANGO_SETTINGS_MODULE=demo.settings after seed.py."""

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

from lfs.payment.models import PaymentMethod  # noqa: E402

admin = User.objects.get(username="admin")
admin.set_unusable_password()
admin.is_active = False
admin.save()

manager = User.objects.create_user(settings.DEMO_LOGIN, settings.DEMO_LOGIN, settings.DEMO_PASSWORD)
manager.user_permissions.add(Permission.objects.get(codename="manage_shop", content_type__app_label="core"))

PaymentMethod.objects.filter(name="Direct debit").update(active=False)
print("demo database prepared")
