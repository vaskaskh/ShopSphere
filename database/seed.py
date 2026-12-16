from __future__ import annotations

import os
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select

from database.db import db, transaction
from models.discount import Discount
from models.product import Category, Product
from models.user import User
from utils.helpers import utcnow


def img(photo_id: str, width: int = 900) -> str:
    return f"https://images.unsplash.com/photo-{photo_id}?w={width}&q=80&auto=format&fit=crop"


CATEGORIES = (
    ("clothing", "ტანსაცმელი", "მინიმალისტური გარდერობი ყოველდღიურობისთვის", img("1434389677669-e08b4cac3105")),
    ("footwear", "ფეხსაცმელი", "კომფორტი და სტილი ყოველ ნაბიჯზე", img("1608231387042-66d1773070a5")),
    ("accessories", "აქსესუარები", "ჩანთები, საათები და დეტალები, რომლებიც სახეს ქმნის", img("1584917865442-de89df76afd3")),
    ("electronics", "ელექტრონიკა", "ტექნოლოგია, რომელიც ცხოვრებას ამარტივებს", img("1505740420928-5e560c06d30e")),
    ("home", "სახლი და დეკორი", "მყუდრო სივრცე დეტალებით", img("1507473885765-e6ed057f782c")),
    ("beauty", "სილამაზე და მოვლა", "შრატები, კრემები და კანის მოვლის საშუალებები", img("1631729371254-42c2892f0e6e")),
)

