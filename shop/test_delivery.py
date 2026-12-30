from types import SimpleNamespace

from django.test import SimpleTestCase

from .delivery import calculate_delivery


def line(shipping_type, quantity=1, units=1):
    return {
        "product": SimpleNamespace(shipping_type=shipping_type, shipping_units=units),
        "quantity": quantity,
    }


class DeliveryCalculationTests(SimpleTestCase):
    def test_empty_basket_has_no_delivery_charge(self):
        self.assertEqual(calculate_delivery([]), 0)

    def test_small_items_do_not_increase_delivery_charge(self):
        self.assertEqual(calculate_delivery([line("small", 100)]), 350)
        self.assertEqual(calculate_delivery([line("tshirt"), line("small", 100)]), 350)
        self.assertEqual(calculate_delivery([line("hoodie"), line("small", 100)]), 450)

    def test_single_tshirt_or_a3_and_one_hoodie(self):
        for kind, expected in (("tshirt", 350), ("a3", 350), ("hoodie", 450)):
            with self.subTest(kind=kind):
                self.assertEqual(calculate_delivery([line(kind)]), expected)

    def test_multiple_of_same_larger_type_cost_four_fifty(self):
        for kind in ("tshirt", "a3", "hoodie"):
            with self.subTest(kind=kind):
                self.assertEqual(calculate_delivery([line(kind, 2)]), 450)
                self.assertEqual(calculate_delivery([line(kind), line(kind)]), 450)
        self.assertEqual(calculate_delivery([line("a3", units=2)]), 450)

    def test_mixed_larger_types_are_capped_at_five_fifty(self):
        for basket in (
            [line("tshirt"), line("a3")],
            [line("hoodie", 99), line("tshirt", 99), line("a3", 99), line("small", 99)],
        ):
            with self.subTest(basket=basket):
                self.assertEqual(calculate_delivery(basket), 550)
