# ალგორითმები

ამ დოკუმენტში აღწერილია სისტემის ძირითადი ალგორითმები: ფსევდოკოდი და ბლოკ-სქემა (Mermaid).

## 1. რეგისტრაცია და ავტორიზაცია

**რეგისტრაცია** (`services/auth_service.register_user`):

1. სახელის ვალიდაცია: 2–120 სიმბოლო.
2. ელ-ფოსტის ვალიდაცია (`validate_email`): trim, lowercase, regex, მაქს. 254.
3. პაროლის ვალიდაცია: ≥ 8 სიმბოლო, ასო + ციფრი, დამთხვევა.
4. ელ-ფოსტის უნიკალურობის შემოწმება.
5. `User` იქმნება; `user.password = ...` setter ინახავს **მხოლოდ ჰეშს**.
6. ჩაწერა `transaction()`-ში და ავტომატური შესვლა.

```mermaid
flowchart TD
    A([POST /register]) --> B{CSRF ტოკენი სწორია?}
    B -- არა --> X1[400 შეცდომა]
    B -- კი --> C[validate_name / validate_email / validate_password]
    C -- ValidationError --> X2[ფორმა შეცდომებით]
    C -- OK --> D{ელ-ფოსტა უკვე არსებობს?}
    D -- კი --> X2
    D -- არა --> E[User + generate_password_hash]
    E --> F[(INSERT users — transaction)]
    F --> G[login_user: session.clear + user_id]
    G --> H[merge_session_cart]
    H --> I([redirect next ან მთავარი])
```

**ავტორიზაცია:** `authenticate()` ორივე შემთხვევაში, არასწორი ელ-ფოსტისა და არასწორი პაროლისას, ერთსა და იმავე შეტყობინებას აბრუნებს. ასე არ ჩანს, არსებობს თუ არა ანგარიში. შესვლისას სესია თავიდან იწყება (session fixation-ისგან დაცვა), მაგრამ სტუმრის კალათა და კუპონი ინახება.

## 2. კალათა

**დამატება** (`cart_service.add_item`):

```
product ← აქტიური პროდუქტი id-ით, ან ProductNotFoundError
qty ← validate_quantity(qty, 1..99)
თუ მომხმარებელი შესულია:
    transaction: cart ← user.cart ან ახალი Cart; cart.add_product(product, qty)
სხვა შემთხვევაში:
    new_qty ← session.cart[id] + qty
    თუ new_qty > 99 ან new_qty > product.stock → InsufficientStockError
    session.cart[id] ← new_qty
```

**რაოდენობის შეცვლა** (`update_item`): `0` — ხაზის წაშლა; `1..99` — განახლება მარაგის შემოწმებით; უარყოფითი, არარიცხვითი ან 99-ზე მეტი მნიშვნელობა → `ValidationError` და კალათა არ იცვლება.

**შერწყმა შესვლისას** (`merge_session_cart`): სესიის ყოველი ხაზისთვის `allowed = min(stock, 99) − უკვე_კალათაში`. თუ `allowed > 0`, ემატება `min(qty, allowed)`. ასე მარაგის ზღვარი არასოდეს ირღვევა.

```mermaid
flowchart TD
    A([დამატება]) --> B{პროდუქტი აქტიურია?}
    B -- არა --> X[ProductNotFoundError 404]
    B -- კი --> C{1 ≤ qty ≤ 99?}
    C -- არა --> Y[ValidationError]
    C -- კი --> D{მომხმარებელი შესულია?}
    D -- კი --> E[DB კალათა: Cart.add_product]
    D -- არა --> F[სესიის dict]
    E --> G{ჯამური qty ≤ stock?}
    F --> G
    G -- არა --> Z[InsufficientStockError]
    G -- კი --> H([შენახვა + toast / JSON პასუხი])
```

## 3. ფასის და ფასდაკლების გამოთვლა

ყველა გამოთვლა სრულდება `Decimal`-ით და მრგვალდება `ROUND_HALF_UP`-ით 0.01-მდე.

```
ხაზის ფასი      = product.final_price × qty
final_price     = PercentageDiscount(sale_percent).apply(price)    (sale_percent > 0-ის შემთხვევაში)
subtotal        = reduce(+, map(ხაზის ფასი, ხაზები), 0.00)
კუპონის ფასდაკლება:
    discount.validate_for(subtotal)     ← აქტიური? დაწყებული? ვადა? ლიმიტი? მინიმუმი?
    strategy  = STRATEGIES[discount_type](value)    ← პოლიმორფიზმი
    discount  = strategy.calculate(subtotal)        ← ≤ subtotal, ≥ 0
მიწოდება        = 0, თუ subtotal ≥ 150 ₾, სხვა შემთხვევაში 7 ₾
total           = max(subtotal − discount + მიწოდება, 0)
```

**მაგალითი:** კალათა 738.20 ₾ (ფასდაკლებული პროდუქტების შემდეგ), კუპონი `SPHERE25` (25%, მინ. 300 ₾):
`discount = 738.20 × 0.25 = 184.55`. მიწოდება 0 ₾, რადგან 738.20 ≥ 150. `total = 738.20 − 184.55 = 553.65 ₾`.

