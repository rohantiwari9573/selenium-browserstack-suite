"""Checkout: a full purchase plus form validation."""

import pytest

from config.settings import CUSTOMER

pytestmark = pytest.mark.regression

PRODUCTS = ["Sauce Labs Backpack", "Sauce Labs Bolt T-Shirt"]


@pytest.mark.e2e
@pytest.mark.smoke
def test_complete_purchase(inventory_page):
    # Arrange: put two products in the cart.
    for product in PRODUCTS:
        inventory_page.add_to_cart(product)

    # Act: walk through all checkout steps.
    cart = inventory_page.open_cart()
    info = cart.checkout()
    overview = info.continue_to_overview(**CUSTOMER)

    # Assert: the overview shows the right items and the maths adds up.
    assert sorted(overview.item_names()) == sorted(PRODUCTS)
    assert overview.subtotal == pytest.approx(sum(overview.item_prices()))
    assert overview.total == pytest.approx(overview.subtotal + overview.tax)

    complete = overview.finish()
    assert complete.header == "Thank you for your order!"


@pytest.fixture
def checkout_info(inventory_page):
    """Arrive at the checkout form with one item in the cart."""
    inventory_page.add_to_cart("Sauce Labs Backpack")
    return inventory_page.open_cart().checkout()


@pytest.mark.parametrize(
    ("first", "last", "postal", "expected_error"),
    [
        ("", "Lovelace", "560001", "Error: First Name is required"),
        ("Ada", "", "560001", "Error: Last Name is required"),
        ("Ada", "Lovelace", "", "Error: Postal Code is required"),
    ],
    ids=["missing-first-name", "missing-last-name", "missing-postal-code"],
)
def test_checkout_form_validation(checkout_info, first, last, postal, expected_error):
    checkout_info.fill_details(first, last, postal)
    checkout_info.submit()

    assert checkout_info.error_message == expected_error
    assert "checkout-step-one.html" in checkout_info.current_url  # did not move on
