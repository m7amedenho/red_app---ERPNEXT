// Copyright (c) 2026, Red Technology and contributors
// For license information, please see license.txt

frappe.ui.form.on("Treasury", {
	refresh(frm) {
		if (frm.is_new()) return;

		frm.trigger("add_toolbar_buttons");
	},

	add_toolbar_buttons(frm) {
		if (!frm.has_perm("write")) return;

		if (frm.doc.is_group) {
			frm.add_custom_button(
				__("Convert to Ledger"),
				() => {
					frappe.confirm(
						__("This will create a linked Account for this treasury. Continue?"),
						() => {
							frappe.call({
								doc: frm.doc,
								method: "convert_to_ledger",
								freeze: true,
								callback: () => frm.refresh(),
							});
						}
					);
				},
				__("Actions")
			);
		} else {
			frm.add_custom_button(
				__("Convert to Group"),
				() => {
					frappe.call({
						doc: frm.doc,
						method: "convert_to_group",
						freeze: true,
						callback: () => frm.refresh(),
					});
				},
				__("Actions")
			);

			if (frm.doc.account) {
				frm.add_custom_button(
					__("New Payment Entry"),
					() => {
						// prefilled on both sides: paid_to matters for a Receive entry,
						// paid_from matters for a Pay entry - Payment Entry only uses
						// whichever side is relevant to the chosen payment type
						frappe.new_doc("Payment Entry", {
							company: frm.doc.company,
							paid_to: frm.doc.account,
							paid_from: frm.doc.account,
						});
					},
					__("Create")
				);

				frm.add_custom_button(
					__("Payments In"),
					() => {
						frappe.set_route("List", "Payment Entry", {
							paid_to: frm.doc.account,
						});
					},
					__("View")
				);

				frm.add_custom_button(
					__("Payments Out"),
					() => {
						frappe.set_route("List", "Payment Entry", {
							paid_from: frm.doc.account,
						});
					},
					__("View")
				);
			}
		}

		if (cint(frm.doc.is_active)) {
			frm.add_custom_button(
				__("Deactivate"),
				() => {
					frappe.confirm(
						__("This treasury will no longer be usable for new transactions. Continue?"),
						() => {
							frappe.call({
								doc: frm.doc,
								method: "deactivate",
								freeze: true,
								callback: () => frm.refresh(),
							});
						}
					);
				},
				__("Actions")
			);
		}
	},
});
