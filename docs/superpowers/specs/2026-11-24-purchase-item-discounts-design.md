# Purchase Item Discounts Design

## Intent

Add an optional, auditable supplier discount per Purchase Invoice Item while
leaving ERPNext 16 responsible for tax totals, stock valuation, Stock Ledger
Entries, and General Ledger Entries. Users enter either a fixed discount on the
whole row or a percentage. The original unit price remains visible and the
standard ERPNext row rate becomes the effective discounted unit cost.

## Constraints and anti-goals

- All product code lives in `red_app`; ERPNext and Frappe core stay unchanged.
- No custom SLE or GLE is created.
- The same discount must never reduce stock cost and also post as income.
- Existing Purchase Invoices and rows without the new discount remain unchanged.
- The feature is enabled independently per Company.
- ERPNext's configured tax templates, FIFO/Moving Average, perpetual inventory,
  currencies, returns, cancellation, and amendment paths remain authoritative.

## Core behavior found in ERPNext 16.60

`taxes_and_totals.calculate_item_rate` already converts the standard per-unit
`discount_amount`/`discount_percentage` into `rate`. It then makes `net_rate`
and `net_amount` from that rate. `buying_controller.update_valuation_rate` uses
`base_net_amount` to calculate the incoming valuation rate. Purchase Invoice
GL posting uses the submitted invoice grand total for the supplier and the
standard Stock Ledger value difference for inventory when Update Stock and
perpetual inventory are enabled.

ERPNext's `enable_discount_accounting` path is called by Sales Invoice only and
its item-level implementation uses customer/income accounts. It is therefore
not a safe Purchase Invoice integration point.

## Approaches considered

1. **Adapt to the standard row discount pipeline (selected).** Store the
   original unit rate and the requested row-total discount in custom fields,
   then set ERPNext's standard `price_list_rate`, `discount_amount` or
   `discount_percentage`, and `rate` consistently before totals run. Taxes,
   valuation and GL continue through core.
2. Override the Purchase Invoice controller or taxes-and-totals class. This
   would give direct control but is update-fragile and violates the goal of
   using the original mechanisms.
3. Convert every row discount into invoice-level Additional Discount. This
   cannot preserve independent row semantics or a reliable supplier/item audit
   trail and is rejected.

## Data model

### Company

- `custom_enable_item_purchase_discount` (Check)

No discount-income account is added. Posting an additional credit after stock
has already been valued at the net cost would double the benefit. Reporting is
provided by a non-posting register instead.

### Purchase Invoice Item

- `custom_item_discount_type`: Select (`Fixed Amount`, `Percentage`)
- `custom_item_discount_value`: Currency entered by the user
- `custom_original_unit_rate`: Currency, original supplier unit price
- `custom_item_gross_amount`: Currency, read-only
- `custom_item_discount_amount`: Currency, read-only total row discount
- `custom_item_discount_percentage`: Percent, read-only normalized percentage
- `custom_item_net_amount`: Currency, read-only
- `custom_effective_unit_cost`: Currency, read-only

The original rate on the first discounted calculation is the row `rate`
supplied by the user, Purchase Order, Purchase Receipt, or pricing logic. The
client updates `custom_original_unit_rate` when the user intentionally edits the
rate; programmatic recalculation is guarded to prevent the net rate becoming a
new original rate.

Fixed discounts are converted to ERPNext's standard per-unit
`discount_amount`. Percentage discounts use the standard
`discount_percentage`. In both cases the standard `rate`, `amount`, `net_rate`
and `net_amount` remain the accounting and valuation source of truth.

## Validation and precision

- Discount value cannot be negative.
- Fixed discount cannot exceed absolute gross row value.
- Percentage must be between 0 and 100.
- A non-zero discount with zero quantity is rejected.
- Calculations use document/field currency precision and preserve positive unit
  rates for return rows. Return register values are signed for aggregation.
- When the Company setting is disabled, the hook does not alter standard fields.

## Purchase Discount Register

A standard, non-submittable DocType stores one immutable audit row per submitted
Purchase Invoice Item with a discount. `purchase_invoice_item` is unique, so a
retry cannot duplicate the record. Cancellation marks the row Cancelled;
amendment creates new rows and links them to the matching original register row
where possible. It never posts accounting or stock entries.

Fields cover company, supplier, invoice and item links, warehouse/date/currency,
quantity, original amount/rate, discount type/value/percentage/amount, net
amount, effective unit cost, status, return flag, and amended-from register.

## Report

`Purchase Discounts Report` reads only register rows whose source Purchase
Invoice remains submitted. It supports Company, Supplier, Item, Item Group,
Warehouse, dates, Currency, and grouping by Detail/Supplier/Item. Currency is
always retained in grouped output so unlike currencies are never summed
together. Native report export provides Excel output and invoice links provide
drill-down.

## Client behavior

The Purchase Invoice script shows/hides the custom fields using the Company
setting and recalculates the row immediately when quantity, original rate,
discount type, or value changes. It mirrors server calculations for feedback;
the server hook is authoritative.

## Lifecycle

- `before_validate`: calculate and apply standard discount fields before core
  Purchase Invoice totals/taxes/valuation validation.
- `on_submit`: create register rows idempotently.
- `on_cancel`: mark related register rows Cancelled.
- Returns use a positive per-unit rate with negative quantity and a signed
  register discount, matching ERPNext's native return accounting.

## Testing strategy

Pure calculation tests cover fixed/percentage discounts, decimal quantities,
zero quantity, bounds, currency precision and returns. Document-hook tests cover
feature gating and standard-field adaptation. Register tests cover idempotency,
cancellation and signed returns. ERPNext integration tests assert numerical
invoice totals, SLE incoming valuation and GL/SLE agreement on an isolated test
site; no tests submit documents on a production site.

