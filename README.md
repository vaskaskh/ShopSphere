# ShopSphere — თანამედროვე ელექტრონული კომერციის სისტემა

ShopSphere არის სრულფუნქციური ონლაინ მაღაზია, დაწერილი **Python / Flask**-ზე. მონაცემები ინახება **Neon Serverless PostgreSQL**-ში.
პროექტი შექმნილია საუნივერსიტეტო კურსისთვის (თემა №7 — ელექტრონული კომერცია): პროდუქტების კატალოგი, რეგისტრაცია, კალათა, შეკვეთების დამუშავება და ფასდაკლებები.

## შესაძლებლობები

**მომხმარებლისთვის**
- მთავარი გვერდი: hero სექცია, კატეგორიები, რჩეული, ახალი და ფასდაკლებული პროდუქტები, newsletter.
- კატალოგი: ძებნა, ფილტრები (კატეგორია, ფასის დიაპაზონი, მარაგში, ფასდაკლებით), 5 ტიპის დალაგება და გვერდებად დაყოფა.
- პროდუქტის გვერდი: მარაგის სტატუსი, დაზოგვა, რაოდენობის არჩევა და მსგავსი პროდუქტები.
- რეგისტრაცია და შესვლა: პაროლი ინახება ჰეშის სახით, ჩანს პაროლის სიძლიერის ინდიკატორი.
- კალათა:
  - სტუმარს კალათა სესიაში ეწერება, ავტორიზებულ მომხმარებელს — ბაზაში; შესვლისას ორივე ერთიანდება.
  - კუპონები და უფასო მიწოდების პროგრესი.
- შეკვეთის გაფორმება:
  - ვალიდაცია და ბარათით გადახდის სიმულაცია ან ნაღდი ფული.
  - ყველაფერი ერთ ტრანზაქციაში, მარაგის დაბლოკვით.
- **ნისიის რვეული** 📒 (`/nisia`): უბნის მაღაზიასავით შეკვეთა „ნისიად“ იწერება რვეულში. ლიმიტი 200 ₾, ვადა 30 დღე; ლიმიტის გადაჭარბებისას ან ვადაგადაცილებულ ვალზე გამყიდველი უარს ამბობს. ვალი ცალ-ცალკე ან ერთად სტუმრდება (სადემონსტრაციო, რეალური კრედიტი არ გაიცემა).
- პირადი კაბინეტი: პროფილი, პაროლის შეცვლა, შეკვეთების ისტორია, შეკვეთის დეტალები და სტატუსის ეტაპები, შეკვეთის გაუქმება.

**ადმინისტრატორისთვის** (`/admin`, მხოლოდ `admin` როლით)
- დაფა: შემოსავალი, შეკვეთები, მომხმარებლები, 14-დღიანი გრაფიკი, სტატუსები, ტოპ და მცირე მარაგის პროდუქტები.
- პროდუქტები: შექმნა, რედაქტირება, წაშლა/დამალვა, ფასების მასობრივი ცვლილება.
- კატეგორიები და კუპონები (CRUD, ჩართვა/გამორთვა).
- შეკვეთები: სტატუსის შეცვლა დაშვებული გადასვლებით; გაუქმებისას მარაგი ბრუნდება.
- მომხმარებლები: როლის და აქტიურობის მართვა.
- JSON სარეზერვო ასლები: ექსპორტი, ჩამოტვირთვა, პროდუქტების იმპორტი.

## ტექნოლოგიები

| ფენა | ტექნოლოგია |
|---|---|
| ენა | Python 3.13 |
| ვებ-ფრეიმვორკი | Flask 3.1 (application factory, Blueprints) |
| ORM | SQLAlchemy 2.1 + Flask-SQLAlchemy |
| მიგრაციები | Flask-Migrate (Alembic) |
| ბაზა | Neon Serverless PostgreSQL (დრაივერი psycopg 3) |
| შაბლონები | Jinja2 |
| ფრონტენდი | საკუთარი CSS და vanilla JavaScript (ფრეიმვორკის გარეშე) |
| ტესტები | Pytest |
| დეპლოი | Render (gunicorn) |

## პროექტის სტრუქტურა

