"""Build the REDLINE print format and letterhead fixtures from source templates."""

from __future__ import annotations

import json
from pathlib import Path


SOURCE_DIR = Path(__file__).resolve().parent
APP_PACKAGE = SOURCE_DIR.parents[0]
FIXTURES_DIR = APP_PACKAGE / "fixtures"


def load_json(path: Path):
	return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data):
	path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def print_format(name, *, doc_type=None, report=None, html, css=None, format_type="Jinja"):
	return {
		"absolute_value": 0,
		"align_labels_right": 0,
		"css": css,
		"custom_format": 1,
		"default_print_language": None,
		"disabled": 0,
		"doc_type": doc_type,
		"docstatus": 0,
		"doctype": "Print Format",
		"font": "Default",
		"font_size": 10,
		"format_data": None,
		"html": html,
		"line_breaks": 0,
		"margin_bottom": 12,
		"margin_left": 10,
		"margin_right": 10,
		"margin_top": 12,
		"module": "Red App",
		"name": name,
		"page_number": "Page {page} of {pages}",
		"print_format_builder": 0,
		"print_format_builder_beta": 0,
		"print_format_for": "Report" if report else "DocType",
		"print_format_type": format_type,
		"report": report,
		"show_section_headings": 0,
		"standard": "No",
	}


def build_print_formats():
	formats_path = FIXTURES_DIR / "print_format.json"
	formats = load_json(formats_path)
	report_fixture = load_json(FIXTURES_DIR / "report.json")
	available_reports = {row.get("name") for row in report_fixture}

	css = (SOURCE_DIR / "redline_documents.css").read_text(encoding="utf-8")
	items_template = (SOURCE_DIR / "items_document.html").read_text(encoding="utf-8")
	payment_template = (SOURCE_DIR / "payment_entry.html").read_text(encoding="utf-8")
	stock_template = (SOURCE_DIR / "stock_reconciliation.html").read_text(encoding="utf-8")
	report_template = (SOURCE_DIR / "report_format.html").read_text(encoding="utf-8")

	item_documents = [
		("REDLINE - فاتورة المبيعات", "Sales Invoice", "فاتورة المبيعات", True),
		("REDLINE - فاتورة نقاط البيع", "POS Invoice", "فاتورة المبيعات", True),
		("REDLINE - أمر البيع", "Sales Order", "أمر بيع", True),
		("REDLINE - عرض السعر", "Quotation", "عرض سعر", True),
		("REDLINE - فاتورة المشتريات", "Purchase Invoice", "فاتورة المشتريات", True),
		("REDLINE - أمر الشراء", "Purchase Order", "أمر شراء", True),
		("REDLINE - إذن التسليم", "Delivery Note", "إذن تسليم", False),
		("REDLINE - استلام المشتريات", "Purchase Receipt", "استلام مشتريات", False),
	]
	new_formats = []
	for name, doctype, title, show_financial in item_documents:
		html = items_template.replace(
			"<!-- REDLINE_SHOW_FINANCIAL -->",
			"{% set show_financial = " + ("true" if show_financial else "false") + " %}",
		).replace("@@DOC_TITLE@@", title)
		new_formats.append(print_format(name, doc_type=doctype, html=html, css=css))

	new_formats.append(
		print_format(
			"REDLINE - سند القبض والصرف",
			doc_type="Payment Entry",
			html=payment_template,
			css=css,
		)
	)
	new_formats.append(
		print_format(
			"REDLINE - محضر تسوية المخزون",
			doc_type="Stock Reconciliation",
			html=stock_template,
			css=css,
		)
	)

	report_names = [
		("General Ledger", "دفتر الأستاذ العام"),
		("كشف حساب العميل", "كشف حساب العميل"),
		("Trial Balance", "ميزان المراجعة"),
		("Balance Sheet", "الميزانية العمومية"),
		("Profit and Loss Statement", "قائمة الأرباح والخسائر"),
		("Cash Flow", "قائمة التدفقات النقدية"),
		("Accounts Receivable", "أعمار ومديونيات العملاء"),
		("Accounts Receivable Summary", "ملخص مديونيات العملاء"),
		("Accounts Payable", "أعمار ومديونيات الموردين"),
		("Accounts Payable Summary", "ملخص مديونيات الموردين"),
		("Sales Register", "سجل المبيعات"),
		("Purchase Register", "سجل المشتريات"),
		("Payment Ledger", "دفتر حركة المدفوعات"),
		("Sales Analytics", "تحليل المبيعات"),
		("Purchase Analytics", "تحليل المشتريات"),
		("Stock Balance", "رصيد المخزون"),
		("Stock Ledger", "حركة المخزون التفصيلية"),
		("Stock Projected Qty", "الكميات المتوقعة للمخزون"),
		("Stock Ageing", "أعمار المخزون"),
		("Warehouse wise Item Balance Age and Value", "أعمار وقيمة الأصناف حسب المخزن"),
		("Batch-Wise Balance History", "حركة أرصدة اللوطات"),
		("Inventory Ageing and Expiry", "أعمار المخزون والصلاحية"),
	]
	for report_name, arabic_title in report_names:
		if report_name not in available_reports:
			continue
		new_formats.append(
			print_format(
				f"REDLINE Report - {arabic_title}",
				report=report_name,
				html=report_template,
				format_type="Jinja",
			)
		)

	new_by_name = {row["name"]: row for row in new_formats}
	formats = [
		row
		for row in formats
		if row.get("name") not in new_by_name
		and not row.get("name", "").startswith(("REDLINE | ", "REDLINE Report | "))
	]
	formats.extend(new_formats)
	write_json(formats_path, formats)
	return len(new_formats), {row["doc_type"]: row["name"] for row in new_formats if row.get("doc_type")}


