# მონაცემთა ბაზა — ERD და Neon PostgreSQL

## 1. ტექნოლოგია

- **ბაზა:** Neon Serverless PostgreSQL. compute და storage გაყოფილია, ამიტომ ბაზა ავტომატურად მასშტაბირდება და „იძინებს“. მხარს უჭერს branch-ებს და აქვს ჩაშენებული connection pooler (PgBouncer).
- **დრაივერი:** psycopg 3 (`postgresql+psycopg://`).
- **ORM:** SQLAlchemy 2.1 + Flask-SQLAlchemy.
- **მიგრაციები:** Flask-Migrate (Alembic). საწყისი მიგრაციაა `migrations/versions/5679cfaeaf44_initial_schema.py`.

## 2. ER დიაგრამა

```mermaid
erDiagram
    USERS ||--o| CARTS : "აქვს (1:1)"
    USERS ||--o{ ORDERS : "აფორმებს (1:N)"
    CARTS ||--o{ CART_ITEMS : "შეიცავს (1:N)"
    PRODUCTS ||--o{ CART_ITEMS : "კალათაში (1:N)"
    CATEGORIES ||--o{ PRODUCTS : "აერთიანებს (1:N)"
    ORDERS ||--|{ ORDER_ITEMS : "შედგება (1:N)"
    PRODUCTS |o--o{ ORDER_ITEMS : "snapshot (SET NULL)"
    DISCOUNTS ||..o{ ORDERS : "discount_code (ლოგიკური)"

    USERS {
        int id PK
        varchar email UK "254"
        varchar full_name "120"
        varchar phone
        varchar address
        varchar city
        varchar password_hash "ჰეში"
        varchar role "customer | admin"
        bool is_active
        timestamptz created_at
        timestamptz updated_at
    }
    CATEGORIES {
        int id PK
        varchar name UK
        varchar slug UK
        varchar description
        varchar image_url
        int sort_order
        timestamptz created_at
    }
    PRODUCTS {
        int id PK
        varchar name
        varchar brand
        text description
        int price_cents "CHECK > 0"
        int sale_percent "CHECK 0..90"
        int stock "CHECK >= 0"
        varchar image_url
        bool is_featured
        bool is_active
        int category_id FK "RESTRICT"
        timestamptz created_at
    }
    CARTS {
        int id PK
        int user_id FK,UK "CASCADE"
        timestamptz created_at
    }
    CART_ITEMS {
        int id PK
        int cart_id FK "CASCADE"
        int product_id FK "CASCADE"
        int quantity "CHECK > 0"
    }
    ORDERS {
        int id PK
        varchar order_number UK "SS-YYYYMMDD-XXXXXX"
        int user_id FK "RESTRICT"
        varchar status
        varchar full_name
        varchar email
        varchar phone
        varchar city
        varchar address
        varchar note
        varchar payment_method "card | cash"
        varchar payment_status "unpaid | paid | refunded"
        varchar payment_reference
        int subtotal_cents
        int savings_cents
        int discount_cents
        int shipping_cents
        int total_cents
        varchar discount_code
        timestamptz created_at
    }
    ORDER_ITEMS {
        int id PK
        int order_id FK "CASCADE"
        int product_id FK "SET NULL"
        varchar product_name "snapshot"
        varchar product_image "snapshot"
        int unit_price_cents
        int original_price_cents
        int quantity "CHECK > 0"
    }
    DISCOUNTS {
        int id PK
        varchar code UK
        varchar description
        varchar discount_type "percentage | fixed"
        int value_hundredths
        int min_order_cents
        timestamptz starts_at
        timestamptz expires_at
        bool is_active
        int usage_limit
        int times_used
    }
```

დამატებით არსებობს `newsletter_subscribers (id, email UNIQUE, created_at)`.

## 3. ცხრილები და დიზაინის გადაწყვეტილებები

| ცხრილი | დანიშნულება | მნიშვნელოვანი შეზღუდვები |
|---|---|---|
| `users` | მომხმარებლები და ადმინები | `email UNIQUE`, `CHECK role IN ('customer','admin')` |
| `categories` | კატეგორიები | `name UNIQUE`, `slug UNIQUE` |
| `products` | პროდუქტები | `CHECK price_cents > 0`, `CHECK stock >= 0`, `CHECK sale_percent BETWEEN 0 AND 90`, ინდექსი `ix_products_category_active` |
| `carts` | ავტორიზებული მომხმარებლის კალათა | `user_id UNIQUE` (1:1) |
| `cart_items` | კალათის ხაზები | `UNIQUE(cart_id, product_id)`, `CHECK quantity > 0` |
| `orders` | შეკვეთები | `order_number UNIQUE`, სტატუსის CHECK, ინდექსი სტატუსზე |
| `order_items` | შეკვეთის ხაზები | snapshot ველები; `product_id ON DELETE SET NULL` |
| `discounts` | კუპონები | `code UNIQUE`, `CHECK discount_type`, `CHECK value_hundredths > 0` |

