# Purchase Item Discounts — ERPNext 16 Phase-One Analysis

## Environment inspected

- Frappe `16.60.2` (`2df0425571`)
- ERPNext `16.60.0` (`886ab6ae18`)
- HRMS `16.60.0`
- red_app `0.0.1` (`4e51f92`), clean server worktree at inspection time

No ERPNext/Frappe core file was changed.

## Existing ERPNext calculation path

`erpnext/controllers/taxes_and_totals.py::calculate_item_rate` already treats
`Purchase Invoice Item.discount_amount` as a **per-unit** discount from
`rate_with_margin`, then sets `rate`. `calculate_item_values` makes
`net_rate = rate`, `amount = rate * billed_qty`, and `net_amount = amount`
before tax/additional-discount processing.

The requested value is different: it is one fixed discount for the whole row.
The safest integration is therefore to calculate the effective per-unit rate
from the requested row-total discount and feed that result into ERPNext's
standard `rate`/`net_rate` pipeline. Do not create SLE or GLE rows manually.

## Stock valuation path

`erpnext/controllers/buying_controller.py::update_valuation_rate` calculates
valuation from `item.base_net_amount`, valuation taxes, landed cost, and stock
quantity. `update_stock_ledger` passes the resulting `item.valuation_rate` as
the inward Stock Ledger `incoming_rate`. Consequently, when the row's standard
net amount is 5,000, a quantity of 10 is valued at 500 per stock unit before
valuation taxes/landed costs, subject to UOM conversion.

FIFO and Moving Average remain handled by ERPNext's standard stock ledger
posting. No custom valuation algorithm is required.

## General Ledger path

`PurchaseInvoice.make_gl_entries` calls `get_gl_entries`, which creates the
supplier line from invoice `grand_total` and item/inventory lines through
`make_item_gl_entries`. For perpetual inventory with `Update Stock`, the
warehouse amount is reconciled to the Stock Ledger's
`stock_value_difference`; supplier liability remains the correct net invoice
total.

Therefore the expected 5,000 inventory / 5,000 supplier result is achieved by
making 5,000 the standard net item amount before ERPNext calculates taxes,
stock valuation, and GL. A second “purchase discount income” GLE would double
count the benefit and must not be created.

## Taxes

`taxes_and_totals.py::get_current_tax_and_net_amount` uses `item.net_amount` as
the normal item tax base. Feeding the discounted net rate into the standard
row calculation makes tax-on-net work without changing the tax engine, while
preserving item-specific templates and mixed taxes. Tax-inclusive pricing,
Actual charges, and regional compliance still require dedicated automated
tests before implementation.

## Returns, cancellation, and amendment

- Cancellation is already reversed by ERPNext's standard GL/SLE cancellation.
- Purchase returns use ERPNext's return-against and stock return-rate paths.
- A discount register should store signed values for submitted returns and
  mark/cancel source records idempotently; it must not post accounting entries.
- Amendment links should follow `amended_from` and preserve a reference to the
  original register row for audit.

## Existing red_app integration points

- `red_app/hooks.py` already defines fixtures, Purchase Invoice JavaScript, and
  Purchase Invoice validation hooks.
- Custom fields are exported in `red_app/fixtures/custom_field.json`.
- Standard DocTypes and Script Reports live under
  `red_app/red_app/doctype` and `red_app/red_app/report`.
- The app currently validates Purchase Invoice paper numbers in
  `red_app.document_controls`; the discount feature should use a separate,
  focused module and append hooks rather than expanding that validator.

## Phase-one conclusion

The requirement is achievable without a core override and without manual
Stock Ledger or General Ledger entries:

1. Optional company setting enables the feature.
2. Custom row fields retain original gross, fixed total discount, calculated
   percentage, net amount, and effective unit cost.
3. Server validation calculates and writes ERPNext's standard row `rate` from
   `(original gross - total discount) / qty`, then ERPNext performs its normal
   totals/tax/valuation/GL calculations.
4. A client script mirrors the calculation for immediate display only; server
   logic remains authoritative.
5. `Purchase Discount Register` and its report are audit/reporting records only,
   with no accounting posting.

## Points to settle before phase two

- Define “original rate” when a Pricing Rule, Purchase Order, or Purchase
  Receipt already supplies a discounted rate.
- Decide whether the feature is allowed when a Purchase Invoice references an
  already-submitted Purchase Receipt whose valuation was posted at a different
  rate. ERPNext can post a purchase-invoice price variance; this is not the
  same flow as Update Stock directly on the invoice.
- Confirm Egyptian VAT treatment for each commercial/cash discount scenario;
  implementation can preserve ERPNext configuration, but policy determines
  which rate users enter as the taxable base.
- Confirm whether discount reporting uses transaction currency, company
  currency, or exposes both. The requested currency filter alone is
  insufficient for cross-currency totals.
