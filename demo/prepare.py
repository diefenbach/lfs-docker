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
from PIL import ImageChops, ImageFilter  # noqa: E402

from lfs.core import demo_pictures  # noqa: E402
from lfs.core.management.commands.lfs_seed import COLOURS, PRODUCTS  # noqa: E402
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


def cut_out(slug: str) -> PILImage.Image:
    """The drawing of a demo product in its first colour with its soft shadow, on a transparent background.

    The shop's own pictures are opaque (white background), so the product is drawn again: the drawing's canvas knows
    which pixels the product covers. Shadow and crop are those of ``_Canvas.finished`` in lfs.core.demo_pictures.
    """
    shape, colours = next((row[-6], row[-4]) for row in PRODUCTS if row[1] == slug)
    canvas = demo_pictures._Canvas(COLOURS[colours[0]])
    for part in demo_pictures.SHAPES[shape]:
        canvas.draw(part)
    canvas.finished()  # adds the light to canvas.image
    size = (demo_pictures.SIZE, demo_pictures.SIZE)
    product = canvas.product.resize(size, PILImage.Resampling.LANCZOS)
    shadow = ImageChops.offset(product, 7, 12).filter(ImageFilter.GaussianBlur(11)).point(lambda value: value * 0.36)
    picture = PILImage.new("RGBA", size, "#3a3f38")
    picture.putalpha(shadow)
    drawing = canvas.image.resize(size, PILImage.Resampling.LANCZOS).convert("RGBA")
    drawing.putalpha(product)
    picture.alpha_composite(drawing)
    return picture.crop((24, 40, 576, 592))


def banner(background: str, slugs: list[str]) -> ContentFile:
    """A wide banner (1200 x 450) with the drawings of three products on a coloured field, as PNG."""
    canvas = PILImage.new("RGB", (1200, 450), background)
    for i, slug in enumerate(slugs):
        picture = cut_out(slug).resize((340, 340), PILImage.Resampling.LANCZOS)
        canvas.paste(picture, (55 + i * 380, 55), picture)
    buf = io.BytesIO()
    canvas.save(buf, "PNG")
    return ContentFile(buf.getvalue())


# Three slides on the home page, each leading to a category. The products' own drawings make the pictures, so the
# demo still has no photos or third-party files.
for position, (title, text, link, background, slugs) in enumerate(
    [
        ("New season", "Linen dresses, light tees and pleated skirts for warm days.", "/category-women/", "#dce4da",
         ["linen-summer-dress", "organic-cotton-tee", "pleated-midi-skirt"]),
        ("Sale: up to 40 % off", "Reduced while stocks last.", "/category-sale/", "#f2c230",
         ["striped-breton-top", "rain-jacket", "espadrille"]),
        ("Free returns", "Try sneakers, boots and loafers at home and send back what does not fit.", "/category-shoes/",
         "#12332e", ["canvas-sneaker", "leather-chelsea-boot", "suede-loafer"]),
    ]
):
    item = CarouselItem(content=Shop.objects.get(), title=title, text=text, link=link, position=(position + 1) * 10)
    item.image.save(f"carousel-{position + 1}.png", banner(background, slugs), save=True)

print("demo database prepared")
