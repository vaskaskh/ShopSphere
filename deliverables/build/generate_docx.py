from __future__ import annotations

import json
import sys
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

sys.path.insert(0, str(Path(__file__).parent))
from docx_lib import Coursework, set_run_font

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "screenshots"
FIGS = ROOT / "figures"
RESULTS = json.loads((ROOT / "build" / "results.json").read_text(encoding="utf-8"))

ACCESS = "(მიმართვის თარიღი: 06.12.2026)"
REFS = {
    "python": f"Python Software Foundation. Python 3.13 Documentation. https://docs.python.org/3.13/ {ACCESS}",
    "flask": f"Pallets Projects. Flask Documentation (3.1.x). https://flask.palletsprojects.com/en/stable/ {ACCESS}",
    "sqlalchemy": f"SQLAlchemy Project. SQLAlchemy 2.x Documentation. https://docs.sqlalchemy.org/ {ACCESS}",
    "postgresql": f"The PostgreSQL Global Development Group. PostgreSQL Documentation. https://www.postgresql.org/docs/current/ {ACCESS}",
    "neon": f"Neon Inc. Neon Documentation — Serverless Postgres. https://neon.com/docs/introduction {ACCESS}",
    "mobbin": f"Mobbin. UI & UX Design Reference Library. https://mobbin.com/ {ACCESS}",
    "dribbble": f"Dribbble. E-commerce Design Inspiration. https://dribbble.com/tags/ecommerce {ACCESS}",
    "jinja": f"Pallets Projects. Jinja Documentation. https://jinja.palletsprojects.com/ {ACCESS}",
    "psycopg": f"Psycopg Team. Psycopg 3 Documentation. https://www.psycopg.org/psycopg3/docs/ {ACCESS}",
    "migrate": f"Grinberg M. Flask-Migrate Documentation. https://flask-migrate.readthedocs.io/ {ACCESS}",
    "alembic": f"SQLAlchemy Project. Alembic Documentation. https://alembic.sqlalchemy.org/ {ACCESS}",
    "pytest": f"pytest-dev. pytest Documentation. https://docs.pytest.org/en/stable/ {ACCESS}",
    "werkzeug": f"Pallets Projects. Werkzeug — Security Helpers. https://werkzeug.palletsprojects.com/en/stable/utils/ {ACCESS}",
    "owasp_csrf": f"OWASP Foundation. Cross-Site Request Forgery Prevention Cheat Sheet. https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html {ACCESS}",
    "owasp_pwd": f"OWASP Foundation. Password Storage Cheat Sheet. https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html {ACCESS}",
    "dotenv": f"python-dotenv. python-dotenv Documentation. https://pypi.org/project/python-dotenv/ {ACCESS}",
    "mermaid": f"Mermaid. Mermaid Diagramming and Charting Tool — Documentation. https://mermaid.js.org/ {ACCESS}",
    "gof": "Gamma E., Helm R., Johnson R., Vlissides J. Design Patterns: Elements of Reusable Object-Oriented Software. Addison-Wesley, 1994.",
    "decimal": f"Python Software Foundation. decimal — Decimal fixed-point and floating-point arithmetic. https://docs.python.org/3/library/decimal.html {ACCESS}",
    "functools": f"Python Software Foundation. functools — Higher-order functions and operations on callable objects. https://docs.python.org/3/library/functools.html {ACCESS}",
    "pg_lock": f"The PostgreSQL Global Development Group. Explicit Locking (SELECT … FOR UPDATE). https://www.postgresql.org/docs/current/explicit-locking.html {ACCESS}",
    "flask_testing": f"Pallets Projects. Testing Flask Applications. https://flask.palletsprojects.com/en/stable/testing/ {ACCESS}",
    "playwright": f"Microsoft. Playwright for Python Documentation. https://playwright.dev/python/ {ACCESS}",
    "render": f"Render. Deploy a Flask App. https://render.com/docs/deploy-flask {ACCESS}",
    "gunicorn": f"Gunicorn. Gunicorn — WSGI HTTP Server Documentation. https://docs.gunicorn.org/ {ACCESS}",
    "mdn": f"Mozilla. MDN Web Docs — CSS Grid Layout. https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_grid_layout {ACCESS}",
}

cw = Coursework(REFS)
doc = cw.doc
C = WD_ALIGN_PARAGRAPH.CENTER


def title_line(text, size=14, bold=False, align=C, before=0, after=6):
    para = doc.add_paragraph()
    para.alignment = align
    pf = para.paragraph_format
    pf.first_line_indent = Cm(0)
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.15
    set_run_font(para.add_run(text), size=size, bold=bold)
    return para


title_line("საქართველოს ტექნიკური უნივერსიტეტი", 16, True, after=4)
title_line("[ფაკულტეტის დასახელება]", 14, after=4)
title_line("[საგანმანათლებლო პროგრამის დასახელება]", 14, after=0)
title_line("საკურსო სამუშაო", 20, True, before=80, after=20)
title_line("თემა:", 14, True, after=4)
title_line("„ელექტრონული კომერციის მართვის სისტემის შემუშავება Python-ის გამოყენებით“", 16, True, after=16)
title_line("პროექტი: ShopSphere", 14, after=0)
R = WD_ALIGN_PARAGRAPH.LEFT
for i, line in enumerate((
    "სტუდენტი: [სახელი და გვარი]",
    "პროგრამის კოდი / ჯგუფი: [პროგრამის კოდი]",
    "ხელმძღვანელი: [სახელი, გვარი, თანამდებობა]",
)):
    para = title_line(line, 13, align=R, before=70 if i == 0 else 0, after=6)
    para.paragraph_format.left_indent = Cm(6.0)
title_line("თბილისი 2026", 14, True, before=80, after=0)

cw.toc()

cw.h1("საკურსო სამუშაოს დავალება", numbered=False)
cw.p("**თემა:** „ელექტრონული კომერციის მართვის სისტემის შემუშავება Python-ის გამოყენებით“ (პროექტი ShopSphere).", indent=False)
cw.p("**დავალების შინაარსი.** უნდა შემუშავდეს ვებ-აპლიკაცია ონლაინ მაღაზიისთვის. მასში იქნება პროდუქტების კატალოგი, "
     "მომხმარებლის რეგისტრაცია და ავტორიზაცია, კალათა, ფასდაკლებები და კუპონები, შეკვეთის გაფორმება და "
     "ადმინისტრატორის მართვის პანელი. სისტემამ უნდა გამოიყენოს რელაციური მონაცემთა ბაზა და იმუშაოს ქართულ ენაზე. "
     "პროექტში უნდა გამოჩნდეს შემდეგი ათი საუნივერსიტეტო მოთხოვნა:", indent=False)
cw.bullets([
    "პროცედურული პროგრამირება: დამოუკიდებელი ფუნქციები გამოთვლებისა და ვალიდაციისთვის;",
    "ობიექტზე ორიენტირებული პროგრამირება: კლასები, ინკაფსულაცია, მემკვიდრეობა, აბსტრაქცია, პოლიმორფიზმი;",
    "ფუნქციური პროგრამირება: lambda, map(), filter(), reduce();",
    "მონაცემთა ბაზა: ცხრილები, კავშირები, შეზღუდვები, ტრანზაქციები;",
    "გამონაკლისების დამუშავება: try / except / finally და საკუთარი გამონაკლისები;",
    "ფაილებთან მუშაობა: JSON ფორმატში ექსპორტი და იმპორტი;",
    "მოდულური სტრუქტურა: პაკეტები და ფენებად დაყოფა;",
    "მონაცემთა სტრუქტურები: list, tuple, dict, set;",
    "ავტომატური ტესტირება Pytest-ით;",
    "ქართულენოვანი დოკუმენტაცია.",
], numbered=True)
cw.p("**მოსალოდნელი შედეგი:** მომუშავე აპლიკაცია, რომელსაც აქვს ღრუბლოვანი PostgreSQL ბაზა, ავტომატური ტესტები "
     "და ეს ახსნა-განმარტებითი ბარათი.", indent=False)

