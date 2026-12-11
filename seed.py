"""Demo data for the LFS image: a small clothing shop. Run once while the image is built, on a database that
``lfs_init`` has just filled.

It shows what LFS can do: categories with filters (size, colour, material), Women with more products than fit on a
page (the "load more" block), products with variants (size x colour, or shoe sizes for the Canvas Sneaker and the
Leather Chelsea Boot, each with its own SKU, stock and colour image, one of each sold out, the Oxford Shirt's listed
in a table), a sold-out product with the back-in-stock form (Trail Runner), a configurable product, a base price
per unit (the socks: price per pack, base price per pair), accessories and related products, invented brands as
manufacturers, delivery times, stock, topsellers and featured products, a voucher, reviews, and about 40 orders
over the last months for the dashboard. Every name, brand, customer and address is invented (customers at
example.com). The product pictures are drawn here; there are no photos or third-party files.

Dates are relative to the build, so the dashboard looks alive for some weeks after it. Also creates the superuser
admin / admin.
"""

import datetime
import io
import os
import random

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "project.settings")
django.setup()

from django.contrib.auth.models import User  # noqa: E402
from django.contrib.contenttypes.models import ContentType  # noqa: E402
from django.core.files.base import ContentFile  # noqa: E402
from django.utils import timezone  # noqa: E402
from PIL import Image as PILImage  # noqa: E402
from PIL import ImageChops, ImageDraw  # noqa: E402
from portlets.models import PortletAssignment, Slot  # noqa: E402
from reviews.models import Review  # noqa: E402

from lfs.addresses.models import Address  # noqa: E402
from lfs.catalog.models import (  # noqa: E402
    Category,
    DeliveryTime,
    GroupsPropertiesRelation,
    Image,
    Product,
    ProductAccessories,
    ProductPropertyValue,
    Property,
    PropertyGroup,
    PropertyOption,
    StaticBlock,
    Unit,
)
from lfs.catalog.settings import (  # noqa: E402
    CHOICES_YES,
    CONFIGURABLE_PRODUCT,
    DELIVERY_TIME_UNIT_DAYS,
    DELIVERY_TIME_UNIT_WEEKS,
    LIST,
    PRODUCT_WITH_VARIANTS,
    PROPERTY_SELECT_FIELD,
    PROPERTY_TEXT_FIELD,
    PROPERTY_VALUE_TYPE_DEFAULT,
    PROPERTY_VALUE_TYPE_DISPLAY,
    PROPERTY_VALUE_TYPE_FILTER,
    PROPERTY_VALUE_TYPE_VARIANT,
    SELECT,
    VARIANT,
)
from lfs.core.models import Action, ActionGroup, Country, Shop  # noqa: E402
from lfs.core.utils import set_category_levels  # noqa: E402
from lfs.manufacturer.models import Manufacturer  # noqa: E402
from lfs.marketing.models import FeaturedProduct, Topseller  # noqa: E402
from lfs.order.models import Order, OrderItem  # noqa: E402
from lfs.order.settings import CANCELED, CLOSED, PAID, SENT, SUBMITTED  # noqa: E402
from lfs.page.models import Page  # noqa: E402
from lfs.payment.models import PaymentMethod  # noqa: E402
from lfs.portlet.models import FilterPortlet  # noqa: E402
from lfs.shipping.models import ShippingMethod  # noqa: E402
from lfs.tax.models import Tax  # noqa: E402
from lfs.voucher.models import Voucher, VoucherGroup  # noqa: E402
from lfs.voucher.settings import PERCENTAGE  # noqa: E402

random.seed(2009)  # the same shop on every build
NOW = timezone.now()
VOUCHER = "WELCOME10"

# Pictures --------------------------------------------------------------------------------------------------------

COLOURS = {
    "Sand": "#d8c3a5",
    "Sage": "#9caf88",
    "Navy": "#2b3a55",
    "White": "#f4f1ea",
    "Black": "#2b2b2b",
    "Coral": "#e8735a",
    "Light blue": "#9cc3e6",
    "Grey": "#9a9a9a",
    "Forest": "#3f5e45",
    "Indigo": "#3b4d7a",
    "Camel": "#b9874f",
    "Brown": "#6b4630",
    "Burgundy": "#7a2e3a",
    "Olive": "#77784a",
    "Mustard": "#d4a23a",
    "Stripes": "#f4f1ea",
    "Natural": "#e9dcc3",
    "Tortoise": "#7a5230",
}


def _darker(hex_colour: str, factor: float = 0.65) -> tuple[int, int, int]:
    rgb = [int(hex_colour[i : i + 2], 16) for i in (1, 3, 5)]
    return tuple(int(c * factor) for c in rgb)


