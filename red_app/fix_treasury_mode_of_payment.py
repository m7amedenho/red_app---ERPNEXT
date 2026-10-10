import frappe


def execute():
    """
    Create missing Mode of Payment for existing Treasury records that don't have one.
    Also links the treasury's account as the default_account for the company.
    """
    treasuries = frappe.db.get_all(
        "Treasury",
        filters={"is_group": 0, "account": ["is", "set"]},
        fields=["name", "treasury_name", "account", "mode_of_payment", "company", "treasury_type"]
    )

    for t in treasuries:
        if t.mode_of_payment:
            # Already has MOP - just make sure the account is linked
            try:
                mop = frappe.get_doc("Mode of Payment", t.mode_of_payment)
                company_linked = any(row.company == t.company for row in (mop.accounts or []))
                if not company_linked:
                    mop.append("accounts", {
                        "company": t.company,
                        "default_account": t.account
                    })
                    mop.save(ignore_permissions=True)
                    print(f"  Linked account to existing MOP: {t.mode_of_payment}")
            except Exception as e:
                print(f"  Error updating MOP {t.mode_of_payment}: {e}")
            continue

        # No MOP - create one
        name_lower = t.treasury_name.lower()
        if any(kw in name_lower for kw in ["بنك", "bank", "بنكي"]):
            mop_type = "Bank"
        elif any(kw in name_lower for kw in ["محفظة", "اليكتروني", "الكتروني", "electronic", "wallet", "phone"]):
            mop_type = "Phone"
        else:
            mop_type = "Cash"

        try:
            if frappe.db.exists("Mode of Payment", t.treasury_name):
                mop = frappe.get_doc("Mode of Payment", t.treasury_name)
            else:
                mop = frappe.get_doc({
                    "doctype": "Mode of Payment",
                    "mode_of_payment": t.treasury_name,
                    "type": mop_type,
                })

            # Link account for company
            company_linked = False
            for row in mop.get("accounts") or []:
                if row.company == t.company:
                    row.default_account = t.account
                    company_linked = True
                    break

            if not company_linked:
                mop.append("accounts", {
                    "company": t.company,
                    "default_account": t.account
                })

            if mop.is_new():
                mop.insert(ignore_permissions=True)
            else:
                mop.save(ignore_permissions=True)

            frappe.db.set_value("Treasury", t.name, "mode_of_payment", mop.name, update_modified=False)
            print(f"  Created/Updated MOP '{mop.name}' for Treasury '{t.treasury_name}' ({mop_type})")

        except Exception as e:
            print(f"  Error creating MOP for {t.treasury_name}: {e}")

    frappe.db.commit()
    print("Done: Treasury Mode of Payment fix complete.")
