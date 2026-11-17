frappe.listview_settings["Sales Invoice"] = frappe.listview_settings["Sales Invoice"] || {};
const erpnext_get_indicator = frappe.listview_settings["Sales Invoice"].get_indicator;

frappe.listview_settings["Sales Invoice"].get_indicator = function(doc) {
    const wf_roles = ["WF - Sales Rep", "WF - Region Manager", "WF - Accounts Manager", "WF - General Manager"];
    const has_wf_roles = frappe.user_roles ? frappe.user_roles.some(r => wf_roles.includes(r)) : false;
    const is_gm = frappe.user_roles ? frappe.user_roles.includes("WF - General Manager") : false;

    // Get the standard payment status from ERPNext
    let standard_indicator = null;
    if (erpnext_get_indicator) {
        standard_indicator = erpnext_get_indicator(doc);
    }
    
    if (!standard_indicator) {
        standard_indicator = [__(doc.status || ""), "gray", "status,=," + doc.status];
    }
    
    // If they are not in the workflow roles, return standard payment status
    if (!has_wf_roles) {
        return standard_indicator;
    }

    // If they are in the workflow roles, workflow state is important
    if (doc.workflow_state) {
        let wf_color = frappe.utils.guess_style(doc.workflow_state, "Workflow State", "Sales Invoice");
        
        if (is_gm) {
            // GM sees both
            let combined_text = __(standard_indicator[0]);
            if (__(standard_indicator[0]) !== __(doc.workflow_state)) {
                combined_text = __(standard_indicator[0]) + " - " + __(doc.workflow_state);
            }
            return [combined_text, wf_color, "workflow_state,=," + doc.workflow_state];
        } else {
            // Other workflow roles see ONLY workflow state
            return [__(doc.workflow_state), wf_color, "workflow_state,=," + doc.workflow_state];
        }
    }
    
    // Fallback
    return standard_indicator;
};

// Remove the standalone workflow_state column for non-workflow users
const original_onload = frappe.listview_settings["Sales Invoice"].onload;
frappe.listview_settings["Sales Invoice"].onload = function(listview) {
    if (original_onload) original_onload.apply(this, arguments);
    
    const wf_roles = ["WF - Sales Rep", "WF - Region Manager", "WF - Accounts Manager", "WF - General Manager"];
    const has_wf_roles = frappe.user_roles ? frappe.user_roles.some(r => wf_roles.includes(r)) : false;
    
    if (!has_wf_roles) {
        // Frappe v16 stores the fieldname under column.df, and rebuilds the
        // columns whenever the user changes the list layout.
        const without_workflow = () => {
            listview.columns = listview.columns.filter(
                col => col.df?.fieldname !== "workflow_state"
            );
        };
        without_workflow();
        const original_setup_columns = listview.setup_columns.bind(listview);
        listview.setup_columns = async function (...args) {
            await original_setup_columns(...args);
            without_workflow();
        };
    }
};
