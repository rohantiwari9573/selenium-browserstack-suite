"""Pytest configuration shared by every test: CLI options, the WebDriver fixture,
BrowserStack integration and screenshots on failure.

How a test gets a browser:
    test_xyz(driver)  ->  pytest sees the ``driver`` argument and runs the
    ``driver`` fixture below. The fixture creates a local or a BrowserStack
    browser, *yields* it to the test, and quits it afterwards, even if the
    test failed.

Command-line options (see ``pytest --help``):
    --run-on local|browserstack   where the browser runs (default: local)
    --browser chrome|firefox      local browser (default: chrome)
    --headless                    run the local browser without a window
"""

import base64
import json
import os
import re
from datetime import datetime
from pathlib import Path

import pytest
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.edge.options import Options as EdgeOptions
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.safari.options import Options as SafariOptions

from config.settings import PASSWORD, STANDARD_USER
from pages.login_page import LoginPage

# Read BROWSERSTACK_USERNAME / BROWSERSTACK_ACCESS_KEY etc. from a local .env file.
# Real environment variables (e.g. CI secrets) take precedence over .env.
load_dotenv()

ROOT = Path(__file__).parent
PLATFORMS_FILE = ROOT / "config" / "platforms.json"
SCREENSHOT_DIR = ROOT / "reports" / "screenshots"
BROWSERSTACK_HUB = "https://hub.browserstack.com/wd/hub"
PROJECT_NAME = "selenium-browserstack-suite"

# Chrome shows a "change your password" pop-up when a known-leaked password
# such as secret_sauce is typed. The pop-up blocks clicks, so switch it off.
CHROME_PREFS = {
    "credentials_enable_service": False,
    "profile.password_manager_enabled": False,
    "profile.password_manager_leak_detection": False,
}


# --------------------------------------------------------------------------
# Command-line options
# --------------------------------------------------------------------------

def pytest_addoption(parser):
    parser.addoption("--run-on", choices=["local", "browserstack"], default="local",
                     help="Run tests in a local browser or on BrowserStack.")
    parser.addoption("--browser", choices=["chrome", "firefox"], default="chrome",
                     help="Browser for local runs.")
    parser.addoption("--headless", action="store_true",
                     help="Run the local browser headless (no window). Use in CI.")


def pytest_configure(config):
    """Runs once at start-up, before any test.

    With pytest-xdist (-n 5) there is one *controller* process plus one
    process per worker. We work out the BrowserStack build name only in the
    controller and put it in an environment variable. Workers inherit it, so
    all parallel sessions land in the same BrowserStack build.
    """
    is_xdist_worker = hasattr(config, "workerinput")
    if not is_xdist_worker:
        os.environ.setdefault("BROWSERSTACK_BUILD_NAME", _build_name())
        if config.getoption("--run-on") == "browserstack":
            _require_browserstack_credentials()


def _build_name() -> str:
    """CI build number if we're in CI, otherwise a timestamp."""
    ci_number = os.getenv("GITHUB_RUN_NUMBER") or os.getenv("BUILD_NUMBER")  # GitHub Actions / Jenkins
    if ci_number:
        return f"saucedemo-ci-{ci_number}"
    return f"saucedemo-local-{datetime.now():%Y%m%d-%H%M%S}"


def _require_browserstack_credentials() -> tuple[str, str]:
    username = os.getenv("BROWSERSTACK_USERNAME")
    access_key = os.getenv("BROWSERSTACK_ACCESS_KEY")
    if not username or not access_key:
        raise pytest.UsageError(
            "BrowserStack mode needs BROWSERSTACK_USERNAME and BROWSERSTACK_ACCESS_KEY. "
            "Copy .env.example to .env and fill them in, or export them as environment variables."
        )
    return username, access_key


# --------------------------------------------------------------------------
# Cross-browser parametrization
# --------------------------------------------------------------------------

def load_platforms() -> list[dict]:
    return json.loads(PLATFORMS_FILE.read_text(encoding="utf-8"))


def pytest_generate_tests(metafunc):
    """In BrowserStack mode, run every test once per platform in platforms.json.

    Any test using ``driver`` (which depends on ``bs_platform``) is multiplied,
    e.g. test_login[win11-chrome], test_login[iphone15-safari], ...
    Locally nothing is parametrized and ``bs_platform`` is just None.
    """
    if "bs_platform" in metafunc.fixturenames and metafunc.config.getoption("--run-on") == "browserstack":
        platforms = load_platforms()
        metafunc.parametrize("bs_platform", platforms, ids=[p["id"] for p in platforms])


@pytest.fixture
def bs_platform():
    """Default when not parametrized (local runs): no BrowserStack platform."""
    return None


# --------------------------------------------------------------------------
# Driver factories
# --------------------------------------------------------------------------

def _local_driver(browser: str, headless: bool) -> webdriver.Remote:
    """Start a browser on this machine. Selenium Manager (built into Selenium 4.6+)
    downloads the matching chromedriver/geckodriver automatically."""
    if browser == "firefox":
        options = FirefoxOptions()
        if headless:
            options.add_argument("-headless")
        options.add_argument("--width=1920")
        options.add_argument("--height=1080")
        return webdriver.Firefox(options=options)

    options = ChromeOptions()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--no-sandbox")             # needed in Docker/Jenkins containers
    options.add_argument("--disable-dev-shm-usage")  # avoids crashes when /dev/shm is small
    options.add_experimental_option("prefs", CHROME_PREFS)
    return webdriver.Chrome(options=options)