PRODUCTS = (
    ("clothing", "ბამბის კლასიკური მაისური", "Essentials", "49.00", 0, 42, True, "1521572163474-6864f9cf17ab",
     "100% ორგანული ბამბისგან დამზადებული თეთრი მაისური რბილი ქსოვილით. თავისუფალი ჭრა, გამძლე ნაკერები — იდეალური ფუძე ნებისმიერი გარდერობისთვის."),
    ("clothing", "ოვერსაიზ მაისური „Urban“", "Essentials", "59.00", 15, 30, False, "1583743814966-8936f5b7be1a",
     "მკვრივი ბამბის ოვერსაიზ მაისური თანამედროვე სილუეტით. ფერი არ ხუნდება რეცხვის შემდეგაც."),
    ("clothing", "ტყავის ქურთუკი „Noir“", "Atelier", "649.00", 20, 8, True, "1551028719-00167b16eac5",
     "ნატურალური ტყავის ქურთუკი კლასიკური ბაიკერის ჭრით. შიდა სატინის სარჩული, ლითონის ელვა-შესაკრავები და ორი შიდა ჯიბე."),
    ("clothing", "ჯინსის ქურთუკი", "Denim Co.", "219.00", 0, 15, False, "1591047139829-d91aecb6caea",
     "მკვრივი დენიმის უნივერსალური ქურთუკი. ერგება როგორც ზაფხულის საღამოებს, ისე შემოდგომის დღეებს."),
    ("footwear", "სპორტული სნიკერსი „Velocity“", "Stride", "329.00", 10, 25, True, "1544441893-675973e31985",
     "მსუბუქი სარბენი სნიკერსი სუნთქვადი ბადით და ამორტიზაციის ძირით. ყოველდღიური ვარჯიშისა და ქალაქისთვის."),
    ("footwear", "თეთრი ტყავის სნიკერსი", "Stride", "289.00", 0, 18, False, "1608231387042-66d1773070a5",
     "მინიმალისტური თეთრი სნიკერსი ნატურალური ტყავისგან. ხელით შეკერილი ძირი და რბილი შიდა საფენი."),
    ("footwear", "ზამშის ლოფერები „Verde“", "Canvas Lab", "159.00", 25, 3, False, "1560343090-f0409e92791a",
     "ნატურალური ზამშის ლოფერები მწვანე ფერში, რბილი ტყავის სარჩულით. ელეგანტური არჩევანი როგორც ოფისისთვის, ისე ყოველდღიურობისთვის."),
    ("footwear", "სარბენი ფეხსაცმელი „Air Flow“", "Stride", "379.00", 0, 12, True, "1491553895911-0055eca6402d",
     "პროფესიონალური სარბენი ფეხსაცმელი რეაქტიული ქაფის ძირით. მაქსიმალური ენერგიის დაბრუნება ყოველ ნაბიჯზე."),
    ("accessories", "მინიმალისტური საათი „Lumen“", "Nordic Time", "459.00", 0, 10, True, "1523275335684-37898b6baf30",
     "სკანდინავიური დიზაინის საათი საფირონის მინით, იაპონური კვარცის მექანიზმით და ნატურალური ტყავის სამაჯურით. წყალგაუმტარი 5 ATM."),
    ("accessories", "ტყავის ჩანთა „Margo“", "Atelier", "389.00", 15, 9, True, "1584917865442-de89df76afd3",
     "ხელნაკეთი ჩანთა იტალიური ტყავისგან. ერთი მთავარი განყოფილება, შიდა ჯიბე ელვით და მოსახსნელი სამხრე."),
    ("accessories", "ტყავის ჩანთა „Terra“", "Atelier", "299.00", 0, 14, False, "1590874103328-eac38a683ce7",
     "თბილი ტერაკოტის ფერის ჩანთა ბუნებრივი ტყავისგან, ოქროსფერი შესაკრავით. კომპაქტური, მაგრამ ტევადი ყოველდღიური აქსესუარი."),
    ("accessories", "მზის სათვალე „Riviera“", "Solare", "189.00", 30, 20, False, "1572635196237-14b3f281503f",
     "პოლარიზებული ლინზები 100% UV დაცვით და მსუბუქი აცეტატის ჩარჩო. ქეისი და საწმენდი ქსოვილი შედის კომპლექტში."),
    ("electronics", "უსადენო ყურსასმენი „Studio Pro“", "Sonique", "549.00", 10, 16, True, "1505740420928-5e560c06d30e",
     "ხმაურის აქტიური ჩახშობა, 40 საათი ბატარეა და სტუდიური ხარისხის ხმა. რბილი ყურის ბალიშები ხანგრძლივი მოსმენისთვის."),
    ("electronics", "ჭკვიანი საათი „Pulse“", "Sonique", "699.00", 0, 11, True, "1546868871-7041f2a55e12",
     "გულისცემის, ძილისა და ვარჯიშის მონიტორინგი, GPS და 7-დღიანი ბატარეა. თავსებადია iOS-თან და Android-თან."),
    ("electronics", "სმარტფონი „Nova X“", "Nova", "2199.00", 5, 6, False, "1511707171634-5f897ff02aa9",
     "6.4-დიუმიანი OLED ეკრანი, სამმაგი კამერა და მთელი დღის ბატარეა. 256 GB მეხსიერება."),
    ("electronics", "პორტატული დინამიკი „Boom“", "Sonique", "249.00", 20, 22, False, "1545127398-14699f92334b",
     "360° ხმა, წყალგაუმტარი კორპუსი (IPX7) და 12 საათი უწყვეტი მუშაობა. იდეალურია ბუნებაში გასასვლელად."),
    ("electronics", "მომენტალური კამერა „Retro“", "Lumio", "319.00", 0, 2, False, "1526170375885-4d8ecf77b99f",
     "მომენტალური ფოტოები ვინტაჟური ესთეტიკით. ავტომატური ექსპოზიცია და ჩაშენებული ფლეში."),
    ("electronics", "ულტრათხელი ლეპტოპი „Air 14“", "Nova", "3499.00", 8, 5, True, "1496181133206-80ce9b88a853",
     "14-დიუმიანი Retina ეკრანი, 16 GB RAM, 512 GB SSD და 18 საათი ბატარეა. წონა — მხოლოდ 1.2 კგ."),
    ("home", "მაგიდის ნათურა „Arc“", "Casa", "179.00", 0, 13, False, "1507473885765-e6ed057f782c",
     "მინიმალისტური მაგიდის ნათურა თბილი LED შუქით და რეგულირებადი სიკაშკაშით."),
    ("home", "დიზაინერული სავარძელი „Oslo“", "Casa", "899.00", 15, 4, True, "1567538096630-e0c55bd6374c",
     "სკანდინავიური სტილის სავარძელი მუხის ფეხებით და გამძლე ტექსტილის გადასაკრავით."),
    ("home", "კერამიკული ფინჯნების ნაკრები", "Casa", "69.00", 0, 35, False, "1514228742587-6b1558fcca3d",
     "ხელით დამზადებული კერამიკის ფინჯნები (4 ცალი). შესაფერისია ჭურჭლის სარეცხი მანქანისთვის."),
    ("home", "ხის სკამი „Nord“", "Casa", "259.00", 10, 7, False, "1503602642458-232111445657",
     "მასიური მუხის სკამი ერგონომიული საზურგით. ბუნებრივი ზეთით დამუშავებული ზედაპირი."),
    ("beauty", "სახის შრატი „Ambre Glow“", "Maison Lys", "129.00", 0, 19, True, "1611930022073-b7a4ba5fcccd",
     "ვიტამინ C-ითა და ჰიალურონის მჟავით გამდიდრებული შრატი, რომელიც კანს ანათებს და ატენიანებს. 30 მლ, მინის პიპეტით."),
    ("beauty", "დამატენიანებელი კრემი „Fleur Blanche“", "Maison Lys", "89.00", 20, 16, False, "1620916566398-39f1143ab7be",
     "მსუბუქი ტექსტურის დღის კრემი თეთრი ყვავილების ექსტრაქტით. სწრაფად შეიწოვება და კანს 24 საათით ატენიანებს. 50 მლ."),
    ("beauty", "კანის მოვლის ნაკრები", "Pure Skin", "139.00", 0, 0, False, "1631729371254-42c2892f0e6e",
     "დასაბანი გელი, ტონერი და დამატენიანებელი კრემი ბუნებრივი ინგრედიენტებით. ყველა ტიპის კანისთვის."),
)

