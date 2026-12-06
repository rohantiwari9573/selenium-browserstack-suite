"""Cart: adding/removing items and the badge count."""

import pytest

pytestmark = pytest.mark.regression

BACKPACK = "Sauce Labs Backpack"
BIKE_LIGHT = "Sauce Labs Bike Light"
ONESIE = "Sauce Labs Onesie"


@pytest.mark.smoke
def test_add_one_item_shows_badge_count_1(inventory_page):
    assert inventory_page.cart_count() == 0

    inventory_page.add_to_cart(BACKPACK)

    assert inventory_page.cart_count() == 1


def test_badge_counts_multiple_items(inventory_page):
    for product in (BACKPACK, BIKE_LIGHT, ONESIE):
        inventory_page.add_to_cart(product)

    assert inventory_page.cart_count() == 3


def test_remove_item_from_inventory_updates_badge(inventory_page):
    inventory_page.add_to_cart(BACKPACK)
    inventory_page.add_to_cart(BIKE_LIGHT)

    inventory_page.remove_from_cart(BACKPACK)
    assert inventory_page.cart_count() == 1

    inventory_page.remove_from_cart(BIKE_LIGHT)
    assert inventory_page.cart_count() == 0  # badge disappears when the cart is empty


def test_cart_page_lists_added_items(inventory_page):
    inventory_page.add_to_cart(BACKPACK)
    inventory_page.add_to_cart(ONESIE)

    cart = inventory_page.open_cart()

    assert sorted(cart.item_names()) == sorted([BACKPACK, ONESIE])


def test_remove_item_on_cart_page(inventory_page):
    inventory_page.add_to_cart(BACKPACK)
    inventory_page.add_to_cart(ONESIE)
    cart = inventory_page.open_cart()

    cart.remove(BACKPACK)

    assert cart.item_names() == [ONESIE]
