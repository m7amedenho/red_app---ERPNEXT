import frappe


def execute():
    """Allow fractional quantities on units used exclusively by pesticide items."""
    group_pattern = "قطاع المبيدات%"
    units = frappe.db.sql(
        """
        select uom.name
          from `tabUOM` uom
          join `tabItem` item
            on uom.name in (item.stock_uom, item.sales_uom, item.purchase_uom)
            or exists (
                select 1
                  from `tabUOM Conversion Detail` conversion
                 where conversion.parenttype = 'Item'
                   and conversion.parent = item.name
                   and conversion.uom = uom.name
            )
         where uom.must_be_whole_number = 1
         group by uom.name
        having sum(item.item_group like %(group_pattern)s) > 0
           and sum(item.item_group not like %(group_pattern)s) = 0
        """,
        {"group_pattern": group_pattern},
        pluck=True,
    )

    for name in units:
        uom = frappe.get_doc("UOM", name)
        uom.must_be_whole_number = 0
        uom.save(ignore_permissions=True)
