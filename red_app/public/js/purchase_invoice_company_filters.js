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

frappe.ui.form.on("Purchase Invoice", {
    setup(frm) {
        red_apply_purchase_invoice_company_filters(frm);
    },
    company(frm) {
        red_apply_purchase_invoice_company_filters(frm);
    },
});
