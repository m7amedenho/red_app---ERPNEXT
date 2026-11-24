function red_apply_purchase_invoice_company_filters(frm) {
    frm.set_query("supplier", function () {
        return {
            query: "red_app.invoice_company_filters.supplier_query",
            filters: { company: frm.doc.company || "" },
        };
    });

    frm.set_query("item_code", "items", function () {
        return {
            query: "red_app.invoice_company_filters.purchase_item_query",
            filters: { company: frm.doc.company || "" },
        };
    });

    frm.set_query("warehouse", "items", function () {
        return { filters: { company: frm.doc.company || "", is_group: 0 } };
    });

    frm.set_query("set_warehouse", function () {
        return { filters: { company: frm.doc.company || "", is_group: 0 } };
    });
}

const red_purchase_discount_fields = [
    "custom_item_discount_type",
    "custom_item_discount_value",
    "custom_original_unit_rate",
    "custom_item_gross_amount",
    "custom_item_discount_amount",
    "custom_item_discount_percentage",
    "custom_item_net_amount",
    "custom_effective_unit_cost",
];

async function red_refresh_purchase_discount_feature(frm) {
    let enabled = false;
    if (frm.doc.company) {
        const response = await frappe.db.get_value(
            "Company",
            frm.doc.company,
            "custom_enable_item_purchase_discount",
        );
        enabled = Boolean(response?.message?.custom_enable_item_purchase_discount);
    }
    frm._red_item_purchase_discount_enabled = enabled;
    red_purchase_discount_fields.forEach((fieldname) => {
        frm.fields_dict.items.grid.set_column_disp(fieldname, enabled);
    });
    frm.refresh_field("items");
}

function red_round(value, precision) {
    return flt(value, precision == null ? 2 : precision);
}

async function red_calculate_purchase_item_discount(frm, cdt, cdn, rate_was_edited = false) {
    if (!frm._red_item_purchase_discount_enabled) return;
    const row = locals[cdt][cdn];
    if (row.__red_discount_recalculating) return;

    const type = row.custom_item_discount_type;
    const input = flt(row.custom_item_discount_value);
    const previously_used = flt(row.custom_original_unit_rate) > 0;
    if (!type && !input && !previously_used) return;

    const qty = Math.abs(flt(row.qty));
    let original_rate = flt(row.custom_original_unit_rate) || flt(row.rate);
    const current_expected = flt(row.custom_effective_unit_cost);
    if (rate_was_edited && Math.abs(flt(row.rate) - current_expected) > 0.000001) {
        original_rate = flt(row.rate);
    }

    if (input < 0 || (type === "Percentage" && input > 100)) {
        frappe.msgprint(__("Discount must be between 0 and the allowed row value."));
        return;
    }
    const gross = red_round(qty * original_rate, precision("custom_item_gross_amount", row));
    let discount = 0;
    if (type === "Fixed Amount") discount = red_round(input, precision("custom_item_discount_amount", row));
    if (type === "Percentage") discount = red_round(gross * input / 100, precision("custom_item_discount_amount", row));
    if (discount > gross || (!qty && discount)) {
        frappe.msgprint(__("Item discount cannot exceed the row gross amount."));
        return;
    }
    const net = red_round(gross - discount, precision("custom_item_net_amount", row));
    const effective = qty ? red_round(net / qty, precision("rate", row)) : original_rate;
    const percentage = gross ? red_round(discount / gross * 100, 2) : 0;
    const unit_discount = red_round(original_rate - effective, precision("discount_amount", row));

    row.__red_discount_recalculating = true;
    try {
        await Promise.all([
            frappe.model.set_value(cdt, cdn, "custom_original_unit_rate", original_rate),
            frappe.model.set_value(cdt, cdn, "custom_item_gross_amount", gross),
            frappe.model.set_value(cdt, cdn, "custom_item_discount_amount", discount),
            frappe.model.set_value(cdt, cdn, "custom_item_discount_percentage", percentage),
            frappe.model.set_value(cdt, cdn, "custom_item_net_amount", net),
            frappe.model.set_value(cdt, cdn, "custom_effective_unit_cost", effective),
            frappe.model.set_value(cdt, cdn, "price_list_rate", original_rate),
            frappe.model.set_value(cdt, cdn, "discount_amount", unit_discount),
            frappe.model.set_value(cdt, cdn, "discount_percentage", type === "Percentage" ? percentage : 0),
            frappe.model.set_value(cdt, cdn, "rate", effective),
        ]);
        frm.cscript.calculate_taxes_and_totals();
    } finally {
        row.__red_discount_recalculating = false;
    }
}

frappe.ui.form.on("Purchase Invoice", {
    setup(frm) {
        red_apply_purchase_invoice_company_filters(frm);
    },
    refresh(frm) {
        red_refresh_purchase_discount_feature(frm);
    },
    company(frm) {
        red_apply_purchase_invoice_company_filters(frm);
        red_refresh_purchase_discount_feature(frm);
    },
});

frappe.ui.form.on("Purchase Invoice Item", {
    qty: red_calculate_purchase_item_discount,
    custom_item_discount_type: red_calculate_purchase_item_discount,
    custom_item_discount_value: red_calculate_purchase_item_discount,
    rate(frm, cdt, cdn) {
        red_calculate_purchase_item_discount(frm, cdt, cdn, true);
    },
});
