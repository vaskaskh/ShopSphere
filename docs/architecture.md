# არქიტექტურა

## 1. ზოგადი სქემა

ShopSphere არის მრავალფენიანი (layered) Flask აპლიკაცია, რომელიც აწყობილია **application factory**-ით (`create_app`).

```mermaid
flowchart TB
    Browser["ბრაუზერი<br/>HTML + CSS + JS"] -->|HTTP| Routes
    subgraph Flask["Flask აპლიკაცია (gunicorn / Render)"]
        Security["utils/security.py<br/>CSRF, g.user, login_required, require_admin"]
        Routes["routes/ (Blueprints)<br/>shop · auth · cart · orders · admin"]
        Services["services/<br/>ბიზნეს-ლოგიკა"]
        Models["models/<br/>SQLAlchemy ORM"]
        Utils["utils/<br/>helpers · validators · functional_utils<br/>json_handler · exceptions"]
        Templates["templates/ (Jinja2)"]
        Security --> Routes
        Routes --> Services
        Routes --> Templates
        Services --> Models
        Services --> Utils
        Models --> Utils
    end
    Models -->|psycopg 3, SSL, pool| Neon[("Neon Serverless<br/>PostgreSQL")]
    Services -->|atomic write| Files[("exports/*.json")]
```

## 2. ფენები და პასუხისმგებლობები

| ფენა | საქაღალდე | პასუხისმგებლობა |
|---|---|---|
| პრეზენტაცია | `templates/`, `static/` | HTML (Jinja2 მაკროები), დიზაინ-სისტემა CSS-ში, პროგრესული JS |
| მარშრუტები | `routes/` | HTTP-ის დამუშავება: ფორმების წაკითხვა, სერვისის გამოძახება, render/redirect, flash შეტყობინებები |
| სერვისები | `services/` | ბიზნეს-წესები: კალათა, კუპონები, შეკვეთის ტრანზაქცია, სტატისტიკა, backup |
| მოდელები | `models/` | ცხრილები, შეზღუდვები, ურთიერთკავშირები, დომენური თვისებები (`final_price`, `is_expired` ...) |
| ინფრასტრუქტურა | `database/`, `config.py` | ბაზასთან კავშირი, პული, მიგრაციები, `transaction()`, seed |
| დამხმარეები | `utils/` | სუფთა ფუნქციები, ვალიდაცია, JSON, გამონაკლისები, უსაფრთხოება |

მარშრუტები პირდაპირ SQL-ს არ წერენ: ბაზასთან მუშაობა სერვისების ფენაშია. ეს კოდს ტესტირებადს ხდის.

## 3. Blueprints

| Blueprint | პრეფიქსი | ძირითადი მარშრუტები |
|---|---|---|
| `shop` | `/` | `/`, `/products`, `/category/<slug>`, `/product/<id>`, `/newsletter`, `/info/<page>` |
| `auth` | `/` | `/register`, `/login`, `/logout`, `/profile` |
| `cart` | `/cart` | `/`, `/add`, `/update`, `/remove`, `/clear`, `/coupon`, `/coupon/remove`, `/count` |
| `orders` | `/` | `/checkout`, `/orders`, `/orders/<n>`, `/orders/<n>/success`, `/orders/<n>/cancel` |
| `admin` | `/admin` | დაფა, `products`, `categories`, `discounts`, `orders`, `users`, `backups` |

## 4. მოთხოვნის სასიცოცხლო ციკლი

1. `before_request → load_current_user`: სესიიდან `user_id`-ის მიხედვით `g.user` იტვირთება. დაბლოკილი მომხმარებელი სესიიდან გამოდის.
2. `before_request → csrf_protect`: ყველა POST/PUT/PATCH/DELETE მოწმდება სესიის ტოკენთან, `hmac.compare_digest`-ით.
3. უფლების შემოწმება: `login_required` (მომხმარებლის მარშრუტები) ან `require_admin` (admin Blueprint-ის `before_request` — ყველა `/admin` მარშრუტისთვის ერთ ადგილას). შემდეგ მარშრუტი იძახებს სერვისს.
4. სერვისი ცვლილებებს `transaction()` კონტექსტში აკეთებს.
5. `ShopSphereError` გამონაკლისს გლობალური დამმუშავებელი გარდაქმნის ქართულ შეცდომის გვერდად ან JSON პასუხად.
6. `after_request` ამატებს უსაფრთხოების header-ებს (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).

## 5. კონფიგურაცია

`config.py`-ში სამი კლასია: `DevelopmentConfig` (`Config`), `ProductionConfig` და `TestingConfig`. არჩევა ხდება `FLASK_ENV_NAME`-ით.

- `DATABASE_URL` სავალდებულოა. `normalize_database_url()` მას გადაიყვანს `postgresql+psycopg://` დრაივერზე.
- Neon-ისთვის `engine_options_for()` აბრუნებს:
  - `pool_pre_ping=True` — serverless compute შეიძლება „დაიძინოს“ და კავშირი გაწყდეს;
  - `pool_recycle=280` — კავშირი Neon-ის idle timeout-მდე ახლდება;
  - `pool_size`, `max_overflow` — გარემოს ცვლადებიდან;
  - `connect_timeout=10`.
- Production რეჟიმში `SHOPSPHERE_SECRET_KEY` აუცილებელია და cookie-ები `Secure` ხდება.

## 6. მონაცემების ნაკადი: კალათა → შეკვეთა

```mermaid
sequenceDiagram
    actor U as მომხმარებელი
    participant R as routes/orders.py
    participant OS as order_service
    participant CS as cart_service
    participant DB as Neon PostgreSQL
    U->>R: POST /checkout (ფორმა + CSRF)
    R->>OS: place_order(user, form)
    OS->>OS: validate_checkout_form()
    OS->>CS: build_summary() — Decimal გამოთვლა
    OS->>DB: BEGIN
    OS->>DB: SELECT products ... FOR UPDATE
    OS->>DB: SELECT discount ... FOR UPDATE
    OS->>DB: INSERT orders, order_items · UPDATE stock, times_used
    OS->>OS: simulate_payment()
    OS->>DB: DELETE cart_items
    OS->>DB: COMMIT (ან ROLLBACK შეცდომისას)
    R-->>U: redirect /orders/<n>/success
```

## 7. ფრონტენდი

- **CSS** (`static/css/style.css`): CSS ცვლადებზე აგებული დიზაინ-სისტემა. ფერებია თეთრი, თბილი თეთრი, charcoal და terracotta აქცენტი; შრიფტები Noto Sans/Serif Georgian. ადაპტიურობა 1100, 960 და 640 px წერტილებზე.
- **JS** (`static/js/main.js`): ფრეიმვორკის გარეშე, პროგრესული გაუმჯობესების პრინციპით. JS-ის გარეშეც ყველა ფორმა მუშაობს.
  - AJAX კალათა, toast-ები, ფილტრების drawer, რაოდენობის stepper-ები, პაროლის სიძლიერე, `data-confirm`, სურათის fallback.

## 8. დეპლოი

```mermaid
flowchart LR
    GH[GitHub] --> Render["Render Web Service<br/>pip install -r requirements.txt"]
    Render -->|startCommand| M["flask db upgrade"] --> S["flask seed --if-empty"] --> G["gunicorn wsgi:app"]
    G -->|DATABASE_URL, SSL| Neon[(Neon pooler)]
```
