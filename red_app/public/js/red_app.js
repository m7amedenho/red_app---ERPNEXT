// Patch get_indicator for Form view and main dots
if (frappe && frappe.get_indicator) {
	frappe.get_indicator = (function (original_get_indicator) {
		return function (doc, doctype, show_workflow_state) {
			let indicator = original_get_indicator.apply(this, arguments);
			
			if (doctype === "Sales Invoice" && doc.status) {
				const wf_roles = ["WF - Sales Rep", "WF - Region Manager", "WF - Accounts Manager", "WF - General Manager"];
				const has_wf_roles = frappe.user_roles ? frappe.user_roles.some(r => wf_roles.includes(r)) : false;
				const is_gm = frappe.user_roles ? frappe.user_roles.includes("WF - General Manager") : false;

				if (doc.workflow_state) {
                    let doc_copy = Object.assign({}, doc);
                    delete doc_copy.workflow_state;
                    
					if (!has_wf_roles) {
						indicator = original_get_indicator(doc_copy, doctype, show_workflow_state);
					} else if (is_gm) {
						if (indicator && indicator[0]) {
							let normal_indicator = original_get_indicator(doc_copy, doctype, show_workflow_state);
							
							let wf_text = indicator[0];
							let normal_text = normal_indicator ? normal_indicator[0] : __(doc.status);
							
							if (wf_text !== normal_text) {
								indicator[0] = normal_text + " - " + wf_text;
							}
						}
					}
				}
			}
			
			return indicator;
		};
	})(frappe.get_indicator);
}

