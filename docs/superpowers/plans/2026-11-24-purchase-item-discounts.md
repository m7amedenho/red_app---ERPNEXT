# Purchase Item Discounts Implementation Plan

**Spec:** `docs/superpowers/specs/2026-11-24-purchase-item-discounts-design.md`

**Goal:** Add optional per-row supplier discounts to Purchase Invoice using
ERPNext's standard rate/tax/valuation/GL pipeline, plus an audit register and
report, without core changes or duplicate accounting.

## Global constraints

- Never create SLE/GLE manually.
- Never post a separate discount-income entry for the same inventory discount.
- Rows without the feature are byte-for-byte behavior-compatible with core.
- Write failing tests before each production change.

## File map

- `red_app/purchase_item_discounts.py`: pure calculation, document hooks,
  register lifecycle, installer.
- `red_app/public/js/purchase_invoice_company_filters.js`: existing Purchase
  Invoice UI plus discount UI behavior.
- `red_app/red_app/doctype/purchase_discount_register/*`: immutable audit model.
- `red_app/red_app/report/purchase_discounts_report/*`: detail/grouped report.
- `red_app/hooks.py`, `red_app/setup.py`: hook and migration wiring.
- `red_app/fixtures/custom_field.json`: exported Company/row customizations.
- `red_app/tests/test_purchase_item_discounts.py`: calculation and hook tests.
- `red_app/red_app/doctype/purchase_discount_register/test_purchase_discount_register.py`:
  lifecycle tests.
- `red_app/red_app/report/purchase_discounts_report/test_purchase_discounts_report.py`:
  report tests.
- `docs/accounting/purchase-item-discounts.md`: administrator/accounting guide.

## Task 1: Calculation engine and standard-field adapter

1. Add failing tests for fixed total discount, percentage discount, decimal
   quantity, invalid bounds, zero quantity, precision, and return quantity.
2. Run the focused test module and confirm failures are missing API behavior.
3. Implement `calculate_discount_values` as a pure function and
   `apply_purchase_item_discounts(doc)` as the `before_validate` adapter.
4. Confirm custom-free/disabled rows are not mutated.
5. Run focused tests green and commit.

## Task 2: Fields, Company gate and client UI

1. Add tests that assert installer field definitions and Company gating.
2. Add custom fields through an idempotent installer and export-compatible
   fixtures; include Company and Purchase Invoice Item in fixture filters.
3. Extend the existing Purchase Invoice JS with guarded live recalculation,
   visibility control, and original-rate preservation.
4. Wire `before_validate` and migration setup.
5. Run Python tests plus JS syntax check and commit.

## Task 3: Purchase Discount Register lifecycle

1. Add failing tests for unique source row, idempotent submit, signed return,
   cancellation and amendment link behavior.
2. Create the DocType and permissions.
3. Implement `sync_discount_registers` and `cancel_discount_registers` hooks.
4. Run lifecycle tests green and commit.

## Task 4: Purchase Discounts Report

1. Add failing tests for filters, submitted-only data, currency-safe grouping,
   supplier totals and item totals.
2. Create Script Report JSON, JS filters and Python query/columns/summary.
3. Run report tests green and commit.

## Task 5: ERPNext accounting and stock integration

1. On an isolated test site, add integration tests for fixed/percentage rows,
   multiple rows, taxes, foreign currency, stock/non-stock, Update Stock,
   perpetual inventory, FIFO/Moving Average, cancel, amend, partial/full return,
   and duplicate-submit protection.
2. Assert numeric gross, discount, net, tax, supplier GL, SLE incoming rate,
   stock value difference and GL/SLE agreement.
3. Fix only adapter behavior; do not override core or manually post ledgers.
4. Run the full focused integration suite green and commit.

## Task 6: Documentation, fixtures and deployment verification

1. Document setup, usage, accounting treatment, report behavior and limits.
2. Run Python compile/lint, focused tests, app tests and fixture validation.
3. Run migration on the isolated site and verify fields/report/DocType.
4. Review the complete diff for core modifications or manual ledger posting.
5. Commit the final documentation and migration artifacts.

## Review focus

- Recalculation must not progressively discount an already-discounted rate.
- Pricing Rule/PO/PR supplied rates remain the original baseline.
- Returns keep positive rates and negative quantities.
- Tax base and inventory valuation use standard net fields.
- Register retries cannot duplicate rows and cancellation cannot erase audit.
- Currency grouping never adds unlike currencies.
- No path creates custom GLE or SLE records.

