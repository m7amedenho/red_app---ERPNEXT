"""Rollback-only site verification for purchase item discounts."""

import uuid

import frappe
from frappe.utils import flt, nowdate


def run_transactional_verification(
	company="_Test Company with perpetual inventory",
	supplier="_Test Supplier",
	item_code="_Test Item",
	warehouse="Stores - TCP1",
	cost_center="Main - TCP1",
	expense_account="_Test Account Cost for Goods Sold - TCP1",
):
	required = {
		"Company": company, "Supplier": supplier, "Item": item_code,
		"Warehouse": warehouse, "Cost Center": cost_center, "Account": expense_account,
	}
	missing = [f"{dt}: {name}" for dt, name in required.items() if not frappe.db.exists(dt, name)]
	if missing:
		return {"status": "skipped", "missing": missing}

	frappe.set_user("Administrator")
	frappe.flags.in_test = True
	try:
		frappe.db.set_value("Company", company, "custom_enable_item_purchase_discount", 1)
		item = frappe.get_cached_doc("Item", item_code)
		invoice = frappe.new_doc("Purchase Invoice")
		invoice.update({
			"company": company, "supplier": supplier, "posting_date": nowdate(),
			"due_date": nowdate(), "bill_no": f"DISC-VERIFY-{uuid.uuid4().hex}", "update_stock": 1,
		})
		invoice.append("items", {
			"item_code": item_code, "item_name": item.item_name,
			"description": item.description or item.item_name, "warehouse": warehouse,
			"qty": 10, "uom": item.stock_uom, "stock_uom": item.stock_uom,
			"conversion_factor": 1, "rate": 700, "price_list_rate": 700,
			"expense_account": expense_account, "cost_center": cost_center,
			"custom_item_discount_type": "Fixed Amount", "custom_item_discount_value": 2000,
		})
		invoice.set_missing_values()
		invoice.insert(ignore_permissions=True)
		invoice.submit()
		row = invoice.items[0]
		stock_value = frappe.db.get_value("Stock Ledger Entry", {
			"voucher_no": invoice.name, "voucher_detail_no": row.name, "is_cancelled": 0,
		}, "stock_value_difference")
		supplier_credit = frappe.db.get_value("GL Entry", {
			"voucher_type": "Purchase Invoice", "voucher_no": invoice.name,
			"party_type": "Supplier", "party": invoice.supplier, "is_cancelled": 0,
		}, "credit")
		result = {
			"status": "passed", "gross": flt(row.custom_item_gross_amount, 2),
			"discount": flt(row.custom_item_discount_amount, 2), "net_rate": flt(row.rate, 2),
			"grand_total": flt(invoice.grand_total, 2),
			"stock_value_difference": flt(stock_value, 2), "supplier_credit": flt(supplier_credit, 2),
			"registers": frappe.db.count("Purchase Discount Register", {"purchase_invoice": invoice.name}),
		}
		assert result == {
			"status": "passed", "gross": 7000.0, "discount": 2000.0,
			"net_rate": 500.0, "grand_total": 5000.0,
			"stock_value_difference": 5000.0, "supplier_credit": 5000.0, "registers": 1,
		}
		invoice.cancel()
		result["cancel_status"] = frappe.db.get_value(
			"Purchase Discount Register", {"purchase_invoice": invoice.name}, "status")
		assert result["cancel_status"] == "Cancelled"
		return result
	finally:
		frappe.db.rollback()
		frappe.flags.in_test = False