# Each shape is a list of polygons (and ellipses as ("ellipse", box)) on a 600 x 600 canvas.
SHAPES = {
    "tee": [[(170, 140), (250, 110), (350, 110), (430, 140), (500, 230), (440, 270), (420, 245), (420, 490),
             (180, 490), (180, 245), (160, 270), (100, 230)]],
    "shirt": [[(170, 140), (255, 105), (300, 150), (345, 105), (430, 140), (480, 330), (430, 340), (420, 260),
               (420, 500), (180, 500), (180, 260), (170, 340), (120, 330)]],
    "hoodie": [[(170, 160), (230, 120), (250, 70), (350, 70), (370, 120), (430, 160), (490, 380), (435, 390),
                (420, 280), (420, 500), (180, 500), (180, 280), (165, 390), (110, 380)]],
    "jumper": [[(170, 140), (250, 110), (275, 140), (300, 148), (325, 140), (350, 110), (430, 140), (490, 400),
                (435, 410), (420, 260), (420, 500), (180, 500), (180, 260), (165, 410), (110, 400)]],
    "dress": [[(240, 90), (270, 90), (300, 130), (330, 90), (360, 90), (370, 200), (350, 250), (460, 510),
               (140, 510), (250, 250), (230, 200)]],
    "skirt": [[(220, 150), (380, 150), (390, 190), (470, 470), (130, 470), (210, 190)]],
    "trousers": [[(200, 90), (400, 90), (420, 510), (330, 510), (300, 220), (270, 510), (180, 510)]],
    "coat": [[(180, 110), (260, 90), (300, 160), (340, 90), (420, 110), (470, 520), (400, 525), (390, 300),
              (390, 530), (210, 530), (210, 300), (200, 525), (130, 520)]],
    "vest": [[(200, 110), (260, 95), (300, 170), (340, 95), (400, 110), (420, 220), (410, 500), (190, 500),
              (180, 220)]],
    "sneaker": [[(110, 380), (130, 300), (230, 290), (330, 330), (470, 360), (500, 400), (490, 430), (110, 430)]],
    "boot": [[(170, 140), (300, 140), (310, 330), (470, 370), (500, 420), (490, 450), (160, 450), (170, 330)]],
    "loafer": [[(100, 390), (150, 340), (300, 330), (450, 350), (500, 395), (480, 430), (110, 430)]],
    "bag": [[(170, 230), (430, 230), (460, 500), (140, 500)], ("handle", (220, 110, 380, 300))],
    "scarf": [[(200, 90), (400, 90), (400, 200), (360, 200), (360, 520), (290, 520), (290, 200), (200, 200)]],
    "beanie": [("ellipse", (170, 160, 430, 420)), [(150, 330), (450, 330), (450, 420), (150, 420)]],
    "hat": [("ellipse", (90, 330, 510, 430)), ("ellipse", (200, 190, 400, 380))],
    "belt": [[(80, 270), (520, 270), (520, 330), (80, 330)], [(250, 255), (330, 255), (330, 345), (250, 345)]],
    "socks": [[(200, 100), (300, 100), (300, 360), (380, 420), (360, 480), (220, 440), (200, 400)],
              [(320, 140), (400, 140), (400, 360), (470, 410), (450, 470), (330, 430), (320, 400)]],
    "sunglasses": [("ellipse", (120, 250, 280, 370)), ("ellipse", (320, 250, 480, 370)),
                   [(270, 290), (330, 290), (330, 305), (270, 305)]],
}


def picture(shape: str, colour: str) -> ContentFile:
    """A flat drawing of ``shape`` in ``colour`` on a white background, as PNG."""
    fill = COLOURS[colour]
    outline = _darker(fill)
    canvas = PILImage.new("RGB", (600, 600), "white")
    draw = ImageDraw.Draw(canvas)
    draw.ellipse((90, 520, 510, 560), fill="#e7e1d8")  # shadow
    for part in SHAPES[shape]:
        if isinstance(part, tuple) and part[0] == "ellipse":
            draw.ellipse(part[1], fill=fill, outline=outline, width=6)
        elif isinstance(part, tuple) and part[0] == "handle":
            draw.arc(part[1], 180, 360, fill=outline, width=14)
        else:
            draw.polygon(part, fill=fill, outline=outline, width=6)
    if colour == "Stripes":
        # The stripes only where the garment is, then its outline again on top of them.
        mask = PILImage.new("L", canvas.size, 0)
        mask_draw = ImageDraw.Draw(mask)
        for part in SHAPES[shape]:
            if not isinstance(part, tuple):
                mask_draw.polygon(part, fill=255)
        stripes = PILImage.new("RGB", canvas.size, "#2b3a55")
        stripe_mask = PILImage.new("L", canvas.size, 0)
        stripe_draw = ImageDraw.Draw(stripe_mask)
        for y in range(150, 520, 44):
            stripe_draw.rectangle((0, y, 600, y + 12), fill=255)
        canvas.paste(stripes, (0, 0), ImageChops.multiply(stripe_mask, mask))
        for part in SHAPES[shape]:
            if not isinstance(part, tuple):
                draw.polygon(part, outline=outline, width=6)
    # The shapes and their shadow fill x 80-520, y 70-560: cut the empty margin, so the product fills the picture.
    canvas = canvas.crop((50, 66, 550, 566)).resize((600, 600), PILImage.LANCZOS)
    buf = io.BytesIO()
    canvas.save(buf, "PNG")
    return ContentFile(buf.getvalue(), f"{shape}-{colour.lower().replace(' ', '-')}.png")


