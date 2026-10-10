import frappe
from frappe.utils import flt


@frappe.whitelist()
def get_customer_credit_status(customer, company=None):
    """Stable dotted-path API kept compatible with the Server Script route.

    Return both the names used by older clients and the concise names used
    by the Flutter app.  The calculation is server-side and therefore is
    not truncated to an arbitrary number of GL Entry rows.
    """
    from erpnext.accounts.utils import get_balance_on
    from erpnext.selling.doctype.customer.customer import get_credit_limit

    if not frappe.db.exists("Customer", customer):
        frappe.throw("Customer does not exist", frappe.DoesNotExistError)
    company = (
        company
        or frappe.defaults.get_user_default("Company")
        or frappe.db.get_single_value("Global Defaults", "default_company")
    )
    if not company:
        frappe.throw("Company is required", frappe.ValidationError)

    credit_limit = flt(get_credit_limit(customer, company))
    outstanding = flt(
        get_balance_on(
            party_type="Customer",
            party=customer,
            company=company,
        )
    )
    available = credit_limit - outstanding if credit_limit > 0 else 0.0
    return {
        "customer": customer,
        "company": company,
        "credit_limit": credit_limit,
        "outstanding": outstanding,
        "available": available,
        "outstanding_amount": outstanding,
        "remaining_credit": available,
    }


@frappe.whitelist()
def get_document_activity(doctype, name):
    """Compact, permission-checked audit timeline for mobile managers."""
    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")
    events = [
        {
            "type": "created",
            "actor": doc.owner,
            "timestamp": doc.creation,
            "label": "تم إنشاء المستند",
        }
    ]
    for version in frappe.get_all(
        "Version",
        filters={"ref_doctype": doctype, "docname": name},
        fields=["owner", "creation", "data"],
        order_by="creation asc",
        limit_page_length=100,
    ):
        label = "تم تعديل المستند"
        try:
            import json

            data = json.loads(version.data or "{}")
            changed = {row[0]: row[2] for row in data.get("changed", []) if len(row) > 2}
            if "workflow_state" in changed:
                label = f"تغيرت حالة الموافقة إلى {changed['workflow_state']}"
            elif "docstatus" in changed and changed["docstatus"] == 1:
                label = "تم ترحيل المستند"
        except (TypeError, ValueError):
            pass
        events.append(
            {
                "type": "version",
                "actor": version.owner,
                "timestamp": version.creation,
                "label": label,
            }
        )

    if doctype in ("Sales Invoice", "Sales Order"):
        payments = frappe.db.sql(
            """
            select pe.name, pe.owner, pe.creation, pe.docstatus,
                   per.allocated_amount
              from `tabPayment Entry Reference` per
              join `tabPayment Entry` pe on pe.name = per.parent
             where per.reference_doctype = %s and per.reference_name = %s
             order by pe.creation asc
            """,
            (doctype, name),
            as_dict=True,
        )
        for payment in payments:
            status = "مرحّل" if payment.docstatus == 1 else "مسودة"
            events.append(
                {
                    "type": "payment",
                    "actor": payment.owner,
                    "timestamp": payment.creation,
                    "label": f"سند قبض {payment.name} ({status}) - {flt(payment.allocated_amount):.2f}",
                    "reference_doctype": "Payment Entry",
                    "reference_name": payment.name,
                }
            )
    return sorted(events, key=lambda row: str(row.get("timestamp") or ""), reverse=True)

@frappe.whitelist()
def get_pending_transfers(sales_person):
    entries = frappe.get_all(
        "Stock Entry",
        filters=[
            ["custom_sales_rep", "=", sales_person],
            ["custom_is_received", "=", 0],
            ["docstatus", "=", 1],
        ],
        fields=["name", "posting_date", "to_warehouse"],
        limit_page_length=50,
        ignore_permissions=True,
        order_by="posting_date desc, modified desc",
    )
    for entry in entries:
        entry["items"] = frappe.get_all(
            "Stock Entry Detail",
            filters={"parent": entry["name"]},
            fields=["item_code", "item_name", "qty", "uom", "transfer_qty"]
        )
    return entries

@frappe.whitelist()
def get_customer_financial_summary(customer=None, party=None, company=None):
    from erpnext.selling.doctype.customer.customer import get_credit_limit
    from erpnext.accounts.utils import get_balance_on

    cust = customer or party
    if not cust:
        return {
            "credit_limit": 0.0,
            "outstanding_amount": 0.0,
            "remaining_credit": 0.0,
        }

    if not company:
        company = frappe.defaults.get_user_default("Company") or frappe.db.get_default("company")

    credit_limit = flt(get_credit_limit(cust, company))
    outstanding = flt(get_balance_on(party_type="Customer", party=cust, company=company))
    remaining = (credit_limit - outstanding) if credit_limit > 0 else 0.0

    return {
        "credit_limit": credit_limit,
        "outstanding_amount": outstanding,
        "remaining_credit": remaining,
    }

