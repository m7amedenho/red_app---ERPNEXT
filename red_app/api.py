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
    from red_app.field_operations import validate_transfer, SITE
    if frappe.local.site==SITE:
        validate_transfer(sales_person)
    entries = frappe.get_all(
        "Stock Entry",
        filters=[
            ["custom_sales_rep", "=", sales_person],
            ["custom_is_received", "=", 0],
            ["docstatus", "=", 1],
        ],
        fields=["name", "posting_date", "to_warehouse"],
        limit_page_length=0,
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
            "currency": "",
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
        "currency": frappe.db.get_value("Company", company, "default_currency") or "",
    }

@frappe.whitelist()
def get_party_balance_summary(party, company, party_type="Customer"):
    """Return a party balance with the company's accounting currency."""
    from erpnext.accounts.utils import get_balance_on

    if not party or party_type not in ("Customer", "Supplier"):
        return {"balance": 0.0, "currency": ""}
    if not company:
        company = frappe.defaults.get_user_default("Company") or frappe.db.get_default("company")
    balance = flt(get_balance_on(party_type=party_type, party=party, company=company))
    currency = frappe.db.get_value("Company", company, "default_currency") or ""
    return {"balance": balance, "currency": currency or ""}

@frappe.whitelist()
def get_customer_balance(customer=None, party=None, company=None, party_type="Customer"):
    from erpnext.accounts.utils import get_balance_on
    cust = customer or party
    if not cust or party_type not in ("Customer", "Supplier"):
        return 0.0
    if not company:
        company = frappe.defaults.get_user_default("Company") or frappe.db.get_default("company")
    return flt(get_balance_on(party_type=party_type, party=cust, company=company))

@frappe.whitelist()
def confirm_material_receipt(stock_entry_name, items=None):
    import json
    import math
    from erpnext.stock.doctype.stock_entry.stock_entry import make_stock_in_entry

    if not stock_entry_name or not frappe.db.exists("Stock Entry", stock_entry_name):
        frappe.throw("الشحنة غير موجودة")

    # Serialize confirmations for the same outward entry. This prevents two
    # fast taps/devices from creating two inward Stock Entries.
    frappe.db.sql(
        "select name from `tabStock Entry` where name = %s for update",
        stock_entry_name,
    )

    source_doc = frappe.get_doc("Stock Entry", stock_entry_name)
    if source_doc.docstatus != 1:
        frappe.throw("الشحنة لم تُرحّل من أمين المخزن بعد")

    sales_rep = source_doc.get("custom_sales_rep")
    if not sales_rep:
        frappe.throw("الشحنة غير مرتبطة بمندوب")

    sales_person = frappe.get_doc("Sales Person", sales_rep)
    rep_user = sales_person.get("custom_user")
    if not rep_user or rep_user != frappe.session.user:
        frappe.throw("غير مسموح لك بتأكيد استلام هذه الشحنة", frappe.PermissionError)

    car_warehouse = sales_person.get("custom_car_warehouse")
    if not car_warehouse or not frappe.db.exists("Warehouse", car_warehouse):
        frappe.throw("لا يوجد مخزن سيارة صالح محدد للمندوب")
    warehouse = frappe.db.get_value(
        "Warehouse",
        car_warehouse,
        ["disabled", "is_group", "company"],
        as_dict=True,
    )
    if warehouse.disabled or warehouse.is_group:
        frappe.throw("مخزن سيارة المندوب غير نشط أو مخزن تجميعي")
    if warehouse.company != source_doc.company:
        frappe.throw("مخزن سيارة المندوب لا يتبع نفس شركة الشحنة")

    # Idempotency/recovery: the inward entry is the source of truth. If a
    # previous request submitted it but failed before updating the custom
    # flag/returning the HTTP response, repair the flag and return success
    # instead of creating a duplicate movement.
    existing_receipt = frappe.db.get_value(
        "Stock Entry",
        {"outgoing_stock_entry": stock_entry_name, "docstatus": 1},
        "name",
        order_by="creation desc",
    )
    if existing_receipt:
        if not source_doc.get("custom_is_received"):
            source_doc.db_set("custom_is_received", 1, update_modified=True)
        return existing_receipt

    if source_doc.get("custom_is_received"):
        frappe.throw("الشحنة مسجلة كمستلمة بالفعل، لكن حركة الاستلام غير موجودة")

    # ERPNext's mapper performs its own Stock Entry `read` permission check.
    # The mobile sales rep intentionally does not have broad Stock Entry read
    # access, so elevate only for the read-only mapping after the ownership
    # check above, then restore the real user before any insert/submit.
    request_user = frappe.session.user
    try:
        frappe.set_user("Administrator")
        draft = make_stock_in_entry(stock_entry_name)
    finally:
        frappe.set_user(request_user)
    doc = frappe.get_doc(draft)
    doc.set_posting_time = 1
    doc.posting_date = frappe.utils.today()

    if not doc.items:
        frappe.throw("لا توجد كميات متبقية للاستلام في هذه الشحنة")

    # Stage 2 always lands in the representative's configured car warehouse,
    # regardless of a stale target warehouse on the original request.
    for row in doc.items:
        row.t_warehouse = car_warehouse

    if items:
        if isinstance(items, str):
            try:
                items = json.loads(items)
            except (TypeError, ValueError):
                frappe.throw("بيانات كميات الاستلام غير صحيحة")
        if not isinstance(items, list):
            frappe.throw("بيانات كميات الاستلام غير صحيحة")

        qty_map = {}
        for item in items:
            if not isinstance(item, dict) or not item.get("item_code"):
                frappe.throw("بيانات أحد أصناف الاستلام غير صحيحة")
            try:
                qty = float(item.get("qty"))
            except (TypeError, ValueError):
                frappe.throw(f"كمية الصنف {item.get('item_code')} غير صحيحة")
            if not math.isfinite(qty) or qty <= 0:
                frappe.throw(f"كمية الصنف {item.get('item_code')} يجب أن تكون أكبر من صفر")
            qty_map[item["item_code"]] = qty

        available_by_item = {}
        for row in doc.items:
            available_by_item[row.item_code] = available_by_item.get(row.item_code, 0.0) + float(row.qty)

        unknown_items = set(qty_map) - set(available_by_item)
        if unknown_items:
            frappe.throw(f"الصنف {sorted(unknown_items)[0]} غير موجود في الشحنة")
        for item_code, qty in qty_map.items():
            if qty > available_by_item[item_code]:
                frappe.throw(f"كمية استلام الصنف {item_code} أكبر من الكمية المتبقية")

        remaining_by_item = dict(qty_map)
        for row in doc.items:
            requested = remaining_by_item.get(row.item_code, 0.0)
            row.qty = min(float(row.qty), requested)
            remaining_by_item[row.item_code] = max(0.0, requested - float(row.qty))

        # Omitted/zero rows represent shortages and must not create zero-qty
        # Stock Entry Detail rows.
        doc.set("items", [row for row in doc.items if float(row.qty) > 0])

    if not doc.items:
        frappe.throw("لا يمكن تأكيد استلام كمية صفر لكل الأصناف")

    doc.insert(ignore_permissions=True)
    doc.submit()

    if doc.docstatus != 1:
        frappe.throw("تعذر ترحيل حركة استلام الشحنة")

    # Mark stage 1 as received only after stage 2 is definitely submitted.
    source_doc.db_set("custom_is_received", 1, update_modified=True)

    # Notifications are secondary. A bad recipient must not roll back a
    # stock movement that was created and submitted successfully.
    try:
        notify_receipt_roles(doc, stock_entry_name)
    except Exception:
        try:
            frappe.log_error(
                title=f"Material receipt notification failed: {stock_entry_name}",
                message=frappe.get_traceback(),
            )
        except Exception:
            # Even error logging is secondary to the posted stock movement.
            pass
    
    return doc.name