def add_picture(product: Product, shape: str, colour: str) -> None:
    """Attach the drawing as the product's (or variant's) image."""
    img = Image(content=product, title=f"{product.name or product.parent.name} {colour}".strip())
    img.image.save(f"{product.slug}.png", picture(shape, colour), save=True)


# Shop, countries, taxes, delivery times, payment -----------------------------------------------------------------

germany = Country.objects.create(code="de", name="Germany")
shop = Shop.objects.get()
shop.name = "Demo Shop"
shop.shop_owner = "Demo GmbH"
shop.from_email = "shop@example.com"
shop.notification_emails = "shop@example.com"
shop.city = ""  # no city: the dashboard's weather tile would ask an external service
shop.product_cols = 3
shop.product_rows = 4
shop.back_in_stock_notifications = True  # sold-out products offer an e-mail when they are back
shop.description = f"""
<h1 class="first-heading">Welcome to the Demo Shop</h1>
<p>Clothes, shoes and accessories from five invented brands, to try out
<a href="https://django-lfs.com/">LFS</a>, the online shop based on Django. Browse the categories, filter by size,
colour and material, and order whatever you like: nothing is shipped and no money changes hands.</p>
<p>Use the voucher code <strong>{VOUCHER}</strong> at checkout for 10 % off.</p>
<div class="demo-tour border border-2 rounded-3 px-4 pt-3 pb-4 mt-4" style="border-style: dashed !important;">
<h2 class="h4 mt-0 mb-3">Tour of this demo</h2>
<div class="row row-cols-1 row-cols-sm-2 row-cols-lg-4 g-3 demo-links">
<div class="col"><a class="d-flex gap-3 h-100 p-3 rounded-3 bg-body-tertiary text-decoration-none text-body" href="/category-women/"><i class="bi bi-funnel fs-4" aria-hidden="true"></i><span><strong class="d-block">Filters and scrolling</strong><span class="small text-body-secondary">in Women</span></span></a></div>
<div class="col"><a class="d-flex gap-3 h-100 p-3 rounded-3 bg-body-tertiary text-decoration-none text-body" href="/product/linen-summer-dress/"><i class="bi bi-palette fs-4" aria-hidden="true"></i><span><strong class="d-block">Size and colour</strong><span class="small text-body-secondary">Linen Summer Dress, one combination sold out</span></span></a></div>
<div class="col"><a class="d-flex gap-3 h-100 p-3 rounded-3 bg-body-tertiary text-decoration-none text-body" href="/product/oxford-shirt/"><i class="bi bi-table fs-4" aria-hidden="true"></i><span><strong class="d-block">Variants in a table</strong><span class="small text-body-secondary">Oxford Shirt</span></span></a></div>
<div class="col"><a class="d-flex gap-3 h-100 p-3 rounded-3 bg-body-tertiary text-decoration-none text-body" href="/product/canvas-sneaker/"><i class="bi bi-rulers fs-4" aria-hidden="true"></i><span><strong class="d-block">Shoe sizes</strong><span class="small text-body-secondary">Canvas Sneaker, the largest sold out</span></span></a></div>
<div class="col"><a class="d-flex gap-3 h-100 p-3 rounded-3 bg-body-tertiary text-decoration-none text-body" href="/product/trail-runner/"><i class="bi bi-bell fs-4" aria-hidden="true"></i><span><strong class="d-block">Back-in-stock e-mail</strong><span class="small text-body-secondary">Trail Runner, sold out</span></span></a></div>
<div class="col"><a class="d-flex gap-3 h-100 p-3 rounded-3 bg-body-tertiary text-decoration-none text-body" href="/product/personalised-tote-bag/"><i class="bi bi-pencil fs-4" aria-hidden="true"></i><span><strong class="d-block">Configurable product</strong><span class="small text-body-secondary">Personalised Tote Bag with your own text</span></span></a></div>
<div class="col"><a class="d-flex gap-3 h-100 p-3 rounded-3 bg-body-tertiary text-decoration-none text-body" href="/product/cotton-socks/"><i class="bi bi-calculator fs-4" aria-hidden="true"></i><span><strong class="d-block">Base price</strong><span class="small text-body-secondary">Cotton Socks, price per pack and per pair</span></span></a></div>
<div class="col"><a class="d-flex gap-3 h-100 p-3 rounded-3 bg-body-tertiary text-decoration-none text-body" href="/category-sale/"><i class="bi bi-tag fs-4" aria-hidden="true"></i><span><strong class="d-block">Sale prices</strong><span class="small text-body-secondary">in Sale</span></span></a></div>
</div>
</div>
"""
shop.save()
shop.invoice_countries.add(germany)
shop.shipping_countries.add(germany)

