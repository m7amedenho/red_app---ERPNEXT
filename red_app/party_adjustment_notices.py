import frappe
from frappe import _
from frappe.utils import flt

CD = "\u062e\u0635\u0645 \u0639\u0645\u064a\u0644"
CA = "\u0625\u0636\u0627\u0641\u0629 \u0639\u0645\u064a\u0644"
SD = "\u062e\u0635\u0645 \u0645\u0648\u0631\u062f"
SA = "\u0625\u0636\u0627\u0641\u0629 \u0645\u0648\u0631\u062f"
SPECS = {
 CD: dict(party_type="Customer", party_account_type="Receivable", party_side="credit", offset_side="debit", number="4130", parent_number="4100", parent_name="\u0625\u064a\u0631\u0627\u062f \u0645\u0628\u0627\u0634\u0631", root_type="Income", account_name="\u062e\u0635\u0648\u0645\u0627\u062a \u0645\u0633\u0645\u0648\u062d \u0628\u0647\u0627 \u0644\u0644\u0639\u0645\u0644\u0627\u0621", account_type=""),
 CA: dict(party_type="Customer", party_account_type="Receivable", party_side="debit", offset_side="credit", number="4140", parent_number="4100", parent_name="\u0625\u064a\u0631\u0627\u062f \u0645\u0628\u0627\u0634\u0631", root_type="Income", account_name="\u0625\u0636\u0627\u0641\u0627\u062a \u0639\u0644\u0649 \u0623\u0631\u0635\u062f\u0629 \u0627\u0644\u0639\u0645\u0644\u0627\u0621", account_type=""),
 SD: dict(party_type="Supplier", party_account_type="Payable", party_side="debit", offset_side="credit", number="5113", parent_number="5110", parent_name="\u0645\u0635\u0631\u0648\u0641\u0627\u062a \u0627\u0644\u0645\u062e\u0632\u0648\u0646", root_type="Expense", account_name="\u062e\u0635\u0648\u0645\u0627\u062a \u0645\u0643\u062a\u0633\u0628\u0629 \u0645\u0646 \u0627\u0644\u0645\u0648\u0631\u062f\u064a\u0646", account_type="Cost of Goods Sold"),
 SA: dict(party_type="Supplier", party_account_type="Payable", party_side="credit", offset_side="debit", number="5114", parent_number="5110", parent_name="\u0645\u0635\u0631\u0648\u0641\u0627\u062a \u0627\u0644\u0645\u062e\u0632\u0648\u0646", root_type="Expense", account_name="\u0625\u0636\u0627\u0641\u0627\u062a \u0645\u0633\u062a\u062d\u0642\u0629 \u0644\u0644\u0645\u0648\u0631\u062f\u064a\u0646", account_type=""),
}
OPTIONS = "\n" + "\n".join(SPECS)
LABELS = {kind: "\u0625\u0634\u0639\u0627\u0631 " + kind for kind in SPECS}


def _parent_for(company, spec):
    parent = frappe.db.get_value("Account", {"company": company, "account_number": spec["parent_number"], "is_group": 1}, "name")
    if not parent:
        parent = frappe.db.get_value("Account", {"company": company, "account_name": spec["parent_name"], "root_type": spec["root_type"], "is_group": 1}, "name")
    return parent


def _ensure_accounts():
    created = []
    for company in frappe.get_all("Company", pluck="name"):
        for spec in SPECS.values():
            existing = frappe.db.get_value("Account", {"company": company, "account_number": spec["number"]}, ["name", "account_name", "root_type", "is_group"], as_dict=True)
            if existing:
                if existing.account_name != spec["account_name"] or existing.root_type != spec["root_type"] or existing.is_group:
                    frappe.throw(_("Account number {0} is occupied by another account in {1}.").format(spec["number"], company))
                continue
            parent = _parent_for(company, spec)
            if not parent:
                frappe.throw(_("The parent account {0} is missing in {1}.").format(spec["parent_name"], company))
            account = frappe.get_doc({"doctype": "Account", "company": company, "account_name": spec["account_name"], "account_number": spec["number"], "parent_account": parent, "root_type": spec["root_type"], "report_type": "Profit and Loss", "account_type": spec["account_type"], "is_group": 0})
            account.insert(ignore_permissions=True)
            created.append(account.name)
    return created