@frappe.whitelist()
def get_customer_balance(customer=None, party=None, company=None, party_type="Customer"):
    from erpnext.accounts.utils import get_balance_on
    cust = customer or party
    if not company:
        company = frappe.defaults.get_user_default("Company") or frappe.db.get_default("company")
    return flt(get_balance_on(party_type="Customer", party=cust, company=company))

@frappe.whitelist()
def confirm_material_receipt(stock_entry_name, items=None):
    import json
    from erpnext.stock.doctype.stock_entry.stock_entry import make_stock_in_entry
    
    draft = make_stock_in_entry(stock_entry_name)
    doc = frappe.get_doc(draft)
    doc.set_posting_time = 1
    doc.posting_date = frappe.utils.today()
    
    if items:
        if isinstance(items, str):
            items = json.loads(items)
        qty_map = {i.get("item_code"): float(i.get("qty")) for i in items}
        for row in doc.items:
            if row.item_code in qty_map:
                row.qty = qty_map[row.item_code]
                row.transfer_qty = row.qty
    
    doc.insert(ignore_permissions=True)
    doc.submit()
    
    frappe.db.set_value("Stock Entry", stock_entry_name, "custom_is_received", 1)
    
    notify_receipt_roles(doc, stock_entry_name)
    
    return doc.name

def notify_receipt_roles(doc, source_name):
    roles = ["Stock Manager", "Accounts Manager"]
    users_to_notify = set()
    
    for role in roles:
        users = frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, fields=["parent"])
        users_to_notify.update(u.parent for u in users)
    
    source_doc = frappe.get_doc("Stock Entry", source_name)
    sales_rep = source_doc.custom_sales_rep
    if sales_rep:
        territories = frappe.get_all("Territory", filters={"custom_sales_person": sales_rep}, fields=["name", "territory_manager"])
        for t in territories:
            if t.territory_manager:
                users_to_notify.add(t.territory_manager)
            parent_territory = frappe.db.get_value("Territory", t.name, "parent_territory")
            if parent_territory:
                parent_manager = frappe.db.get_value("Territory", parent_territory, "territory_manager")
                if parent_manager:
                    users_to_notify.add(parent_manager)
                
    subject = f"استلام مواد: تم استلام الشحنة {source_name} بنجاح"
    for user in users_to_notify:
        if user == frappe.session.user:
            continue
        frappe.get_doc({
            "doctype": "Notification Log",
            "subject": subject,
            "for_user": user,
            "type": "Alert",
            "document_type": "Stock Entry",
            "document_name": doc.name
        }).insert(ignore_permissions=True)

@frappe.whitelist()
def get_completed_transfers(sales_person):
    entries = frappe.get_all(
        "Stock Entry",
        filters=[
            ["custom_sales_rep", "=", sales_person],
            ["custom_is_received", "=", 1],
            ["docstatus", "=", 1],
        ],
        fields=["name", "posting_date", "to_warehouse"],
        limit_page_length=50,
        ignore_permissions=True,
        order_by="posting_date desc, modified desc",
    )
    for entry in entries:
        entry["items"] = frappe.get_all(
            "Stock Entry Detail",
            filters={"parent": entry["name"]},
            fields=["item_code", "item_name", "qty", "uom", "transfer_qty"]
        )
    return entries


@frappe.whitelist(allow_guest=True)
def open_doc(doctype, name):
    frappe.local.response.type = "html"
    frappe.local.response.filecontent = f"""
    <!DOCTYPE html>
    <html lang="ar" dir="rtl">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>جاري تحويلك...</title>
        <script>
            var isMobile = /iPhone|iPad|iPod|Android/i.test(navigator.userAgent);
            var webUrl = "https://nahda.alexasfor.com/desk#Form/" + encodeURIComponent("{doctype}") + "/" + encodeURIComponent("{name}");
            
            if (isMobile) {{
                // محاولة فتح التطبيق (إذا كان مبرمجاً لاستقبال redapp://)
                var appUrl = "redapp://open?doctype=" + encodeURIComponent("{doctype}") + "&name=" + encodeURIComponent("{name}");
                window.location.href = appUrl;
                
                // تحويل للموقع لو التطبيق مش موجود بعد ثانيتين
                setTimeout(function() {{
                    window.location.href = webUrl;
                }}, 2500);
            }} else {{
                window.location.href = webUrl;
            }}
        </script>
        <style>
            body {{ font-family: Tahoma, sans-serif; text-align: center; padding-top: 50px; background: #f4f7f6; color: #333; }}
            .loader {{ border: 4px solid #f3f3f3; border-top: 4px solid #ffc107; border-radius: 50%; width: 50px; height: 50px; animation: spin 1s linear infinite; margin: 20px auto; }}
            @keyframes spin {{ 0% {{ transform: rotate(0deg); }} 100% {{ transform: rotate(360deg); }} }}
        </style>
    </head>
    <body>
        <h2>جاري تحويلك...</h2>
        <div class="loader"></div>
        <p>إذا لم يفتح التطبيق تلقائياً، سيتم تحويلك لنسخة المتصفح.</p>
    </body>
    </html>
    """