vat = Tax.objects.create(rate=19, description="VAT 19 %")
fast = DeliveryTime.objects.get()  # 1-2 days, from lfs_init
medium = DeliveryTime.objects.create(min=3, max=5, unit=DELIVERY_TIME_UNIT_DAYS)
slow = DeliveryTime.objects.create(min=1, max=2, unit=DELIVERY_TIME_UNIT_WEEKS)
prepayment = PaymentMethod.objects.get(name="Prepayment")
cash = PaymentMethod.objects.get(name="Cash on delivery")
standard = ShippingMethod.objects.get(name="Standard")
standard.price = 4.90
standard.save()

brands = {
    name: Manufacturer.objects.create(name=name, slug=slug, short_description=f"{name} is an invented brand.")
    for name, slug in [
        ("Fjordline", "fjordline"),
        ("Maple & Co", "maple-co"),
        ("Northwind Supply", "northwind-supply"),
        ("Atelier Lumen", "atelier-lumen"),
        ("Kestrel Footwear", "kestrel-footwear"),
    ]
}

# Categories ------------------------------------------------------------------------------------------------------

categories = {}
for position, (name, slug, text) in enumerate(
    [
        ("Women", "women", "Dresses, tops, skirts and trousers"),
        ("Men", "men", "Shirts, trousers, jackets and coats"),
        ("Shoes", "shoes", "Sneakers, boots and loafers"),
        ("Accessories", "accessories", "Bags, belts, scarves and hats"),
        ("Sale", "sale", "Reduced while stocks last"),
    ]
):
    categories[slug] = Category.objects.create(
        name=name, slug=slug, position=(position + 1) * 10, short_description=text, product_cols=3, product_rows=4
    )
set_category_levels()

# The filters (size, colour, material, price, brand) stand in the left column of every category.
filters = FilterPortlet.objects.create(title="Filter", show_manufacturer_filters=True)
for category in categories.values():
    PortletAssignment.objects.create(slot=Slot.objects.get(name="Left"), content=category, portlet=filters, position=1)

# Properties: size and colour make the variants, material describes products; all three filter categories ---------

clothing = PropertyGroup.objects.create(name="Clothing")
properties = {}
for position, (name, options, variants) in enumerate(
    [
        ("Size", ["XS", "S", "M", "L", "XL", *(f"EU {n}" for n in range(38, 46))], True),
        ("Colour", list(COLOURS), True),
        ("Material", ["Cotton", "Linen", "Wool", "Denim", "Leather", "Suede", "Canvas", "Polyester"], False),
    ]
):
    prop = Property.objects.create(
        name=name, title=name, type=PROPERTY_SELECT_FIELD, filterable=True, variants=variants,
        display_on_product=not variants, position=(position + 1) * 10,
    )
    GroupsPropertiesRelation.objects.create(group=clothing, property=prop, position=(position + 1) * 10)
    for i, option in enumerate(options):
        PropertyOption.objects.create(property=prop, name=option, position=(i + 1) * 10)
    properties[name] = prop


def option_id(prop: str, name: str) -> str:
    """The id of an option, as LFS stores it in property values."""
    return str(properties[prop].options.get(name=name).id)


def set_value(product: Product, prop: str, value: str, *types: int) -> None:
    """Store the option ``value`` of ``prop`` for ``product`` with each of the given value types."""
    for value_type in types:
        ProductPropertyValue.objects.create(
            product=product, property=properties[prop], property_group=clothing, value=option_id(prop, value),
            type=value_type,
        )


# Products --------------------------------------------------------------------------------------------------------
# (name, slug, brand, categories, price, sale price, shape, material, colours, sizes, delivery time, stock)
# With colours and sizes the product has a variant for each pair; otherwise colours holds its one colour.