def build_default_print_formats(defaults):
	path = FIXTURES_DIR / "property_setter.json"
	setters = load_json(path)

	for doctype, format_name in defaults.items():
		name = f"{doctype}-main-default_print_format"
		setter = next((row for row in setters if row.get("name") == name), None)
		if setter is None:
			setter = {
				"default_value": None,
				"doc_type": doctype,
				"docstatus": 0,
				"doctype": "Property Setter",
				"doctype_or_field": "DocType",
				"field_name": None,
				"is_system_generated": 1,
				"module": "Red App",
				"name": name,
				"property": "default_print_format",
				"property_type": "Data",
				"row_name": None,
				"value": format_name,
			}
			setters.append(setter)
		else:
			setter["value"] = format_name
			setter["property_type"] = "Data"
		write_json(path, setters)


def build_letterhead():
	path = FIXTURES_DIR / "letter_head.json"
	letterheads = load_json(path)
	name = "REDLINE - الترويسة الرسمية"
	content = (SOURCE_DIR / "letterhead.html").read_text(encoding="utf-8")
	for row in letterheads:
		row["is_default"] = 0
	letterhead = {
		"align": "Right",
		"content": content,
		"disabled": 0,
		"docstatus": 0,
		"doctype": "Letter Head",
		"footer": None,
		"footer_align": "Right",
		"footer_image": None,
		"footer_image_height": 0,
		"footer_image_width": 0,
		"footer_script": None,
		"footer_source": "HTML",
		"header_script": None,
		"image": None,
		"image_height": 0,
		"image_width": 0,
		"is_default": 1,
		"letter_head_name": name,
		"name": name,
		"source": "HTML",
	}
	letterheads = [
		row
		for row in letterheads
		if row.get("name") != name and not row.get("name", "").startswith("REDLINE | ")
	]
	letterheads.append(letterhead)
	write_json(path, letterheads)


if __name__ == "__main__":
	count, defaults = build_print_formats()
	build_default_print_formats(defaults)
	print(f"Prepared {count} branded print formats and {len(defaults)} document defaults.")
	build_letterhead()
