"""Page object for the shopping cart (cart.html)."""

from selenium.webdriver.common.by import By

from pages.base_page import BasePage
from pages.inventory_page import slugify


class CartPage(BasePage):
    TITLE = (By.CSS_SELECTOR, "[data-test='title']")
    CART_ITEM = (By.CSS_SELECTOR, "[data-test='inventory-item']")
    ITEM_NAMES = (By.CSS_SELECTOR, "[data-test='inventory-item-name']")
    CHECKOUT_BUTTON = (By.CSS_SELECTOR, "[data-test='checkout']")
    CONTINUE_SHOPPING = (By.CSS_SELECTOR, "[data-test='continue-shopping']")

    @staticmethod
    def _remove_button(product_name: str):
        return (By.CSS_SELECTOR, f"[data-test='remove-{slugify(product_name)}']")

    def wait_until_loaded(self) -> "CartPage":
        self.wait_for_url_contains("cart.html")
        self.find(self.CHECKOUT_BUTTON)
        return self

    def item_names(self) -> list[str]:
        # An empty cart is valid, so don't wait for items to appear.
        return [el.text for el in self.driver.find_elements(*self.ITEM_NAMES)]

    def remove(self, product_name: str) -> None:
        locator = self._remove_button(product_name)
        self.click(locator)
        self.wait_until_gone(locator)  # the whole row disappears

    def checkout(self):
        from pages.checkout_page import CheckoutInfoPage

        self.click(self.CHECKOUT_BUTTON)
        return CheckoutInfoPage(self.driver).wait_until_loaded()
