"""Page objects for the three checkout steps.

Saucedemo's checkout has three screens, so there is one class per screen:
  1. CheckoutInfoPage      (checkout-step-one.html): name + postal code form
  2. CheckoutOverviewPage  (checkout-step-two.html): order summary and totals
  3. CheckoutCompletePage  (checkout-complete.html): "Thank you for your order!"
"""

import re

from selenium.webdriver.common.by import By

from pages.base_page import BasePage


def _money(text: str) -> float:
    """Pull the amount out of a label like 'Item total: $39.98'."""
    return float(re.search(r"\$([\d.]+)", text).group(1))


class CheckoutInfoPage(BasePage):
    FIRST_NAME = (By.CSS_SELECTOR, "[data-test='firstName']")
    LAST_NAME = (By.CSS_SELECTOR, "[data-test='lastName']")
    POSTAL_CODE = (By.CSS_SELECTOR, "[data-test='postalCode']")
    CONTINUE_BUTTON = (By.CSS_SELECTOR, "[data-test='continue']")
    ERROR = (By.CSS_SELECTOR, "[data-test='error']")

    def wait_until_loaded(self) -> "CheckoutInfoPage":
        self.wait_for_url_contains("checkout-step-one.html")
        self.find(self.FIRST_NAME)
        return self

    def fill_details(self, first_name: str, last_name: str, postal_code: str) -> None:
        # Empty strings are allowed so tests can leave a field blank on purpose.
        self.type(self.FIRST_NAME, first_name)
        self.type(self.LAST_NAME, last_name)
        self.type(self.POSTAL_CODE, postal_code)

    def submit(self) -> None:
        """Click Continue and stay here (used by the validation-error tests)."""
        self.click(self.CONTINUE_BUTTON)

    def continue_to_overview(self, first_name: str, last_name: str, postal_code: str):
        self.fill_details(first_name, last_name, postal_code)
        self.submit()
        return CheckoutOverviewPage(self.driver).wait_until_loaded()

    @property
    def error_message(self) -> str:
        return self.text_of(self.ERROR)


class CheckoutOverviewPage(BasePage):
    ITEM_NAMES = (By.CSS_SELECTOR, "[data-test='inventory-item-name']")
    ITEM_PRICES = (By.CSS_SELECTOR, "[data-test='inventory-item-price']")
    SUBTOTAL = (By.CSS_SELECTOR, "[data-test='subtotal-label']")
    TAX = (By.CSS_SELECTOR, "[data-test='tax-label']")
    TOTAL = (By.CSS_SELECTOR, "[data-test='total-label']")
    FINISH_BUTTON = (By.CSS_SELECTOR, "[data-test='finish']")

    def wait_until_loaded(self) -> "CheckoutOverviewPage":
        self.wait_for_url_contains("checkout-step-two.html")
        self.find(self.FINISH_BUTTON)
        return self

    def item_names(self) -> list[str]:
        return [el.text for el in self.find_all(self.ITEM_NAMES)]

    def item_prices(self) -> list[float]:
        return [_money(el.text) for el in self.find_all(self.ITEM_PRICES)]

    @property
    def subtotal(self) -> float:
        return _money(self.text_of(self.SUBTOTAL))

    @property
    def tax(self) -> float:
        return _money(self.text_of(self.TAX))

    @property
    def total(self) -> float:
        return _money(self.text_of(self.TOTAL))

    def finish(self):
        self.click(self.FINISH_BUTTON)
        return CheckoutCompletePage(self.driver).wait_until_loaded()


class CheckoutCompletePage(BasePage):
    HEADER = (By.CSS_SELECTOR, "[data-test='complete-header']")
    BACK_HOME = (By.CSS_SELECTOR, "[data-test='back-to-products']")

    def wait_until_loaded(self) -> "CheckoutCompletePage":
        self.wait_for_url_contains("checkout-complete.html")
        self.find(self.HEADER)
        return self

    @property
    def header(self) -> str:
        return self.text_of(self.HEADER)
