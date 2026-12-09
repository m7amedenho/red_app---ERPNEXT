from collections import defaultdict

import frappe
from frappe.utils import add_days, cint, flt, getdate

from erpnext.accounts.report.accounts_payable.accounts_payable import execute as payable_report
from erpnext.accounts.report.accounts_receivable.accounts_receivable import execute as receivable_report
from erpnext.accounts.report.balance_sheet.balance_sheet import execute as balance_sheet
from erpnext.accounts.report.gross_profit.gross_profit import execute as gross_profit
from erpnext.accounts.report.profit_and_loss_statement.profit_and_loss_statement import execute as profit_and_loss
from erpnext.assets.report.fixed_asset_register.fixed_asset_register import get_data as asset_register
from erpnext.stock.report.stock_balance.stock_balance import execute as stock_balance


SECTIONS = {
    "customers": "مديونيات العملاء",
    "suppliers": "مستحقات الموردين",
    "performance": "المبيعات والمندوبون",
    "profit": "الأرباح والخسائر",
    "position": "المركز المالي",
    "assets": "الأصول الثابتة",
    "stock": "المخزون",
}

# A detailed filter only applies to sections that can be calculated at that granularity.
FILTER_SECTIONS = {
    "customer": {"customers", "performance"},
    "supplier": {"suppliers"},
    "sales_person": {"performance"},
    "warehouse": {"stock"},
    "overdue_only": {"customers"},
}


def execute(filters=None):
    filters = frappe._dict(filters or {})
    if not all(filters.get(field) for field in ("company", "from_date", "to_date")):
        return get_columns(), []
    frappe.only_for(("Accounts Manager", "System Manager"))
    company = frappe.get_doc("Company", filters.company)
    company.check_permission("read")
    if filters.warehouse:
        warehouse = frappe.get_doc("Warehouse", filters.warehouse)
        warehouse.check_permission("read")
        if warehouse.company != company.name:
            frappe.throw("اختار مخزن تابع للقطاع المحدد.")
    filters.from_date = getdate(filters.from_date)
    filters.to_date = getdate(filters.to_date)
    if filters.from_date > filters.to_date:
        frappe.throw("تاريخ البداية لازم يكون قبل تاريخ النهاية أو يساويه.")
    selected = {key for key in SECTIONS if cint(filters.get(key))}
    applicable = set(SECTIONS)
    for fieldname, sections in FILTER_SECTIONS.items():
        value = filters.get(fieldname)
        active = cint(value) if fieldname == "overdue_only" else bool(value)
        if active:
            applicable.intersection_update(sections)
    if not applicable:
        return get_columns(), [], "الفلاتر دي تخص أقسام مختلفة. امسح الفلتر اللي مش محتاجه.", None, [], 1
    if not selected:
        return get_columns(), [], "اختار قسم واحد على الأقل.", None, [], 1

    scoped = applicable != set(SECTIONS)
    visible = selected & applicable
    if scoped and not visible:
        visible = applicable
    report = ManagementReport(filters, company.default_currency)
    for key in SECTIONS:
        if key in visible:
            getattr(report, key)()
    chart_key = next((key for key, label in SECTIONS.items() if label == filters.chart_section), None)
    chart = report.charts.get(chart_key) or next(iter(report.charts.values()), None)
    message = "الأرصدة حتى تاريخ النهاية. المبيعات والأرباح عن الفترة."
    if scoped:
        shown = "، ".join(label for key, label in SECTIONS.items() if key in visible)
        message += f" الأقسام المطابقة للفلاتر: {shown}."
    if not report.rows:
        message += " لا توجد حركات مطابقة للفلاتر."
    core_columns = {"section", "label", "detail", "amount", "reference"}
    columns = [
        column for column in get_columns()
        if column["fieldname"] in core_columns
        or any(row.get(column["fieldname"]) is not None for row in report.rows)
    ]
    return columns, report.rows, message, chart, report.summary, 1


