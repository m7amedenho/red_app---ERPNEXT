"""Keep the Nahda accounting home page's common actions visible."""

import json

import frappe


SHORTCUTS = (
    ("red-sales-invoice", "فاتورة مبيعات", "Sales Invoice", "file-text"),
    ("red-purchase-invoice", "فاتورة مشتريات", "Purchase Invoice", "shopping-cart"),
    ("red-payment-entry", "حركة مالية", "Payment Entry", "credit-card"),
    ("red-journal-entry", "قيد يومي", "Journal Entry", "book-open"),
)


def install():
    if frappe.local.site != "nahda.alexasfor.com":
        return {"skipped": True}

    workspace = frappe.get_doc("Workspace", "Accounting")
    content = json.loads(workspace.content or "[]")
    if not isinstance(content, list):
        frappe.throw("Accounting workspace content must be a list")

    desired_ids = {block_id for block_id, _, _, _ in SHORTCUTS}
    content = [block for block in content if block.get("id") not in desired_ids]
    blocks = []
    for block_id, label, doctype, icon in SHORTCUTS:
        shortcut = next(
            (row for row in workspace.shortcuts if row.label == label and row.link_to == doctype),
            None,
        )
        if not shortcut:
            shortcut = workspace.append("shortcuts", {})
        shortcut.label = label
        shortcut.type = "DocType"
        shortcut.link_to = doctype
        shortcut.icon = icon
        blocks.append({"id": block_id, "type": "shortcut", "data": {"shortcut_name": label, "col": 3}})

    workspace.content = json.dumps(blocks + content, ensure_ascii=False)
    workspace.save(ignore_permissions=True)
    frappe.clear_cache(doctype="Workspace")
    return {"shortcuts": len(blocks)}
