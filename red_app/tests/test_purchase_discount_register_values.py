import importlib.util
from pathlib import Path
import sys
import types
import unittest


APP_PATH = Path(__file__).parents[1]


class FakeDB:
	def __init__(self):
		self.existing = False

	def exists(self, doctype, filters):
		return self.existing

	def get_value(self, *args, **kwargs):
		return None


class FakeRegister:
	def __init__(self, values, frappe):
		self.values = values
		self.frappe = frappe

	def insert(self, ignore_permissions=False):
		self.frappe.inserted.append(self.values)
		self.frappe.db.existing = True
		return self


class FakeFrappe(types.ModuleType):
	def __init__(self):
		super().__init__("frappe")
		self.db = FakeDB()
		self.inserted = []

	def get_cached_value(self, *args):
		return True

	def get_doc(self, values):
		return FakeRegister(values, self)


class Row(dict):
	def __getattr__(self, name):
		return self.get(name)


class Doc:
	name = "PINV-0001"
	company = "Test Company"
	supplier = "SUP-1"
	posting_date = "2026-11-24"
	currency = "EGP"
	is_return = 0
	amended_from = None

	def __init__(self, row):
		self.items = [row]


def load_module(fake_frappe):
	sys.modules["frappe"] = fake_frappe
	package = types.ModuleType("red_app")
	package.__path__ = [str(APP_PATH)]
	sys.modules["red_app"] = package
	for module_name in ("purchase_item_discount_calculator", "purchase_item_discounts"):
		spec = importlib.util.spec_from_file_location(
			f"red_app.{module_name}", APP_PATH / f"{module_name}.py"
		)
		module = importlib.util.module_from_spec(spec)
		sys.modules[spec.name] = module
		spec.loader.exec_module(module)
	return sys.modules["red_app.purchase_item_discounts"]


def discounted_row(qty=10):
	return Row({
		"name": "ROW-1",
		"idx": 1,
		"item_code": "ITEM-1",
		"item_name": "Product A",
		"warehouse": "Stores - TC",
		"qty": qty,
		"custom_item_discount_type": "Fixed Amount",
		"custom_item_discount_value": 2000,
		"custom_original_unit_rate": 700,
		"custom_item_gross_amount": 7000,
		"custom_item_discount_amount": 2000,
		"custom_item_discount_percentage": 28.57,
		"custom_item_net_amount": 5000,
		"custom_effective_unit_cost": 500,
	})


class TestPurchaseDiscountRegisterValues(unittest.TestCase):
	def test_builds_submitted_audit_values(self):
		module = load_module(FakeFrappe())
		values = module.build_register_values(Doc(discounted_row()), discounted_row())
		self.assertEqual(values["purchase_invoice_item"], "ROW-1")
		self.assertEqual(values["discount_amount"], 2000)
		self.assertEqual(values["net_amount"], 5000)
		self.assertEqual(values["status"], "Submitted")

	def test_return_values_are_signed_for_aggregation(self):
		module = load_module(FakeFrappe())
		doc = Doc(discounted_row(-10))
		doc.is_return = 1
		values = module.build_register_values(doc, doc.items[0])
		self.assertEqual(values["original_amount"], -7000)
		self.assertEqual(values["discount_amount"], -2000)
		self.assertEqual(values["net_amount"], -5000)
		self.assertEqual(values["is_return"], 1)

	def test_submit_sync_is_idempotent(self):
		fake = FakeFrappe()
		module = load_module(fake)
		doc = Doc(discounted_row())
		module.sync_discount_registers(doc)
		module.sync_discount_registers(doc)
		self.assertEqual(len(fake.inserted), 1)


if __name__ == "__main__":
	unittest.main()