PRODUCTS = [
    ("Linen Summer Dress", "linen-summer-dress", "Fjordline", ["women"], 89, None, "dress", "Linen",
     ["Sand", "Sage", "Navy"], ["S", "M", "L"], fast, 6),
    ("Organic Cotton Tee", "organic-cotton-tee", "Maple & Co", ["women"], 24.90, None, "tee", "Cotton",
     ["White", "Black", "Coral"], ["XS", "S", "M", "L"], fast, 12),
    ("High-Waist Jeans", "high-waist-jeans", "Northwind Supply", ["women"], 79, None, "trousers", "Denim",
     ["Indigo"], [], fast, 15),
    ("Merino Cardigan", "merino-cardigan", "Atelier Lumen", ["women"], 119, None, "coat", "Wool",
     ["Burgundy"], [], medium, 4),
    ("Pleated Midi Skirt", "pleated-midi-skirt", "Fjordline", ["women"], 69, None, "skirt", "Polyester",
     ["Mustard"], [], fast, 9),
    ("Striped Breton Top", "striped-breton-top", "Maple & Co", ["women", "sale"], 39, 27, "tee", "Cotton",
     ["Stripes"], [], fast, 20),
    ("Oxford Shirt", "oxford-shirt", "Northwind Supply", ["men"], 59, None, "shirt", "Cotton",
     ["Light blue", "White"], ["S", "M", "L", "XL"], fast, 8),
    ("Hooded Sweatshirt", "hooded-sweatshirt", "Maple & Co", ["men"], 64, None, "hoodie", "Cotton",
     ["Grey", "Forest"], ["M", "L", "XL"], fast, 7),
    ("Chino Trousers", "chino-trousers", "Northwind Supply", ["men"], 74, None, "trousers", "Cotton",
     ["Camel"], [], fast, 11),
    ("Wool Overcoat", "wool-overcoat", "Atelier Lumen", ["men"], 289, None, "coat", "Wool",
     ["Navy"], [], slow, 2),
    ("Quilted Vest", "quilted-vest", "Fjordline", ["men"], 89, None, "vest", "Polyester",
     ["Olive"], [], fast, 6),
    ("Rain Jacket", "rain-jacket", "Fjordline", ["men", "sale"], 129, 89, "coat", "Polyester",
     ["Mustard"], [], fast, 5),
    ("Canvas Sneaker", "canvas-sneaker", "Kestrel Footwear", ["shoes"], 69, None, "sneaker", "Canvas",
     ["White"], [f"EU {n}" for n in range(38, 45)], fast, 4),
    ("Trail Runner", "trail-runner", "Kestrel Footwear", ["shoes"], 119, None, "sneaker", "Polyester",
     ["Forest"], [], medium, 6),
    ("Leather Chelsea Boot", "leather-chelsea-boot", "Kestrel Footwear", ["shoes"], 159, None, "boot", "Leather",
     ["Brown"], [f"EU {n}" for n in range(40, 46)], medium, 3),
    ("Suede Loafer", "suede-loafer", "Atelier Lumen", ["shoes"], 129, None, "loafer", "Suede",
     ["Camel"], [], medium, 5),
    ("Espadrille", "espadrille", "Kestrel Footwear", ["shoes", "sale"], 49, 29, "loafer", "Canvas",
     ["Navy"], [], fast, 10),
    ("Leather Belt", "leather-belt", "Northwind Supply", ["accessories"], 45, None, "belt", "Leather",
     ["Brown"], [], fast, 18),
    ("Wool Scarf", "wool-scarf", "Atelier Lumen", ["accessories"], 55, None, "scarf", "Wool",
     ["Burgundy"], [], fast, 9),
    ("Knit Beanie", "knit-beanie", "Maple & Co", ["accessories"], 29, None, "beanie", "Wool",
     ["Mustard"], [], fast, 16),
    ("Cotton Socks, 3 pairs", "cotton-socks", "Maple & Co", ["accessories"], 19, None, "socks", "Cotton",
     ["Grey"], [], fast, 30),
    ("Sunglasses", "sunglasses", "Atelier Lumen", ["accessories"], 99, None, "sunglasses", "Polyester",
     ["Tortoise"], [], fast, 4),
    ("Straw Hat", "straw-hat", "Fjordline", ["accessories", "sale"], 45, 29, "hat", "Canvas",
     ["Natural"], [], fast, 1),
    ("Personalised Tote Bag", "personalised-tote-bag", "Maple & Co", ["accessories"], 35, None, "bag", "Canvas",
     ["Natural"], [], medium, 0),
    ("Shirt Dress", "shirt-dress", "Fjordline", ["women"], 79, None, "dress", "Cotton",
     ["Light blue", "White"], ["XS", "S", "M", "L"], fast, 5),
    ("Wide-Leg Linen Trousers", "wide-leg-linen-trousers", "Fjordline", ["women"], 85, None, "trousers", "Linen",
     ["Sand"], [], fast, 8),
    ("Denim Jacket", "denim-jacket", "Northwind Supply", ["women"], 99, None, "coat", "Denim",
     ["Indigo"], [], fast, 6),
    ("Wrap Blouse", "wrap-blouse", "Atelier Lumen", ["women"], 69, None, "shirt", "Polyester",
     ["Coral"], [], medium, 7),
    ("Cable Knit Jumper", "cable-knit-jumper", "Maple & Co", ["women"], 95, None, "jumper", "Wool",
     ["Natural"], [], fast, 5),
    ("Denim Mini Skirt", "denim-mini-skirt", "Northwind Supply", ["women", "sale"], 55, 39, "skirt", "Denim",
     ["Black"], [], fast, 9),
    ("Trench Coat", "trench-coat", "Atelier Lumen", ["women"], 229, None, "coat", "Cotton",
     ["Camel"], [], slow, 3),
    ("Ribbed Tank Top", "ribbed-tank-top", "Maple & Co", ["women"], 19.90, None, "vest", "Cotton",
     ["White"], [], fast, 25),
    ("Turtleneck Jumper", "turtleneck-jumper", "Atelier Lumen", ["women"], 109, None, "jumper", "Wool",
     ["Grey"], [], medium, 4),
    ("Linen Shirt", "linen-shirt", "Fjordline", ["men"], 69, None, "shirt", "Linen",
     ["White", "Sand"], ["M", "L", "XL"], fast, 6),
    ("Merino Crew Jumper", "merino-crew-jumper", "Atelier Lumen", ["men"], 115, None, "jumper", "Wool",
     ["Navy"], [], medium, 5),
]

