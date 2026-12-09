import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

DIAGRAMS = {
    "fig_architecture": """
flowchart TB
    Browser["ბრაუზერი<br/>HTML · CSS · JavaScript"] -->|HTTP მოთხოვნა| Security
    subgraph Flask["Flask აპლიკაცია (create_app)"]
        Security["utils/security.py<br/>CSRF · g.user · RBAC"]
        Routes["routes/ — 5 Blueprint<br/>shop · auth · cart · orders · admin"]
        Services["services/<br/>ბიზნეს-ლოგიკა"]
        Models["models/<br/>SQLAlchemy ORM"]
        Utils["utils/<br/>helpers · validators · functional_utils<br/>json_handler · exceptions"]
        Templates["templates/ — Jinja2"]
        Security --> Routes
        Routes --> Services
        Routes --> Templates
        Services --> Models
        Services --> Utils
        Models --> Utils
    end
    Models -->|psycopg 3 · SSL · კავშირების პული| Neon[("Neon Serverless<br/>PostgreSQL")]
    Services -->|ატომური ჩაწერა| Files[("exports/*.json")]
""",
    "fig_modules": """
flowchart LR
    subgraph R["routes — Blueprints"]
        shop[shop.py]
        auth[auth.py]
        cart[cart.py]
        orders[orders.py]
        admin[admin.py]
    end
    subgraph S["services — ბიზნეს-ლოგიკა"]
        ps[product_service]
        as_[auth_service]
        cs[cart_service]
        ds[discount_service]
        os_[order_service]
        bs[backup_service]
    end
    subgraph M["models — ORM"]
        mp[Product · Category]
        mu[User]
        mc[Cart · CartItem]
        md[Discount]
        mo[Order · OrderItem]
    end
    U["utils — helpers · validators · functional_utils · json_handler · exceptions (საერთო ყველა ფენისთვის)"]
    shop --> ps
    auth --> as_
    cart --> cs
    cart --> ds
    orders --> os_
    admin --> bs
    ps --> mp
    as_ --> mu
    cs --> mc
    ds --> md
    os_ --> mo
    os_ -.-> cs
    cs -.-> ds
    S --> U
""",
    "fig_user_workflow": """
flowchart TB
    subgraph R1[" "]
        direction LR
        A([მთავარი გვერდი]) --> B[კატალოგი:<br/>ძებნა · ფილტრი · დალაგება] --> C[პროდუქტის გვერდი] --> D[კალათაში დამატება] --> E[კალათა:<br/>რაოდენობა · კუპონი]
    end
    subgraph R2[" "]
        direction LR
        F{ავტორიზებულია?} -- არა --> G[შესვლა / რეგისტრაცია<br/>კალათის შერწყმა] --> H[შეკვეთის გაფორმება]
        F -- კი --> H
        H --> I[გადახდის სიმულაცია] --> J([შეკვეთა მიღებულია<br/>SS-YYYYMMDD-XXXXXX]) --> K[ჩემი შეკვეთები:<br/>დეტალები · გაუქმება]
    end
    R1 -- კალათიდან checkout-ზე --> R2
    style R1 fill:#fff,stroke:#fff
    style R2 fill:#fff,stroke:#fff
""",
    "fig_checkout_sequence": """
sequenceDiagram
    actor U as მომხმარებელი
    participant R as routes/orders.py
    participant OS as order_service
    participant CS as cart_service
    participant DB as Neon PostgreSQL
    U->>R: POST /checkout (ფორმა + CSRF)
    R->>OS: place_order(user, form)
    OS->>OS: validate_checkout_form()
    OS->>CS: build_summary() — Decimal
    OS->>DB: BEGIN
    OS->>DB: SELECT products … FOR UPDATE
    OS->>DB: SELECT discount … FOR UPDATE
    OS->>DB: INSERT orders, order_items · UPDATE stock
    OS->>OS: simulate_payment()
    OS->>DB: DELETE cart_items
    OS->>DB: COMMIT (შეცდომისას ROLLBACK)
    R-->>U: redirect /orders/№/success
""",
    "fig_erd": """
erDiagram
    direction LR
    CATEGORIES ||--o{ PRODUCTS : "1:N"
    PRODUCTS ||--o{ CART_ITEMS : "1:N"
    PRODUCTS |o--o{ ORDER_ITEMS : "SET NULL"
    CARTS ||--o{ CART_ITEMS : "1:N"
    ORDERS ||--|{ ORDER_ITEMS : "1:N"
    USERS ||--o| CARTS : "1:1"
    USERS ||--o{ ORDERS : "1:N"
    USERS {
        int id PK
        varchar email UK
        varchar full_name
        varchar password_hash
        varchar role
        bool is_active
    }
    CATEGORIES {
        int id PK
        varchar name UK
        varchar slug UK
        int sort_order
    }
    PRODUCTS {
        int id PK
        varchar name
        int price_cents
        int sale_percent
        int stock
        bool is_active
        int category_id FK
    }
    CARTS {
        int id PK
        int user_id FK
    }
    CART_ITEMS {
        int id PK
        int cart_id FK
        int product_id FK
        int quantity
    }
    ORDERS {
        int id PK
        varchar order_number UK
        int user_id FK
        varchar status
        varchar payment_status
        int total_cents
        varchar discount_code
    }
    ORDER_ITEMS {
        int id PK
        int order_id FK
        int product_id FK
        varchar product_name
        int unit_price_cents
        int quantity
    }
    DISCOUNTS {
        int id PK
        varchar code UK
        varchar discount_type
        int value_hundredths
        int min_order_cents
        timestamptz expires_at
        bool is_active
    }
    NEWSLETTER_SUBSCRIBERS {
        int id PK
        varchar email UK
    }
""",
    "fig_order_states": """
stateDiagram-v2
    direction LR
    [*] --> pending
    pending --> paid
    pending --> processing
    pending --> cancelled
    paid --> processing
    paid --> shipped
    paid --> cancelled
    processing --> shipped
    processing --> cancelled
    shipped --> delivered
    delivered --> [*]
    cancelled --> [*]
""",
}

HTML = """<!doctype html><html><head><meta charset="utf-8">
<style>body{margin:0;background:#fff;font-family:Sylfaen,'Noto Sans Georgian',sans-serif}
#d{display:inline-block;padding:16px} #d svg{padding:6px;background:#fff}</style>
<script src="https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js"></script></head>
<body><div id="d"><pre class="mermaid">%s</pre></div>
<script>mermaid.initialize({startOnLoad:true, theme:'neutral',
  themeVariables:{fontFamily:'Sylfaen, Noto Sans Georgian, sans-serif', fontSize:'15px'},
  flowchart:{htmlLabels:true, curve:'basis', useMaxWidth:false}, sequence:{useMaxWidth:false},
  er:{fontSize:14, useMaxWidth:false}, state:{useMaxWidth:false}});</script></body></html>"""

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1400, "height": 1000}, device_scale_factor=2.5)
    only = set(sys.argv[2:])
    for name, src in DIAGRAMS.items():
        if only and name not in only:
            continue
        page.set_content(HTML % src.strip(), wait_until="networkidle")
        page.wait_for_selector("#d svg", timeout=20000)
        page.wait_for_timeout(400)
        page.locator("#d svg").screenshot(path=str(OUT / f"{name}.png"))
        print("rendered", name)
    browser.close()