cw.h1("შესავალი", numbered=False)
cw.p("ელექტრონული კომერცია დღეს ვაჭრობის ერთ-ერთი მთავარი არხია. მცირე ონლაინ მაღაზიასაც კი სჭირდება სისტემა, "
     "რომელიც ფასებს ზუსტად ითვლის, მარაგს აკონტროლებს და მომხმარებლის მონაცემებს იცავს. ამ ამოცანების "
     "ხელით შესრულება ბევრ შეცდომას იწვევს, მზა პლატფორმები კი ხშირად ძვირია და ქართულ ენას სრულად არ უჭერს მხარს.")
cw.p("სამუშაოს **მიზანია** ShopSphere-ის შექმნა. ეს არის ელექტრონული კომერციის სისტემა Python-ზე და Flask "
     "ფრეიმვორკზე {c:python, flask}, რომლის მონაცემები ინახება Neon Serverless PostgreSQL ბაზაში. **ამოცანებია:** "
     "საგნობრივი სფეროს ანალიზი, არქიტექტურისა და მონაცემთა ბაზის დაპროექტება, ფუნქციონალის რეალიზაცია "
     "პროგრამირების სხვადასხვა პარადიგმით და შედეგის ავტომატური ტესტირება.")
cw.p("ნაშრომი ექვსი თავისგან შედგება. პირველ თავში გაანალიზებულია მოთხოვნები, მეორეში აღწერილია არქიტექტურა, "
     "მესამეში მონაცემთა ბაზა. მეოთხე თავი პროგრამირების პარადიგმებს ეთმობა, მეხუთე ფუნქციონალს, მეექვსე კი "
     "ტესტირების შედეგებს.")

cw.h1("1. პროექტის ანალიზი")
cw.h2("1.1. საგნობრივი სფეროს აღწერა")
cw.p("ონლაინ მაღაზიის ძირითადი ბიზნეს-პროცესია: მომხმარებელი პოულობს პროდუქტს, ამატებს კალათაში, იყენებს "
     "ფასდაკლებას და აფორმებს შეკვეთას. ამის შემდეგ ადმინისტრატორი შეკვეთას ამუშავებს. ShopSphere ამ ციკლს "
     "სრულად ფარავს. სადემონსტრაციო ბაზაში არის 6 კატეგორია და 25 პროდუქტი (ტანსაცმელი, ფეხსაცმელი, "
     "აქსესუარები, სუნამოები და სხვ.). ფასები ლარშია (₾), ინტერფეისი კი მთლიანად ქართულია.")
cw.h2("1.2. პრობლემის დასმა")
cw.p("ონლაინ ვაჭრობის სისტემაში ყველაზე ხშირი შეცდომები ასეთია:")
cw.bullets([
    "თანხის არაზუსტი გამოთვლა მცურავი წერტილის (float) არითმეტიკის გამო;",
    "მარაგზე მეტის გაყიდვა, როცა ორი მყიდველი ერთდროულად აფორმებს შეკვეთას;",
    "პაროლების ღია სახით შენახვა და CSRF შეტევებისადმი მოწყვლადობა;",
    "ვადაგასული ან გამორთული კუპონის გამოყენება.",
])
cw.p("ShopSphere თითოეულ ამ პრობლემას სერვერის მხარეს წყვეტს. ფულადი თანხები ითვლება `Decimal` ტიპით "
     "{c:decimal}, შეკვეთა სრულდება ერთ ტრანზაქციაში მარაგის დაბლოკვით, პაროლები ინახება ჰეშის სახით, "
     "კუპონი კი ყოველ ნაბიჯზე ხელახლა მოწმდება.")
cw.h2("1.3. მიზნები და ამოცანები")
cw.p("პროექტის მიზნებია: ქართულენოვანი, რესპონსიული მაღაზია; ზუსტი ფინანსური გამოთვლები, სადაც თანხები "
     "ბაზაში მთელ თეთრებში ინახება (`*_cents`); გაფართოებადი ფასდაკლების ძრავა „სტრატეგიის“ პატერნით; "
     "საიმედო შეკვეთის პროცესი ერთ ტრანზაქციაში; ღრუბლოვანი ინფრასტრუქტურა (Neon PostgreSQL, Render) და ათივე "
     "საუნივერსიტეტო მოთხოვნის დემონსტრირება რეალურ კოდში.")
cw.h2("1.4. მომხმარებლის როლები")
cw.table(
    ["როლი", "შესაძლებლობები"],
    [
        ["სტუმარი", "კატალოგის დათვალიერება, ძებნა და ფილტრები, კალათა (სესიაში), კუპონის შემოწმება"],
        ["მომხმარებელი (`customer`)", "სტუმრის ყველა შესაძლებლობა, შეკვეთის გაფორმება, შეკვეთების ისტორია და გაუქმება, პროფილის მართვა"],
        ["ადმინისტრატორი (`admin`)", "მართვის პანელი: პროდუქტები, კატეგორიები, კუპონები, შეკვეთების სტატუსები, მომხმარებლები, JSON სარეზერვო ასლები"],
    ],
    "მომხმარებლის როლები და უფლებები", [4.2, 10.4], font_size=10.5,
)
cw.h2("1.5. ფუნქციური მოთხოვნები")
cw.bullets([
    "რეგისტრაცია, შესვლა და გასვლა; პროფილის და პაროლის შეცვლა;",
    "კატალოგი: ძებნა სახელით, აღწერით, ბრენდით და კატეგორიით; ფილტრები ფასით, მარაგით და ფასდაკლებით; დალაგება და გვერდებად დაყოფა;",
    "კალათა: დამატება (მათ შორის AJAX-ით), რაოდენობის შეცვლა, წაშლა, გასუფთავება; სტუმრის კალათის შერწყმა შესვლისას;",
    "კუპონები: პროცენტული და ფიქსირებული, ვადით, მინიმალური თანხით და გამოყენების ლიმიტით;",
    "შეკვეთა: ფორმის ვალიდაცია, გადახდის სიმულაცია, უნიკალური ნომერი, სტატუსების კონტროლი, გაუქმება;",
    "ადმინისტრირება: სტატისტიკა, სრული CRUD, ფასების მასობრივი ცვლილება, JSON ექსპორტი და იმპორტი.",
])
cw.h2("1.6. არაფუნქციური მოთხოვნები")
cw.p("**უსაფრთხოება:** პაროლის ჰეში, CSRF ტოკენი, როლებზე დაფუძნებული წვდომა და უსაფრთხოების HTTP თავსართები. "
     "**საიმედოობა:** ტრანზაქციები, მონაცემთა შეზღუდვები და შეცდომის უსაფრთხო გვერდები. **გამოყენებადობა:** "
     "ქართული ინტერფეისი და მობილურზე მორგებული განლაგება. **გაშვება:** კონფიგურაცია გარემოს ცვლადებით, "
     "მიგრაციები და `gunicorn` სერვერი.")
