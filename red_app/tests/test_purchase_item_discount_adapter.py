import importlib.util
from pathlib import Path
import sys
import types
import unittest


APP_PATH = Path(__file__).parents[1]


class FakeFrappe(types.ModuleType):
	def __init__(self):
		super().__init__("frappe")
		self.enabled = True

	def get_cached_value(self, doctype, name, fieldname):
		assert (doctype, fieldname) == ("Company", "custom_enable_item_purchase_discount")
		return self.enabled

	def throw(self, message):
		raise ValueError(message)


class Row(dict):
	def __getattr__(self, name):
		return self.get(name)

	def __setattr__(self, name, value):
		self[name] = value

	def precision(self, fieldname):
		return 2 if "amount" in fieldname else 6


class Doc:
	company = "Test Company"
	currency = "EGP"

	def __init__(self, row):
		self.items = [row]


def load_adapter(fake_frappe):
	sys.modules["frappe"] = fake_frappe
	package = types.ModuleType("red_app")
	package.__path__ = [str(APP_PATH)]
	sys.modules["red_app"] = package

	calculator_spec = importlib.util.spec_from_file_location(
		"red_app.purchase_item_discount_calculator",
		APP_PATH / "purchase_item_discount_calculator.py",
	)
	calculator = importlib.util.module_from_spec(calculator_spec)
	sys.modules[calculator_spec.name] = calculator
	calculator_spec.loader.exec_module(calculator)

	adapter_path = APP_PATH / "purchase_item_discounts.py"
	adapter_spec = importlib.util.spec_from_file_location("red_app.purchase_item_discounts", adapter_path)
	adapter = importlib.util.module_from_spec(adapter_spec)
	sys.modules[adapter_spec.name] = adapter
	adapter_spec.loader.exec_module(adapter)
	return adapter


class TestPurchaseItemDiscountAdapter(unittest.TestCase):
	def setUp(self):
		self.frappe = FakeFrappe()

	def row(self, **overrides):
		values = {
			"qty": 10,
			"rate": 700,
			"price_list_rate": 750,
			"discount_amount": 50,
			"discount_percentage": 0,
			"custom_item_discount_type": "Fixed Amount",
			"custom_item_discount_value": 2000,
			"custom_original_unit_rate": 0,
		}
		values.update(overrides)
		return Row(values)

	def test_fixed_total_adapts_to_standard_per_unit_discount(self):
		adapter = load_adapter(self.frappe)
		row = self.row()
		adapter.apply_purchase_item_discounts(Doc(row))
		self.assertEqual(row.custom_original_unit_rate, 700)
		self.assertEqual(row.custom_item_gross_amount, 7000)
		self.assertEqual(row.custom_item_discount_amount, 2000)
		self.assertEqual(row.custom_item_net_amount, 5000)
		self.assertEqual(row.custom_effective_unit_cost, 500)
		self.assertEqual(row.price_list_rate, 700)
		self.assertEqual(row.discount_amount, 200)
		self.assertEqual(row.discount_percentage, 0)
		self.assertEqual(row.rate, 500)

	def test_percentage_uses_standard_percentage_without_compounding(self):
		adapter = load_adapter(self.frappe)
		row = self.row(
			custom_item_discount_type="Percentage",
			custom_item_discount_value=10,
			custom_original_unit_rate=700,
			rate=630,
		)
		adapter.apply_purchase_item_discounts(Doc(row))
		adapter.apply_purchase_item_discounts(Doc(row))
		self.assertEqual(row.custom_item_discount_amount, 700)
		self.assertEqual(row.rate, 630)
		self.assertEqual(row.discount_percentage, 10)
		self.assertEqual(row.discount_amount, 70)

	def test_native_discount_row_is_untouched_without_custom_feature_values(self):
		adapter = load_adapter(self.frappe)
		row = self.row(
			custom_item_discount_type=None,
			custom_item_discount_value=0,
			custom_original_unit_rate=0,
		)
		before = dict(row)
		adapter.apply_purchase_item_discounts(Doc(row))
		self.assertEqual(row, before)

	def test_clearing_custom_discount_restores_original_rate(self):
		adapter = load_adapter(self.frappe)
		row = self.row(
			custom_item_discount_type=None,
			custom_item_discount_value=0,
			custom_original_unit_rate=700,
			rate=500,
		)
		adapter.apply_purchase_item_discounts(Doc(row))
		self.assertEqual(row.rate, 700)
		self.assertEqual(row.discount_amount, 0)
		self.assertEqual(row.discount_percentage, 0)

	def test_disabled_company_does_not_mutate_row(self):
		self.frappe.enabled = False
		adapter = load_adapter(self.frappe)
		row = self.row()
		before = dict(row)
		adapter.apply_purchase_item_discounts(Doc(row))
		self.assertEqual(row, before)

	def test_installer_defines_company_gate_and_all_row_fields(self):
		adapter = load_adapter(self.frappe)
		fields = adapter.get_custom_fields()
		self.assertEqual(
			[field["fieldname"] for field in fields["Company"]],
			["custom_enable_item_purchase_discount"],
		)
		self.assertEqual(
			{field["fieldname"] for field in fields["Purchase Invoice Item"]},
			{
				"custom_item_discount_type",
				"custom_item_discount_value",
				"custom_original_unit_rate",
				"custom_item_gross_amount",
				"custom_item_discount_amount",
				"custom_item_discount_percentage",
				"custom_item_net_amount",
				"custom_effective_unit_cost",
			},
		)
		calculated = {
			field["fieldname"]: field
			for field in fields["Purchase Invoice Item"]
			if field["fieldname"].startswith("custom_item_")
			and field["fieldname"] not in {"custom_item_discount_type", "custom_item_discount_value"}
		}
		self.assertTrue(all(field.get("read_only") for field in calculated.values()))


if __name__ == "__main__":
	unittest.main()
