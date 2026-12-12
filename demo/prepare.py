"""Builds the demo database demo.sqlite3 from the seeded laptop database while the image is built: admin can no
longer log in, the demo manager may use the management only and has a dashboard about sales, direct debit (which
asks for bank details) is off, and the home page shows a carousel of three slides. Run with
DJANGO_SETTINGS_MODULE=demo.settings after lfs_seed."""

import io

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
from django.core.files.base import ContentFile  # noqa: E402
from django.core.management import call_command  # noqa: E402
from lfs_carousel.models import CarouselItem  # noqa: E402
from PIL import Image as PILImage  # noqa: E402

from lfs.catalog.models import Product  # noqa: E402
from lfs.core.models import Shop  # noqa: E402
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

# The carousel add-on is installed in the demo only: its table goes into the demo database.
call_command("migrate", "lfs_carousel", verbosity=0)


def banner(background: str, slugs: list[str]) -> ContentFile:
    """A wide banner (1200 x 450) with the drawn pictures of three products on a coloured field, as PNG."""
    canvas = PILImage.new("RGB", (1200, 450), background)
    for i, slug in enumerate(slugs):
        product = Product.objects.get(slug=slug)
        image = product.get_image() or product.variants.order_by("variant_position").first().get_image()
        with image.image.open() as f:
            picture = PILImage.open(f).convert("RGB").resize((340, 340))
        canvas.paste(picture, (55 + i * 380, 55))
    buf = io.BytesIO()
    canvas.save(buf, "PNG")
    return ContentFile(buf.getvalue())


# Three slides on the home page, each leading to a category. The products' own drawings make the pictures, so the
# demo still has no photos or third-party files.
for position, (title, text, link, background, slugs) in enumerate(
    [
        ("New season", "Linen dresses, light tees and pleated skirts for warm days.", "/category-women/", "#9caf88",
         ["linen-summer-dress", "organic-cotton-tee", "pleated-midi-skirt"]),
        ("Sale: up to 40 % off", "Reduced while stocks last.", "/category-sale/", "#d4a23a",
         ["striped-breton-top", "rain-jacket", "espadrille"]),
        ("Free returns", "Try sneakers, boots and loafers at home and send back what does not fit.", "/category-shoes/",
         "#2b3a55", ["canvas-sneaker", "leather-chelsea-boot", "suede-loafer"]),
    ]
):
    item = CarouselItem(content=Shop.objects.get(), title=title, text=text, link=link, position=(position + 1) * 10)
    item.image.save(f"carousel-{position + 1}.png", banner(background, slugs), save=True)

print("demo database prepared")