```mermaid
flowchart TD
    A([კუპონის კოდი]) --> B[validate_discount_code: trim, upper, A-Z0-9]
    B --> C{კუპონი არსებობს?}
    C -- არა --> X[InvalidDiscountError: არ არსებობს]
    C -- კი --> D{is_active?}
    D -- არა --> X2[გამორთულია]
    D -- კი --> E{starts_at ≤ ახლა ≤ expires_at?}
    E -- არა --> X3[ვადა / ჯერ არ დაწყებულა]
    E -- კი --> F{times_used < usage_limit?}
    F -- არა --> X4[ლიმიტი ამოწურულია]
    F -- კი --> G{subtotal ≥ min_order?}
    G -- არა --> X5[მინიმალური თანხა]
    G -- კი --> H[build_strategy → PercentageDiscount / FixedAmountDiscount]
    H --> I[strategy.calculate subtotal]
    I --> J([ფასდაკლება ≤ subtotal])
```

კუპონი სესიაში მხოლოდ კოდის სახით ინახება და **ყოველ ჯერზე ხელახლა მოწმდება**: კალათის ნახვისას, checkout-ზე და შეკვეთის ტრანზაქციის შიგნით. ასე ვადაგასული ან გამორთული კუპონი შეკვეთაში ვერ მოხვდება.

## 4. შეკვეთის გაფორმება

```mermaid
flowchart TD
    A([POST /checkout]) --> B[validate_checkout_form: სახელი, ელ-ფოსტა, ტელეფონი 5XXXXXXXX, ქალაქი, მისამართი, გადახდის მეთოდი]
    B -- შეცდომა --> X1[ფორმა ველების შეცდომებით]
    B -- OK --> C{კალათა ცარიელია?}
    C -- კი --> X2[EmptyCartError]
    C -- არა --> D{კუპონი კვლავ ვალიდურია?}
    D -- არა --> X3[InvalidDiscountError]
    D -- კი --> E[[BEGIN TRANSACTION]]
    E --> F[SELECT products WHERE id IN ... FOR UPDATE]
    F --> G{ყველა ხაზისთვის stock ≥ qty?}
    G -- არა --> R[ROLLBACK → InsufficientStockError]
    G -- კი --> H[Order + OrderItem snapshot; stock -= qty]
    H --> I[კუპონი FOR UPDATE; times_used += 1]
    I --> J[ჯამების ჩაწერა cents-ში]
    J --> K{გადახდის მეთოდი}
    K -- card --> L[simulate_payment → paid, SIM-XXXX, status=paid]
    K -- cash --> M[payment_status=unpaid, status=pending]
    L --> N[კალათის გასუფთავება]
    M --> N
    N --> O[[COMMIT]]
    O --> P([redirect /orders/№/success])
```

## 5. შეკვეთის სტატუსების მდგომარეობის მანქანა

დაშვებული გადასვლები ინახება `dict[str, set[str]]` სტრუქტურაში (`models/order.STATUS_TRANSITIONS`):

```mermaid
stateDiagram-v2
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
```

- გაუქმებისას (`cancelled`) მარაგი ბრუნდება (`_restock`). თუ შეკვეთა გადახდილი იყო, `payment_status` ხდება `refunded`.
- მომხმარებელს გაუქმება შეუძლია მხოლოდ `pending` ან `paid` სტატუსში (`can_be_cancelled_by_customer`).
- დაუშვებელი გადასვლა (მაგ. `delivered → pending`) აგდებს `ValidationError`-ს.

## 6. კატალოგის ფილტრაცია (ფუნქციური)

```
predicates ← [p ↦ p.is_active]
თუ query      → დაამატე p ↦ query ∈ (name | description | brand | category)
თუ categories → დაამატე p ↦ p.category_id ∈ categories
თუ min/max    → დაამატე p ↦ min ≤ p.final_price ≤ max
თუ in_stock   → დაამატე p ↦ p.stock > 0
თუ on_sale    → დაამატე p ↦ p.sale_percent > 0
result ← filter(p ↦ all(map(pred ↦ pred(p), predicates)), products)
result ← sorted(result, key = SORT_OPTIONS[sort].key)
გვერდი ← result[(page−1)·12 : page·12]
```

ფილტრაცია `final_price`-ზე (ფასდაკლების შემდეგ) Python-ში სრულდება, რადგან ეს მნიშვნელობა გამოთვლილი property-ა. 25 პროდუქტისთვის ეს ეფექტურია. დიდი კატალოგისთვის ფილტრი SQL-ში უნდა გადავიდეს (იხ. [conclusion.md](conclusion.md)).

## 7. შეკვეთის ნომრის გენერაცია

`SS-` + თარიღი `YYYYMMDD` + `secrets.token_hex(3).upper()` (6 hex სიმბოლო, 16 777 216 ვარიანტი დღეში). უნიკალურობას ბაზის `UNIQUE` შეზღუდვა იცავს.

## 8. JSON-ის ატომური ჩაწერა

```
tmp ← tempfile.mkstemp(იმავე საქაღალდეში)
json.dump(data, tmp, ShopJSONEncoder)        ← Decimal → string, datetime → ISO
os.replace(tmp, path)                         ← ატომური ოპერაცია
finally: თუ tmp კვლავ არსებობს → წაშლა
```

ასე ჩაწერის დროს წარმოქმნილი შეცდომა არასოდეს ტოვებს ნახევრად ჩაწერილ ან დაზიანებულ ფაილს.