def _browserstack_driver(platform: dict, test_name: str) -> webdriver.Remote:
    """Start a browser on BrowserStack's cloud via Remote WebDriver.

    ``webdriver.Remote`` sends the same WebDriver commands over HTTPS to
    BrowserStack's hub instead of to a local driver. The *capabilities* tell
    the hub which browser/OS/device we want. BrowserStack-specific settings
    go inside the "bstack:options" capability.
    """
    username, access_key = _require_browserstack_credentials()

    browser_name = platform["browserName"]
    options_class = {
        "chrome": ChromeOptions,
        "firefox": FirefoxOptions,
        "safari": SafariOptions,
        "edge": EdgeOptions,
    }[browser_name.lower()]
    options = options_class()
    options.set_capability("browserName", browser_name)
    if "browserVersion" in platform:
        options.set_capability("browserVersion", platform["browserVersion"])

    bstack_options = {
        **platform["bstack:options"],                        # os / device from platforms.json
        "userName": username,
        "accessKey": access_key,
        "projectName": PROJECT_NAME,
        "buildName": os.environ["BROWSERSTACK_BUILD_NAME"],  # groups sessions on the dashboard
        "sessionName": test_name,                            # e.g. "test_valid_login[win11-chrome]"
        "seleniumVersion": "4.0.0",
    }
    options.set_capability("bstack:options", bstack_options)

    is_desktop_chrome = browser_name.lower() == "chrome" and "deviceName" not in bstack_options
    if is_desktop_chrome:
        options.add_experimental_option("prefs", CHROME_PREFS)

    return webdriver.Remote(command_executor=BROWSERSTACK_HUB, options=options)


def _mark_browserstack_session(driver, item) -> None:
    """Report pass/fail to BrowserStack so the dashboard shows the real result.

    BrowserStack intercepts this special 'browserstack_executor' script.
    json.dumps builds the payload, so quotes or newlines in an error message
    can't break the JavaScript.
    """
    failed_report = next(
        (r for r in (getattr(item, "rep_setup", None), getattr(item, "rep_call", None)) if r and r.failed),
        None,
    )
    if failed_report:
        status = "failed"
        # reprcrash.message is the error itself, e.g. "AssertionError: assert 'a' == 'b'".
        # Fall back to the last line of the traceback if it isn't available.
        crash = getattr(failed_report.longrepr, "reprcrash", None)
        reason = crash.message.splitlines()[0] if crash else str(failed_report.longrepr).strip().splitlines()[-1]
        reason = reason[:250]  # keep the dashboard message short
    elif getattr(getattr(item, "rep_call", None), "wasxfail", None):
        # An xfail test failed exactly as expected (a known bug). The session is
        # "passed" for the suite, but say why instead of "All assertions passed".
        status, reason = "passed", f"Expected failure (xfail): {item.rep_call.wasxfail}"[:250]
    else:
        status, reason = "passed", "All assertions passed"

    payload = {"action": "setSessionStatus", "arguments": {"status": status, "reason": reason}}
    try:
        driver.execute_script(f"browserstack_executor: {json.dumps(payload)}")
    except Exception as exc:  # never let reporting break teardown
        print(f"Could not set BrowserStack session status: {exc}")


# --------------------------------------------------------------------------
# Fixtures used by tests
# --------------------------------------------------------------------------

@pytest.fixture
def driver(request, bs_platform):
    """A fresh browser for each test (function scope = full isolation between tests)."""
    config = request.config
    run_on = config.getoption("--run-on")

    if run_on == "browserstack":
        drv = _browserstack_driver(bs_platform, request.node.name)
    else:
        drv = _local_driver(config.getoption("--browser"), config.getoption("--headless"))

    yield drv  # ---- the test runs here ----

    # Teardown: runs after the test, whether it passed or failed.
    if run_on == "browserstack":
        _mark_browserstack_session(drv, request.node)
    drv.quit()


@pytest.fixture
def login_page(driver) -> LoginPage:
    """The login page, already opened."""
    return LoginPage(driver).load()


@pytest.fixture
def inventory_page(login_page):
    """Logged in as standard_user and sitting on the product list."""
    return login_page.login_as(STANDARD_USER, PASSWORD)


# --------------------------------------------------------------------------
# Reporting hook: remember each phase's result + screenshot on failure
# --------------------------------------------------------------------------

@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    """Runs after each test phase (setup / call / teardown).

    1. Stores the phase's report on the test item (item.rep_setup, item.rep_call)
       so the driver fixture can tell BrowserStack whether the test passed.
    2. If the phase failed and a browser exists, takes a screenshot, saves it
       to reports/screenshots/ and embeds it in the pytest-html report.
    """
    report = yield
    setattr(item, f"rep_{report.when}", report)

    driver = item.funcargs.get("driver") if hasattr(item, "funcargs") else None
    if report.failed and report.when in ("setup", "call") and driver is not None:
        _attach_screenshot(item, report, driver)
    return report


def _attach_screenshot(item, report, driver) -> None:
    try:
        png = driver.get_screenshot_as_png()
    except Exception as exc:  # e.g. the browser already crashed
        print(f"Could not take screenshot: {exc}")
        return

    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^\w.-]+", "_", item.nodeid)  # "tests/test_x.py::test[a]" -> safe file name
    path = SCREENSHOT_DIR / f"{safe_name}_{datetime.now():%H%M%S}.png"
    path.write_bytes(png)

    pytest_html = item.config.pluginmanager.getplugin("html")
    if pytest_html:
        extras = getattr(report, "extras", [])
        extras.append(pytest_html.extras.image(base64.b64encode(png).decode(), "Screenshot"))
        report.extras = extras
