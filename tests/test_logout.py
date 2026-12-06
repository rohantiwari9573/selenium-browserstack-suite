"""Logout: returns to the login page and the session really ends."""

import pytest

from pages.login_page import LoginPage

pytestmark = pytest.mark.regression


@pytest.mark.smoke
def test_logout_returns_to_login_page(inventory_page):
    login_page = inventory_page.logout()

    assert login_page.is_displayed()
    assert "inventory.html" not in login_page.current_url


def test_inventory_is_protected_after_logout(inventory_page):
    inventory_page.logout()

    # Try to jump straight back to a logged-in page.
    login_page = LoginPage(inventory_page.driver)
    login_page.open("inventory.html")

    assert login_page.error_message == (
        "Epic sadface: You can only access '/inventory.html' when you are logged in."
    )
