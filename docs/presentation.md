# ShopSphere — პრეზენტაცია (15 სლაიდი)

---

## სლაიდი 1 — სათაური

**ShopSphere**
თანამედროვე ელექტრონული კომერციის სისტემა

- თემა №7: ელექტრონული კომერცია
- Python · Flask · Neon PostgreSQL
- სტუდენტი: __________ · ხელმძღვანელი: __________ · 2026

---

## სლაიდი 2 — პრობლემა და მიზანი

- ონლაინ მაღაზიას სჭირდება ზუსტი თანხები, მარაგის კონტროლი და უსაფრთხოება.
- მიზანი: სრული ციკლი **კატალოგი → კალათა → კუპონი → შეკვეთა → ადმინი**.
- ქართული ინტერფეისი, ფასები ლარში (₾).

---

## სლაიდი 3 — ფუნქციონალი

| მომხმარებელი | ადმინისტრატორი |
|---|---|
| ძებნა, ფილტრები, დალაგება | დაფა და სტატისტიკა |
| კალათა (სტუმარიც) | პროდუქტები და კატეგორიები |
| კუპონები | კუპონები |
| შეკვეთა და გადახდა (სიმულაცია) | შეკვეთის სტატუსები |
| ისტორია და გაუქმება | მომხმარებლები, JSON ასლები |

---

## სლაიდი 4 — ტექნოლოგიები

- **Backend:** Python 3.13, Flask 3.1 (factory + Blueprints)
- **ORM:** SQLAlchemy 2.1, Flask-Migrate (Alembic)
- **ბაზა:** Neon Serverless PostgreSQL, psycopg 3
- **Frontend:** Jinja2, საკუთარი CSS დიზაინ-სისტემა, vanilla JS
- **ტესტები:** Pytest · **დეპლოი:** Render + gunicorn

---

## სლაიდი 5 — არქიტექტურა

```
ბრაუზერი → routes (Blueprints) → services (ბიზნეს-ლოგიკა) → models (ORM) → Neon
                    ↓                       ↓
               templates               utils (helpers, validators, functional, json)
```

- ფენებს შორის დამოკიდებულება ცალმხრივია.
- მარშრუტები SQL-ს არ წერენ.

---

## სლაიდი 6 — მონაცემთა ბაზა (ERD)

- 8 ცხრილი: users, categories, products, carts, cart_items, orders, order_items, discounts
- 1:1 User–Cart · 1:N Category–Product, Order–OrderItem
- CHECK (stock ≥ 0, quantity > 0), UNIQUE, FK (CASCADE / RESTRICT / SET NULL)
- თანხები ინახება **მთელ თეთრებში**, Python-ში ბრუნდება Decimal-ად

---

## სლაიდი 7 — Neon Serverless PostgreSQL

- compute და storage გაყოფილია: ავტომატური მასშტაბირება, „ძილის“ რეჟიმი
- pooled კავშირი (PgBouncer) და `pool_pre_ping`, `pool_recycle=280`
- `DATABASE_URL` ინახება მხოლოდ გარემოს ცვლადში, კოდში არა
- branch-ები: ცალკე `test` ბაზა ტესტებისთვის

---

## სლაიდი 8 — OOP: ფასდაკლების სტრატეგია

```
DiscountStrategy (ABC)
 ├── PercentageDiscount
 ├── FixedAmountDiscount
 └── NoDiscount (null object)
```

- `build_strategy(type, value)` — factory
- ერთი ინტერფეისი: `calculate()`, `apply()`, `describe()` — **პოლიმორფიზმი**
- გამოიყენება პროდუქტის ფასდაკლებისთვისაც და კუპონებისთვისაც

---

## სლაიდი 9 — პროცედურული და ფუნქციური

- **პროცედურული:** `calculate_total`, `calculate_discount`, `validate_email`, `validate_product`, `generate_order_number`, `export_orders_to_json`
- **ფუნქციური:** `filter(lambda …)` კატალოგში, `map` ფასების ცვლილებაში, `reduce` ჯამებში
- სუფთა ფუნქციები → მარტივი ტესტირება

---

## სლაიდი 10 — შეკვეთის ალგორითმი

1. ფორმის ვალიდაცია
2. კუპონის ხელახალი შემოწმება
3. **BEGIN** → `SELECT … FOR UPDATE` (მარაგი)
4. Order + OrderItem (snapshot) → stock −= qty
5. გადახდის სიმულაცია → კალათის გასუფთავება
6. **COMMIT** (ან ROLLBACK ნებისმიერ შეცდომაზე)

---

## სლაიდი 11 — გამონაკლისები და ფაილები

- `ShopSphereError` → 10 საკუთარი გამონაკლისი, ქართული შეტყობინებით
- `transaction()`: try / except / finally, rollback, `DatabaseError`
- JSON: ატომური ჩაწერა (`tempfile` + `os.replace`), Decimal-ის სწორი სერიალიზაცია
- ექსპორტი/იმპორტი ადმინიდან, path traversal დაცვა

---

## სლაიდი 12 — უსაფრთხოება

- პაროლის ჰეში (Werkzeug); პაროლის წაკითხვა შეუძლებელია
- CSRF ტოკენი ყველა POST მოთხოვნაზე
- RBAC: `login_required`, `require_admin` (403 ჩვეულებრივ მომხმარებელს)
- open redirect დაცვა, უსაფრთხოების header-ები, HttpOnly/SameSite cookie
- ფასი ყოველთვის სერვერზე ითვლება

---

## სლაიდი 13 — ტესტირება

- **101 ტესტი → 101 passed** — მეხსიერების ბაზაზეც და Neon PostgreSQL-ზეც
- 8 მოდული: auth, cart, database, discounts, edge cases, errors & files, orders, products
- იზოლირებული ბაზა ყოველი ტესტისთვის, მხარს უჭერს `TEST_DATABASE_URL`-ს (Neon branch)
- მაგალითი: 500 ₾ + SAVE10 → 450 ₾ ✓

---

## სლაიდი 14 — დემო

1. კატალოგი: ძებნა „ჩანთა“, ფილტრი ფასით
2. კალათაში დამატება (AJAX) → კუპონი `SPHERE25`
3. შესვლა → კალათის შერწყმა → checkout → შეკვეთა `SS-…`
4. ადმინი: დაფა → შეკვეთის სტატუსი → JSON ექსპორტი

---

## სლაიდი 15 — დასკვნა

- ათივე საუნივერსიტეტო მოთხოვნა რეალიზებულია მომუშავე კოდში
- მზადაა cloud-ში გასაშვებად: Neon + Render
- შემდეგი ნაბიჯები: რეალური გადახდა, ელ-ფოსტა, SQL full-text ძებნა, CI

**გმადლობთ! კითხვები?**