def notify_receipt_roles(doc, source_name):
    from red_app.field_operations import SITE
    if frappe.local.site==SITE:
        source=frappe.get_doc("Stock Entry",source_name)
        from red_app.field_delivery import close_receipt
        close_receipt(source)
        if source.owner and source.owner!=frappe.session.user and frappe.has_permission("Stock Entry","read",source,user=source.owner):
            from red_app.field_delivery import receipt_notice
            receipt_notice(source)
        return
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
                manager_user = frappe.db.get_value(
                    "Sales Person", t.territory_manager, "custom_user"
                )
                if manager_user and frappe.db.exists("User", manager_user):
                    users_to_notify.add(manager_user)
            parent_territory = frappe.db.get_value("Territory", t.name, "parent_territory")
            if parent_territory:
                parent_manager = frappe.db.get_value("Territory", parent_territory, "territory_manager")
                if parent_manager:
                    parent_manager_user = frappe.db.get_value(
                        "Sales Person", parent_manager, "custom_user"
                    )
                    if parent_manager_user and frappe.db.exists("User", parent_manager_user):
                        users_to_notify.add(parent_manager_user)
                
    subject = f"استلام مواد: تم استلام الشحنة {source_name} بنجاح"
    for user in users_to_notify:
        if user == frappe.session.user or not frappe.db.exists("User", user):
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
    from red_app.field_operations import validate_transfer, SITE
    if frappe.local.site==SITE:
        validate_transfer(sales_person)
    entries = frappe.get_all(
        "Stock Entry",
        filters=[
            ["custom_sales_rep", "=", sales_person],
            ["custom_is_received", "=", 1],
            ["docstatus", "=", 1],
        ],
        fields=["name", "posting_date", "to_warehouse"],
        limit_page_length=0,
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
@frappe.whitelist()
def get_item_tracking(doctype, docname):
    """Batch, serial and expiry details for a document the user may read."""
    allowed = {"Sales Invoice", "Sales Order", "Material Request", "Stock Entry",
               "Delivery Note", "Purchase Receipt"}
    if doctype not in allowed:
        frappe.throw("Unsupported document", frappe.PermissionError)
    doc = frappe.get_doc(doctype, docname)
    doc.check_permission("read")
    result = {}
    for item in doc.get("items") or []:
        batches = set()
        serials = set()
        if item.get("batch_no"):
            batches.add(item.batch_no)
        if item.get("serial_no"):
            serials.update(item.serial_no.splitlines())
        bundle = item.get("serial_and_batch_bundle")
        if bundle:
            for entry in frappe.get_all("Serial and Batch Entry",
                    filters={"parent": bundle}, fields=["batch_no", "serial_no"]):
                if entry.batch_no:
                    batches.add(entry.batch_no)
                if entry.serial_no:
                    serials.add(entry.serial_no)
        result[item.name] = {
            "batches": [{"batch_no": name,
                         "expiry_date": str(frappe.db.get_value("Batch", name, "expiry_date") or "")}
                        for name in sorted(batches)],
            "serials": sorted(serials),
        }
    return result
