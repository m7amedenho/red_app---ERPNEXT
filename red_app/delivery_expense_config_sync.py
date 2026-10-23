"""Copy the usable representative treasury setup to the test site.

The target has its own company currency and chart of accounts. This creates
equivalent local accounts, modes, and treasuries for users present on both
sites; it does not import any financial transaction or overwrite accounts.
"""

import frappe


# Active, employee-linked treasuries on nahda that are absent from app.
_REP_TREASURIES = {
    "k.elhelaly@redtch.com": (
        "حساب بنكي - كريم الهلالى", "محفظه الكتروينة - كريم الهلالى", "نقدي - كريم الهلالى"),
    "g.elhelaly@redtch.com": ("نقدي - جمال الهلالى",),
    "hany.saad@redtch.com": ("نقدي - هاني سعد",),
    "a.sameh@redtch.com": ("نقدي - احمد سامح",),
    "emad.khames@redtch.com": (
        "حساب بنكي - عماد خميس", "محفظه الكتروينة - عماد خميس", "نقدي - عماد خميس"),
    "m.abdelatief@redtch.com": ("نقدي - محمد عبداللطيف",),
}

_MISSING_ROLES = {
    # Emad has no Role Profile on the test site. Other matched users do;
    # their profiles intentionally manage roles and discard user-level edits.
    "emad.khames@redtch.com": ("Accounts User", "Mobile User", "Sales User", "Stock User"),
}

_MISSING_VEHICLES = {
    "a.salloma@redtch.com": ("س ع ع 3896", "شيفوليه اوبترا 2014", "2014"),
    "emad.khames@redtch.com": ("س أ م", "متسوبيشي لانسر", "2015"),
}


def sync_test_vehicles(dry_run=True):
    if frappe.local.site != "app.alexasfor.com":
        frappe.throw("This setup only applies to the test site")
    changes = []
    try:
        for user, (plate, make, model) in _MISSING_VEHICLES.items():
            employee = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")
            if not employee:
                frappe.throw(f"Missing active employee: {user}")
            if not frappe.db.exists("Vehicle", plate):
                frappe.get_doc({"doctype": "Vehicle", "license_plate": plate,
                    "make": make, "model": model, "last_odometer": 0,
                    "fuel_type": "Petrol", "uom": "Litre", "employee": employee}
                ).insert(ignore_permissions=True)
                changes.append((plate, employee))
            if frappe.db.get_value("Vehicle", plate, "employee") != employee:
                frappe.throw(f"Vehicle employee conflict: {plate}")
        if dry_run:
            frappe.db.rollback()
        else:
            frappe.db.commit()
            frappe.clear_cache()
        return {"dry_run": dry_run, "changes": changes}
    except Exception:
        frappe.db.rollback()
        raise


def sync_test_roles(dry_run=True):
    if frappe.local.site != "app.alexasfor.com":
        frappe.throw("This setup only applies to the test site")
    changes = []
    try:
        for user, roles in _MISSING_ROLES.items():
            doc = frappe.get_doc("User", user)
            current = {row.role for row in doc.roles}
            missing = [role for role in roles if role not in current]
            for role in missing:
                if not frappe.db.exists("Role", role):
                    frappe.throw(f"Missing role: {role}")
                doc.append("roles", {"role": role})
                changes.append((user, role))
            if missing:
                doc.save(ignore_permissions=True)
        if dry_run:
            frappe.db.rollback()
        else:
            frappe.db.commit()
            for user in _MISSING_ROLES:
                frappe.clear_cache(user=user)
        return {"dry_run": dry_run, "changes": changes}
    except Exception:
        frappe.db.rollback()
        raise