DISCOUNTS = (
    ("SAVE10", "10% ფასდაკლება 100 ₾-ზე მეტ შეკვეთაზე", "percentage", "10", "100", 365),
    ("WELCOME20", "20 ₾ ფასდაკლება პირველ შეკვეთაზე", "fixed", "20", "80", 365),
    ("SPHERE25", "25% ფასდაკლება 300 ₾-დან", "percentage", "25", "300", 90),
    ("SUMMER50", "ვადაგასული სადემონსტრაციო კუპონი", "fixed", "50", "200", -10),
)


def seed(only_if_empty: bool = False) -> str:
    if only_if_empty and db.session.scalar(select(func.count(Product.id))):
        return "ბაზაში მონაცემები უკვე არსებობს — seed გამოტოვებულია."

    now = utcnow()
    created = {"categories": 0, "products": 0, "discounts": 0, "users": 0}
    with transaction():
        categories: dict[str, Category] = {}
        for order, (slug, name, description, image) in enumerate(CATEGORIES):
            category = db.session.scalar(select(Category).where(Category.slug == slug))
            if category is None:
                category = Category(slug=slug)
                db.session.add(category)
                created["categories"] += 1
            category.name, category.description, category.image_url, category.sort_order = name, description, image, order
            categories[slug] = category
        db.session.flush()

        for index, (cat, name, brand, price, sale, stock, featured, photo, description) in enumerate(PRODUCTS):
            product = db.session.scalar(select(Product).where(Product.name == name))
            if product is None:
                product = Product(name=name, created_at=now - timedelta(days=len(PRODUCTS) - index))
                db.session.add(product)
                created["products"] += 1
            product.brand = brand
            product.price = Decimal(price)
            product.sale_percent = sale
            product.stock = stock
            product.is_featured = featured
            product.is_active = True
            product.image_url = img(photo)
            product.description = description
            product.category = categories[cat]

        for code, description, kind, value, min_order, days in DISCOUNTS:
            discount = db.session.scalar(select(Discount).where(Discount.code == code))
            if discount is None:
                discount = Discount(code=code)
                db.session.add(discount)
                created["discounts"] += 1
            discount.description = description
            discount.discount_type = kind
            discount.value = Decimal(value)
            discount.min_order = Decimal(min_order)
            discount.expires_at = now + timedelta(days=days)
            discount.is_active = True

        admin_email = os.environ.get("ADMIN_EMAIL", "admin@shopsphere.ge").lower()
        admin_password = os.environ.get("ADMIN_PASSWORD", "Admin12345")
        accounts = (
            (admin_email, "ადმინისტრატორი ShopSphere", admin_password, "admin"),
            ("demo@shopsphere.ge", "ნინო ბერიძე", "Demo12345", "customer"),
        )
        for email, full_name, password, role in accounts:
            user = db.session.scalar(select(User).where(User.email == email))
            if user is None:
                user = User(email=email, full_name=full_name, role=role)
                user.password = password
                db.session.add(user)
                created["users"] += 1
    return (
        f"Seed დასრულდა: კატეგორიები +{created['categories']}, პროდუქტები +{created['products']}, "
        f"კუპონები +{created['discounts']}, მომხმარებლები +{created['users']}."
    )