cw.h2("1.7. ტექნოლოგიების შერჩევა")
cw.p("Backend-ისთვის შეირჩა **Python 3.13** და **Flask 3.1** {c:flask}. Flask მსუბუქი ფრეიმვორკია, რომელიც "
     "აპლიკაციის ფაბრიკას და Blueprint-ებს იყენებს, ამიტომ კოდის სტრუქტურას სრულად პროგრამისტი განსაზღვრავს. "
     "შაბლონები იწერება Jinja2-ზე {c:jinja}. ORM-ად გამოიყენება **SQLAlchemy 2.1** {c:sqlalchemy}, ბაზად "
     "**PostgreSQL** {c:postgresql}, რომელსაც Neon-ის serverless პლატფორმა მასპინძლობს {c:neon}. დრაივერია "
     "psycopg 3 {c:psycopg}. სქემის ვერსიებს მართავს Flask-Migrate და Alembic {c:migrate, alembic}, "
     "ტესტირება სრულდება Pytest-ით {c:pytest}.")
cw.p("ინტერფეისის დაპროექტებამდე გაანალიზდა ონლაინ მაღაზიების ეკრანების ნიმუშები Mobbin-ისა {c:mobbin} და "
     "Dribbble-ის {c:dribbble} ბიბლიოთეკებში: კატალოგის ბადე, კალათის შეჯამების ბლოკი, checkout-ის ფორმის "
     "სტრუქტურა. ამის საფუძველზე შეიქმნა საკუთარი CSS დიზაინ-სისტემა ბიბლიოთეკების გარეშე.")

cw.h1("2. სისტემის არქიტექტურა")
cw.h2("2.1. არქიტექტურული მიდგომა")
cw.p("ShopSphere აგებულია ფენოვანი არქიტექტურით. მოთხოვნას ჯერ მარშრუტი (`routes`) იღებს, ბიზნეს-ლოგიკას "
     "სერვისები (`services`) ასრულებს, მონაცემებს კი მოდელები (`models`) წარმოადგენს. ფენებს შორის დამოკიდებულება "
     "ცალმხრივია: მარშრუტები SQL-ს პირდაპირ არ წერს, მოდელებმა კი არაფერი იცის HTTP-ის შესახებ. აპლიკაცია "
     "იქმნება ფაბრიკის ფუნქციით `create_app()`, რაც ტესტებში იზოლირებული ეგზემპლარის შექმნის საშუალებას იძლევა "
     "{c:flask}. დიაგრამები აგებულია Mermaid-ის ნოტაციით {c:mermaid}.")
cw.h2("2.2. სისტემის არქიტექტურა")
cw.p("ნახ. 2.1-ზე ნაჩვენებია მოთხოვნის გზა ბრაუზერიდან ბაზამდე. ყველა მოთხოვნა ჯერ გადის უსაფრთხოების ფენას: "
     "CSRF შემოწმება და მიმდინარე მომხმარებლის ჩატვირთვა `g.user`-ში.", keep_next=True)
cw.figure(FIGS / "fig_architecture.png", 8.0, "ShopSphere-ის ფენოვანი არქიტექტურა")
cw.h2("2.3. მოდულების ურთიერთქმედება")
cw.p("ხუთი Blueprint (shop, auth, cart, orders, admin) იძახებს შესაბამის სერვისს. სერვისები მუშაობს მოდელებთან "
     "და იყენებს საერთო `utils` პაკეტს (ნახ. 2.2). მაგალითად, `order_service` კალათის ჯამს `cart_service`-ით იღებს, "
     "ის კი კუპონს `discount_service`-ით ამოწმებს.", keep_next=True)
cw.figure(FIGS / "fig_modules.png", 12.0, "მოდულების ურთიერთქმედება")
cw.h2("2.4. მომხმარებლის სამუშაო ნაკადი")
cw.p("ნახ. 2.3-ზე ნაჩვენებია მყიდველის ტიპური გზა: მთავარი გვერდიდან შეკვეთის დადასტურებამდე. თუ "
     "მომხმარებელი ავტორიზებული არ არის, checkout-ის წინ იგი შესვლის გვერდზე გადადის. შესვლის შემდეგ "
     "სტუმრის კალათა ანგარიშის კალათას უერთდება.", keep_next=True)
cw.figure(FIGS / "fig_user_workflow.png", 14.5, "მომხმარებლის სამუშაო ნაკადი")
cw.h2("2.5. დირექტორიების სტრუქტურა")
cw.p("პროექტის რეალური სტრუქტურა (Python-ის 46 ფაილი, დაახლოებით 3 500 სტრიქონი აპლიკაციის კოდი):", keep_next=True)
cw.code("""ShopSphere/
├── app.py              # create_app(), შეცდომის დამმუშავებლები, CLI ბრძანებები
├── config.py           # Development / Testing / Production კონფიგურაცია
├── wsgi.py             # gunicorn-ის შესასვლელი წერტილი
├── database/           # db.py (SQLAlchemy, transaction()), seed.py
├── models/             # base, user, product, cart, discount, order, newsletter
├── services/           # auth, product, cart, discount, order, backup
├── routes/             # shop, auth, cart, orders, admin (Blueprints)
├── utils/              # helpers, validators, functional_utils,
│                       # json_handler, exceptions, security
├── templates/          # Jinja2 შაბლონები (+ admin/)
├── static/             # css/style.css, js/main.js, images/
├── migrations/         # Alembic მიგრაციები
├── tests/              # 8 ტესტ-მოდული, conftest.py
├── docs/               # ქართული დოკუმენტაცია
└── requirements.txt, render.yaml, Procfile, .env.example""")
cw.h2("2.6. კონფიგურაცია და გარემო")
cw.p("საიდუმლო მონაცემები (`DATABASE_URL`, `SHOPSPHERE_SECRET_KEY`) კოდში არ ინახება. ისინი იკითხება გარემოს "
     "ცვლადებიდან ან `.env` ფაილიდან python-dotenv-ის დახმარებით {c:dotenv}. `.env` ფაილი `.gitignore`-შია "
     "დამატებული. თუ `DATABASE_URL` მითითებული არ არის, `create_app()` გასაგები ქართული შეტყობინებით ჩერდება. "
     "პროდაქშენში სერვერი ეშვება gunicorn-ით {c:gunicorn}, Render-ის კონფიგურაცია კი `render.yaml`-შია {c:render}.")

cw.h1("3. მონაცემთა ბაზის დაპროექტება")
cw.h2("3.1. ER მოდელი")
cw.p("ბაზა შედგება 9 ცხრილისგან (ნახ. 3.1). ძირითადი კავშირებია: მომხმარებელი–კალათა (1:1), "
     "მომხმარებელი–შეკვეთები (1:N), კატეგორია–პროდუქტები (1:N), კალათა–კალათის ხაზები (1:N) და "
     "შეკვეთა–შეკვეთის ხაზები (1:N). `discounts` და `newsletter_subscribers` დამოუკიდებელი ცხრილებია: შეკვეთა კუპონის "
     "კოდს ტექსტად ინახავს, რათა კუპონის წაშლამ ისტორია არ შეცვალოს.", keep_next=True)
