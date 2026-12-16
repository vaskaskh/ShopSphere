from __future__ import annotations


class ShopSphereError(Exception):

    default_message = "მოხდა შეცდომა. გთხოვთ, სცადოთ თავიდან."
    status_code = 400

    def __init__(self, message: str | None = None, *, errors: list[str] | None = None):
        self.message = message or self.default_message
        self.errors = errors or []
        super().__init__(self.message)


class ValidationError(ShopSphereError):
    default_message = "შეყვანილი მონაცემები არასწორია."


class AuthenticationError(ShopSphereError):
    default_message = "ელ-ფოსტა ან პაროლი არასწორია."
    status_code = 401


class AuthorizationError(ShopSphereError):
    default_message = "ამ გვერდზე წვდომა არ გაქვთ."
    status_code = 403


class ProductNotFoundError(ShopSphereError):
    default_message = "პროდუქტი ვერ მოიძებნა."
    status_code = 404


class InsufficientStockError(ShopSphereError):
    default_message = "მარაგში საკმარისი რაოდენობა არ არის."
    status_code = 409

    def __init__(self, product_name: str = "", available: int = 0, message: str | None = None):
        self.product_name = product_name
        self.available = available
        if message is None and product_name:
            message = f"„{product_name}“ — მარაგში დარჩენილია მხოლოდ {available} ცალი."
        super().__init__(message)


class InvalidDiscountError(ShopSphereError):
    default_message = "ფასდაკლების კოდი არასწორია."


class EmptyCartError(ShopSphereError):
    default_message = "კალათა ცარიელია."


class NisiaLimitError(ShopSphereError):
    default_message = "ნისიად ვეღარ ჩაგიწერთ — ჯერ ძველი ვალი გადაიხადეთ."
    status_code = 409


class OrderNotFoundError(ShopSphereError):
    default_message = "შეკვეთა ვერ მოიძებნა."
    status_code = 404


class DatabaseError(ShopSphereError):
    default_message = "მონაცემთა ბაზასთან მუშაობისას მოხდა შეცდომა."
    status_code = 500


class JsonFileError(ShopSphereError):
    default_message = "JSON ფაილის დამუშავება ვერ მოხერხდა."