# Sold out: one variant of each product with variants, the last size in the last colour, and for the Linen Summer
# Dress size M, Navy. The Trail Runner is sold out, so its page offers the back-in-stock form instead of the cart
# button.
SOLD_OUT = {"linen-summer-dress": ("M", "Navy")}
SOLD_OUT_PRODUCT = "trail-runner"
LIST_VARIANTS = "oxford-shirt"



def sold_out(slug: str, size: str, colour: str, sizes: list[str], colours: list[str]) -> bool:
    """Whether the variant of the given size and colour is out of stock (see SOLD_OUT above)."""
    return (size, colour) == SOLD_OUT.get(slug, (sizes[-1], colours[-1]))


products = {}
for position, (name, slug, brand, cats, price, sale, shape, material, colours, sizes, delivery, stock) in enumerate(
    PRODUCTS
):
    product = Product.objects.create(
        name=name, slug=slug, sku=f"DS-{position + 1:03d}", price=price, tax=vat, active=True,
        manufacturer=brands[brand],
        short_description=f"<p>{name} by {brand}, made of {material.lower()}.</p>",
        description=(
            f"<p>The {name.lower()} is part of the invented {brand} collection of this demo shop. "
            f"Material: {material}.</p><p>Nothing here is real: the product, the brand and the picture are made up "
            "to show what LFS can do.</p>"
        ),
        for_sale=sale is not None, for_sale_price=sale or 0.0,
        manual_delivery_time=delivery is not fast, delivery_time=delivery,
        manage_stock_amount=not sizes and slug != "personalised-tote-bag",
        stock_amount=0 if sizes or slug == SOLD_OUT_PRODUCT else stock,
        weight=0.5,
    )
    product.property_groups.add(clothing)
    for cat in cats:
        categories[cat].products.add(product)
    set_value(product, "Material", material, PROPERTY_VALUE_TYPE_FILTER, PROPERTY_VALUE_TYPE_DISPLAY)

    if not sizes:
        set_value(product, "Colour", colours[0], PROPERTY_VALUE_TYPE_FILTER)
        add_picture(product, shape, colours[0])
    else:
        product.sub_type = PRODUCT_WITH_VARIANTS
        # The Oxford Shirt lists its variants in a table; the others choose size and colour in select boxes.
        product.variants_display_type = LIST if slug == LIST_VARIANTS else SELECT
        add_picture(product, shape, colours[0])
        variant_position = 0
        for colour in colours:
            for size in sizes:
                variant_position += 10
                variant = Product.objects.create(
                    name="", slug=f"{slug}-{size.lower().replace(' ', '-')}-{colour.lower().replace(' ', '-')}",
                    parent=product, sub_type=VARIANT, active=True,
                    sku=f"{product.sku}-{colour[:3].upper()}-{size.removeprefix('EU ')}",
                    active_sku=True, active_images=True, variant_position=variant_position, price=price,
                    manage_stock_amount=True,
                    stock_amount=0 if sold_out(slug, size, colour, sizes, colours) else stock + random.randint(-2, 4),
                )
                set_value(variant, "Size", size, PROPERTY_VALUE_TYPE_VARIANT, PROPERTY_VALUE_TYPE_FILTER)
                set_value(variant, "Colour", colour, PROPERTY_VALUE_TYPE_VARIANT, PROPERTY_VALUE_TYPE_FILTER)
                add_picture(variant, shape, colour)
                if product.default_variant is None:
                    product.default_variant = variant
        product.save()
    products[slug] = product