def _field(dt, fieldname, label, fieldtype, after, options="", read_only=0, depends_on=""):
    name = f"{dt}-{fieldname}"
    values = {"dt": dt, "fieldname": fieldname, "label": label, "fieldtype": fieldtype, "insert_after": after, "options": options, "read_only": read_only, "depends_on": depends_on, "no_copy": 1, "allow_on_submit": 0}
    if frappe.db.exists("Custom Field", name):
        field = frappe.get_doc("Custom Field", name)
        field.update(values)
        field.save(ignore_permissions=True)
    else:
        frappe.get_doc({"doctype": "Custom Field", **values}).insert(ignore_permissions=True)


def install():
    created = _ensure_accounts()
    _field("Journal Entry", "custom_adjustment_notice_type", "\u0646\u0648\u0639 \u0625\u0634\u0639\u0627\u0631 \u0627\u0644\u0637\u0631\u0641", "Select", "voucher_type", OPTIONS)
    _field("Journal Entry", "custom_adjustment_offset_account", "\u0627\u0644\u062d\u0633\u0627\u0628 \u0627\u0644\u0645\u0642\u0627\u0628\u0644 \u0644\u0644\u0625\u0634\u0639\u0627\u0631", "Link", "custom_adjustment_notice_type", "Account", 1)
    _field("Journal Entry", "custom_adjustment_customer", "\u0627\u0644\u0639\u0645\u064a\u0644 \u0627\u0644\u0645\u0639\u0646\u064a \u0628\u0627\u0644\u0625\u0634\u0639\u0627\u0631", "Link", "custom_adjustment_offset_account", "Customer", depends_on="eval:['خصم عميل','إضافة عميل'].includes(doc.custom_adjustment_notice_type)")
    _field("Journal Entry", "custom_adjustment_supplier", "\u0627\u0644\u0645\u0648\u0631\u062f \u0627\u0644\u0645\u0639\u0646\u064a \u0628\u0627\u0644\u0625\u0634\u0639\u0627\u0631", "Link", "custom_adjustment_customer", "Supplier", depends_on="eval:['خصم مورد','إضافة مورد'].includes(doc.custom_adjustment_notice_type)")
    _field("Journal Entry", "custom_adjustment_amount", "\u0642\u064a\u0645\u0629 \u0627\u0644\u0625\u0634\u0639\u0627\u0631", "Currency", "custom_adjustment_supplier", depends_on="eval:!!doc.custom_adjustment_notice_type")
    _field("GL Entry", "custom_adjustment_notice_type", "\u0646\u0648\u0639 \u0625\u0634\u0639\u0627\u0631 \u0627\u0644\u0637\u0631\u0641", "Select", "voucher_no", OPTIONS, 1)
    frappe.clear_cache(doctype="Journal Entry")
    frappe.clear_cache(doctype="GL Entry")
    frappe.db.commit()
    return {"accounts_created": created, "notice_types": len(SPECS)}


def _account_for(company, spec):
    return frappe.db.get_value("Account", {"company": company, "account_number": spec["number"]}, "name")


@frappe.whitelist()
def get_notice_template(company, kind, party):
    """Return the two ledger accounts for an adjustment to one party."""
    if not frappe.has_permission("Journal Entry", "create"):
        frappe.throw(_("You do not have permission to create a Journal Entry."), frappe.PermissionError)
    spec = SPECS.get(kind)
    if not spec or not company or not party:
        frappe.throw(_("Select the company, notice type and customer or supplier first."))
    if not frappe.db.exists(spec["party_type"], party):
        frappe.throw(_("The selected customer or supplier does not exist."))

    from erpnext.accounts.party import get_party_account

    party_account = get_party_account(spec["party_type"], party, company)
    offset_account = _account_for(company, spec)
    if not party_account or not offset_account:
        frappe.throw(_("The party or adjustment account is missing for this company."))
    if frappe.db.get_value("Account", party_account, "account_type") != spec["party_account_type"]:
        frappe.throw(_("The party account is not an Accounts Receivable/Payable account."))
    company_currency = frappe.db.get_value("Company", company, "default_currency")
    for account in (party_account, offset_account):
        currency = frappe.db.get_value("Account", account, "account_currency") or company_currency
        if currency != company_currency:
            frappe.throw(_("This notice uses a foreign-currency account. Enter the exchange rate in the journal lines manually."))
    return {
        "party_account": party_account,
        "offset_account": offset_account,
        "party_type": spec["party_type"],
        "party_side": spec["party_side"],
        "offset_side": spec["offset_side"],
    }