```
ShopSphere/
├── app.py                 # create_app(), შეცდომების დამმუშავებლები, CLI ბრძანებები
├── config.py              # კონფიგურაცია გარემოს ცვლადებიდან, Neon პული
├── wsgi.py                # gunicorn-ის შესასვლელი წერტილი
├── database/              # db, migrate, transaction(), seed მონაცემები
├── models/                # User, Category, Product, Cart, CartItem, Order, OrderItem, Discount
├── services/              # ბიზნეს-ლოგიკა (auth, product, cart, discount, order, backup)
├── routes/                # Blueprints: shop, auth, cart, orders, admin
├── utils/                 # helpers, validators, functional_utils, json_handler, exceptions, security
├── templates/             # Jinja შაბლონები (+ admin/)
├── static/                # css/style.css, js/main.js, images/
├── migrations/            # Alembic მიგრაციები
├── tests/                 # Pytest ტესტები (110, 9 ფაილი)
├── docs/                  # საკურსო დოკუმენტაცია
├── render.yaml, Procfile  # Render-ის კონფიგურაცია
├── requirements.txt
└── .env.example
```

## ინსტალაცია

### 1. ვირტუალური გარემო და დამოკიდებულებები

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

(Linux/macOS: `source .venv/bin/activate`)

### 2. Neon ბაზის შექმნა

