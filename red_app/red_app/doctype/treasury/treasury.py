import frappe
from frappe import _
from frappe.utils.nestedset import NestedSet


class Treasury(NestedSet):
    nsm_parent_field = "parent_treasury"

    def before_insert(self):
        self.create_linked_account()

    def after_insert(self):
        super().after_insert()
        if self.is_group:
            return
        self.create_mode_of_payment()
        self.apply_permissions()

    def validate(self):
        if self.is_group:
            return

        if self.treasury_type == "Sales Rep" and not self.linked_employees:
            frappe.throw(_("Please link at least one employee for a Sales Rep treasury"))

        if self.visibility == "Department-Based" and not self.linked_departments:
            frappe.throw(_("Please link at least one department to enable department-based visibility"))

        if not self.is_new() and self.account:
            original = frappe.db.get_value("Treasury", self.name, "account")
            if original and original != self.account:
                frappe.throw(_("The linked account cannot be changed manually"))

    def create_linked_account(self):
        if self.parent_treasury:
            parent_account = frappe.db.get_value("Treasury", self.parent_treasury, "account")
            if not parent_account:
                parent_account = self.get_default_parent_account()
        else:
            parent_account = self.get_default_parent_account()

        account_fields = {
            "doctype": "Account",
            "account_name": self.treasury_name,
            "parent_account": parent_account,
            "company": self.company,
            "is_group": 1 if self.is_group else 0
        }
        if not self.is_group:
            account_fields["account_type"] = "Cash"
            account_fields["account_currency"] = self.currency

        # Auto-generate account_number based on parent's next available number
        next_number = self._get_next_account_number(parent_account)
        if next_number:
            account_fields["account_number"] = next_number

        account = frappe.get_doc(account_fields)
        account.insert(ignore_permissions=True)
        self.account = account.name

    def _get_next_account_number(self, parent_account):
        """Generate sequential account number under the parent account."""
        if not parent_account:
            return None

        # Get parent account number
        parent_number = frappe.db.get_value("Account", parent_account, "account_number")
        if not parent_number:
            return None

        # Find all existing child account numbers under this parent
        existing = frappe.db.get_all(
            "Account",
            filters={"parent_account": parent_account, "company": self.company},
            pluck="account_number"
        )

        # Filter valid numeric suffixes
        used_numbers = []
        for n in existing:
            if n and str(n).startswith(str(parent_number)):
                suffix = str(n)[len(str(parent_number)):]
                if suffix.isdigit():
                    used_numbers.append(int(suffix))

        next_suffix = max(used_numbers) + 1 if used_numbers else 1
        return f"{parent_number}{next_suffix:02d}"

    def create_mode_of_payment(self):
        """Create a Mode of Payment linked to this treasury's account."""
        if not self.account:
            return

        if frappe.db.exists("Mode of Payment", self.treasury_name):
            # Update existing MOP to link to this account
            mop = frappe.get_doc("Mode of Payment", self.treasury_name)
        else:
            # Determine payment type from treasury_type
            mop_type_map = {
                "Main": "Cash",
                "Branch": "Cash",
                "Sales Rep": "Cash",
                "General": "Cash",
            }
            # If treasury name suggests bank/electronic, use Bank/Phone
            name_lower = self.treasury_name.lower()
            if any(kw in name_lower for kw in ["بنك", "bank", "بنكي"]):
                mop_type = "Bank"
            elif any(kw in name_lower for kw in ["محفظة", "اليكتروني", "الكتروني", "electronic", "wallet", "phone"]):
                mop_type = "Phone"
            else:
                mop_type = mop_type_map.get(self.treasury_type, "Cash")

            mop = frappe.get_doc({
                "doctype": "Mode of Payment",
                "mode_of_payment": self.treasury_name,
                "type": mop_type,
            })

        # Ensure the account is linked for this company
        company_linked = False
        for row in mop.get("accounts") or []:
            if row.company == self.company:
                row.default_account = self.account
                company_linked = True
                break

        if not company_linked:
            mop.append("accounts", {
                "company": self.company,
                "default_account": self.account
            })

        if mop.is_new():
            mop.insert(ignore_permissions=True)
        else:
            mop.save(ignore_permissions=True)

        self.mode_of_payment = mop.name
        frappe.db.set_value("Treasury", self.name, "mode_of_payment", mop.name, update_modified=False)

    def get_default_parent_account(self):
        # يبحث بنوع الحساب "Cash" بدل الاسم الحرفي "Cash" عشان يشتغل مع أي شجرة حسابات
        # (عربي أو إنجليزي) طالما فيه مجموعة من نوع Cash معرّفة للشركة
        return frappe.db.get_value(
            "Account",
            {"account_type": "Cash", "company": self.company, "is_group": 1},
            "name"
        )

    def apply_permissions(self):
        for row in self.linked_employees:
            user_id = frappe.db.get_value("Employee", row.employee, "user_id")
            if user_id:
                self._create_user_permission(user_id)

        if self.visibility == "Specific Users":
            for row in self.allowed_users:
                self._create_user_permission(row.user)

    def _create_user_permission(self, user):
        if not frappe.db.exists("User Permission", {"user": user, "allow": "Treasury", "for_value": self.name}):
            frappe.get_doc({
                "doctype": "User Permission",
                "user": user,
                "allow": "Treasury",
                "for_value": self.name
            }).insert(ignore_permissions=True)

    def on_trash(self):
        if self.is_group:
            children = frappe.db.count("Treasury", {"parent_treasury": self.name})
            if children:
                frappe.throw(_("Cannot delete a treasury group that still contains sub-treasuries"))
        else:
            if self.get_account_balance() != 0:
                frappe.throw(_("Cannot delete a treasury with a non-zero balance"))

            frappe.db.delete("User Permission", {"allow": "Treasury", "for_value": self.name})

        if self.account:
            # clear the link first: this Treasury row still exists mid-delete and would
            # otherwise be reported as still linking to the Account it's about to delete
            account_to_delete = self.account
            frappe.db.set_value("Treasury", self.name, "account", None, update_modified=False)
            frappe.delete_doc("Account", account_to_delete, ignore_permissions=True)

        super().on_trash()

    def get_account_balance(self):
        """Live GL balance of the linked account (Account has no stored 'balance' field)."""
        if not self.account:
            return 0

        from erpnext.accounts.utils import get_balance_on

        return get_balance_on(self.account, company=self.company)

    def check_if_child_exists(self):
        return frappe.db.exists("Treasury", {"parent_treasury": self.name})

    def check_gl_entry_exists(self):
        if not self.account:
            return False
        return bool(frappe.db.exists("GL Entry", {"account": self.account, "is_cancelled": 0}))

    @frappe.whitelist()
    def convert_to_group(self):
        if self.is_group:
            return
        if self.check_gl_entry_exists():
            frappe.throw(_("Treasury with existing ledger transactions cannot be converted to a group"))

        self.is_group = 1
        if self.account:
            frappe.db.set_value("Account", self.account, {"is_group": 1, "account_type": ""})
        self.save()

    @frappe.whitelist()
    def convert_to_ledger(self):
        if not self.is_group:
            return
        if self.check_if_child_exists():
            frappe.throw(_("Treasury groups with sub-treasuries cannot be converted to a ledger"))

        self.is_group = 0
        if not self.account:
            self.create_linked_account()
        else:
            frappe.db.set_value(
                "Account",
                self.account,
                {"is_group": 0, "account_type": "Cash", "account_currency": self.currency}
            )
        self.save()
        self.apply_permissions()

    @frappe.whitelist()
    def deactivate(self):
        if self.is_group:
            self.is_active = 0
            self.save()
            return

        if self.get_account_balance() != 0:
            frappe.throw(_("Cannot deactivate a treasury with a non-zero balance. Transfer the balance first."))

        self.is_active = 0
        self.save()


