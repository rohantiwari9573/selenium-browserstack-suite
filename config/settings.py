"""Central place for test settings and test data.

Keeping these values in one module means a page object or test never
hard-codes a URL, timeout or username. Change it here, and every test picks it up.
Values can be overridden with environment variables (or a .env file).
"""

import os

# The application under test.
BASE_URL = os.getenv("BASE_URL", "https://www.saucedemo.com")

# How long (seconds) explicit waits poll before giving up.
# Real mobile devices on BrowserStack are slower than a local browser,
# so this is configurable rather than hard-coded.
DEFAULT_TIMEOUT = int(os.getenv("DEFAULT_TIMEOUT", "10"))

# Saucedemo publishes these demo accounts on its login page; they are not secrets.
PASSWORD = "secret_sauce"
STANDARD_USER = "standard_user"
LOCKED_OUT_USER = "locked_out_user"
PROBLEM_USER = "problem_user"

# Customer details used to fill in the checkout form.
CUSTOMER = {"first_name": "Ada", "last_name": "Lovelace", "postal_code": "560001"}
