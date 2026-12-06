"""Page object for the login screen (https://www.saucedemo.com/)."""

from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class LoginPage(BasePage):
    # Locators live at the top of the class. If the UI changes,
    # this is the only place that needs updating.
    USERNAME = (By.CSS_SELECTOR, "[data-test='username']")
    PASSWORD = (By.CSS_SELECTOR, "[data-test='password']")
    LOGIN_BUTTON = (By.CSS_SELECTOR, "[data-test='login-button']")
    ERROR = (By.CSS_SELECTOR, "[data-test='error']")

    def load(self) -> "LoginPage":
        self.open()
        self.find(self.USERNAME)  # wait for the form to render
        return self

    def login(self, username: str, password: str) -> None:
        """Fill in the form and submit. Doesn't assume success, so negative tests can use it too."""
        self.type(self.USERNAME, username)
        self.type(self.PASSWORD, password)
        self.click(self.LOGIN_BUTTON)

    def login_as(self, username: str, password: str):
        """Log in and return the InventoryPage once it has loaded (the happy path)."""
        from pages.inventory_page import InventoryPage  # local import avoids a circular import

        self.login(username, password)
        return InventoryPage(self.driver).wait_until_loaded()

    @property
    def error_message(self) -> str:
        return self.text_of(self.ERROR)

    def is_displayed(self) -> bool:
        return self.is_visible(self.LOGIN_BUTTON)
