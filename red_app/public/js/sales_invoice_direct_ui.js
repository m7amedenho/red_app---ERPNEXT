// Office-created invoices use ERPNext's ordinary save/submit actions.
// Invoices created by field staff keep their approval workflow, even when an
// office user opens them to approve them.
function red_is_direct_office_invoice(frm) {
    const owner = (frm.doc.owner || frappe.session.user || "").toLowerCase();
    return owner.includes("office");
}

function red_apply_sales_invoice_company_filters(frm) {
    frm.set_query("customer", function () {
        return {
            query: "red_app.invoice_company_filters.customer_query",
            filters: { company: frm.doc.company || "" },
        };
    });

    frm.set_query("item_code", "items", function () {
        return {
            query: "red_app.invoice_company_filters.sales_item_query",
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

frappe.ui.form.on("Sales Invoice", {
    setup(frm) {
        red_apply_sales_invoice_company_filters(frm);
    },
    company(frm) {
        red_apply_sales_invoice_company_filters(frm);
    },
    refresh(frm) {
        const states = frm.states;
        if (states && !states._red_direct_ui_patched) {
            states._red_direct_ui_patched = true;
            const original_default = states.set_default_state;
            const original_actions = states.show_actions;
            states.set_default_state = function (...args) {
                if (red_is_direct_office_invoice(frm)) return;
                return original_default.apply(this, args);
            };
            states.show_actions = function (...args) {
                if (red_is_direct_office_invoice(frm)) return;
                return original_actions.apply(this, args);
            };
        }

        const direct = red_is_direct_office_invoice(frm);
        frm.toggle_display("workflow_state", !direct);
        if (!direct || !frm.toolbar) return;

        // Frappe caches this flag per form. Set it for the current document so
        // a draft office invoice gets the standard Submit action.
        frm.toolbar._has_workflow = false;
        frm.page.clear_actions_menu();
        if (frm.is_new() && frm.doc.workflow_state) {
            frm.doc.workflow_state = null;
            frm.refresh_field("workflow_state");
        }
        frm.toolbar.set_primary_action(false);
    },
});
