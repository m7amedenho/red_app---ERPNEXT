(() => {
    const managementReportName = "Management Financial and Sales Report";
    const reportTitle = "تقرير الإدارة الشامل";
    const stylesheet = "/assets/red_app/css/management_financial_report.css";
    const sectionFilters = [
        ["customers", "مديونيات العملاء", 1],
        ["suppliers", "مستحقات الموردين", 1],
        ["performance", "المبيعات والمندوبون", 1],
        ["profit", "الأرباح والخسائر", 1],
        ["position", "المركز المالي", 0],
        ["assets", "الأصول الثابتة", 0],
        ["stock", "المخزون", 0],
    ];
    const chartSections = [["auto", "تلقائي"], ...sectionFilters];
    const chartFilterLabels = chartSections.map(([, label]) => label);

    function addHeading(target, title, detail) {
        const heading = $('<div class="management-section-heading">');
        heading.append($("<h2>").text(title));
        if (detail) heading.append($("<span>").text(detail));
        heading.insertBefore(target);
    }

    frappe.query_reports[managementReportName] = {
        separate_check_filters: true,
        filters: [
            {
                fieldname: "company", label: "القطاع", fieldtype: "Link", options: "Company",
                reqd: 1, default: frappe.defaults.get_user_default("Company"),
                on_change(report) {
                    const warehouse = report.get_filter("warehouse");
                    if (warehouse.get_value()) {
                        warehouse.set_value("");
                    } else {
                        report.refresh();
                    }
                },
            },
            {
                fieldname: "from_date", label: "من تاريخ", fieldtype: "Date", reqd: 1,
                default: frappe.datetime.month_start(),
            },
            {
                fieldname: "to_date", label: "حتى تاريخ", fieldtype: "Date", reqd: 1,
                default: frappe.datetime.get_today(),
            },
            ...sectionFilters.map(([fieldname, label, value]) => ({
                fieldname, label, fieldtype: "Check", default: value,
            })),
            {
                fieldname: "customer", label: "العميل", fieldtype: "Link", options: "Customer",
            },
            {
                fieldname: "supplier", label: "المورد", fieldtype: "Link", options: "Supplier",
            },
            {
                fieldname: "sales_person", label: "المندوب", fieldtype: "Link", options: "Sales Person",
            },
            {
                fieldname: "warehouse", label: "المخزن", fieldtype: "Link", options: "Warehouse",
                get_query: () => ({
                    filters: {company: frappe.query_report.get_filter_value("company"), is_group: 0},
                }),
            },
            {fieldname: "overdue_only", label: "العملاء المتأخرون فقط", fieldtype: "Check"},
            {fieldname: "show_documents", label: "تفاصيل المستندات", fieldtype: "Check", default: 1},
            {
                fieldname: "chart_section", label: "المخطط", fieldtype: "Select",
                options: chartFilterLabels.join("\n"), default: "تلقائي",
            },
        ],

        onload(report) {
            report.page.set_title(reportTitle);
            frappe.require(stylesheet);
            const sources = [
                ["كشف أعمار ديون العملاء", "Accounts Receivable", "report_date"],
                ["كشف أعمار مستحقات الموردين", "Accounts Payable", "report_date"],
                ["الأرباح والخسائر", "Profit and Loss Statement", "financial"],
                ["الميزانية العمومية", "Balance Sheet", "financial"],
                ["دفتر الأستاذ العام", "General Ledger", "range"],
                ["سجل الأصول الثابتة", "Fixed Asset Register", "assets"],
                ["رصيد المخزون", "Stock Balance", "stock"],
                ["مجمل الربح حسب الفاتورة", "Gross Profit", "range"],
            ];
            for (const [label, route, mode] of sources) {
                report.page.add_inner_button(label, () => {
                    const company = report.get_filter_value("company");
                    const to_date = report.get_filter_value("to_date");
                    const from_date = report.get_filter_value("from_date");
                    const filters = {company};
                    const customer = report.get_filter_value("customer");
                    const supplier = report.get_filter_value("supplier");
                    const salesperson = report.get_filter_value("sales_person");
                    const warehouse = report.get_filter_value("warehouse");
                    const overdueOnly = report.get_filter_value("overdue_only");
                    const accepts = {
                        customer: ["Accounts Receivable", "Gross Profit"],
                        supplier: ["Accounts Payable"],
                        salesperson: ["Gross Profit"],
                        warehouse: ["Stock Balance"],
                    };
                    const parties = {customer, supplier, salesperson, warehouse};
                    if (overdueOnly || Object.entries(parties).some(
                        ([key, value]) => value && !accepts[key].includes(route)
                    )) {
                        frappe.msgprint("التقرير الأصلي ده ما بيدعمش كل الفلاتر المختارة. التفاصيل المطابقة موجودة هنا.");
                        return;
                    }
                    if (mode === "report_date") {
                        Object.assign(filters, {report_date: to_date, ageing_based_on: "Due Date"});
                        if (customer) Object.assign(filters, {party_type: "Customer", party: [customer]});
                        if (supplier) Object.assign(filters, {party_type: "Supplier", party: [supplier]});
                    } else if (mode === "financial") {
                        Object.assign(filters, {
                            filter_based_on: "Date Range", period_start_date: from_date,
                            period_end_date: to_date, periodicity: "Yearly", accumulated_values: 1,
                        });
                    } else if (mode === "assets") {
                        Object.assign(filters, {filter_based_on: "Date Range", from_date: "1900-01-01", to_date});
                    } else if (mode === "stock") {
                        Object.assign(filters, {from_date, to_date, warehouse: report.get_filter_value("warehouse")});
                    } else {
                        Object.assign(filters, {from_date, to_date});
                        if (route === "Gross Profit") {
                            Object.assign(filters, {
                                group_by: "Invoice", customer, sales_person: salesperson,
                            });
                        }
                    }
                    frappe.set_route("query-report", route, filters);
                }, "التقارير الأصلية");
            }
        },

        after_refresh(report) {
            report.page.main.find(".management-section-heading").remove();
            report.page.set_title(reportTitle);
            if (!report.data?.length) {
                report.$chart.hide();
                return;
            }
            if (report.chart_options?.data?.labels?.length && report.$chart.is(":visible")) {
                addHeading(report.$chart, "المخطط", report.chart_options.data.datasets[0]?.name);
            }
            addHeading(report.$report, "تفاصيل التقرير", `${report.data.length.toLocaleString(frappe.boot.lang)} صف`);
        },

        formatter(value, row, column, data, defaultFormatter) {
            const rendered = defaultFormatter(value, row, column, data);
            if (column.fieldname === "overdue" && Number(value) > 0) {
                return `<span class="management-overdue">${rendered}</span>`;
            }
            return data?.is_summary && ["label", "amount"].includes(column.fieldname)
                ? `<strong>${rendered}</strong>`
                : rendered;
        },
    };

})();
