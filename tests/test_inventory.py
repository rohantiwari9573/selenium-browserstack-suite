"""Inventory: product listing and the four sort orders."""

import pytest

pytestmark = pytest.mark.regression


@pytest.mark.smoke
def test_inventory_lists_six_products(inventory_page):
    assert len(inventory_page.product_names()) == 6


# Each case: dropdown value, what to read from the page, and how the result
# should be ordered. We compare the page's order against Python's sorted().
@pytest.mark.parametrize(
    ("sort_value", "read", "reverse"),
    [
        ("az", "names", False),
        ("za", "names", True),
        ("lohi", "prices", False),
        ("hilo", "prices", True),
    ],
    ids=["name-a-to-z", "name-z-to-a", "price-low-to-high", "price-high-to-low"],
)
def test_sorting(inventory_page, sort_value, read, reverse):
    inventory_page.sort_by(sort_value)

    values = inventory_page.product_names() if read == "names" else inventory_page.product_prices()
    assert values == sorted(values, reverse=reverse)
