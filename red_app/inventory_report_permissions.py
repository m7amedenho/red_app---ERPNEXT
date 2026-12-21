"""Restrict inventory valuation output on the Nahda site."""
from collections.abc import Mapping

import frappe


VALUE_VIEWERS = {"asfor@redtch.com", "Administrator"}

REPORTS = {
    "Stock Balance": {"bal_val", "opening_val", "in_val", "out_val", "val_rate"},
    "Stock Ledger": {
        "incoming_rate", "outgoing_rate", "valuation_rate", "in_out_rate",
        "stock_value", "stock_value_difference",
    },
}


class InventoryReportMixin:
    def execute_script_report(self, filters):
        result = super().execute_script_report(filters)
        if (
            self.name not in REPORTS
            or frappe.local.site != "nahda.alexasfor.com"
            or (frappe.session.user in VALUE_VIEWERS
                and str((filters or {}).get("show_inventory_value", 0)) in {"1", "True"})
        ):
            return result

        columns, rows = result[:2]
        visible = [
            (index, column) for index, column in enumerate(columns)
            if column["fieldname"] not in REPORTS[self.name]
            and column.get("fieldtype") != "Currency"
        ]
        safe_columns = [column for _, column in visible]
        fieldnames = [column["fieldname"] for column in safe_columns]
        safe_rows = [
            {field: row.get(field) for field in fieldnames} if isinstance(row, Mapping)
            else [row[index] for index, _ in visible]
            for row in rows
        ]
        return safe_columns, safe_rows


@frappe.whitelist()
def get_script(report_name: str):
    from frappe.desk.query_report import get_script as core_get_script

    response = core_get_script(report_name)
    if (report_name in REPORTS and frappe.local.site == "nahda.alexasfor.com"
            and frappe.session.user in VALUE_VIEWERS):
        report_key = frappe.as_json(report_name)
        response["script"] += (
            '\nfrappe.query_reports[' + report_key + '].filters.push({'
            'fieldname: "show_inventory_value",'
            'label: "عرض رصيد المخزون", fieldtype: "Check", default: 0'
            '});\n'
        )
    return response
