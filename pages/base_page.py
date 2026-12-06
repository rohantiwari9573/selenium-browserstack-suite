"""BasePage: the parent of every page object.

It wraps Selenium's *explicit waits* in small, readable helpers. An explicit
wait polls the page until a condition is true (an element is visible,
clickable, has some text...) or the timeout expires. That makes tests
fast when the page is quick, patient when it is slow, and it means we
never need a fixed ``time.sleep()``.
"""

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from config.settings import BASE_URL, DEFAULT_TIMEOUT

# A locator is a (strategy, value) pair, e.g. (By.ID, "login-button").
Locator = tuple[str, str]


class BasePage:
    def __init__(self, driver: WebDriver, timeout: int = DEFAULT_TIMEOUT):
        self.driver = driver
        self.timeout = timeout
        self.wait = WebDriverWait(driver, timeout)

    # ---- navigation -------------------------------------------------------

    def open(self, path: str = "") -> None:
        """Navigate to BASE_URL + path, e.g. open("inventory.html")."""
        self.driver.get(f"{BASE_URL}/{path.lstrip('/')}")

    @property
    def current_url(self) -> str:
        return self.driver.current_url

    def wait_for_url_contains(self, fragment: str) -> None:
        self.wait.until(EC.url_contains(fragment))

    # ---- finding elements --------------------------------------------------

    def find(self, locator: Locator) -> WebElement:
        """Wait until the element is visible, then return it."""
        return self.wait.until(EC.visibility_of_element_located(locator))

    def find_all(self, locator: Locator) -> list[WebElement]:
        """Wait until at least one matching element is visible, then return all of them."""
        return self.wait.until(EC.visibility_of_all_elements_located(locator))

    # ---- interacting -------------------------------------------------------

    def click(self, locator: Locator) -> None:
        """Wait until the element is clickable (visible + enabled), then click it."""
        self.wait.until(EC.element_to_be_clickable(locator)).click()

    def type(self, locator: Locator, text: str) -> None:
        """Clear an input and type into it."""
        element = self.find(locator)
        element.clear()
        element.send_keys(text)

    def text_of(self, locator: Locator) -> str:
        return self.find(locator).text

    # ---- state checks (return booleans, never raise) -----------------------

    def is_visible(self, locator: Locator, timeout: int | None = None) -> bool:
        """True if the element becomes visible within ``timeout`` seconds."""
        try:
            WebDriverWait(self.driver, timeout or self.timeout).until(
                EC.visibility_of_element_located(locator)
            )
            return True
        except TimeoutException:
            return False

    def wait_until_gone(self, locator: Locator) -> bool:
        """True once the element is invisible or removed from the page."""
        try:
            self.wait.until(EC.invisibility_of_element_located(locator))
            return True
        except TimeoutException:
            return False