cw.figure(FIGS / "fig_erd.png", 8.0, "მონაცემთა ბაზის ER დიაგრამა (ძირითადი ველები)")
cw.h2("3.2. მონაცემთა ლექსიკონი")
cw.p("ყველა ცხრილი მემკვიდრეობით იღებს `BaseModel`-ის ველებს: `id` (PK), `created_at`, `updated_at` "
     "(`timestamptz`). ქვემოთ მოცემულია ძირითადი ცხრილების ველები `models/` პაკეტის მიხედვით.", keep_next=True)
cw.table(
    ["ცხრილი", "ძირითადი ველები (ტიპი)", "შეზღუდვები"],
    [
        ["users", "email varchar(254), full_name varchar(120), password_hash varchar(255), role varchar(20), is_active bool, phone, city, address", "email UNIQUE; CHECK role IN ('customer','admin')"],
        ["categories", "name varchar(80), slug varchar(80), description, image_url, sort_order int", "name, slug UNIQUE"],
        ["products", "name varchar(160), brand, description text, price_cents int, sale_percent int, stock int, image_url, is_featured, is_active, category_id", "CHECK price_cents > 0; stock ≥ 0; 0 ≤ sale_percent ≤ 90; FK → categories (RESTRICT)"],
        ["carts", "user_id int", "UNIQUE user_id; FK → users (CASCADE)"],
        ["cart_items", "cart_id, product_id, quantity int", "UNIQUE (cart_id, product_id); CHECK quantity > 0; FK CASCADE"],
        ["orders", "order_number varchar(32), user_id, status, full_name, email, phone, city, address, note, payment_method, payment_status, payment_reference, subtotal_cents, savings_cents, discount_cents, shipping_cents, total_cents, discount_code", "order_number UNIQUE; CHECK თანხები ≥ 0; CHECK status ∈ 6 მნიშვნელობა; FK → users (RESTRICT)"],
        ["order_items", "order_id, product_id, product_name, product_image, unit_price_cents, original_price_cents, quantity", "CHECK quantity > 0; unit_price_cents ≥ 0; FK → orders (CASCADE), → products (SET NULL)"],
        ["discounts", "code varchar(32), description, discount_type, value_hundredths int, min_order_cents, starts_at, expires_at, is_active, usage_limit, times_used", "code UNIQUE; CHECK type IN ('percentage','fixed'); value > 0; min_order ≥ 0; times_used ≥ 0"],
        ["newsletter_subscribers", "email varchar(254)", "email UNIQUE"],
    ],
    "მონაცემთა ლექსიკონი", [2.9, 7.2, 4.5], font_size=9.5,
)
cw.h2("3.3. გასაღებები და შეზღუდვები")
cw.p("მთლიანობას იცავს ბაზის დონის შეზღუდვები {c:postgresql}. **UNIQUE** არ უშვებს დუბლიკატებს (ელ-ფოსტა, "
     "შეკვეთის ნომერი, კუპონის კოდი). **CHECK** გამორიცხავს უარყოფით მარაგს და არასწორ სტატუსს. "
     "**FOREIGN KEY** სხვადასხვა ქცევით მუშაობს: `CASCADE` კალათის ხაზებისთვის, `RESTRICT` შეკვეთის "
     "მფლობელისთვის (შეკვეთების მქონე მომხმარებლის წაშლა შეუძლებელია) და `SET NULL` შეკვეთის ხაზში "
     "პროდუქტისთვის. ბოლო შემთხვევაში `OrderItem` ინახავს პროდუქტის სახელისა და ფასის ასლს, ამიტომ პროდუქტის "
     "წაშლა ძველ შეკვეთებს არ ცვლის. თანხები ინახება მთელ რიცხვად (თეთრებში), Python-ში კი ბრუნდება `Decimal`-ად.")
cw.h2("3.4. ტრანზაქციები და კონკურენტულობა")
cw.p("ყველა ჩაწერა სრულდება `transaction()` კონტექსტ-მენეჯერში (იხ. 4.9). შეკვეთის გაფორმებისას პროდუქტის "
     "რიგები იბლოკება ბრძანებით `SELECT … FOR UPDATE` {c:pg_lock}. ამიტომ ორი ერთდროული შეკვეთა ერთსა და იმავე "
     "ბოლო ერთეულს ვერ იყიდის. თუ რომელიმე ხაზისთვის მარაგი არ კმარა, ტრანზაქცია მთლიანად უქმდება (rollback): "
     "შეკვეთა არ იქმნება და მარაგი არ იცვლება. ეს ქცევა ავტომატური ტესტით მოწმდება (ცხრილი 6.3).")
cw.h2("3.5. Neon Serverless PostgreSQL და მიგრაციები")
cw.p("Neon-ში გამოთვლითი ნაწილი (compute) და საცავი (storage) ერთმანეთისგან გამოყოფილია. ამიტომ compute "
     "უმოქმედობისას „იძინებს“ და მოთხოვნისას ავტომატურად იღვიძებს {c:neon}. ამ ქცევის გათვალისწინებით "
     "SQLAlchemy-ის კავშირების პული ასეა კონფიგურირებული: `pool_pre_ping=True` „მკვდარ“ კავშირს გამოყენებამდე "
     "ამოიცნობს, `pool_recycle=280` წამი კი კავშირს Neon-ის idle timeout-მდე ანახლებს. კავშირი დაშიფრულია "
     "(`sslmode=require`) და გადის Neon-ის pooler-ზე. სქემა იქმნება Alembic-ის მიგრაციით `5679cfaeaf44` "
     "(`flask db upgrade`). შემოწმების დროს Neon-ზე ბაზის ვერსია იყო PostgreSQL 18.7. ბრძანება "
     "`flask db check` აბრუნებდა „No new upgrade operations detected“, ანუ მოდელები და სქემა ერთმანეთს ემთხვევა.")

cw.h1("4. პროგრამირების პარადიგმები")
cw.p("ამ თავში ნაჩვენებია, როგორ სრულდება საუნივერსიტეტო მოთხოვნები ShopSphere-ის რეალურ კოდში. "
     "ფრაგმენტები აღებულია პროექტის ფაილებიდან, `…` ნიშნავს გამოტოვებულ სტრიქონებს.")
cw.h2("4.1. პროცედურული პროგრამირება")
cw.p("`utils/helpers.py` შეიცავს დამოუკიდებელ ფუნქციებს: `calculate_total`, `calculate_discount`, "
     "`generate_order_number`, `export_orders_to_json`, `format_price`. მაგალითად, `calculate_total` "
     "ითვლის ჯამს `Decimal`-ით და იღებს როგორც ობიექტებს, ისე (ფასი, რაოდენობა) წყვილებს:", keep_next=True,
     align=WD_ALIGN_PARAGRAPH.LEFT)
cw.code('''def calculate_total(items: Iterable) -> Decimal:
    from utils.functional_utils import sum_decimals

    def line(item) -> Decimal:
        if isinstance(item, tuple):
            price, qty = item
        else:
            price, qty = item.unit_price, item.quantity
        return to_decimal(price) * int(qty)

    return quantize_money(sum_decimals(map(line, items)))''')
cw.h2("4.2. კლასები და ინკაფსულაცია")
cw.p("`User` კლასი პაროლის ჰეშს მალავს. `password` თვისების წაკითხვა გამონაკლისს აგდებს, მასზე მინიჭება კი "
     "Werkzeug-ის ფუნქციით {c:werkzeug} მხოლოდ ჰეშს ინახავს. ეს OWASP-ის რეკომენდაციას შეესაბამება {c:owasp_pwd}:", keep_next=True)
