frappe.listview_settings["Customer"] = frappe.listview_settings["Customer"] || {};

const customerListSettings = frappe.listview_settings["Customer"];
customerListSettings.add_fields = Array.from(
	new Set([...(customerListSettings.add_fields || []), "disabled"])
);

customerListSettings.get_indicator = function (doc) {
	const disabled = Number(doc.disabled) === 1;
	return [
		disabled ? "معطل" : "ممكن",
		disabled ? "red" : "green",
		`disabled,=,${disabled ? 1 : 0}`,
	];
};

const customerListOriginalOnload = customerListSettings.onload;
customerListSettings.onload = function (listview) {
	if (customerListOriginalOnload) {
		customerListOriginalOnload.apply(this, arguments);
	}

	listview.columns = listview.columns.filter(
		(column) => column.fieldname !== "workflow_state"
	);
};