class ManagementReport:
    def __init__(self, filters, currency):
        self.filters = filters
        self.company = filters.company
        self.currency = currency
        self.rows = []
        self.summary = []
        self.charts = {}
        self._account_metadata = None
        self._position_rows = None

    def row(self, section, label, **fields):
        self.rows.append(dict(section=SECTIONS[section], label=label, currency=self.currency, **fields))

    def total(self, label, value):
        self.summary.append(dict(label=label, value=value, datatype="Currency", currency=self.currency))

    def chart(self, section, labels, *datasets):
        if labels:
            self.charts[section] = dict(
                type="bar",
                colors=["#23675b", "#bd7136", "#495d85"],
                height=280,
                data=dict(labels=labels, datasets=[dict(name=name, values=values) for name, values in datasets]),
            )

    def source_filters(self, **kwargs):
        filters = frappe._dict(company=self.company, from_date=self.filters.from_date, to_date=self.filters.to_date)
        filters.update(kwargs)
        return filters

    def customers(self):
        self.dues("customers", receivable_report, "Customer", self.filters.customer)

    def suppliers(self):
        self.dues("suppliers", payable_report, "Supplier", self.filters.supplier)

    def dues(self, section, source, party_type, party):
        end = self.filters.to_date
        filters = self.source_filters(
            report_date=end, age_as_on="Report Date", ageing_based_on="Due Date", based_on_payment_terms=1
        )
        if party:
            filters.party_type = party_type
            filters.party = [party]
        raw = source(filters)[1]
        opening = opening_vouchers(raw)
        groups = defaultdict(list)
        for record in raw:
            if record.party_type != party_type or not record.outstanding or (party and record.party != party):
                continue
            due = getdate(record.due_date) if record.due_date else None
            if (record.voucher_type, record.voucher_no) in opening or record.voucher_type not in (
                "Sales Invoice", "Purchase Invoice"
            ):
                due = None
            age = (end - due).days if due else None
            overdue = record.outstanding if age and age > 0 and record.outstanding > 0 else 0
            if record.outstanding < 0:
                status = "رصيد دائن لدى العميل" if party_type == "Customer" else "رصيد مدين لدى المورد"
            elif not due:
                status = "استحقاق غير مؤكد"
            else:
                status = "متأخر" if overdue else "غير متأخر"
            groups[record.party].append(
                frappe._dict(record, due=due, late_days=age if overdue else None, overdue=overdue, status=status)
            )

        balances = []
        for key, docs in groups.items():
            balance = sum(row.outstanding for row in docs)
            late = sum(row.overdue for row in docs)
            unknown = sum(row.outstanding for row in docs if not row.due and row.outstanding > 0)
            name = docs[0].get(f"{party_type.lower()}_name") or key
            balances.append((late, balance, unknown, name, key, docs))
        balances.sort(key=lambda entry: (-entry[0], -entry[1], entry[3]))
        overdue_only = section == "customers" and cint(self.filters.overdue_only)
        if overdue_only:
            balances = [row for row in balances if row[0] > 0]
        self.total(f"صافي {SECTIONS[section]}", sum(row[1] for row in balances))
        self.total(f"متأخر · {SECTIONS[section]}", sum(row[0] for row in balances))
        self.total(f"استحقاق غير مؤكد · {SECTIONS[section]}", sum(row[2] for row in balances))
        top = [row for row in balances if row[0] > 0][:10]
        if top:
            self.chart(section, [row[3] for row in top], ("المبلغ المتأخر", [row[0] for row in top]))
        else:
            top = sorted(balances, key=lambda entry: -abs(entry[1]))[:10]
            self.chart(section, [row[3] for row in top], ("صافي الرصيد", [row[1] for row in top]))
        for late, balance, unknown, name, key, docs in balances:
            self.row(
                section, name, voucher_type=party_type, reference=key, amount=balance, overdue=late,
                auxiliary=unknown, detail="إجمالي الطرف · القيمة الإضافية هي الرصيد غير مؤكد الاستحقاق", is_summary=1,
                late_days=max((row.late_days or 0 for row in docs), default=0) if late else None,
            )
            if cint(self.filters.show_documents):
                for row in sorted(docs, key=lambda entry: (-entry.overdue, entry.posting_date)):
                    if overdue_only and not row.overdue:
                        continue
                    self.row(
                        section, name, detail=row.status, voucher_type=row.voucher_type, reference=row.voucher_no,
                        posting_date=row.posting_date, due_date=row.due, amount=row.outstanding, overdue=row.overdue,
                        late_days=row.late_days, is_detail=1,
                    )

    def performance(self):
        filters = dict(company=self.company, docstatus=1, is_opening="No",
                       posting_date=["between", [self.filters.from_date, self.filters.to_date]])
        if self.filters.customer:
            filters["customer"] = self.filters.customer
        fields = ["name", "customer", "customer_name", "posting_date", "base_net_total", "is_return", "return_against"]
        invoices = frappe.get_list("Sales Invoice", filters=filters, fields=fields, limit_page_length=0)
        collections = self.get_collections()
        by_name = {row.name: row for row in invoices}
        return_sources = {row.return_against for row in invoices if row.return_against}
        related = return_sources | {row.reference for row in collections}
        team = self.get_sales_team(set(by_name), related)
        receipts = defaultdict(list)
        for receipt in collections:
            for rep, share in sales_allocations(team[receipt.reference]):
                if not self.filters.sales_person or self.filters.sales_person == rep:
                    receipts[rep].append((receipt, share))
        profit = {
            row["sales_invoice"]: row["gross_profit"]
            for row in (gross_profit(self.source_filters(group_by="Invoice"))[1] if invoices else [])
            if isinstance(row, dict) and not row.get("indent") and row.get("sales_invoice") in by_name
        }
        reps = defaultdict(list)
        for invoice in invoices:
            shares = team[invoice.name] or team[invoice.return_against]
            for rep, share in sales_allocations(shares):
                if not self.filters.sales_person or self.filters.sales_person == rep:
                    reps[rep].append((invoice, share))
        rankings = []
        for rep in reps.keys() | receipts.keys():
            docs = reps[rep]
            sale = sum(row.base_net_total * share for row, share in docs)
            margin = sum(profit[row.name] * share for row, share in docs if row.name in profit)
            margin = margin if all(row.name in profit for row, _ in docs) else None
            rankings.append((sale, margin, rep, docs))
        rankings.sort(key=lambda row: (-row[0], row[2] or ""))
        self.total("صافي مبيعات الفترة", sum(row[0] for row in rankings))
        self.total("التحصيلات المرتبطة بفواتير البيع", sum(
            row.value * share for entries in receipts.values() for row, share in entries
        ))
        top = rankings[:10]
        self.chart("performance", [row[2] or "غير منسوب" for row in top],
                   ("صافي المبيعات", [row[0] for row in top]))
        for sale, margin, rep, docs in rankings:
            count = len({row.customer for row, _ in docs if not row.is_return})
            name = rep or "غير منسوب"
            self.row(
                "performance", name, voucher_type="Sales Person" if rep else None, reference=rep,
                amount=sale, auxiliary=margin, count=count,
                collected=sum(row.value * share for row, share in receipts[rep]),
                detail="القيمة الإضافية هي مجمل الربح · العدد هو العملاء المشترون", is_summary=1,
            )
            if cint(self.filters.show_documents):
                for row, share in sorted(docs, key=lambda entry: entry[0].posting_date, reverse=True):
                    self.row(
                        "performance", name, detail=f"{row.customer_name} · حصة {share:.1%}",
                        voucher_type="Sales Invoice", reference=row.name, posting_date=row.posting_date,
                        amount=row.base_net_total * share,
                        auxiliary=profit[row.name] * share if row.name in profit else None, is_detail=1,
                    )

                for row, share in receipts[rep]:
                    self.row(
                        "performance", name, detail=f"تحصيل على {row.reference}",
                        voucher_type=row.voucher_type, reference=row.voucher, posting_date=row.posting_date,
                        collected=row.value * share, is_detail=1,
                    )

    def get_sales_team(self, invoice_names, related_names):
        team = defaultdict(list)
        if related_names:
            invoice_names.update(frappe.get_list(
                "Sales Invoice", filters=dict(company=self.company, name=["in", list(related_names)]),
                pluck="name", limit_page_length=0,
            ))
        if invoice_names:
            for row in frappe.get_all(
                "Sales Team", filters=dict(parenttype="Sales Invoice", parent=["in", list(invoice_names)]),
                fields=["parent", "sales_person", "allocated_percentage"],
            ):
                if row.sales_person and flt(row.allocated_percentage) > 0:
                    team[row.parent].append((row.sales_person, flt(row.allocated_percentage)))
        return team

    def get_collections(self):
        invoice, payment, ref, pos, account = (
            frappe.qb.DocType(dt) for dt in (
                "Sales Invoice", "Payment Entry", "Payment Entry Reference", "Sales Invoice Payment", "Account"
            )
        )
        common = (invoice.company == self.company) & (invoice.docstatus == 1) & (invoice.is_opening == "No")
        if self.filters.customer:
            common &= invoice.customer == self.filters.customer
        dates = [self.filters.from_date, self.filters.to_date]
        paid = (
            frappe.qb.from_(payment).join(ref).on(ref.parent == payment.name)
            .join(invoice).on((invoice.name == ref.reference_name) & (ref.reference_doctype == "Sales Invoice"))
            .join(account).on(account.name == payment.paid_to)
            .select(invoice.name.as_("reference"), payment.name.as_("voucher"), payment.posting_date,
                    (ref.allocated_amount * payment.source_exchange_rate).as_("value"))
            .where(common & (payment.company == self.company) & (payment.docstatus == 1)
                   & (payment.payment_type == "Receive") & (payment.party_type == "Customer")
                   & (payment.party == invoice.customer) & account.account_type.isin(("Cash", "Bank"))
                   & (ref.allocated_amount > 0) & payment.posting_date.between(*dates))
        ).run(as_dict=True)
        point_of_sale = (
            frappe.qb.from_(invoice).join(pos).on(pos.parent == invoice.name)
            .join(account).on(account.name == pos.account)
            .select(invoice.name.as_("reference"), invoice.name.as_("voucher"), invoice.posting_date,
                    pos.base_amount.as_("value"))
            .where(common & (invoice.is_pos == 1) & (pos.base_amount != 0)
                   & account.account_type.isin(("Cash", "Bank")) & invoice.posting_date.between(*dates))
        ).run(as_dict=True)
        accessible = self.permitted_collection_invoices(paid + point_of_sale)
        allowed_payments = set(frappe.get_list(
            "Payment Entry", filters=dict(name=["in", list({row.voucher for row in paid})]),
            pluck="name", limit_page_length=0,
        )) if paid else set()
        paid = [row for row in paid if row.voucher in allowed_payments]
        return [
            frappe._dict(row, voucher_type=dt)
            for dt, rows in (("Payment Entry", paid), ("Sales Invoice", point_of_sale))
            for row in rows if row.reference in accessible
        ]

    def permitted_collection_invoices(self, rows):
        if not rows:
            return set()
        return set(frappe.get_list(
            "Sales Invoice", filters=dict(name=["in", list({row.reference for row in rows})]),
            pluck="name", limit_page_length=0,
        ))

    def financial_rows(self, source, start):
        filters = self.source_filters(
            filter_based_on="Date Range", period_start_date=start,
            period_end_date=self.filters.to_date, periodicity="Yearly", accumulated_values=1,
            finance_book=frappe.get_cached_value("Company", self.company, "default_finance_book"),
            include_default_book_entries=1,
        )
        if self._account_metadata is None:
            self._account_metadata = {
                account.name: account for account in frappe.get_list(
                    "Account", filters=dict(company=self.company),
                    fields=["name", "root_type", "account_type", "is_group"], limit_page_length=0,
                )
            }
        result = source(filters)
        return [
            frappe._dict(row, metadata=self._account_metadata[row["account"]])
            for row in result[1] if row.get("account") in self._account_metadata
        ] if result else []

    def profit(self):
        rows = self.financial_rows(profit_and_loss, self.filters.from_date)
        totals = defaultdict(float)
        for row in rows:
            root = row.metadata.root_type
            if row.metadata.is_group:
                continue
            totals[root] += row.total
            self.row(
                "profit", row.account_name, detail="إيراد" if root == "Income" else "مصروف / تكلفة",
                voucher_type="Account", reference=row.account, amount=row.total,
            )
        income, expense = totals["Income"], totals["Expense"]
        self.total("الإيرادات", income)
        self.total("التكلفة والمصروفات", expense)
        self.total("صافي الربح أو الخسارة", income - expense)
        self.chart("profit", ["الإيرادات", "التكلفة والمصروفات", "صافي النتيجة"],
                   ("القيمة", [income, expense, income - expense]))

    def get_position(self):
        if self._position_rows is None:
            self._position_rows = self.financial_rows(balance_sheet, self.filters.to_date)
        return self._position_rows

    def position(self):
        totals = defaultdict(float)
        cash = 0
        labels = {"Asset": "الأصول", "Liability": "الالتزامات", "Equity": "حقوق الملكية"}
        for row in self.get_position():
            root = row.metadata.root_type
            if row.metadata.is_group:
                continue
            totals[root] += row.total
            if row.metadata.account_type in ("Cash", "Bank"):
                cash += row.total
            self.row("position", row.account_name, detail=labels[root],
                     voucher_type="Account", reference=row.account, amount=row.total)
        self.total("إجمالي الأصول الدفتري", totals["Asset"])
        self.total("إجمالي الالتزامات", totals["Liability"])
        self.total("صافي الخزن والبنوك", cash)
        self.total("حقوق الملكية المسجلة", totals["Equity"])
        self.total("الأصول ناقص الالتزامات وحقوق الملكية المسجلة", totals["Asset"] - totals["Liability"] - totals["Equity"])
        self.chart("position", [labels[key] for key in labels], ("القيمة", [totals[key] for key in labels]))

    def assets(self):
        start = frappe.db.get_value(
            "Asset", dict(company=self.company, docstatus=1, purchase_date=["<=", self.filters.to_date]),
            "purchase_date", order_by="purchase_date asc",
        )
        records = asset_register(self.source_filters(
            filter_based_on="Date Range", date_based_on="Purchase Date", include_default_book_assets=1,
            from_date=start,
        )) if start else []
        book = sum(row["asset_value"] for row in records)
        ledger = sum(row.total for row in self.get_position()
                     if not row.metadata.is_group
                     and row.metadata.account_type in ("Fixed Asset", "Accumulated Depreciation"))
        self.total("صافي الأصول الثابتة · الدفاتر", ledger)
        self.total("صافي الأصول الثابتة · السجل", book)
        self.total("فرق مطابقة الأصول الثابتة", ledger - book)
        groups = defaultdict(float)
        for row in records:
            groups[row["asset_category"] or "دون تصنيف"] += row["asset_value"]
            detail = " · ".join(filter(None, [row["asset_category"], row["location"], frappe._(row["status"])]))
            self.row(
                "assets", row["asset_name"], detail=detail, voucher_type="Asset", reference=row["asset_id"],
                posting_date=row["purchase_date"], amount=row["asset_value"], auxiliary=row["net_purchase_amount"],
                depreciation=flt(row["opening_accumulated_depreciation"]) + flt(row["depreciated_amount"]),
            )
        top = sorted(groups.items(), key=lambda entry: -entry[1])[:10]
        self.chart("assets", [label for label, _ in top], ("صافي القيمة الدفترية", [value for _, value in top]))

    def stock(self):
        data = stock_balance(self.source_filters(
            warehouse=self.filters.warehouse, from_date=add_days(self.filters.to_date, -1)
        ))[1]
        groups = defaultdict(float)
        for row in data:
            if not row.bal_qty and not row.bal_val:
                continue
            groups[row.warehouse] += row.bal_val
            self.row(
                "stock", row.item_name or row.item_code, voucher_type="Item", reference=row.item_code,
                detail=f"{row.warehouse} · {row.stock_uom}", amount=row.bal_val, quantity=row.bal_qty,
            )
        value = sum(groups.values())
        self.total("قيمة المخزون", value)
        if not self.filters.warehouse:
            ledger = sum(row.total for row in self.get_position()
                         if not row.metadata.is_group and row.metadata.account_type == "Stock")
            self.total("فرق مقارنة المخزون بحساباته", ledger - value)
        top = sorted(groups.items(), key=lambda entry: -entry[1])[:10]
        self.chart("stock", [label for label, _ in top], ("قيمة المخزون", [value for _, value in top]))