**რატომ მთელი რიცხვები (cents) თანხისთვის?** მცურავი წერტილის რიცხვებში (`float`) ცდომილება გროვდება. მაგალითად, `0.1 + 0.2 ≠ 0.3`. ბაზაში ფასი ინახება თეთრებში (`INTEGER`), Python-ში კი მოდელის property-ები მას `Decimal`-ად აბრუნებს.

**რატომ snapshot `order_items`-ში?** პროდუქტის ფასი ან სახელი შეიძლება მოგვიანებით შეიცვალოს, მაგრამ შეკვეთა უნდა ასახავდეს ყიდვის მომენტის მონაცემებს. ამიტომ სახელი, სურათი და ფასი შეკვეთის ხაზში კოპირდება.

**რატომ `RESTRICT` შეკვეთებზე?** მომხმარებლის ან კატეგორიის წაშლა არ უნდა შლიდეს ფინანსურ ისტორიას. პროდუქტი, რომელიც შეკვეთაშია, ადმინ-პანელიდან არ იშლება, არამედ იმალება (`is_active = false`).

**დრო:** ყველა `DateTime` არის `timezone=True` (PostgreSQL `timestamptz`) და ინახება UTC-ში.

## 4. ტრანზაქციები და კონკურენცია

`database/db.py` → `transaction()` კონტექსტური მენეჯერი:

- წარმატებისას → `COMMIT`;
- `ShopSphereError` (ბიზნეს შეცდომა) → `ROLLBACK` და გამონაკლისის ხელახლა აგდება;
- `IntegrityError` / `SQLAlchemyError` → `ROLLBACK` და `DatabaseError`-ად გარდაქმნა.

შეკვეთის გაფორმებისას (`order_service.place_order`) პროდუქტების და კუპონის რიგები იბლოკება `SELECT ... FOR UPDATE`-ით. ასე ორი ერთდროული შეკვეთა ვერ გაყიდის ერთსა და იმავე ბოლო ერთეულს. პროდუქტები დალაგებული id-ებით იბლოკება, რაც deadlock-ის რისკს ამცირებს.

## 5. Neon-ის დაყენება

1. **Neon Console → New Project** → რეგიონი (მაგ. `aws-eu-central-1`) → ბაზა `neondb`.
2. **Connect → Connection pooling: ON** → დააკოპირეთ სტრიქონი (`...-pooler...neon.tech/neondb?sslmode=require`).
3. ჩასვით `.env`-ში, როგორც `DATABASE_URL` (Render-ზე — Environment-ში). კოდში credentials არ იწერება.
4. სქემის შექმნა: `flask --app app db upgrade`, მონაცემების ჩატვირთვა: `flask --app app seed`.
5. ტესტებისთვის: **Branches → Create branch `test`** → მისი სტრიქონი გადადის `TEST_DATABASE_URL`-ში.

### კავშირების პული

Neon-ის pooler-ი (PgBouncer, transaction mode) ზოგავს სერვერის კავშირებს. აპლიკაციის მხარეს SQLAlchemy-ს პატარა პული აქვს:

| პარამეტრი | მნიშვნელობა | მიზეზი |
|---|---|---|
| `pool_pre_ping` | `True` | compute-ის „გაღვიძების“ შემდეგ მკვდარი კავშირი ავტომატურად იცვლება |
| `pool_recycle` | 280 წმ | კავშირი ახლდება სერვერის idle timeout-მდე |
| `pool_size` / `max_overflow` | 5 / 5 (env) | gunicorn-ის 2 worker × 4 thread-ისთვის საკმარისია |
| `connect_timeout` | 10 წმ | cold start-ის დროს ლოდინის ზღვარი |

### მიგრაციები

```powershell
flask --app app db migrate -m "აღწერა"   # ახალი მიგრაცია მოდელების ცვლილების შემდეგ
flask --app app db upgrade               # გამოყენება
flask --app app db downgrade             # ერთი ნაბიჯით უკან
```
