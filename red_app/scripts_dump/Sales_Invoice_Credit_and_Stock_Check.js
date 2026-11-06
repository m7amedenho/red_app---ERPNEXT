function redOpenPartyStatement(frm, partyType, party) {
    if (!party || !frm.doc.company) return;
    frappe.route_options = {
        company: frm.doc.company,
        party_type: partyType,
        party: party
    };
    frappe.set_route("query-report", "General Ledger");
}

function redFinancialDisplay(frm, summary, state) {
    if (!frm.__red_financial_box) {
        const anchor = frm.fields_dict.customer;
        if (!anchor || !anchor.$wrapper) return;
        frm.__red_financial_box = $(
            '<section class="red-financial-summary" style="margin:10px 0;padding:12px 14px;border:1px solid var(--border-color);border-radius:10px;background:transparent;color:var(--text-color)">' +
            '<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:10px">' +
            '<strong style="font-size:14px;color:var(--text-color)">\u0645\u0644\u062e\u0635 \u0645\u0627\u0644\u064a \u0627\u0644\u0639\u0645\u064a\u0644</strong>' +
            '<button type="button" class="btn btn-xs btn-default red-view-statement">\u0643\u0634\u0641 \u0627\u0644\u062d\u0633\u0627\u0628</button></div>' +
            '<div class="red-financial-grid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:10px 18px">' +
            '<div><div style="font-size:12px;color:var(--text-muted)">\u0633\u0642\u0641 \u0627\u0644\u062f\u064a\u0646</div><div class="credit-limit" style="font-weight:600;margin-top:3px"></div></div>' +
            '<div><div style="font-size:12px;color:var(--text-muted)">\u0627\u0644\u0645\u062f\u064a\u0648\u0646\u064a\u0629 \u0627\u0644\u062d\u0627\u0644\u064a\u0629</div><div class="outstanding" style="font-weight:700;font-variant-numeric:tabular-nums;margin-top:3px"></div><small class="outstanding-meaning" style="display:block;color:var(--text-muted);margin-top:3px"></small></div>' +
            '<div><div style="font-size:12px;color:var(--text-muted)">\u0627\u0644\u0645\u062a\u0628\u0642\u064a \u0645\u0646 \u0633\u0642\u0641 \u0627\u0644\u062f\u064a\u0646</div><div class="remaining" style="font-weight:600;margin-top:3px"></div></div>' +
            '</div></section>'
        );
        anchor.$wrapper.after(frm.__red_financial_box);
        frm.__red_financial_box.on("click", ".red-view-statement", function() {
            redOpenPartyStatement(frm, "Customer", frm.doc.customer);
        });
    }
    const currency = (summary && summary.currency) || frm.__financial_currency || (frappe.boot.sysdefaults && frappe.boot.sysdefaults.currency) || "";
    const formatAmount = function(value) {
        if (state === "error") return "\u062a\u0639\u0630\u0631 \u0627\u0644\u062a\u062d\u0645\u064a\u0644";
        if (state !== "ready") return "...";
        const formatted = flt(value).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        return currency ? formatted + " " + currency : formatted;
    };
    const outstanding = flt(summary && summary.outstanding_amount);
    frm.__red_financial_box.find(".credit-limit").text(formatAmount(summary && summary.credit_limit));
    frm.__red_financial_box.find(".outstanding").text(formatAmount(outstanding)).css("color", outstanding > 0 ? "var(--green-600, #16803c)" : outstanding < 0 ? "var(--red-600, #c0392b)" : "var(--text-color)");
    const meaning = state !== "ready" ? "..." : outstanding > 0
        ? "\u0645\u0633\u062a\u062d\u0642 \u0644\u0646\u0627 \u0645\u0646 \u0627\u0644\u0639\u0645\u064a\u0644"
        : outstanding < 0
            ? "\u0645\u0633\u062a\u062d\u0642 \u0644\u0644\u0639\u0645\u064a\u0644 \u0639\u0644\u064a\u0646\u0627"
            : "\u0644\u0627 \u064a\u0648\u062c\u062f \u0631\u0635\u064a\u062f \u0645\u0633\u062a\u062d\u0642";
    frm.__red_financial_box.find(".outstanding-meaning").text(meaning);
    frm.__red_financial_box.find(".remaining").text(formatAmount(summary && summary.remaining_credit));
    frm.__red_financial_box.find(".red-view-statement").prop("disabled", !(frm.doc.customer && frm.doc.company));
    frm.__red_financial_box.toggle(!!(frm.doc.customer && frm.doc.company));
}
function loadRedCustomerFinancialSummary(frm) {
    const customer = frm.doc.customer;
    const company = frm.doc.company;
    if (!customer || !company) {
        frm.__financial_key = null;
        frm.__financial_loading = false;
        frm.__financial_fetched = false;
        frm.__financial_attempted = false;
        frm.__financial_summary = null;
        redFinancialDisplay(frm, null, "empty");
        return;
    }

    const requestKey = customer + "::" + company;
    const cacheKey = "red_customer_financial:" + frappe.session.user + ":" + requestKey;
    let cachedSummary = null;
    try {
        const cached = JSON.parse(sessionStorage.getItem(cacheKey) || "null");
        if (cached && cached.summary && Date.now() - cached.saved_at < 5 * 60 * 1000) {
            cachedSummary = cached.summary;
        }
    } catch (e) {}

    frm.__financial_summary = cachedSummary;
    if (cachedSummary) {
        redFinancialDisplay(frm, cachedSummary, "ready");
    } else if (!(frm.__financial_key === requestKey && frm.__financial_summary)) {
        redFinancialDisplay(frm, null, "loading");
    }

    if (frm.__financial_key === requestKey && (frm.__financial_loading || frm.__financial_fetched || frm.__financial_attempted)) return;
    frm.__financial_key = requestKey;
    frm.__financial_loading = true;
    frm.__financial_fetched = false;
    frm.__financial_attempted = true;

    frappe.call({
        method: "red_app.api.get_customer_financial_summary",
        args: { customer: customer, company: company },
        callback: function(r) {
            if (frm.__financial_key !== requestKey || frm.doc.customer !== customer || frm.doc.company !== company) return;
            frm.__financial_loading = false;
            if (!r || !r.message) {
                redFinancialDisplay(frm, null, "error");
                return;
            }
            frm.__financial_summary = {
                credit_limit: flt(r.message.credit_limit),
                outstanding_amount: flt(r.message.outstanding_amount),
                remaining_credit: flt(r.message.remaining_credit),
                currency: r.message.currency || (frappe.boot.sysdefaults && frappe.boot.sysdefaults.currency) || ""
            };
            frm.__financial_fetched = true;
            try {
                sessionStorage.setItem(cacheKey, JSON.stringify({ saved_at: Date.now(), summary: frm.__financial_summary }));
            } catch (e) {}
            redFinancialDisplay(frm, frm.__financial_summary, "ready");
        },
        error: function() {
            if (frm.__financial_key !== requestKey) return;
            frm.__financial_loading = false;
            redFinancialDisplay(frm, null, "error");
        }
    });
}