cw.code('''class User(BaseModel):
    __tablename__ = "users"
    _password_hash = db.Column("password_hash", db.String(255), nullable=False)
    ...
    @property
    def password(self):
        raise AttributeError("პაროლის წაკითხვა შეუძლებელია — ინახება მხოლოდ ჰეში.")

    @password.setter
    def password(self, raw_password: str) -> None:
        self._password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return bool(self._password_hash) and check_password_hash(
            self._password_hash, raw_password or "")''')
cw.h2("4.3. მემკვიდრეობა და აბსტრაქცია")
cw.p("`BaseModel` აბსტრაქტული მოდელია (`__abstract__ = True`). მისთვის ცხრილი არ იქმნება, მაგრამ ყველა მოდელი "
     "იღებს `id`, `created_at`, `updated_at` ველებს და `to_dict()` მეთოდს, რომელსაც თითოეული ქვეკლასი "
     "თავისებურად გადატვირთავს. ფასდაკლების აბსტრაქცია `DiscountStrategy` აგებულია `abc.ABC`-ზე {c:python}. "
     "მისი პირდაპირი ეგზემპლარის შექმნა შეუძლებელია, რასაც ტესტი `test_abstract_class_cannot_be_instantiated` ამოწმებს.")
cw.code('''class DiscountStrategy(ABC):
    @abstractmethod
    def calculate(self, amount: Decimal) -> Decimal: ...
    @abstractmethod
    def describe(self) -> str: ...

    def apply(self, amount: Decimal) -> Decimal:
        amount = to_decimal(amount)
        return max(quantize_money(amount - self.calculate(amount)), ZERO)''')
cw.h2("4.4. პოლიმორფიზმი: „სტრატეგიის“ პატერნი")
cw.p("`PercentageDiscount`, `FixedAmountDiscount` და `NoDiscount` (Null Object) ერთსა და იმავე ინტერფეისს "
     "ახორციელებს. კლასს ფაბრიკა `build_strategy` ირჩევს `STRATEGIES` ლექსიკონიდან. ეს არის Strategy და "
     "Factory Method პატერნები {c:gof}. ფასდაკლების გამომყენებელმა კოდმა არ იცის, რომელ კონკრეტულ კლასთან მუშაობს:", keep_next=True)
cw.code('''STRATEGIES: dict[str, type[DiscountStrategy]] = {
    "percentage": PercentageDiscount,
    "fixed": FixedAmountDiscount,
}

def build_strategy(discount_type: str, value) -> DiscountStrategy:
    try:
        strategy_cls = STRATEGIES[discount_type]
    except KeyError as exc:
        raise ValidationError("ფასდაკლების უცნობი ტიპი.") from exc
    return strategy_cls(value)''')
cw.p("ერთი და იგივე სტრატეგია გამოიყენება პროდუქტის ფასდაკლებაშიც (`Product.final_price`) და კუპონებშიც "
     "(`Discount.calculate` → `calculate_discount`).")
cw.h2("4.5. ფუნქციური პროგრამირება")
cw.p("`utils/functional_utils.py`-ში კატალოგის ფილტრი აგებულია lambda-პრედიკატების სიით და `filter()`/`map()` "
     "ფუნქციებით. ჯამები ითვლება `functools.reduce()`-ით {c:functools}:", keep_next=True)
cw.code('''predicates: list[Callable] = [lambda p: p.is_active]
if in_stock_only:
    predicates.append(lambda p: p.stock > 0)
...
return list(filter(lambda p: all(map(lambda pred: pred(p), predicates)), products))

def sum_decimals(values: Iterable[Decimal]) -> Decimal:
    return reduce(lambda acc, value: acc + value, values, ZERO)''')
cw.p("`apply_percentage` ფასებს `map()`-ით გარდაქმნის ადმინისტრატორის მიერ ფასების მასობრივი ცვლილებისას, "
     "`revenue_by_day` კი დაფის შემოსავლის გრაფიკს ამზადებს.")
cw.h2("4.6. მონაცემთა სტრუქტურები")
cw.table(
    ["სტრუქტურა", "მაგალითი კოდიდან", "დანიშნულება"],
    [
        ["list", "`predicates: list[Callable]`, კალათის ხაზები", "ცვლადი, დალაგებული კოლექცია"],
        ["tuple", "`ORDER_STATUSES`, `ROLES`, `DISCOUNT_TYPES`", "უცვლელი, ფიქსირებული მნიშვნელობები"],
        ["dict", "`STRATEGIES`, `STATUS_LABELS`, `SORT_OPTIONS`, სესიის კალათა", "გასაღებით სწრაფი ძებნა"],
        ["set", "`STATUS_TRANSITIONS` (dict[str, set]: სტატუსიდან დაშვებული გადასვლები), `TRUTHY`, `SAFE_METHODS`", "უნიკალურობა, „ეკუთვნის თუ არა“ შემოწმება"],
    ],
    "Python-ის მონაცემთა სტრუქტურები პროექტში", [2.4, 7.0, 5.2], font_size=10,
)
cw.h2("4.7. გამონაკლისების დამუშავება")
cw.p("`utils/exceptions.py` განსაზღვრავს იერარქიას: საბაზისო `ShopSphereError` და 10 ქვეკლასი (მაგ. "
     "`ValidationError`, `InsufficientStockError`, `InvalidDiscountError`, `DatabaseError`). თითოეულს აქვს HTTP "
     "სტატუსის კოდი და უსაფრთხო ქართული შეტყობინება, რომელსაც `errorhandler` გვერდად ან JSON-ად აქცევს. "
     "მოულოდნელი შეცდომა ჟურნალში იწერება, მომხმარებელი კი ტექნიკურ დეტალებს ვერ ხედავს.")
cw.h2("4.8. ფაილებთან მუშაობა (JSON)")
cw.p("ადმინისტრატორს შეუძლია შეკვეთების, პროდუქტების და სრული ბაზის ექსპორტი JSON-ში და პროდუქტების იმპორტი. "
     "ჩაწერა ატომურია: ჯერ იწერება დროებითი ფაილი, შემდეგ `os.replace` ცვლის ძველს. `ShopJSONEncoder` "
     "`Decimal`-ს სტრიქონად, თარიღს კი ISO ფორმატად გარდაქმნის. სრული ასლი პაროლის ჰეშებს არ შეიცავს.", keep_next=True)
cw.code('''def write_json(path: str, data) -> str:
    directory = os.path.dirname(os.path.abspath(path))
    tmp_path = None
    try:
        os.makedirs(directory, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=directory)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2, cls=ShopJSONEncoder)
        os.replace(tmp_path, path)
        tmp_path = None
        return path
    except (OSError, TypeError, ValueError) as exc:
        raise JsonFileError(f"ფაილის ჩაწერა ვერ მოხერხდა: {os.path.basename(path)}") from exc
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)''')
cw.h2("4.9. კონტექსტ-მენეჯერი და დეკორატორები")
cw.p("`transaction()` აერთიანებს try / except / finally-ს: წარმატებისას აკეთებს commit-ს, ბიზნეს-შეცდომისას "
     "rollback-ს და გამონაკლისს ხელახლა აგდებს, ბაზის შეცდომას კი `DatabaseError`-ად გარდაქმნის:", keep_next=True)
