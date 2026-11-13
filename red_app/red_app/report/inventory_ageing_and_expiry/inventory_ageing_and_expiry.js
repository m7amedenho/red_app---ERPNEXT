frappe.query_reports["Inventory Ageing and Expiry"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			reqd: 1,
		},
		{
			fieldname: "as_on_date",
			label: __("As On Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
		{
			fieldname: "warehouse",
			label: __("Warehouse"),
			fieldtype: "Link",
			options: "Warehouse",
			get_query: () => ({filters: {company: frappe.query_report.get_filter_value("company")}}),
		},
		{
			fieldname: "warehouse_type",
			label: __("Warehouse Type"),
			fieldtype: "Link",
			options: "Warehouse Type",
		},
		{
			fieldname: "item_group",
			label: __("Item Group"),
			fieldtype: "Link",
			options: "Item Group",
		},
		{
			fieldname: "item_code",
			label: __("Item"),
			fieldtype: "Link",
			options: "Item",
			get_query: () => ({filters: {is_stock_item: 1}}),
		},
		{
			fieldname: "batch_no",
			label: __("Batch"),
			fieldtype: "Link",
			options: "Batch",
		},
		{
			fieldname: "expiry_status",
			label: "\u062d\u0627\u0644\u0629 \u0627\u0644\u0635\u0644\u0627\u062d\u064a\u0629",
			fieldtype: "Select",
			options: "\u0627\u0644\u0643\u0644\n\u0645\u0646\u062a\u0647\u064a\n\u0642\u0631\u064a\u0628 \u0627\u0644\u0627\u0646\u062a\u0647\u0627\u0621\n\u0633\u0627\u0631\u064a\n\u0628\u062f\u0648\u0646 \u062a\u0627\u0631\u064a\u062e \u0635\u0644\u0627\u062d\u064a\u0629\n\u0628\u062f\u0648\u0646 \u0631\u0642\u0645 \u062f\u0641\u0639\u0629\n\u0628\u064a\u0627\u0646\u0627\u062a \u062f\u0641\u0639\u0629 \u0646\u0627\u0642\u0635\u0629\n\u062a\u062a\u0628\u0639 \u0627\u0644\u0644\u0648\u0637 \u063a\u064a\u0631 \u0645\u0641\u0639\u0644\n\u063a\u064a\u0631 \u0645\u0646\u0637\u0628\u0642",
			default: "\u0627\u0644\u0643\u0644",
		},
		{
			fieldname: "expiry_warning_days",
			label: "\u062a\u0646\u0628\u064a\u0647 \u0627\u0644\u0635\u0644\u0627\u062d\u064a\u0629 \u0642\u0628\u0644 \u0628\u0643\u0645 \u064a\u0648\u0645",
			fieldtype: "Int",
			default: 90,
		},
		{
			fieldname: "age_ranges",
			label: "\u0641\u062a\u0631\u0627\u062a \u062a\u0642\u0627\u062f\u0645 \u0627\u0644\u0645\u062e\u0632\u0648\u0646 (\u0623\u064a\u0627\u0645)",
			fieldtype: "Data",
			default: "30, 60, 90",
		},
	],
	formatter(value, row, column, data, default_formatter) {
		const rendered = default_formatter(value, row, column, data);
		if (!data) return rendered;
		const status = data.expiry_status;
		if (status === "\u0645\u0646\u062a\u0647\u064a" && ["expiry_date", "days_to_expiry", "expiry_status"].includes(column.fieldname)) {
			return `<span style="color:#b42318;font-weight:700">${rendered}</span>`;
		}
		if (status === "\u0642\u0631\u064a\u0628 \u0627\u0644\u0627\u0646\u062a\u0647\u0627\u0621" && ["expiry_date", "days_to_expiry", "expiry_status"].includes(column.fieldname)) {
			return `<span style="color:#b54708;font-weight:600">${rendered}</span>`;
		}
		if (["\u0628\u064a\u0627\u0646\u0627\u062a \u062f\u0641\u0639\u0629 \u0646\u0627\u0642\u0635\u0629", "\u062a\u062a\u0628\u0639 \u0627\u0644\u0644\u0648\u0637 \u063a\u064a\u0631 \u0645\u0641\u0639\u0644"].includes(status) && column.fieldname === "expiry_status") {
			return `<span style="color:#b54708;font-weight:600">${rendered}</span>`;
		}
		return rendered;
	},
};
