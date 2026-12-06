"""Login: happy path, error messages and a known-bug example."""

import pytest

from config.settings import LOCKED_OUT_USER, PASSWORD, PROBLEM_USER, STANDARD_USER
from pages.inventory_page import InventoryPage

# Every test in this module is part of the regression suite.
pytestmark = pytest.mark.regression


@pytest.mark.smoke
def test_valid_login_opens_inventory(login_page):
    inventory = login_page.login_as(STANDARD_USER, PASSWORD)

    assert inventory.title == "Products"
    assert "inventory.html" in inventory.current_url


@pytest.mark.smoke
def test_locked_out_user_sees_error(login_page):
    login_page.login(LOCKED_OUT_USER, PASSWORD)

    assert login_page.error_message == "Epic sadface: Sorry, this user has been locked out."
    assert "inventory.html" not in login_page.current_url


# One test function, several data sets: pytest runs it once per tuple.
@pytest.mark.parametrize(
    ("username", "password", "expected_error"),
    [
        ("", PASSWORD, "Epic sadface: Username is required"),
        (STANDARD_USER, "", "Epic sadface: Password is required"),
        (STANDARD_USER, "wrong_password",
         "Epic sadface: Username and password do not match any user in this service"),
    ],
    ids=["missing-username", "missing-password", "wrong-password"],
)
def test_invalid_login_shows_error(login_page, username, password, expected_error):
    login_page.login(username, password)

    assert login_page.error_message == expected_error


# problem_user can log in, but saucedemo deliberately shows the same picture
# for every product. xfail(strict=True) records a *known* bug: the test is
# expected to fail, and if the bug is ever fixed the run flags it so we update the test.
@pytest.mark.xfail(strict=True, reason="Known bug: problem_user sees the same image for every product")
def test_problem_user_sees_unique_product_images(login_page):
    inventory: InventoryPage = login_page.login_as(PROBLEM_USER, PASSWORD)

    images = inventory.product_image_sources()
    assert len(set(images)) == len(images)
