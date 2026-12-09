# პროგრამირების პარადიგმები — 10 საუნივერსიტეტო მოთხოვნა

ქვემოთ თითოეულ მოთხოვნას ახლავს ფაილის მისამართი და **რეალური კოდის** ნაწყვეტი პროექტიდან. ყველა ეს კოდი აპლიკაციაში გამოიყენება და ტესტებით მოწმდება.

---

## 1. პროცედურული პროგრამირება

**ფაილები:** `utils/helpers.py`, `utils/validators.py`

დამოუკიდებელი ფუნქციები, რომლებიც იღებენ მონაცემს და აბრუნებენ შედეგს:

| ფუნქცია | ფაილი | დანიშნულება |
|---|---|---|
| `calculate_total(items)` | helpers.py | კალათის ჯამი Σ(ფასი × რაოდენობა) |
| `calculate_discount(subtotal, type, value)` | helpers.py | ფასდაკლების თანხა |
| `validate_email(email)` | validators.py | ელ-ფოსტის ნორმალიზება და შემოწმება |
| `validate_product(data)` | validators.py | პროდუქტის ველების ვალიდაცია (ყველა შეცდომა ერთად) |
| `generate_order_number()` | helpers.py | `SS-20261206-7F3A9C` |
| `export_orders_to_json(orders, path)` | helpers.py | შეკვეთების JSON ექსპორტი |

```python
def calculate_total(items: Iterable) -> Decimal:
    def line(item) -> Decimal:
        if isinstance(item, tuple):
            price, qty = item
        else:
            price, qty = item.unit_price, item.quantity
        return to_decimal(price) * int(qty)

    return quantize_money(sum_decimals(map(line, items)))


def generate_order_number(now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    return f"SS-{now:%Y%m%d}-{secrets.token_hex(3).upper()}"
```

```python
def validate_email(email: str) -> str:
    email = (email or "").strip().lower()
    if not email:
        raise ValidationError("ელ-ფოსტა სავალდებულოა.")
    if len(email) > 254 or not EMAIL_RE.match(email):
        raise ValidationError("ელ-ფოსტის ფორმატი არასწორია.")
    return email
```

## 2. ობიექტზე ორიენტირებული პროგრამირება (OOP)

**ფაილები:** `models/discount.py`, `models/*.py`, `utils/exceptions.py`

- **აბსტრაქცია:** `DiscountStrategy(ABC)` აბსტრაქტული მეთოდებით `calculate()` და `describe()`.
- **მემკვიდრეობა:** `PercentageDiscount`, `FixedAmountDiscount`, `NoDiscount` (null-object). ყველა მოდელი იღებს `BaseModel`-ს (`id`, `created_at`, `updated_at`, `to_dict`).
- **ინკაფსულაცია:**
  - `User._password_hash` — პაროლი მხოლოდ ჩაწერადი property-ა, წაკითხვისას აგდებს `AttributeError`-ს;
  - `PercentageDiscount._percent` ხელმისაწვდომია მხოლოდ წაკითხვადი property-ით.
- **პოლიმორფიზმი:** კოდი იძახებს `strategy.calculate()`-ს ისე, რომ არ იცის კონკრეტული კლასი.

```python
class DiscountStrategy(ABC):
    @abstractmethod
    def calculate(self, amount: Decimal) -> Decimal: ...

    @abstractmethod
    def describe(self) -> str: ...

    def apply(self, amount: Decimal) -> Decimal:          # საერთო ლოგიკა ყველა ქვეკლასისთვის
        amount = to_decimal(amount)
        return max(quantize_money(amount - self.calculate(amount)), ZERO)


class PercentageDiscount(DiscountStrategy):
    def calculate(self, amount):
        return min(quantize_money(amount * self._percent / Decimal(100)), quantize_money(amount))


class FixedAmountDiscount(DiscountStrategy):
    def calculate(self, amount):
        return min(self._amount, quantize_money(amount))   # ფასი უარყოფითი ვერ გახდება


STRATEGIES: dict[str, type[DiscountStrategy]] = {
    "percentage": PercentageDiscount,
    "fixed": FixedAmountDiscount,
}

def build_strategy(discount_type: str, value) -> DiscountStrategy:   # factory
    return STRATEGIES[discount_type](value)
```

ერთი და იგივე სტრატეგიები გამოიყენება ორ ადგილას:

- `Product.final_price` → `PercentageDiscount(sale_percent).apply(price)`;
- `Discount.calculate()` (კუპონები) → პროცედურული `calculate_discount(subtotal, type, value)` → `build_strategy(...).calculate()`.

