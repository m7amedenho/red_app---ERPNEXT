import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).parents[1] / "purchase_item_discount_calculator.py"
SPEC = importlib.util.spec_from_file_location("purchase_item_discount_calculator", MODULE_PATH)
calculator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(calculator)
calculate_discount_values = calculator.calculate_discount_values


class TestPurchaseItemDiscountCalculator(unittest.TestCase):
	def test_fixed_discount_on_row_total(self):
		result = calculate_discount_values(10, 700, "Fixed Amount", 2000)
		self.assertEqual(result.gross_amount, 7000)
		self.assertEqual(result.discount_amount, 2000)
		self.assertEqual(result.discount_percentage, 28.57)
		self.assertEqual(result.net_amount, 5000)
		self.assertEqual(result.effective_unit_cost, 500)
		self.assertEqual(result.standard_unit_discount, 200)

	def test_percentage_discount_on_row_total(self):
		result = calculate_discount_values(10, 700, "Percentage", 10)
		self.assertEqual(result.discount_amount, 700)
		self.assertEqual(result.discount_percentage, 10)
		self.assertEqual(result.net_amount, 6300)
		self.assertEqual(result.effective_unit_cost, 630)

	def test_decimal_quantity_and_rate_precision(self):
		result = calculate_discount_values(2.5, 10.1234, "Fixed Amount", 5, currency_precision=2)
		self.assertEqual(result.gross_amount, 25.31)
		self.assertEqual(result.net_amount, 20.31)
		self.assertEqual(result.effective_unit_cost, 8.124)

	def test_return_quantity_keeps_positive_unit_cost(self):
		result = calculate_discount_values(-10, 700, "Fixed Amount", 2000)
		self.assertEqual(result.gross_amount, 7000)
		self.assertEqual(result.net_amount, 5000)
		self.assertEqual(result.effective_unit_cost, 500)
		self.assertEqual(result.document_sign, -1)

	def test_zero_quantity_rejects_nonzero_discount(self):
		with self.assertRaisesRegex(ValueError, "zero quantity"):
			calculate_discount_values(0, 700, "Fixed Amount", 10)

	def test_negative_or_excessive_discount_is_rejected(self):
		with self.assertRaisesRegex(ValueError, "negative"):
			calculate_discount_values(10, 700, "Fixed Amount", -1)
		with self.assertRaisesRegex(ValueError, "gross amount"):
			calculate_discount_values(10, 700, "Fixed Amount", 7000.01)
		with self.assertRaisesRegex(ValueError, "between 0 and 100"):
			calculate_discount_values(10, 700, "Percentage", 100.01)

	def test_no_discount_returns_original_values(self):
		result = calculate_discount_values(3, 12.50, None, 0)
		self.assertEqual(result.discount_amount, 0)
		self.assertEqual(result.net_amount, 37.50)
		self.assertEqual(result.effective_unit_cost, 12.50)


if __name__ == "__main__":
	unittest.main()
