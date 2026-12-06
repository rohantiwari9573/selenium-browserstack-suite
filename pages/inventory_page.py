"""Page object for the product list (inventory.html), including the header and side menu."""

from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select, WebDriverWait

from pages.base_page import BasePage


def slugify(product_name: str) -> str:
    """'Sauce Labs Backpack' -> 'sauce-labs-backpack' (the format saucedemo uses in data-test ids)."""
    return product_name.lower().replace(" ", "-")


class InventoryPage(BasePage):
    TITLE = (By.CSS_SELECTOR, "[data-test='title']")
    INVENTORY_LIST = (By.CSS_SELECTOR, "[data-test='inventory-list']")
    ITEM_NAMES = (By.CSS_SELECTOR, "[data-test='inventory-item-name']")
    ITEM_PRICES = (By.CSS_SELECTOR, "[data-test='inventory-item-price']")
    ITEM_IMAGES = (By.CSS_SELECTOR, ".inventory_item_img img")
    SORT_DROPDOWN = (By.CSS_SELECTOR, "[data-test='product-sort-container']")
    CART_LINK = (By.CSS_SELECTOR, "[data-test='shopping-cart-link']")
    CART_BADGE = (By.CSS_SELECTOR, "[data-test='shopping-cart-badge']")
    MENU_BUTTON = (By.ID, "react-burger-menu-btn")
    LOGOUT_LINK = (By.CSS_SELECTOR, "[data-test='logout-sidebar-link']")

    # Dropdown option values and what they mean.
    SORT_OPTIONS = {
        "az": "Name (A to Z)",
        "za": "Name (Z to A)",
        "lohi": "Price (low to high)",
        "hilo": "Price (high to low)",
    }

    @staticmethod
    def _add_button(product_name: str):
        return (By.CSS_SELECTOR, f"[data-test='add-to-cart-{slugify(product_name)}']")

    @staticmethod
    def _remove_button(product_name: str):
        return (By.CSS_SELECTOR, f"[data-test='remove-{slugify(product_name)}']")

    def wait_until_loaded(self) -> "InventoryPage":
        self.wait_for_url_contains("inventory.html")
        self.find(self.INVENTORY_LIST)
        return self

    @property
    def title(self) -> str:
        return self.text_of(self.TITLE)

    # ---- products ----------------------------------------------------------

    def product_names(self) -> list[str]:
        return [el.text for el in self.find_all(self.ITEM_NAMES)]

    def product_prices(self) -> list[float]:
        # Prices are shown as "$29.99", so strip the dollar sign.
        return [float(el.text.replace("$", "")) for el in self.find_all(self.ITEM_PRICES)]

    def product_image_sources(self) -> list[str]:
        return [el.get_attribute("src") for el in self.find_all(self.ITEM_IMAGES)]

    def sort_by(self, option_value: str) -> None:
        """Pick a sort option, then wait until the dropdown really holds that value.

        We check the <select>'s *value*, not the "Name (A to Z)" label next to it:
        on phone-sized screens saucedemo hides that label (only an icon shows),
        so waiting for its text timed out on real iPhone/Android devices.

        Sorting makes React re-render the dropdown, so the element we clicked can
        go *stale* (it no longer exists in the page). We therefore look it up
        again on every poll and treat "stale" as "not ready yet, keep polling".
        """
        if option_value not in self.SORT_OPTIONS:
            raise ValueError(f"Unknown sort option {option_value!r}; use one of {list(self.SORT_OPTIONS)}")
        Select(self.find(self.SORT_DROPDOWN)).select_by_value(option_value)

        WebDriverWait(self.driver, self.timeout, ignored_exceptions=[StaleElementReferenceException]).until(
            lambda d: d.find_element(*self.SORT_DROPDOWN).get_attribute("value") == option_value
        )

    # ---- cart --------------------------------------------------------------

    def add_to_cart(self, product_name: str) -> None:
        self.click(self._add_button(product_name))
        # The button flips to "Remove" once the cart is updated. Waiting for that
        # means the badge count is reliable straight after this method returns.
        self.find(self._remove_button(product_name))

    def remove_from_cart(self, product_name: str) -> None:
        self.click(self._remove_button(product_name))
        self.find(self._add_button(product_name))

    def cart_count(self) -> int:
        """Number on the cart badge; 0 when the badge isn't shown (empty cart)."""
        badges = self.driver.find_elements(*self.CART_BADGE)  # no wait: absence is a valid answer
        return int(badges[0].text) if badges else 0

    def open_cart(self):
        from pages.cart_page import CartPage

        self.click(self.CART_LINK)
        return CartPage(self.driver).wait_until_loaded()

    # ---- side menu ---------------------------------------------------------

    def logout(self):
        from pages.login_page import LoginPage

        self.click(self.MENU_BUTTON)
        # The menu slides in with an animation, so the explicit "clickable" wait
        # inside click() is what stops this from being flaky.
        self.click(self.LOGOUT_LINK)
        return LoginPage(self.driver)