**Duck typing:** `CartItem` (ბაზის ჩანაწერი) და `CartLine` (სესიის dataclass) ერთსა და იმავე ინტერფეისს ავლენენ: `product`, `quantity`, `unit_price`, `line_total`. ამიტომ `calculate_total` (კალათის ერთადერთი ჯამის ფუნქცია) და შაბლონები ორივე ტიპთან ერთნაირად მუშაობს.

## 3. ფუნქციური პროგრამირება

**ფაილი:** `utils/functional_utils.py`

`lambda`, `map()`, `filter()` და `functools.reduce()` გამოიყენება რეალურ ფუნქციონალში: კატალოგის ფილტრებში, კალათის ჯამებში, ფასების მასობრივ ცვლილებაში და ადმინის გრაფიკში.

```python
SORT_OPTIONS = {
    "price_asc":  ("ფასი: ზრდადობით",  lambda p: p.final_price, False),
    "price_desc": ("ფასი: კლებადობით", lambda p: p.final_price, True),
    "name":       ("სახელით (ა–ჰ)",    lambda p: p.name.casefold(), False),
    ...
}

def filter_products(products, *, query=None, category_ids=None, min_price=None, ...):
    predicates = [lambda p: p.is_active]
    if min_price is not None:
        predicates.append(lambda p: p.final_price >= min_price)
    ...
    return list(filter(lambda p: all(map(lambda pred: pred(p), predicates)), products))

def apply_percentage(prices, percent):                       # map — ფასების ცვლილება ადმინში
    factor = Decimal(1) + Decimal(percent) / Decimal(100)
    return list(map(lambda price: max(quantize_money(price * factor), ZERO), prices))

def sum_decimals(values):                                    # reduce — ჯამი
    return reduce(lambda acc, value: acc + value, values, ZERO)

def count_items(items):                                      # reduce — ნივთების რაოდენობა კალათაში
    return reduce(lambda acc, item: acc + item.quantity, items, 0)
```

ფუნქციები **სუფთაა** (pure): არ ცვლიან შემავალ მონაცემს, ერთსა და იმავე შესავალზე ერთსა და იმავე შედეგს აბრუნებენ, ამიტომ ტესტირება მარტივია.

## 4. მონაცემთა ბაზა

**ფაილები:** `models/`, `database/db.py`, `migrations/`, `config.py`

- Neon Serverless PostgreSQL, SQLAlchemy ORM, Flask-Migrate (Alembic).
- 8 ძირითადი ცხრილი: `users`, `categories`, `products`, `carts`, `cart_items`, `orders`, `order_items`, `discounts`.
- ურთიერთკავშირები:
  - 1:1 — User ↔ Cart;
  - 1:N — Category → Product, Order → OrderItem, User → Order.
- `PRIMARY KEY`, `FOREIGN KEY` (`CASCADE` / `RESTRICT` / `SET NULL`), `UNIQUE`, `CHECK` და ინდექსები.
- ტრანზაქციები და `SELECT ... FOR UPDATE`.

```python
class Product(BaseModel):
    __tablename__ = "products"
    __table_args__ = (
        db.CheckConstraint("price_cents > 0", name="ck_products_price_positive"),
        db.CheckConstraint("stock >= 0", name="ck_products_stock_non_negative"),
        db.CheckConstraint("sale_percent >= 0 AND sale_percent <= 90", name="ck_products_sale_range"),
        db.Index("ix_products_category_active", "category_id", "is_active"),
    )
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id", ondelete="RESTRICT"), nullable=False)
```

დეტალები: [database_erd.md](database_erd.md).

## 5. გამონაკლისების დამუშავება

**ფაილები:** `utils/exceptions.py`, `database/db.py`, `utils/json_handler.py`, `app.py`

საკუთარი იერარქია: `ShopSphereError` → `ValidationError`, `AuthenticationError`, `AuthorizationError`, `ProductNotFoundError`, `InsufficientStockError`, `InvalidDiscountError`, `EmptyCartError`, `OrderNotFoundError`, `DatabaseError`, `JsonFileError`.

თითოეულს აქვს ქართული შეტყობინება და HTTP სტატუსის კოდი.

```python
@contextmanager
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
        logger.debug("Transaction finished: %s", status)
```

გლობალური დამმუშავებლები (`app.py`) აჩვენებენ ქართულ შეცდომის გვერდს. თუ მოთხოვნა AJAX-ია, აბრუნებენ JSON-ს. მომხმარებელი Python-ის traceback-ს ვერასოდეს ხედავს.

## 6. ფაილებთან მუშაობა (JSON)