# The socks are sold by the pack of three and show their base price per pair below the price.
socks = products["cotton-socks"]
socks.price_unit = "pack"
socks.active_base_price = CHOICES_YES
socks.base_price_unit = "pair"
socks.base_price_amount = 3
socks.save()
for name in ["pack", "pair"]:  # the product form offers the shop's units
    Unit.objects.get_or_create(name=name, defaults={"position": Unit.objects.count() * 10 + 10})

# A configurable product: the customer chooses the print, and the gift wrap costs extra.
tote = products["personalised-tote-bag"]
tote.sub_type = CONFIGURABLE_PRODUCT
tote.save()
personalisation = PropertyGroup.objects.create(name="Personalisation")
personalisation.products.add(tote)
for position, (name, kind, options) in enumerate(
    [
        ("Print", PROPERTY_SELECT_FIELD, [("Plain", 0.0), ("Initials", 5.0), ("Small logo", 8.0)]),
        ("Gift wrap", PROPERTY_SELECT_FIELD, [("No", 0.0), ("Yes", 3.5)]),
        ("Initials", PROPERTY_TEXT_FIELD, []),
    ]
):
    prop = Property.objects.create(name=name, title=name, type=kind, configurable=True, position=position)
    GroupsPropertiesRelation.objects.create(group=personalisation, property=prop, position=(position + 1) * 10)
    for i, (option, option_price) in enumerate(options):
        PropertyOption.objects.create(property=prop, name=option, price=option_price, position=(i + 1) * 10)
    if options:
        ProductPropertyValue.objects.create(
            product=tote, property=prop, property_group=personalisation, value=str(prop.options.first().id),
            type=PROPERTY_VALUE_TYPE_DEFAULT,
        )

# Accessories and related products
for slug, accessories in {
    "linen-summer-dress": ["leather-belt", "straw-hat", "sunglasses"],
    "wool-overcoat": ["wool-scarf", "knit-beanie", "leather-chelsea-boot"],
    "oxford-shirt": ["leather-belt", "chino-trousers"],
    "canvas-sneaker": ["cotton-socks"],
}.items():
    for position, accessory in enumerate(accessories):
        ProductAccessories.objects.create(product=products[slug], accessory=products[accessory], position=position)
for slug, related in {
    "organic-cotton-tee": ["striped-breton-top", "high-waist-jeans"],
    "high-waist-jeans": ["organic-cotton-tee", "canvas-sneaker"],
    "hooded-sweatshirt": ["chino-trousers", "trail-runner"],
    "suede-loafer": ["espadrille", "leather-chelsea-boot"],
}.items():
    products[slug].related_products.add(*(products[r] for r in related))

for position, slug in enumerate(["linen-summer-dress", "wool-overcoat", "canvas-sneaker", "personalised-tote-bag"]):
    FeaturedProduct.objects.create(product=products[slug], position=position)
for position, slug in enumerate(["organic-cotton-tee", "oxford-shirt", "canvas-sneaker"]):
    Topseller.objects.create(product=products[slug], position=position)

# Voucher, pages, footer, reviews ---------------------------------------------------------------------------------

welcome = VoucherGroup.objects.create(name="Welcome")
Voucher.objects.create(number=VOUCHER, group=welcome, kind_of=PERCENTAGE, value=10, tax=vat, limit=None)

for title, slug, body in [
    ("Imprint", "imprint", "<p>Demo GmbH, Example Street 1, 12345 Example Town. This shop is a demo of LFS.</p>"),
    ("Terms and Conditions", "terms-and-conditions",
     "<p>Orders in this demo shop are not real: nothing is shipped and nothing is paid.</p>"),
    ("Privacy", "privacy", "<p>The demo stores what you enter only until it is reset.</p>"),
    # The default theme links "*inc. VAT" below every price to /page/versandkosten, whatever the language.
    ("Shipping", "versandkosten", f"<p>Standard shipping costs 4.90 EUR. Use the voucher code <strong>{VOUCHER}</strong>"
                             " for 10 % off your first order.</p>"),
]:
    Page.objects.update_or_create(slug=slug, defaults={"title": title, "body": body, "active": True})

for name in ["About us", "Shipping", "Contact"]:
    StaticBlock.objects.get_or_create(name=name, defaults={"html": f"<p>{name} information.</p>"})

footer = ActionGroup.objects.get(name="Footer")
footer.actions.all().delete()  # lfs_init's links, replaced by the pages above
for i, (title, slug) in enumerate([("Imprint", "imprint"), ("Terms and Conditions", "terms-and-conditions"),
                                   ("Privacy", "privacy"), ("Shipping", "versandkosten")]):
    Action.objects.create(group=footer, title=title, link=f"/page/{slug}/", position=i, active=True)

