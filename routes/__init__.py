from routes import admin, auth, cart, orders, shop

BLUEPRINTS = (shop.bp, auth.bp, cart.bp, orders.bp, admin.bp)