**ფაილები:** `utils/json_handler.py`, `services/backup_service.py`

- `ShopJSONEncoder`: `Decimal` → string (სიზუსტე არ იკარგება), `datetime` → ISO 8601.
- `write_json`: ატომური ჩაწერა (`tempfile` + `os.replace`), `try / except / finally`.
- `read_json`: ცალ-ცალკე იჭერს `FileNotFoundError`-ს, `JSONDecodeError`-ს (ხაზის ნომრით) და `OSError`-ს.
- ადმინ-პანელიდან: შეკვეთების, პროდუქტების და სრული ბაზის ექსპორტი (პაროლის ჰეშების გარეშე), ჩამოტვირთვა და პროდუქტების იმპორტი. ფაილის სახელი მოწმდება path traversal-ის წინააღმდეგ.
- CLI: `flask --app app export-backup`.

```python
def write_json(path: str, data) -> str:
    tmp_path = None
    try:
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
            os.remove(tmp_path)
```

## 7. მოდულური სტრუქტურა

```
models/    → მონაცემთა მოდელები (თითო დომენი თითო ფაილში)
services/  → ბიზნეს-ლოგიკა (auth, product, cart, discount, order, backup)
routes/    → HTTP მარშრუტები (5 Blueprint)
utils/     → helpers, validators, functional_utils, json_handler, exceptions, security
database/  → კავშირი, ტრანზაქცია, seed
templates/ → Jinja2 შაბლონები და მაკროები
tests/     → Pytest
```

- **Application factory** (`create_app`) საშუალებას იძლევა შეიქმნას სხვადასხვა კონფიგურაციის აპლიკაცია: dev, prod, test.
- **Blueprints** ჩამოთვლილია `routes/__init__.py`-ის `BLUEPRINTS` tuple-ში.
- ფენებს შორის დამოკიდებულება ცალმხრივია: routes → services → models/utils.

## 8. მონაცემთა სტრუქტურები

| სტრუქტურა | სად | რისთვის |
|---|---|---|
| `list` | `get_lines()`, `filter_products()` | კალათის ხაზები, ფილტრირებული პროდუქტები |
| `dict` | `session["cart"]`, `STRATEGIES`, `SORT_OPTIONS`, `STATUS_LABELS`, `INFO_PAGES` | სესიის კალათა `{product_id: qty}`, factory, კონფიგურაცია |
| `dict[str, set]` | `STATUS_TRANSITIONS` | შეკვეთის სტატუსების მდგომარეობის მანქანა |
| `set` | `unique_category_names()`, `category_ids` | უნიკალური კატეგორიები, სწრაფი `in` შემოწმება O(1) |
| `tuple` | `ORDER_STATUSES`, `ROLES`, `DISCOUNT_TYPES`, `BLUEPRINTS`, `simulate_payment()` | უცვლელი მნიშვნელობები, მრავალი მნიშვნელობის დაბრუნება |
| `@dataclass` | `CartLine`, `CartSummary`, `CatalogFilters` | სტრუქტურირებული მონაცემები |

```python
STATUS_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"paid", "processing", "cancelled"},
    "paid": {"processing", "shipped", "cancelled"},
    "processing": {"shipped", "cancelled"},
    "shipped": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}
```

## 9. ტესტირება (Pytest)

**საქაღალდე:** `tests/` — 101 ტესტი 8 ფაილში. fixture-ები ქმნიან იზოლირებულ ბაზას ყოველი ტესტისთვის, სატესტო მონაცემებს და ავტორიზებულ კლიენტებს (`logged_in`, `admin_client`).

```python
def test_coupon_example_from_spec():
    # SAVE10, ჯამი 500 ₾ → ფასდაკლება 50 ₾, საბოლოო 450 ₾
    assert calculate_discount(Decimal("500"), "percentage", 10) == Decimal("50.00")

def test_abstract_class_cannot_be_instantiated():
    with pytest.raises(TypeError):
        DiscountStrategy()
```

დეტალები და შედეგები: [testing.md](testing.md).

## 10. ქართული დოკუმენტაცია

- `README.md` — ინსტალაცია, Neon, გაშვება, დეპლოი.
- `docs/` — 10 დოკუმენტი: აღწერა, ალგორითმები, არქიტექტურა, ERD, პარადიგმები, ტესტირება, დასკვნა, წყაროები, პრეზენტაცია, დაცვის სცენარი.
- კოდის docstring-ები და კომენტარები ქართულად. მომხმარებლის ინტერფეისი და შეცდომის შეტყობინებები სრულად ქართულია.