1. დარეგისტრირდით [neon.tech](https://neon.tech)-ზე და შექმენით ახალი პროექტი (რეგიონი, მაგ. `AWS Europe Central`).
2. **Dashboard → Connect** ფანჯარაში ჩართეთ **Connection pooling** და დააკოპირეთ connection string. ის ასე გამოიყურება:
   `postgresql://USER:PASSWORD@ep-xxxx-pooler.REGION.aws.neon.tech/neondb?sslmode=require`
3. ტესტებისთვის სასურველია ცალკე **branch** (მაგ. `test`) და მისი connection string.

### 3. გარემოს ცვლადები

```powershell
Copy-Item .env.example .env
```

შეავსეთ `.env`:

| ცვლადი | აღწერა |
|---|---|
| `DATABASE_URL` | Neon-ის pooled connection string (**სავალდებულო**) |
| `SHOPSPHERE_SECRET_KEY` | სესიის საიდუმლო გასაღები: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `FLASK_ENV_NAME` | `development` ან `production` |
| `SESSION_COOKIE_SECURE` | HTTPS-ზე `1` |
| `TEST_DATABASE_URL` | იზოლირებული სატესტო ბაზა (არასავალდებულო) |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` | კავშირების პულის ზომა |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD` | seed-ით შექმნილი ადმინის მონაცემები |
| `SHOW_DEMO_ACCOUNTS` | `1` (ნაგულისხმევი) — სადემონსტრაციო ანგარიშები შესვლის გვერდზე, `0` — დამალვა |

> ბაზის მონაცემები კოდში არსად წერია, მხოლოდ გარემოს ცვლადებშია. `.env` დამატებულია `.gitignore`-ში.
> აპლიკაცია `DATABASE_URL`-ის გარეშე არ ეშვება და აჩვენებს გასაგებ შეცდომას.
> `postgres://` და `postgresql://` მისამართები ავტომატურად გადაიწერება `postgresql+psycopg://` ფორმატში.

### 4. ბაზის ინიციალიზაცია

```powershell
flask --app app db upgrade     # ცხრილების შექმნა მიგრაციებით
flask --app app seed           # 6 კატეგორია, 25 პროდუქტი, 4 კუპონი, ადმინი და დემო მომხმარებელი
```

სხვა ბრძანებები:

```powershell
flask --app app seed --if-empty      # seed მხოლოდ ცარიელ ბაზაზე (გამოიყენება Render-ზე)
flask --app app init-db --drop       # ცხრილების წაშლა და თავიდან შექმნა — ითხოვს დადასტურებას, პროდაქშენში აკრძალულია
flask --app app export-backup        # სრული JSON ასლი exports/ საქაღალდეში
flask --app app db migrate -m "..."  # ახალი მიგრაცია მოდელების შეცვლის შემდეგ
```

### 5. გაშვება

```powershell
flask --app app run --debug
```

გახსენით http://127.0.0.1:5000

## სადემონსტრაციო ანგარიშები

| როლი | ელ-ფოსტა | პაროლი |
|---|---|---|
| ადმინისტრატორი | `admin@shopsphere.ge` | `Admin12345` |
| მომხმარებელი | `demo@shopsphere.ge` | `Demo12345` |

ორივე ანგარიში ჩანს შესვლის გვერდზე — ბარათზე დაჭერით ველები ავტომატურად ივსება (გამოსართავად `SHOW_DEMO_ACCOUNTS=0`).
ადმინის მონაცემები იცვლება `ADMIN_EMAIL` / `ADMIN_PASSWORD` ცვლადებით.

## კუპონები

| კოდი | ტიპი | მნიშვნელობა | მინ. შეკვეთა | შენიშვნა |
|---|---|---|---|---|
| `SAVE10` | პროცენტული | 10% | 100 ₾ | |
| `WELCOME20` | ფიქსირებული | 20 ₾ | 80 ₾ | |
| `SPHERE25` | პროცენტული | 25% | 300 ₾ | მოქმედებს 90 დღე |
| `SUMMER50` | პროცენტული | 50% | — | ვადაგასულია (შეცდომის საჩვენებლად) |

მიწოდება 150 ₾-დან უფასოა, ნაკლებ თანხაზე ღირს 7 ₾.

## ტესტები

```powershell
python -m pytest
```

- თუ `TEST_DATABASE_URL` მითითებულია (მაგ. Neon-ის `test` branch), ტესტები PostgreSQL-ზე გაეშვება.
- თუ არა, გამოიყენება მეხსიერებაში შექმნილი იზოლირებული ბაზა, რომელიც ყოველი ტესტის შემდეგ ქრება. მთავარ ბაზას ტესტები არასოდეს ეხება.

ბოლო გაშვების შედეგი: **110 passed** მეხსიერების ბაზაზე (2026-12-17). Neon PostgreSQL-ზე ბოლოს გაეშვა ნისიის ფუნქციამდელი ნაკრები: **101 passed** (დეტალები: [docs/testing.md](docs/testing.md)).

## დეპლოი Render-ზე

1. ატვირთეთ პროექტი GitHub-ზე (`.env` არ აიტვირთება).
2. Render-ში აირჩიეთ **New → Blueprint** და მიუთითეთ რეპოზიტორია. `render.yaml` შექმნის web სერვისს.
3. **Environment** ჩანართში შეავსეთ `DATABASE_URL` (Neon pooled string), `ADMIN_EMAIL` და `ADMIN_PASSWORD`. `SHOPSPHERE_SECRET_KEY` ავტომატურად გენერირდება.
4. ყოველ გაშვებაზე სრულდება:
   `flask --app app db upgrade && flask --app app seed --if-empty && gunicorn wsgi:app`

იგივე ბრძანება წერია `Procfile`-შიც, სხვა პლატფორმებისთვის.

## უსაფრთხოება

- პაროლები ინახება Werkzeug-ის ჰეშით (scrypt/pbkdf2) და არასოდეს ღია ტექსტად.
- CSRF ტოკენი მოწმდება ყველა POST მოთხოვნაზე (ფორმის ველით ან `X-CSRFToken` header-ით).
- როლებზე დაფუძნებული წვდომა: `login_required` დეკორატორი და `require_admin` — admin Blueprint-ის `before_request`, რომელიც ყველა `/admin` მარშრუტს ერთ ადგილას იცავს (`AuthorizationError` → 403).
- open redirect-ისგან დაცვა (`next` პარამეტრი), უსაფრთხოების HTTP header-ები, HttpOnly/SameSite cookie-ები.
- ფასი და კუპონი ყოველთვის სერვერზე ხელახლა ითვლება; კლიენტის მიერ გამოგზავნილ თანხას სისტემა არ ენდობა.

## დოკუმენტაცია

| ფაილი | შინაარსი |
|---|---|
| [docs/project_description.md](docs/project_description.md) | პროექტის აღწერა და მიზნები |
| [docs/algorithm.md](docs/algorithm.md) | ალგორითმები და ბლოკ-სქემები |
| [docs/architecture.md](docs/architecture.md) | არქიტექტურა და მოდულები |
| [docs/database_erd.md](docs/database_erd.md) | ბაზის ERD და Neon-ის კონფიგურაცია |
| [docs/paradigms.md](docs/paradigms.md) | 10 საუნივერსიტეტო მოთხოვნა კოდის მაგალითებით |
| [docs/testing.md](docs/testing.md) | ტესტირება და შედეგები |
| [docs/conclusion.md](docs/conclusion.md) | დასკვნა |
| [docs/references.md](docs/references.md) | წყაროები |
| [docs/presentation.md](docs/presentation.md) | პრეზენტაცია (15 სლაიდი) |
| [docs/defense_script.md](docs/defense_script.md) | დაცვის სცენარი |
