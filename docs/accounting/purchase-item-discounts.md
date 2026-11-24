# Purchase item discounts

## Accounting policy

The feature treats a supplier's item-level trade discount as a reduction of
acquisition cost. ERPNext receives the net row rate through its standard
Purchase Invoice fields, so its normal tax, General Ledger and Stock Ledger
code remains authoritative. The app does not create manual GL or Stock Ledger
entries and does not credit a separate income account for the same discount.

For 10 units at 700 with a fixed total discount of 2,000, the row posts at a
net unit cost of 500 and a total of 5,000. With Update Stock, the inventory and
supplier entries are both 5,000 before taxes and other valuation additions.

## Setup and use

Enable **Enable Item Purchase Discounts** on each Company that should use the
feature. On a Purchase Invoice item, choose **Fixed Amount** or **Percentage**
and enter the value. The original rate, gross amount, calculated discount, net
amount and effective unit cost are then read-only audit values.

Rows that do not use the custom fields are left untouched. Existing invoices,
Pricing Rules and the native per-unit discount fields continue to use ERPNext's
standard behavior.

## Audit and reporting

Submitting an invoice creates one immutable **Purchase Discount Register** row
for each discounted invoice item. A retry cannot duplicate a source item.
Cancellation marks the register row Cancelled, while an amendment links its
new row to the original register.

**Purchase Discounts Report** includes submitted invoices only and filters by
Company, Supplier, Item, Item Group, Warehouse, dates and currency. Supplier
and item summaries group by currency; unlike currencies are never combined.

## Returns, taxes and valuation

Returns retain a positive effective unit rate with signed quantities and signed
register totals. ERPNext remains responsible for FIFO/Moving Average valuation,
tax templates, landed costs, perpetual inventory, return valuation and GL/SLE
reconciliation. The adapter changes only the standard row rate before ERPNext
performs those calculations.

The correct tax treatment still depends on the configured tax templates and
local tax policy. This feature supplies the net commercial row amount as the
standard tax base; it does not override ERPNext tax rules.

## Operational verification

The production-safe verifier creates and submits a discounted Update Stock
invoice inside a database transaction, checks the invoice total, supplier GL,
Stock Ledger value and audit register, cancels it, and always rolls back. It is
kept in `red_app/tests/test_purchase_item_discount_integration.py`.