frappe.ui.form.on("Sales Invoice", {
    setup: function(frm) {
        if (!frappe.user.has_role("Stock Manager") && frm.fields_dict.items) {
            frm.fields_dict.items.grid.update_docfield_property("actual_qty", "hidden", 1);
        }
    },
    refresh: function(frm) {
        if (!frappe.user.has_role("Stock Manager") && frm.fields_dict.items) {
            frm.fields_dict.items.grid.update_docfield_property("actual_qty", "hidden", 1);
        }
        loadRedCustomerFinancialSummary(frm);
    },
    customer: function(frm) {
        loadRedCustomerFinancialSummary(frm);
    },
    company: function(frm) {
        frm.__financial_key = null;
        frm.__financial_loading = false;
        frm.__financial_fetched = false;
        frm.__financial_attempted = false;
        loadRedCustomerFinancialSummary(frm);
    },
    validate: function(frm) {
        if (frm.doc.docstatus !== 0) return;

        let is_valid = true;

        // 1. التحقق من سقف الدين
        let current_total = flt(frm.doc.grand_total);
        if (frm.doc.customer && !frm.__financial_fetched) {
            frappe.msgprint(__("\u0628\u064a\u0627\u0646\u0627\u062a \u0645\u062f\u064a\u0648\u0646\u064a\u0629 \u0627\u0644\u0639\u0645\u064a\u0644 \u0644\u0645 \u062a\u0643\u062a\u0645\u0644 \u0628\u0639\u062f. \u0627\u0646\u062a\u0638\u0631 \u0644\u062d\u0638\u0629 \u062b\u0645 \u0627\u062d\u0641\u0638."));
            frappe.validated = false;
            return;
        }
        const financial_summary = frm.__financial_summary || {};
        let old_debt = flt(financial_summary.outstanding_amount);
        let max_limit = flt(financial_summary.credit_limit);
        let new_total_debt = old_debt + current_total;

        if (max_limit > 0 && new_total_debt > max_limit) {
            let diff = new_total_debt - max_limit;

            frappe.msgprint({
                title: __("تنبيه: تخطي سقف الدين"),
                indicator: "red",
                message:
                    "لا يمكن حفظ أو اعتماد المستند.<br><br>" +
                    "• <b>سقف الدين المسموح:</b> " + max_limit + "<br>" +
                    "• <b>المديونية الحالية:</b> " + old_debt + "<br>" +
                    "• <b>قيمة المستند الحالي:</b> " + current_total + "<br>" +
                    "• <b>إجمالي المديونية الجديد:</b> " + new_total_debt + "<br><br>" +
                    "المبلغ يتجاوز سقف الدين بمقدار: <b>" + diff + "</b>"
            });

            is_valid = false;
        }

        // 2. التحقق من كميات المخزن
        let stock_errors = [];

        $.each(frm.doc.items || [], function(i, row) {
            let req_qty = flt(row.qty);
            let available_qty = flt(row.actual_qty);

            if (req_qty > available_qty) {
                stock_errors.push(
                    "• الصنف <b>" + (row.item_code || row.item_name) +
                    "</b>: المطلوب (" + req_qty +
                    ") أكبر من المتوفر بالمخزن (" + available_qty + ")"
                );
            }
        });

        if (stock_errors.length > 0) {
            frappe.msgprint({
                title: __("تنبيه: رصيد المخزن غير كافٍ"),
                indicator: "red",
                message:
                    "لا يمكن حفظ المستند للأسباب التالية (نقص في المخزون):<br><br>" +
                    stock_errors.join("<br>")
            });

            is_valid = false;
        }

        if (!is_valid) {
            frappe.validated = false;
        }
    }
});
