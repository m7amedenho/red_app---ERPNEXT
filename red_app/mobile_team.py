"""Company-scoped, complete team aggregates. Never accepts a client team filter."""
import calendar
import frappe
from frappe.utils import flt, getdate, add_months


def team_scope(user=None):
    user = user or frappe.session.user
    roles = set(frappe.get_roles(user))
    if user == "Guest" or not roles.intersection({"WF - Region Manager", "Region Manager", "WF - General Manager", "System Manager"}):
        frappe.throw("لوحة الفريق متاحة لمدير المنطقة أو المدير العام فقط", frappe.PermissionError)
    employee = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, ["name", "company"], as_dict=True)
    if not employee:
        frappe.throw("اربط حساب المدير بموظف نشط وشركة لعرض الفريق")
    company = employee.company
    if roles.intersection({"WF - General Manager", "System Manager"}):
        candidates = frappe.get_all("Sales Person", filters={"enabled": 1, "is_group": 0}, fields=["name", "sales_person_name", "custom_user", "employee"])
    else:
        manager = frappe.db.get_value("Sales Person", {"custom_user": user, "enabled": 1}, ["name", "lft", "rgt"], as_dict=True)
        if not manager:
            frappe.throw("اربط حساب المدير بسجل Sales Person")
        candidates = frappe.get_all("Sales Person", filters={"enabled": 1, "is_group": 0, "lft": [">", manager.lft], "rgt": ["<", manager.rgt]}, fields=["name", "sales_person_name", "custom_user", "employee"])
        # Territory managers can also have reps outside their Sales Person subtree.
        territories = frappe.get_all("Territory", filters={"territory_manager": manager.name}, fields=["lft", "rgt"])
        for territory in territories:
            reps = frappe.get_all("Territory", filters={"lft": [">=", territory.lft], "rgt": ["<=", territory.rgt]}, pluck="custom_sales_person")
            if any(reps):
                candidates.extend(frappe.get_all("Sales Person", filters={"name": ["in", [r for r in reps if r]], "enabled": 1, "is_group": 0}, fields=["name", "sales_person_name", "custom_user", "employee"]))
    result = {}
    for rep in candidates:
        emp = frappe.db.get_value("Employee", rep.employee, ["company", "user_id", "status"], as_dict=True) if rep.employee else None
        if emp and emp.company == company and emp.status == "Active":
            result[rep.name] = rep
    return company, list(result.values())


def _scalar(query, values):
    return flt(frappe.db.sql(query, values)[0][0])


@frappe.whitelist()
def dashboard(month=None):
    company, reps = team_scope()
    today = getdate(month) if month else getdate()
    start = today.replace(day=1)
    end = add_months(start, 1)
    fiscal_year = frappe.db.get_value("Fiscal Year", {"year_start_date": ["<=", today], "year_end_date": [">=", today]}, "name")
    summaries = []
    for rep in reps:
        params = {"rep": rep.name, "employee": rep.employee, "user": rep.custom_user,
                  "company": company, "start": start, "end": end}
        sales = _scalar("""select coalesce(sum(i.base_grand_total * s.allocated_percentage / 100),0)
            from `tabSales Invoice` i join `tabSales Team` s on s.parent=i.name
            and s.parenttype='Sales Invoice' where s.sales_person=%(rep)s
            and i.company=%(company)s and i.docstatus=1
            and i.posting_date >= %(start)s and i.posting_date < %(end)s""", params)
        expenses = _scalar("""select coalesce(sum(base_grand_total),0) from `tabExpense Claim`
            where company=%(company)s and docstatus=1 and posting_date >= %(start)s
            and posting_date < %(end)s and (`المندوب`=%(rep)s or
                (coalesce(`المندوب`,'')='' and employee=%(employee)s))""", params)
        # Attribute a customer once. Current territory wins after a transfer.
        customers = frappe.db.sql("""select c.name from tabCustomer c
            join tabTerritory t on t.name=c.territory
            where t.custom_sales_person=%(rep)s or
            (coalesce(t.custom_sales_person,'')='' and
              (select count(*) from `tabSales Team` s where s.parent=c.name and s.parenttype='Customer')=1
              and exists (select 1 from `tabSales Team` st where st.parent=c.name and st.parenttype='Customer'
                             and st.sales_person=%(rep)s))""",params,pluck=True)
        collections = debt = 0
        if customers:
            params["customers"] = tuple(customers)
            collections = _scalar("""select coalesce(sum(case when payment_type='Receive'
                then base_paid_amount else -base_paid_amount end),0) from `tabPayment Entry`
                where company=%(company)s and docstatus=1 and party_type='Customer'
                and party in %(customers)s and posting_date >= %(start)s
                and posting_date < %(end)s and payment_type in ('Receive','Pay')""", params)
            debt = _scalar("""select coalesce(sum(debit-credit),0) from `tabGL Entry`
                where company=%(company)s and is_cancelled=0 and party_type='Customer'
                and party in %(customers)s and posting_date <= CURDATE()""", params)
        visits = int(_scalar("""select count(*) from `tabCustomer Visit`
            where sales_person=%(rep)s and docstatus<2
            and visit_datetime >= %(start)s and visit_datetime < %(end)s""", params))
        pending = 0
        if rep.custom_user:
            for dt in ("Sales Order", "Sales Invoice", "Material Request"):
                pending += frappe.db.count(dt, {"owner": rep.custom_user, "company": company, "docstatus": 0})
        target = None
        target_rows = frappe.get_all("Target Detail", filters={"parent": rep.name, "parenttype": "Sales Person", "fiscal_year": fiscal_year}, fields=["target_amount", "distribution_id"]) if fiscal_year else []
        if target_rows:
            target = 0
            for row in target_rows:
                percent = 100 / 12
                if row.distribution_id:
                    distribution = frappe.get_doc("Monthly Distribution", row.distribution_id)
                    matches = [r.percentage_allocation for r in distribution.get("percentages", []) if r.month == calendar.month_name[today.month]]
                    if len(matches) != 1:
                        frappe.throw(f"راجع توزيع مستهدف المندوب {rep.sales_person_name} للشهر الحالي")
                    percent = flt(matches[0])
                target += flt(row.target_amount) * percent / 100
        summaries.append({"sales_person": rep.name, "label": rep.sales_person_name,
            "achieved": sales, "target": target, "expenses": expenses,
            "collections": collections, "debt": debt, "visit_count": visits, "in_flight_count": pending})
    return {"reps": summaries, "region_achieved": sum(r["achieved"] for r in summaries),
            "region_expenses": sum(r["expenses"] for r in summaries),
            "currency": frappe.get_cached_value("Company", company, "default_currency"),
            "period_start": str(start), "period_end_exclusive": str(end)}


