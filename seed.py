"""Demo data for the LFS demo image: categories, products with images and variants, pages, footer blocks, and
the superuser admin / admin. Run once while the image is built, on an empty database."""

import io
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "project.settings")
django.setup()

from django.contrib.auth.models import User  # noqa: E402
from django.core.files.base import ContentFile  # noqa: E402
from PIL import Image as PILImage  # noqa: E402

from lfs.catalog.models import Category, Image, Product, StaticBlock  # noqa: E402
from lfs.catalog.settings import VARIANT  # noqa: E402
from lfs.core.models import Action, ActionGroup, Shop  # noqa: E402
from lfs.page.models import Page  # noqa: E402


def png(color):
    buf = io.BytesIO()
    PILImage.new("RGB", (600, 600), color).save(buf, "PNG")
    return ContentFile(buf.getvalue(), "demo.png")


shop = Shop.objects.get()
shop.name = "Demo Shop"
shop.shop_owner = "Demo GmbH"
shop.from_email = "shop@example.com"
shop.save()

garden = Category.objects.create(name="Garden", slug="garden", position=10, short_description="Everything for the garden")
tools = Category.objects.create(name="Tools", slug="tools", parent=garden, position=10)
plants = Category.objects.create(name="Plants", slug="plants", parent=garden, position=20)
Category.objects.create(name="Spades", slug="spades", parent=tools, position=10)
kitchen = Category.objects.create(name="Kitchen", slug="kitchen", position=20)
# Category.save() does not set the level; the category tree (mobile menu) needs it.
from lfs.core.utils import set_category_levels  # noqa: E402
set_category_levels()

colors = ["#c0392b", "#2980b9", "#27ae60", "#8e44ad", "#d35400", "#16a085"]
for i in range(6):
    p = Product.objects.create(
        name=f"Product {i + 1}", slug=f"product-{i + 1}", price=10 + i * 5, active=True,
        short_description=f"<p>Short description of product {i + 1}.</p>",
        description=f"<p>Long description of product {i + 1}.</p>", manage_stock_amount=False,
    )
    p.categories.add(tools if i < 3 else kitchen)
    img = Image(content=p, title=p.name)
    img.image.save("demo.png", png(colors[i]), save=True)

parent = Product.objects.get(slug="product-1")
parent.sub_type = "1"  # PRODUCT_WITH_VARIANTS
parent.save()
for n in range(2):
    Product.objects.create(name="", slug=f"product-1-v{n}", parent=parent, sub_type=VARIANT, price=11 + n, active=True,
                           active_price=True, active_name=False)

for title, slug in [("Imprint", "imprint"), ("Terms", "terms"), ("Privacy", "privacy")]:
    Page.objects.get_or_create(slug=slug, defaults={"title": title, "body": f"<p>{title} text.</p>", "active": True})

for name in ["About us", "Shipping", "Contact"]:
    StaticBlock.objects.get_or_create(name=name, defaults={"html": f"<p>{name} information.</p>"})

footer, _ = ActionGroup.objects.get_or_create(name="Footer")
for i, (title, slug) in enumerate([("Imprint", "imprint"), ("Terms", "terms"), ("Privacy", "privacy")]):
    Action.objects.get_or_create(group=footer, title=title, defaults={"link": f"/page/{slug}/", "position": i, "active": True})

User.objects.filter(username="admin").delete()
User.objects.create_superuser("admin", "admin@example.com", "admin")
print("seeded")