@frappe.whitelist()
def get_treasury_balances(names=None):
	"""Live GL balance for one or more treasuries, keyed by name — used by
	the mobile app's home screen so a rep can see how much they currently
	have in each of their own cash boxes/bank accounts/e-wallets without
	needing separate List/Report access to GL Entry. Silently skips any
	name the calling user doesn't actually have read access to, same
	fail-closed spirit as `get_permission_query_conditions` above.
	"""
	if isinstance(names, str):
		names = frappe.parse_json(names)
	if not names:
		return {}

	result = {}
	for name in names:
		doc = frappe.get_cached_doc("Treasury", name)
		if not doc.has_permission("read"):
			continue
		result[name] = doc.get_account_balance()
	return result


def get_permission_query_conditions(user=None):
    if not user:
        user = frappe.session.user
    if "Accounts Manager" in frappe.get_roles(user):
        return ""

    user_departments = frappe.db.get_list(
        "User Permission",
        filters={"user": user, "allow": "Department"},
        pluck="for_value"
    )

    conditions = f"""(`tabTreasury`.`is_group` = 1 or `tabTreasury`.`name` in (
        select for_value from `tabUser Permission`
        where user = '{user}' and allow = 'Treasury'
    )"""

    if user_departments:
        department_list = ", ".join([f"'{d}'" for d in user_departments])
        conditions += f"""
        or (
            `tabTreasury`.`visibility` = 'Department-Based'
            and exists (
                select 1 from `tabTreasury Department Link`
                where parent = `tabTreasury`.`name`
                and department in ({department_list})
            )
        )"""

    conditions += ")"
    return conditions