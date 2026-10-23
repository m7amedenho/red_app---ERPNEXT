"""Rollback-only integration checks. Never sends mail/push or commits fixtures."""
from unittest.mock import patch
import frappe
from frappe.utils import nowdate


def run():
    from red_app import fcm, mobile_expenses, mobile_team, mobile_notifications
    results = []
    original_user = frappe.session.user
    with patch.object(frappe, "enqueue") as enqueue, patch.object(frappe, "sendmail") as sendmail:
        try:
            user = "rashad.saeed@redtch.com"
            employee = frappe.db.get_value("Employee", {"user_id": user}, ["name", "company"], as_dict=True)
            treasuries = frappe.get_all("Treasury", filters={"company": employee.company, "is_group": 0}, fields=["name", "account", "mode_of_payment"])
            treasury = next(t for t in treasuries if any(r.employee == employee.name for r in frappe.get_doc("Treasury", t.name).get("linked_employees", [])))
            types = frappe.get_all("Expense Claim Type", pluck="name")
            expense_type = next(t for t in types if t == "وجبات")
            vehicle = frappe.db.get_value("Vehicle", {"employee": employee.name}, ["name", "last_odometer"], as_dict=True)
            for is_vehicle in ([False, True] if vehicle else [False]):
                frappe.set_user(user)
                payload = {"requestId": ("b" if is_vehicle else "a") * 48,
                    "expenseType": expense_type, "amount": 1, "expenseDate": nowdate(),
                    "modeOfPayment": treasury.mode_of_payment, "account": treasury.account,
                    "note": "Rollback-only delivery verification"}
                if is_vehicle:
                    payload.update(licensePlate=vehicle.name, odometer=vehicle.last_odometer + 1, type="Fuel")
                result = mobile_expenses.record_expense(payload)
                assert mobile_expenses.record_expense(payload) == result, "Retry duplicated a document"
                claim = frappe.get_doc("Expense Claim", result["expense_claim"])
                payment = frappe.get_doc("Payment Entry", result["payment_entry"])
                assert claim.docstatus == payment.docstatus == 1 and claim.is_paid == 0
                assert payment.party == employee.name and payment.paid_from == treasury.account
                assert payment.references[0].reference_name == claim.name
                assert claim.total_amount_reimbursed == 1
                rows = frappe.db.sql("select voucher_no,sum(debit-credit) balance from `tabGL Entry` where voucher_no in (%s,%s) group by voucher_no", (claim.name, payment.name), as_dict=True)
                assert len(rows) == 2 and all(abs(r.balance) < .00001 for r in rows)
                cash = frappe.db.sql("select sum(credit-debit) from `tabGL Entry` where voucher_no in (%s,%s) and account=%s", (claim.name, payment.name, treasury.account))[0][0]
                assert cash == 1, "Cash was paid twice"
                if is_vehicle:
                    assert frappe.db.get_value("Vehicle Log", result["vehicle_log"], "docstatus") == 1
                frappe.set_user("a.zahra@redtch.com")
                dashboard = mobile_team.dashboard()
                assert next(r for r in dashboard["reps"] if r["sales_person"] == claim.get("المندوب"))["expenses"] >= 1
                assert frappe.has_permission("Expense Claim", "read", claim.name)
                frappe.set_user("emad.khames@redtch.com")
                assert not frappe.has_permission("Expense Claim", "read", claim.name), "Other region can read claim"
                frappe.db.rollback()
                assert not frappe.db.exists("Expense Claim", claim.name)
                assert not frappe.db.exists("Payment Entry", payment.name)
                results.append("vehicle+claim+payment+retry+balanced-GL+scope" if is_vehicle else "personal+claim+payment+retry+balanced-GL+scope")
            frappe.set_user("rashad.saeed@redtch.com")
            try:
                mobile_team.dashboard()
                raise AssertionError("Rep gained manager dashboard")
            except frappe.PermissionError:
                results.append("rep-dashboard-denied")
            warehouses = [w for w in frappe.db.get_value("Sales Person", {"custom_user": user}, ["custom_car_warehouse", "custom_transit_warehouse"]) if w]
            item = frappe.db.get_value("Stock Ledger Entry", {"warehouse": ["in", warehouses], "is_cancelled": 0}, "item_code") if warehouses else None
            if item:
                totals = mobile_team.stock_totals(item, warehouses)
                actual = frappe.db.sql("select coalesce(sum(actual_qty),0) from `tabStock Ledger Entry` where item_code=%s and warehouse in %s and is_cancelled=0", (item, tuple(warehouses)))[0][0]
                assert abs(totals["net"] - float(actual)) < .00001
                results.append("stock-aggregate-matches-ledger")
            if frappe.local.site == "app.alexasfor.com":
                frappe.set_user("a.zahra@redtch.com")
                assert mobile_team.dashboard("2026-09-01")["region_expenses"] == 925
                results.append("september-expenses-925")
                frappe.set_user(user)
            token = "delivery-verification-token-never-send"
            assert fcm.register_device(token)["registered"]
            assert fcm.unregister_device(token)["unregistered"]
            frappe.db.rollback()
            results.append("device-registration-and-revocation")
            try:
                mobile_notifications.queue_email([user], "test", "test", "User", user)
                raise AssertionError("Public mail relay is exposed")
            except frappe.PermissionError:
                results.append("public-mail-relay-denied")
            from frappe.utils.safe_exec import safe_exec
            safe_exec('frappe.call("red_app.mobile_notifications.queue_email", recipients=[doc.name], subject="verification", message="verification", doctype="User", docname=doc.name)', _locals={"doc": frappe.get_doc("User", user)})
            assert enqueue.call_args.kwargs["enqueue_after_commit"] is True
            assert sendmail.call_count == 0
            results.append("mail-enqueued-after-commit-no-external-send")
        finally:
            frappe.db.rollback()
            frappe.set_user(original_user)
    return {"passed": results, "all_test_documents_rolled_back": True}
