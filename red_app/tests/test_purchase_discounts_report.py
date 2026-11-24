import importlib.util
from pathlib import Path
import sys
import types
import unittest


REPORT_PATH = (
	Path(__file__).parents[1]
	/ "red_app"
	/ "report"
	/ "purchase_discounts_report"
	/ "purchase_discounts_report.py"
)


class FakeDB:
	def __init__(self):
		self.query = ""
		self.values = {}

	def sql(self, query, values=None, as_dict=False):
		self.query = query
		self.values = values or {}
		return []


class FakeFrappe(types.ModuleType):
	def __init__(self):
		super().__init__("frappe")
		self.db = FakeDB()
		self._ = lambda value: value
		self._dict = lambda value=None, **kwargs: value or kwargs


def load_report(fake):
	sys.modules["frappe"] = fake
	spec = importlib.util.spec_from_file_location("purchase_discounts_report", REPORT_PATH)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


class TestPurchaseDiscountsReport(unittest.TestCase):
	def test_detail_filters_submitted_sources_and_all_requested_dimensions(self):
		fake = FakeFrappe()
		report = load_report(fake)
		report.execute({
			"company": "Test Company",
			"supplier": "SUP-1",
			"item_code": "ITEM-1",
			"item_group": "Products",
			"warehouse": "Stores - TC",
			"from_date": "2026-01-01",
			"to_date": "2026-12-31",
			"currency": "EGP",
			"group_by": "Detail",
		})
		self.assertIn("pi.docstatus = 1", fake.db.query)
		self.assertIn("r.status = 'Submitted'", fake.db.query)
		self.assertIn("item.item_group = %(item_group)s", fake.db.query)
		self.assertEqual(fake.db.values["company"], "Test Company")
		self.assertEqual(fake.db.values["currency"], "EGP")

	def test_supplier_grouping_keeps_currency_separate(self):
		fake = FakeFrappe()
		report = load_report(fake)
		columns, _ = report.execute({"group_by": "Supplier"})
		self.assertIn("GROUP BY r.supplier, r.currency", fake.db.query)
		self.assertIn("SUM(r.discount_amount)", fake.db.query)
		self.assertIn("currency", [column["fieldname"] for column in columns])

	def test_item_grouping_keeps_currency_separate(self):
		fake = FakeFrappe()
		report = load_report(fake)
		report.execute({"group_by": "Item"})
		self.assertIn("GROUP BY r.item_code, r.item_name, r.currency", fake.db.query)


if __name__ == "__main__":
	unittest.main()