cw.code('''@contextmanager
def transaction():
    status = "commit"
    try:
        yield db.session
        db.session.commit()
    except ShopSphereError:
        status = "rollback"
        db.session.rollback()
        raise
    except IntegrityError as exc:
        status = "rollback"
        db.session.rollback()
        raise DatabaseError("ჩანაწერი ეწინააღმდეგება მონაცემთა შეზღუდვებს (მაგ. დუბლიკატი).") from exc
    except SQLAlchemyError as exc:
        status = "rollback"
        db.session.rollback()
        raise DatabaseError() from exc
    finally:
        logger.debug("Transaction finished: %s", status)''')
cw.p("დეკორატორი `login_required` სტუმარს შესვლის გვერდზე გადაამისამართებს. ადმინისტრატორის Blueprint-ზე "
     "`bp.before_request(require_admin)` ყველა ადმინ-მარშრუტს ერთ ადგილას იცავს: ჩვეულებრივი მომხმარებელი "
     "იღებს 403 შეცდომას ქართული შეტყობინებით.")
cw.h2("4.10. მოდულური სტრუქტურა")
cw.p("კოდი ექვს პაკეტადაა დაყოფილი (`models`, `services`, `routes`, `utils`, `database`, `tests`). ხუთი "
     "Blueprint რეგისტრირდება ციკლით, სულ 44 მარშრუტია (admin 21, cart 8, shop 6, orders 5, auth 4). CLI "
     "ბრძანება `init-db --drop` დადასტურებას მოითხოვს, პროდაქშენში კი აკრძალულია.")

cw.h1("5. სისტემის ფუნქციონალი")
cw.p("ამ თავის სკრინშოტები გადაღებულია მომუშავე აპლიკაციიდან Playwright-ის {c:playwright} და Microsoft Edge-ის "
     "დახმარებით, სადემონსტრაციო მონაცემებით (ფანჯრის სიგანე 1280 px, მობილურისთვის 390 px).")
cw.h2("5.1. მთავარი გვერდი")
cw.p("მთავარ გვერდზეა გამორჩეული პროდუქტები, კატეგორიები, ახალი და ფასდაკლებული პროდუქტები და "
     "სიახლეების გამოწერის ფორმა (ნახ. 5.1).", keep_next=True)
cw.figure(SHOTS / "01_home.png", 10.0, "მთავარი გვერდი")
cw.h2("5.2. კატალოგი, ძებნა და ფილტრები")
cw.p("კატალოგის გვერდზე პროდუქტები 12-12 ჩანს. ფილტრებია: ტექსტური ძებნა, კატეგორიები, ფასის დიაპაზონი, "
     "„მხოლოდ მარაგში“ და „ფასდაკლებით“. დალაგება ხუთი ვარიანტით არის შესაძლებელი (`SORT_OPTIONS`). "
     "არასწორ პარამეტრებს (მაგ. `min_price=abc`) სისტემა უგულებელყოფს და შეცდომას არ აგდებს (ნახ. 5.2).", keep_next=True)
cw.figure(SHOTS / "02_catalog.png", 10.0, "კატალოგი ფილტრებით")
cw.h2("5.3. პროდუქტის გვერდი")
cw.p("პროდუქტის გვერდზე ჩანს ძველი და ახალი ფასი, ფასდაკლების პროცენტი, მარაგის სტატუსი, რაოდენობის "
     "არჩევა და მსგავსი პროდუქტები (დანართი ა, ნახ. ა.1). საბოლოო ფასი ითვლება `PercentageDiscount`-ით.")
cw.h2("5.4. რეგისტრაცია და ავტორიზაცია")
cw.p("რეგისტრაციისას მოწმდება სახელი, ელ-ფოსტის ფორმატი და პაროლი: მინიმუმ 8 სიმბოლო, ასოები და ციფრები. "
     "შესვლისას არასწორი ელ-ფოსტა და არასწორი პაროლი ერთსა და იმავე შეტყობინებას იწვევს, რათა არ ჩანდეს, "
     "არსებობს თუ არა ანგარიში. სესია ხელახლა იქმნება (session fixation-ისგან დაცვა). შესვლის გვერდზე "
     "ლექტორისთვის ჩანს სადემონსტრაციო ადმინისტრატორისა და მომხმარებლის ანგარიშები. ამ ბლოკს "
     "`SHOW_DEMO_ACCOUNTS=0` გამორთავს (დანართი ა, ნახ. ა.2–ა.3).")
cw.h2("5.5. კალათა")
cw.p("კალათა სტუმრისთვის სესიაში ინახება, ავტორიზებული მომხმარებლისთვის კი ბაზაში. შესვლისას ორივე "
     "კალათა ერთიანდება ისე, რომ მარაგის ზღვარი არ ირღვევა. რაოდენობა 1-დან 99-მდეა. `0` ხაზს შლის, "
     "უარყოფითი მნიშვნელობა კი უარყოფილია. 150 ₾-დან მიწოდება უფასოა, ნაკლებ თანხაზე 7 ₾ ღირს (ნახ. 5.3).", keep_next=True)
cw.figure(SHOTS / "06_cart.png", 9.5, "კალათა გააქტიურებული კუპონით SAVE10")
cw.h2("5.6. კუპონები და ფასდაკლება")
cw.p("კუპონის გამოყენებისას `Discount.validate_for()` ამოწმებს აქტიურობას, დაწყებისა და ვადის თარიღებს, "
     "გამოყენების ლიმიტს და მინიმალურ თანხას. ნახ. 5.3-ზე კალათის ჯამი 200.20 ₾-ია. კუპონი SAVE10 (10%) "
     "აკლებს 20.02 ₾-ს, მიწოდება უფასოა და საბოლოო თანხაა 180.18 ₾. კუპონი სესიაში მხოლოდ კოდის სახით "
     "ინახება და შეკვეთის ტრანზაქციაში ხელახლა მოწმდება.")
cw.h2("5.7. შეკვეთის გაფორმება და გადახდის სიმულაცია")
cw.p("checkout-ის ფორმაში მოწმდება ქართული მობილურის ფორმატი (`5XX XXX XXX`), ქალაქი, მისამართი და "
     "გადახდის მეთოდი. ბარათით გადახდა სიმულირებულია: ბარათის მონაცემები არ შეიყვანება, "
     "შეკვეთა კი იღებს `SIM-…` ტრანზაქციის ნომერს და სტატუსს `paid`. კურიერთან გადახდისას სტატუსია "
     "`pending` (ფორმა იხ. დანართი ა, ნახ. ა.4). ნახ. 5.4-ზე ნაჩვენებია `place_order()`-ის თანმიმდევრობა.", keep_next=True)
cw.figure(FIGS / "fig_checkout_sequence.png", 10.5, "შეკვეთის გაფორმების თანმიმდევრობის დიაგრამა")
cw.p("შეკვეთის სტატუსები იცვლება მხოლოდ დაშვებული გადასვლებით (ნახ. 5.5). გაუქმებისას მარაგი ბრუნდება, "
     "გადახდილი შეკვეთის `payment_status` კი ხდება `refunded`. მომხმარებელს შეკვეთის გაუქმება მხოლოდ "
     "`pending` ან `paid` სტატუსში შეუძლია.", keep_next=True)
