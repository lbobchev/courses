import unittest
from decimal import Decimal

from shop.cart import Cart, Item


class CartTests(unittest.TestCase):
    def test_empty_cart_total_is_zero(self):
        self.assertEqual(Cart().total(), Decimal("0"))

    def test_total_multiplies_price_by_quantity(self):
        cart = Cart()
        cart.add(Item("a", Decimal("2.50"), 2))
        cart.add(Item("b", Decimal("1.00")))
        self.assertEqual(cart.total(), Decimal("6.00"))

    def test_quantity_below_one_is_rejected(self):
        with self.assertRaises(ValueError):
            Cart().add(Item("a", Decimal("1"), 0))


if __name__ == "__main__":
    unittest.main()
