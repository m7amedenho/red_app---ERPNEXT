function redPartyBalanceDisplay(frm, value, state) {
    if (!frm.__red_party_balance_box) {
        const anchor = frm.fields_dict.party || frm.fields_dict.party_type;
        if (!anchor || !anchor.$wrapper) return;
        frm.__red_party_balance_box = $(
            '<div class="red-party-balance" style="margin:8px 0;padding:10px 14px;border:1px solid #ead7d8;border-radius:8px;background:#fffafa">' +
            '<div style="font-size:13px;font-weight:700;color:#263445">\u0627\u0644\u0631\u0635\u064a\u062f \u0627\u0644\u0645\u0627\u0644\u064a \u0644\u0644\u0637\u0631\u0641</div>' +
            '<div class="balance-value" dir="ltr" style="font-size:17px;font-weight:700;color:#263445;font-variant-numeric:tabular-nums;margin-top:4px"></div>' +
            '<div class="balance-meaning" style="font-size:12px;color:#687385;margin-top:4px"></div></div>'
        );
        anchor.$wrapper.after(frm.__red_party_balance_box);
    }
    const currency = (frappe.boot.sysdefaults && frappe.boot.sysdefaults.currency) || "EGP";
    if (state === "loading") {
        frm.__red_party_balance_box.find(".balance-value").text("\u062c\u0627\u0631\u064a \u062a\u062d\u0645\u064a\u0644 \u0627\u0644\u0631\u0635\u064a\u062f...");
        frm.__red_party_balance_box.find(".balance-meaning").text("");
    } else if (state === "error") {
        frm.__red_party_balance_box.find(".balance-value").text("\u062a\u0639\u0630\u0631 \u062a\u062d\u0645\u064a\u0644 \u0627\u0644\u0631\u0635\u064a\u062f");
        frm.__red_party_balance_box.find(".balance-meaning").text("");
    } else if (state === "ready") {
        const number = flt(value);
        const sign = number > 0 ? "+" : number < 0 ? "-" : "";
        const amount = Math.abs(number).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
        const valueColor = number > 0 ? "#157347" : number < 0 ? "#b42318" : "#263445";
        const meaning = number > 0
            ? "\u0645\u0633\u062a\u062d\u0642 \u0644\u0646\u0627 \u0645\u0646 \u0627\u0644\u0637\u0631\u0641"
            : number < 0
                ? "\u0645\u0633\u062a\u062d\u0642 \u0644\u0644\u0637\u0631\u0641 \u0639\u0644\u064a\u0646\u0627"
                : "\u0644\u0627 \u064a\u0648\u062c\u062f \u0631\u0635\u064a\u062f \u0645\u0633\u062a\u062d\u0642";
        frm.__red_party_balance_box.find(".balance-value").css("color", valueColor).text(sign + amount + " " + currency);
        frm.__red_party_balance_box.find(".balance-meaning").text(meaning);
    } else {
        frm.__red_party_balance_box.find(".balance-value").text("");
        frm.__red_party_balance_box.find(".balance-meaning").text("");
    }
    frm.__red_party_balance_box.toggle(!!(frm.doc.party && frm.doc.company));
}

function loadRedPartyBalance(frm) {
    const partyType = frm.doc.party_type;
    const party = frm.doc.party;
    const company = frm.doc.company;
    if (!party || !company || !["Customer", "Supplier"].includes(partyType)) {
        frm.__party_balance_key = null;
        frm.__party_balance_loading = false;
        frm.__party_balance_fetched = false;
        redPartyBalanceDisplay(frm, null, "empty");
        return;
    }

    const requestKey = [partyType, party, company].join("::");
    if (frm.__party_balance_key === requestKey && frm.__party_balance_fetched) {
        redPartyBalanceDisplay(frm, frm.__party_balance_value, "ready");
        return;
    }
    if (frm.__party_balance_key === requestKey && frm.__party_balance_loading) return;

    frm.__party_balance_key = requestKey;
    frm.__party_balance_loading = true;
    frm.__party_balance_fetched = false;
    redPartyBalanceDisplay(frm, null, "loading");

    frappe.call({
        method: "red_app.api.get_customer_balance",
        args: { party: party, party_type: partyType, company: company },
        callback: function(r) {
            if (frm.__party_balance_key !== requestKey || frm.doc.party_type !== partyType || frm.doc.party !== party || frm.doc.company !== company) return;
            frm.__party_balance_loading = false;
            if (!r || r.message === undefined || r.message === null) {
                redPartyBalanceDisplay(frm, null, "error");
                return;
            }
            frm.__party_balance_value = flt(r.message);
            frm.__party_balance_fetched = true;
            redPartyBalanceDisplay(frm, frm.__party_balance_value, "ready");
        },
        error: function() {
            if (frm.__party_balance_key !== requestKey) return;
            frm.__party_balance_loading = false;
            redPartyBalanceDisplay(frm, null, "error");
        }
    });
}

frappe.ui.form.on("Payment Entry", {
    refresh: function(frm) { loadRedPartyBalance(frm); },
    party_type: function(frm) {
        frm.__party_balance_key = null;
        frm.__party_balance_loading = false;
        frm.__party_balance_fetched = false;
        loadRedPartyBalance(frm);
    },
    party: function(frm) {
        frm.__party_balance_key = null;
        frm.__party_balance_loading = false;
        frm.__party_balance_fetched = false;
        loadRedPartyBalance(frm);
    },
    company: function(frm) {
        frm.__party_balance_key = null;
        frm.__party_balance_loading = false;
        frm.__party_balance_fetched = false;
        loadRedPartyBalance(frm);
    }
});