cw.figure(FIGS / "fig_order_states.png", 13.0, "შეკვეთის სტატუსების მდგომარეობის დიაგრამა")
cw.h2("5.8. პროფილი და შეკვეთების ისტორია")
cw.p("მომხმარებელს შეუძლია პროფილის მონაცემების და პაროლის შეცვლა, შეკვეთების სიის ნახვა და "
     "თითოეული შეკვეთის დეტალების ნახვა სტატუსის ტაიმლაინით (დანართი ა, ნახ. ა.5–ა.7). სხვისი შეკვეთის "
     "გახსნა შეუძლებელია: სერვერი 404 შეცდომას აბრუნებს.")
cw.h2("5.9. ადმინისტრატორის პანელი")
cw.p("დაფაზე ჩანს შემოსავალი, შეკვეთების, მომხმარებლების და პროდუქტების რაოდენობა, ბოლო 14 დღის "
     "შემოსავლის გრაფიკი და მარაგში შემცირებული პროდუქტები (ნახ. 5.6). ადმინისტრატორი მართავს "
     "პროდუქტებს, კატეგორიებს, კუპონებს, შეკვეთების სტატუსებს, მომხმარებლების როლებს და JSON სარეზერვო ასლებს.", keep_next=True)
cw.figure(SHOTS / "10_admin_dashboard.png", 10.0, "ადმინისტრატორის დაფა")
cw.h2("5.10. რესპონსიული დიზაინი და უსაფრთხოება")
cw.p("განლაგება აგებულია CSS Grid-ით {c:mdn} და 375 px სიგანეზეც კარგად ჩანს (დანართი ა, ნახ. ა.9). უსაფრთხოებას "
     "უზრუნველყოფს: CSRF ტოკენი ყველა POST მოთხოვნაზე, შედარება `hmac.compare_digest`-ით {c:owasp_csrf}, "
     "`HttpOnly` და `SameSite=Lax` ქუქი-ფაილები, თავსართები `X-Content-Type-Options`, `X-Frame-Options` და "
     "`Referrer-Policy`, open-redirect-ისგან დაცვა და სურათის ბმულის შეზღუდვა (`https://` ან `/static/`). "
     "ფასი ყოველთვის სერვერზე ითვლება და ბრაუზერიდან არ მიიღება.")

inmem = RESULTS["inmemory"]
neon = RESULTS.get("neon")
cw.h1("6. ტესტირება")
cw.h2("6.1. ტესტირების სტრატეგია და გარემო")
cw.p("ავტომატური ტესტები დაწერილია Pytest-ით {c:pytest}. ისინი იყენებს Flask-ის სატესტო კლიენტს "
     "{c:flask_testing}. ყოველი ტესტი იღებს სუფთა ბაზას (`create_all` / `drop_all` fixture-ში). ნაგულისხმევად "
     "ტესტები ეშვება მეხსიერებაში შექმნილ ბაზაზე, ცვლადით `TEST_DATABASE_URL` კი შესაძლებელია ცალკე "
     "PostgreSQL ბაზის მითითება. გარემო: " + inmem["platform"] + ".")
cw.p("ცხრილებში 6.1–6.3 მოცემულია რეალურად გაშვებული ტესტების ნაწილი. ტესტის ID შედგება ფაილის "
     "აბრევიატურისა და ნომრისგან, სრული სახელი კი ფრჩხილებშია. ყველა ჩამოთვლილი ტესტი " + inmem["date"] +
     "-ის გაშვებისას წარმატებით გავიდა (`PASSED`).")
cw.h2("6.2. ერთეულოვანი ტესტები")
W6 = [1.4, 4.0, 2.8, 2.5, 2.2, 1.7]
H6 = ["ID", "აღწერა (ტესტი)", "შემავალი მონაცემი", "მოსალოდნელი", "ფაქტობრივი", "სტატუსი"]
cw.table(H6, [
    ["DS-01", "პროცენტული ფასდაკლება (`test_percentage_discount_example_from_spec`)", "ფასი 200 ₾, 20%", "160.00 ₾", "160.00 ₾", "PASSED"],
    ["DS-02", "კუპონი SAVE10 (`test_coupon_example_from_spec`)", "ჯამი 500 ₾, 10%", "ფასდაკლება 50.00, ჯამი 450.00 ₾", "50.00 / 450.00 ₾", "PASSED"],
    ["DS-03", "პოლიმორფიზმი (`test_polymorphism_same_interface`)", "25%, 40 ₾, NoDiscount; 200 ₾", "150.00, 160.00, 200.00", "150.00, 160.00, 200.00", "PASSED"],
    ["DS-04", "არასწორი პროცენტი (`test_invalid_percentage_rejected`)", "0, −5, 101", "ValidationError", "ValidationError (3 შემთხვევა)", "PASSED"],
    ["AU-01", "პაროლი მხოლოდ ჩაწერადია (`test_password_is_write_only`)", "`user.password` წაკითხვა", "AttributeError", "AttributeError", "PASSED"],
    ["EF-01", "JSON ჩაწერა/წაკითხვა (`test_write_and_read_json_roundtrip`)", "Decimal 19.90, set {b, a}", "\"19.90\", [a, b]", "\"19.90\", [a, b]", "PASSED"],
], "ერთეულოვანი ტესტები (ფასდაკლება, ავტორიზაცია, ფაილები)", W6, font_size=9)
cw.h2("6.3. ინტეგრაციული და ფუნქციური ტესტები")
cw.table(H6, [
    ["OR-01", "სრული შეკვეთა კუპონით (`test_full_order_flow_with_coupon`)", "2 × 50 ₾ + 1 × 200 ₾ (−20%), SAVE10, ბარათი", "ჯამი 260.00, ფასდაკლება 26.00, სულ 234.00 ₾, `paid`", "234.00 ₾, `paid`, მარაგი 8 და 2", "PASSED"],
    ["OR-02", "მარაგის ნაკლებობისას rollback (`test_insufficient_stock_rolls_back`)", "კალათაში 3, მარაგი 1", "შეკვეთა 0, მარაგი 1", "შეკვეთა 0, მარაგი 1", "PASSED"],
    ["OR-03", "გაუქმება (`test_customer_can_cancel_and_stock_restores`)", "4 ცალის შეკვეთა → გაუქმება", "მარაგი 6 → 10, `refunded`", "მარაგი 10, `refunded`", "PASSED"],
    ["OR-04", "ადმინის წვდომა (`test_admin_requires_admin_role`)", "მომხმარებელი / სტუმარი → ადმინ-გვერდი", "403 / 302 → /login", "403 / 302", "PASSED"],
    ["CA-01", "მიწოდების წესი (`test_summary_shipping_rules`)", "50 ₾; შემდეგ 150 ₾", "57.00 ₾; „უფასო“", "57.00 ₾; „უფასო“", "PASSED"],
    ["DB-01", "CHECK შეზღუდვა (`test_check_constraint_negative_stock`)", "stock = −1", "IntegrityError", "IntegrityError", "PASSED"],
    ["EF-02", "CSRF დაცვა (`test_csrf_protection_blocks_forged_post`)", "POST ტოკენით და მის გარეშე", "400 / 302", "400 / 302", "PASSED"],
], "ინტეგრაციული ტესტები (შეკვეთა, კალათა, ბაზა, უსაფრთხოება)", W6, font_size=9)
cw.h2("6.4. კიდურა შემთხვევები")
cw.table(H6, [
    ["EC-01", "ბაზასთან კავშირის შეცდომა (`test_database_connection_failure_shows_safe_error`)", "მიუწვდომელი სერვერი 127.0.0.1:1", "500, საიდუმლოების და traceback-ის გარეშე", "500, უსაფრთხო გვერდი", "PASSED"],
    ["EC-02", "ცარიელი ფორმები (`test_register_with_empty_inputs`, `test_login_with_empty_inputs`)", "ყველა ველი ცარიელი", "400, ანგარიში 0; 401", "400 / 0; 401", "PASSED"],
    ["EC-03", "უარყოფითი რაოდენობა (`test_negative_quantity_is_rejected_on_add_and_update`)", "−2, −5, \"abc\"", "400, კალათა უცვლელი", "კალათაში კვლავ 2", "PASSED"],
    ["EC-04", "ცარიელი კალათით checkout (`test_posting_checkout_with_empty_cart_creates_no_order`)", "POST /checkout", "302 → /cart, შეკვეთა 0", "0 შეკვეთა", "PASSED"],
    ["EC-05", "`init-db --drop` პროდაქშენში (`test_init_db_drop_is_refused_in_production`)", "FLASK_ENV_NAME=production", "შეცდომა „აკრძალულია“", "შეცდომა, exit ≠ 0", "PASSED"],
], "კიდურა შემთხვევების ტესტები", W6, font_size=9)
cw.h2("6.5. შედეგების შეჯამება")
counts = inmem["per_file"]
rows = [[f, str(n)] for f, n in counts.items()]
rows.append(["სულ", str(sum(counts.values()))])
cw.table(["ტესტ-მოდული", "ტესტების რაოდენობა (ყველა PASSED)"], rows,
         "ტესტების განაწილება მოდულების მიხედვით", [7.5, 7.1], font_size=10)