product_type = ContentType.objects.get_for_model(Product)
for slug, name, score, comment in [
    ("linen-summer-dress", "Erika", 5, "Light and comfortable, perfect for summer evenings."),
    ("linen-summer-dress", "Anna", 4, "Lovely colour. I took a size larger than usual."),
    ("organic-cotton-tee", "Max", 5, "Soft fabric that keeps its shape after washing."),
    ("canvas-sneaker", "Lukas", 4, "Comfortable from day one."),
    ("wool-overcoat", "Jonas", 5, "Warm, well cut and worth the price."),
    ("oxford-shirt", "Paul", 3, "Good shirt, the sleeves are a bit long for me."),
]:
    review = Review.objects.create(
        content_type=product_type, content_id=products[slug].id, user_name=name,
        user_email=f"{name.lower()}@example.com", comment=comment, score=score, active=True,
    )
    Review.objects.filter(pk=review.pk).update(creation_date=NOW - datetime.timedelta(days=random.randint(3, 60)))

# Orders over the last months, for the dashboard ------------------------------------------------------------------

CUSTOMERS = [
    ("Max", "Mustermann", "Musterstraße 1", "10115", "Berlin", germany),
    ("Erika", "Musterfrau", "Beispielweg 7", "20095", "Hamburg", germany),
    ("Hans", "Beispiel", "Probegasse 3", "80331", "München", germany),
    ("Lisa", "Testmann", "Demoallee 12", "50667", "Köln", germany),
    ("John", "Doe", "1 Example Street", "10001", "New York", None),
    ("Jane", "Doe", "22 Sample Avenue", "94105", "San Francisco", None),
    ("Otto", "Normal", "Hauptstraße 5", "60311", "Frankfurt", germany),
    ("Mia", "Muster", "Ringstraße 9", "70173", "Stuttgart", germany),
]
usa = Country.objects.get(code="us")
sellable = [p for p in products.values() if p.slug != "personalised-tote-bag"]
weights = [6 if p.slug in ("organic-cotton-tee", "linen-summer-dress", "canvas-sneaker", "oxford-shirt") else 1
           for p in sellable]
address_type = ContentType.objects.get_for_model(Address)

for n in range(40):
    first, last, street, zip_code, city, country = random.choice(CUSTOMERS)
    created = NOW - datetime.timedelta(days=random.randint(0, 150) if n >= 6 else random.randint(0, 3),
                                       hours=random.randint(0, 12), minutes=random.randint(0, 59))
    address = Address.objects.create(
        firstname=first, lastname=last, line1=street, zip_code=zip_code, city=city,
        state="" if country else "NY", country=country or usa,
        email=f"{first.lower()}.{last.lower()}@example.com",
    )
    chosen = random.choices(sellable, weights=weights, k=random.randint(1, 3))
    lines = []
    for product in dict.fromkeys(chosen):  # each product once
        item = product.variants.filter(stock_amount__gt=0).order_by("?").first() if product.variants.exists() \
            else product
        amount = random.randint(1, 2)
        gross = product.for_sale_price if product.for_sale else product.price
        lines.append((item, product, amount, gross))
    total = sum(amount * gross for _, _, amount, gross in lines) + standard.price
    state = SUBMITTED if n < 3 else PAID if n < 6 else random.choice([SENT, SENT, SENT, CLOSED, CLOSED, CANCELED])
    order = Order.objects.create(
        number=f"{10001 + n}", state=state, price=round(total, 2), tax=round(total - total / 1.19, 2),
        customer_firstname=first, customer_lastname=last, customer_email=address.email,
        sa_content_type=address_type, sa_object_id=address.id, ia_content_type=address_type, ia_object_id=address.id,
        shipping_method=standard, shipping_price=standard.price, shipping_tax=round(standard.price * 0.19 / 1.19, 2),
        payment_method=random.choice([prepayment, prepayment, cash]),
    )
    for item, product, amount, gross in lines:
        net = round(gross / 1.19, 2)
        OrderItem.objects.create(
            order=order, product=item, product_amount=amount, product_sku=item.get_sku(),
            product_name=product.name, product_price_gross=gross, product_price_net=net,
            product_tax=round(gross - net, 2), price_gross=round(gross * amount, 2), price_net=round(net * amount, 2),
            tax=round((gross - net) * amount, 2),
        )
    Order.objects.filter(pk=order.pk).update(created=created, state_modified=created)
    Address.objects.filter(pk=address.pk).update(order=order)

# The order number generator continues after the sample orders.
from lfs_order_numbers.models import OrderNumberGenerator  # noqa: E402

OrderNumberGenerator.objects.filter(id="order_number").update(last=10000 + 40)

# Products exist for half a year, so the dashboard's shelf warmers have something to show.
Product.objects.update(creation_date=NOW - datetime.timedelta(days=180))

User.objects.filter(username="admin").delete()
User.objects.create_superuser("admin", "admin@example.com", "admin")
print("seeded")
