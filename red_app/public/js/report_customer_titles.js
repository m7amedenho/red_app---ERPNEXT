(() => {
	const control = frappe.ui.form.ControlMultiSelectList?.prototype;
	if (!control || control.update_status.redAppCustomerTitle) return;

	function selectedCustomer(filter) {
		const report = frappe.query_report;
		const { fieldname, options } = filter.df;
		if (report?.get_filter(fieldname, false) !== filter || filter.values.length !== 1) {
			return;
		}
		if (options === "Customer" || (
			options === "party_type" && report.get_filter_value("party_type", false) === "Customer"
		)) {
			return filter.values[0];
		}
	}

	const updateStatus = control.update_status;
	control.update_status = function () {
		const customer = selectedCustomer(this);
		if (!customer) return updateStatus.call(this);

		const showTitle = (title) => {
			this.$list_wrapper.find(".status-text").text(title);
		};
		const cachedTitle = frappe.utils.get_link_title("Customer", customer);
		if (cachedTitle) {
			showTitle(cachedTitle);
			return;
		}

		updateStatus.call(this);
		frappe.utils.fetch_link_title("Customer", customer).then((title) => {
			if (title && title !== customer && selectedCustomer(this) === customer) {
				showTitle(title);
			}
		});
	};
	control.update_status.redAppCustomerTitle = true;
})();