summary = (f"ბრძანებამ `pytest -v` მეხსიერების ბაზაზე დააბრუნა: **{inmem['summary']}**. ")
if neon:
    summary += (f"იგივე ნაკრები გაეშვა Neon PostgreSQL-ზეც, დროებით იზოლირებულ სქემაში (`shopsphere_test`), "
                f"რომელიც ტესტის შემდეგ წაიშალა. შედეგი: **{neon['summary']}**. ძირითადი ცხრილების მონაცემები "
                f"უცვლელი დარჩა (users: {neon['users_before']} ჩანაწერი ტესტამდე და {neon['users_after']} ტესტის შემდეგ).")
else:
    summary += ("Neon PostgreSQL-ზე სრული ნაკრების გაშვება ამ დოკუმენტის მომზადებისას არ დასრულებულა, "
                "ამიტომ მისი შედეგი აქ არ არის მოყვანილი.")
cw.p(summary)
cw.h2("6.6. ხელით და ბრაუზერში შემოწმება")
cw.p("ავტომატური ტესტების გარდა, შემოწმდა აპლიკაციის ყველა შიდა ბმული სამი როლით: სტუმარი (50 გვერდი), "
     "მომხმარებელი (50) და ადმინისტრატორი (100). ყველა პასუხი იყო 200 ან მოსალოდნელი 302. სტუმარი "
     "`/admin/`-ზე გადამისამართდა (302), მომხმარებელმა კი მიიღო 403. პროდუქტის 32 სურათიდან არცერთი არ იყო "
     "დაზიანებული. ბრაუზერის კონსოლში JavaScript-ის შეცდომა არ დაფიქსირებულა, საჯარო გვერდები კი 375 px "
     "სიგანეზე ჰორიზონტალური გადახვევის გარეშე ჩანს.")

cw.h1("დასკვნა", numbered=False)
cw.p("საკურსო სამუშაოს ფარგლებში შეიქმნა ShopSphere, ელექტრონული კომერციის მომუშავე სისტემა Python-ზე და "
     "Flask-ზე, Neon Serverless PostgreSQL ბაზით. სისტემა ფარავს ონლაინ ვაჭრობის სრულ ციკლს: კატალოგი, "
     "კალათა, კუპონები, შეკვეთა, გადახდის სიმულაცია და ადმინისტრირება.")
cw.p("ათივე საუნივერსიტეტო მოთხოვნა რეალიზებულია რეალურ კოდში და არა ცალკე მაგალითებად. პროცედურული "
     "ფუნქციები ითვლის ჯამებს, OOP-ის სტრატეგიის პატერნი მართავს ფასდაკლებებს, ფუნქციური სტილი ფილტრავს "
     "კატალოგს, ტრანზაქციები და შეზღუდვები იცავს მონაცემთა მთლიანობას. გამონაკლისების იერარქია მომხმარებელს "
     "უსაფრთხო შეტყობინებებს აჩვენებს, JSON ასლები კი ატომურად იწერება. 101 ავტომატური ტესტი წარმატებით გავიდა.")
cw.p("**შეზღუდვები:** გადახდა სიმულირებულია, ელ-ფოსტის გაგზავნა რეალიზებული არ არის, კატალოგის ფილტრაცია "
     "Python-ში სრულდება (25 პროდუქტისთვის ეფექტურია, დიდი კატალოგისთვის კი SQL-ში უნდა გადავიდეს). "
     "**განვითარების გზები:** რეალური გადახდის სისტემის ინტეგრაცია, შეტყობინებები ელ-ფოსტით, PostgreSQL-ის "
     "სრულტექსტოვანი ძებნა და CI/CD-ის დანერგვა.")

cw.references()

cw.h1("დანართები", numbered=False)
cw.chapter = "ა"
cw.fig_no = 0
cw.h2("დანართი ა. დამატებითი სკრინშოტები")
cw.figure(SHOTS / "03_product_detail.png", 12.0, "პროდუქტის დეტალური გვერდი")
cw.figure(SHOTS / "05_login.png", 12.0, "შესვლის გვერდი სადემონსტრაციო ანგარიშებით")
cw.figure(SHOTS / "04_register.png", 12.0, "რეგისტრაციის გვერდი")
cw.figure(SHOTS / "07_checkout.png", 11.0, "შეკვეთის გაფორმების გვერდი")
cw.figure(SHOTS / "08_profile.png", 12.0, "მომხმარებლის პროფილი")
cw.figure(SHOTS / "09_order_history.png", 12.0, "შეკვეთების ისტორია")
cw.figure(SHOTS / "09b_order_detail.png", 11.0, "შეკვეთის დეტალები სტატუსის ტაიმლაინით")
cw.figure(SHOTS / "11_admin_orders.png", 12.0, "ადმინისტრატორის შეკვეთების სია")
cw.figure(SHOTS / "12_mobile_catalog.png", 5.0, "კატალოგი მობილურ ეკრანზე (390 px)")
cw.chapter = "ბ"
cw.h2("დანართი ბ. გაშვების ბრძანებები")
cw.p("ლოკალური გაშვება (Windows PowerShell). `DATABASE_URL` უნდა ჩაიწეროს `.env` ფაილში:", indent=False, keep_next=True)
cw.code("""python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
copy .env.example .env          # DATABASE_URL-ის ჩასმა
flask --app app db upgrade      # სქემის შექმნა მიგრაციით
flask --app app seed --if-empty # სადემონსტრაციო მონაცემები
flask --app app run --debug     # http://127.0.0.1:5000
pytest -v                       # ავტომატური ტესტები""", size=9.5)

out = ROOT / "ShopSphere_Coursework.docx"
cw.save(out)
print("saved", out, "| references:", len(cw.cited))