def before_validate(doc, method=None):
    kind = doc.get("custom_adjustment_notice_type")
    if not kind:
        return
    spec = SPECS.get(kind)
    if not spec:
        frappe.throw(_("Invalid adjustment notice type."))
    account = _account_for(doc.company, spec)
    if not account:
        frappe.throw(_("The adjustment account has not been created for this company."))
    doc.custom_adjustment_offset_account = account
    label = LABELS[kind]
    remark = (doc.get("remark") or "").strip()
    if not remark.startswith(label):
        for previous in LABELS.values():
            if remark.startswith(previous):
                remark = remark[len(previous):].lstrip(" \u2014:-")
                break
        doc.remark = f"{label} \u2014 {remark}" if remark else label


def validate_notice(doc, method=None):
    kind = doc.get("custom_adjustment_notice_type")
    if not kind:
        return
    spec = SPECS.get(kind)
    if not spec:
        frappe.throw(_("Invalid adjustment notice type."))
    offset = _account_for(doc.company, spec)
    if not offset or doc.get("custom_adjustment_offset_account") != offset:
        frappe.throw(_("The adjustment account does not match this company and notice type."))
    party_rows, offset_rows = [], []
    for row in doc.get("accounts", []):
        if row.account == offset:
            offset_rows.append(row)
        if row.party_type == spec["party_type"] and row.party:
            account_type = frappe.db.get_value("Account", row.account, "account_type") if row.account else None
            if account_type == spec["party_account_type"]:
                party_rows.append(row)
    if not party_rows:
        frappe.throw(_("Add an Accounts Receivable/Payable row with the matching party type and party."))
    if any(row.party or row.party_type for row in offset_rows):
        frappe.throw(_("Select the party on the Accounts Receivable/Payable row, not on the adjustment account."))
    if len({row.party for row in party_rows}) != 1:
        frappe.throw(_("One adjustment notice can affect only one party."))
    party_amount = sum(flt(row.get(spec["party_side"])) for row in party_rows)
    offset_amount = sum(flt(row.get(spec["offset_side"])) for row in offset_rows)
    if party_amount <= 0 or offset_amount <= 0:
        frappe.throw(_("The debit/credit direction does not match the notice type."))
    if abs(party_amount - offset_amount) > 0.01:
        frappe.throw(_("The party amount and adjustment account amount must match."))
    selected_party = doc.get("custom_adjustment_customer" if spec["party_type"] == "Customer" else "custom_adjustment_supplier")
    if selected_party and any(row.party != selected_party for row in party_rows):
        frappe.throw(_("The party in the journal lines must match the party selected on the notice."))
    selected_amount = flt(doc.get("custom_adjustment_amount"))
    if selected_amount and abs(selected_amount - party_amount) > 0.01:
        frappe.throw(_("The notice amount must match the journal lines."))


def _tag_gl_entries(doc):
    if not doc.get("custom_adjustment_notice_type") or not frappe.db.has_column("GL Entry", "custom_adjustment_notice_type"):
        return
    rows = frappe.get_all("GL Entry", filters={"voucher_type": "Journal Entry", "voucher_no": doc.name}, pluck="name")
    for row in rows:
        frappe.db.set_value("GL Entry", row, "custom_adjustment_notice_type", doc.custom_adjustment_notice_type, update_modified=False)


def on_submit(doc, method=None):
    _tag_gl_entries(doc)


def on_cancel(doc, method=None):
    _tag_gl_entries(doc)