def sales_allocations(shares):
    total = sum(percent for _, percent in shares)
    if not total:
        return [(None, 1)]
    divisor = max(total, 100)
    result = [(rep, percent / divisor) for rep, percent in shares]
    if total < 100:
        result.append((None, (100 - total) / 100))
    return result


def opening_vouchers(rows):
    result = set()
    for dt in ("Sales Invoice", "Purchase Invoice"):
        names = {row.voucher_no for row in rows if row.voucher_type == dt and row.voucher_no}
        if names:
            result.update((dt, name) for name in frappe.get_all(
                dt, filters=dict(name=["in", list(names)], is_opening="Yes"), pluck="name"
            ))
    return result


def get_columns():
    fields = [
        ("section", "القسم", "Data", 170),
        ("label", "البيان", "Data", 245),
        ("amount", "القيمة", "Currency", 135, "currency"),
        ("overdue", "المتأخر", "Currency", 130, "currency"),
        ("detail", "التفاصيل", "Data", 290),
        ("reference", "المرجع", "Dynamic Link", 175, "voucher_type"),
        ("voucher_type", "نوع المستند", "Link", 135, "DocType"),
        ("posting_date", "التاريخ", "Date", 105),
        ("due_date", "تاريخ الاستحقاق", "Date", 110),
        ("late_days", "أيام التأخير", "Int", 100),
        ("auxiliary", "قيمة إضافية", "Currency", 130, "currency"),
        ("depreciation", "الإهلاك المتراكم", "Currency", 135, "currency"),
        ("collected", "التحصيل المرتبط", "Currency", 135, "currency"),
        ("quantity", "الكمية", "Float", 100),
        ("count", "عدد العملاء", "Int", 100),
    ]
    return [
        dict(fieldname=name, label=label, fieldtype=kind, width=width, options=extra[0] if extra else None)
        for name, label, kind, width, *extra in fields
    ]