def sync_test_treasuries(dry_run=True):
    if frappe.local.site != "app.alexasfor.com":
        frappe.throw("This setup only applies to the test site")
    company = frappe.get_cached_doc("Company", "اليكس للمستلزمات الزراعية")
    if company.abbr != "ALEX" or company.default_currency != "جنيه":
        frappe.throw("Test company chart or currency changed; review mapping first")
    root_account = "خزائن السيارات - ALEX"
    root_treasury = "خزائن السيارات"
    if not frappe.db.exists("Account", root_account) or not frappe.db.exists("Treasury", root_treasury):
        frappe.throw("Test treasury roots are missing")

    changes = []
    try:
        for user, names in _REP_TREASURIES.items():
            employee = frappe.db.get_value("Employee", {"user_id": user, "status": "Active", "company": company.name}, "name")
            rep = frappe.db.get_value("Sales Person", {"custom_user": user, "enabled": 1}, ["name", "parent_sales_person"], as_dict=True)
            if not frappe.db.exists("User", user) or not employee or not rep:
                frappe.throw(f"Missing active user/employee/representative mapping: {user}")

            parent_account, parent_treasury = root_account, root_treasury
            parent_rep = rep.parent_sales_person or ""
            if "بحري" in parent_rep:
                region = "خزائن وجه بحري"
            elif "قبلى" in parent_rep or "قبلي" in parent_rep or "قبلى" in rep.name or "قبلي" in rep.name:
                region = "خزائن وجه قبلي"
            else:
                region = None
            if region:
                parent_account, parent_treasury = _ensure_group(
                    region, root_account, root_treasury, company, changes)

            for name in names:
                person = name.split(" - ", 1)[-1]
                group_account, group_treasury = _ensure_group(
                    f"خزائن {person}", parent_account, parent_treasury, company, changes)
                account_name = f"{name} - ALEX"
                if not frappe.db.exists("Treasury", name):
                    frappe.get_doc({"doctype": "Treasury", "treasury_name": name,
                        "parent_treasury": group_treasury, "treasury_type": "Sales Rep",
                        "company": company.name, "currency": company.default_currency,
                        "is_group": 0, "is_active": 1,
                        "linked_employees": [{"employee": employee}],
                        "allowed_users": [{"user": user}]}
                    ).insert(ignore_permissions=True)
                    changes.append(("Treasury", name))
                treasury = frappe.get_doc("Treasury", name)
                if (treasury.account != account_name or treasury.mode_of_payment != name or
                        not any(row.employee == employee for row in treasury.linked_employees) or
                        not any(row.user == user for row in treasury.allowed_users)):
                    frappe.throw(f"Treasury conflict: {name}")
                account = frappe.get_doc("Account", account_name)
                if (account.company != company.name or account.account_currency != company.default_currency or
                        account.parent_account != group_account or account.is_group):
                    frappe.throw(f"Account conflict: {account_name}")
                mode = frappe.get_doc("Mode of Payment", name)
                if not any(row.company == company.name and row.default_account == account_name for row in mode.accounts):
                    frappe.throw(f"Mode of Payment conflict: {name}")

        if dry_run:
            frappe.db.rollback()
        else:
            frappe.db.commit()
            frappe.clear_cache()
        return {"dry_run": dry_run, "changes": changes}
    except Exception:
        frappe.db.rollback()
        raise


def _ensure_group(name, parent_account, parent_treasury, company, changes):
    account_name = f"{name} - ALEX"
    if not frappe.db.exists("Treasury", name):
        frappe.get_doc({"doctype": "Treasury", "treasury_name": name,
            "parent_treasury": parent_treasury, "treasury_type": "Sales Rep",
            "company": company.name, "currency": company.default_currency,
            "is_group": 1, "is_active": 1}
        ).insert(ignore_permissions=True)
        changes.append(("Treasury", name))
    treasury = frappe.get_doc("Treasury", name)
    if treasury.account != account_name or treasury.parent_treasury != parent_treasury or not treasury.is_group:
        frappe.throw(f"Treasury group conflict: {name}")
    account = frappe.get_doc("Account", account_name)
    if account.parent_account != parent_account or not account.is_group or account.company != company.name:
        frappe.throw(f"Account group conflict: {account_name}")
    return account_name, name