@frappe.whitelist()
def stock_totals(item_code, warehouses):
    warehouses = frappe.parse_json(warehouses)
    if not isinstance(warehouses, list) or not warehouses:
        frappe.throw("حدد المخزن لحساب الإجمالي")
    user = frappe.session.user
    roles = set(frappe.get_roles(user))
    names = frappe.get_all("Sales Person", filters={"custom_user": user, "enabled": 1}, pluck="name")
    if roles.intersection({"WF - Region Manager", "Region Manager", "WF - General Manager", "System Manager"}):
        _, reps = team_scope()
        names += [r.name for r in reps]
    allowed = set()
    for name in names:
        row = frappe.db.get_value("Sales Person", name, ["custom_car_warehouse", "custom_transit_warehouse"])
        allowed.update(w for w in row if w)
    if not set(warehouses).issubset(allowed):
        frappe.throw("لا يمكنك عرض إجمالي مخزن خارج نطاقك", frappe.PermissionError)
    base = [["item_code", "=", item_code], ["warehouse", "in", warehouses], ["is_cancelled", "=", 0]]
    def quantity(op):
        rows = frappe.get_list("Stock Ledger Entry", filters=base + [["actual_qty", op, 0]],
                               fields=[{"SUM": "actual_qty", "as": "qty"}], limit_page_length=1)
        return flt(rows[0].qty) if rows else 0
    incoming, outgoing = quantity(">"), -quantity("<")
    return {"incoming": incoming, "outgoing": outgoing, "net": incoming-outgoing,
            "uom": frappe.db.get_value("Item", item_code, "stock_uom")}


@frappe.whitelist()
def stock_balance():
    """Current positive stock in the signed-in rep's team warehouses."""
    user = frappe.session.user
    if user == "Guest":
        frappe.throw("Login required", frappe.PermissionError)
    names = set(frappe.get_all("Sales Person", filters={"custom_user": user, "enabled": 1}, pluck="name"))
    roles = set(frappe.get_roles(user))
    if roles.intersection({"WF - Region Manager", "Region Manager", "WF - General Manager", "System Manager"}):
        _, reps = team_scope(user)
        names.update(rep.name for rep in reps)
    warehouses = set()
    for name in names:
        row = frappe.db.get_value("Sales Person", name,
            ["custom_car_warehouse", "custom_transit_warehouse"])
        if row:
            warehouses.update(value for value in row if value)
    if not warehouses:
        return []
    bins = frappe.get_all("Bin", filters={"warehouse": ["in", sorted(warehouses)],
        "actual_qty": [">", 0]}, fields=["item_code", "warehouse", "actual_qty"],
        order_by="warehouse asc, item_code asc", limit_page_length=2000)
    codes = sorted({row.item_code for row in bins})
    items = {row.name: row for row in frappe.get_all("Item", filters={"name": ["in", codes]},
        fields=["name", "item_name", "stock_uom", "has_batch_no", "has_serial_no"],
        limit_page_length=len(codes))} if codes else {}
    return [{"item_code": row.item_code, "item_name": items[row.item_code].item_name,
             "warehouse": row.warehouse, "qty": flt(row.actual_qty),
             "uom": items[row.item_code].stock_uom,
             "has_batch_no": bool(items[row.item_code].has_batch_no),
             "has_serial_no": bool(items[row.item_code].has_serial_no)}
            for row in bins if row.item_code in items]
