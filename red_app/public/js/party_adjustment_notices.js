frappe.ui.form.on("Journal Entry", {
  refresh(frm) { set_adjustment_account(frm); },
  company(frm) { set_adjustment_account(frm); },
  custom_adjustment_notice_type(frm) {
    set_adjustment_account(frm);
    set_adjustment_remark(frm);
  }
});

function set_adjustment_account(frm) {
  const accountNumbers = {
    "\u062e\u0635\u0645 \u0639\u0645\u064a\u0644": "4130",
    "\u0625\u0636\u0627\u0641\u0629 \u0639\u0645\u064a\u0644": "4140",
    "\u062e\u0635\u0645 \u0645\u0648\u0631\u062f": "5113",
    "\u0625\u0636\u0627\u0641\u0629 \u0645\u0648\u0631\u062f": "5114"
  };
  const number = accountNumbers[frm.doc.custom_adjustment_notice_type];
  if (!number || !frm.doc.company) {
    if (!number) frm.set_value("custom_adjustment_offset_account", "");
    return;
  }
  frappe.db.get_value("Account", {company: frm.doc.company, account_number: number, is_group: 0}, "name")
    .then(r => frm.set_value("custom_adjustment_offset_account", r.message?.name || ""));
}

function set_adjustment_remark(frm) {
  const kind = frm.doc.custom_adjustment_notice_type;
  if (!kind) return;
  const label = "\u0625\u0634\u0639\u0627\u0631 " + kind;
  const previousLabels = [
    "\u0625\u0634\u0639\u0627\u0631 \u062e\u0635\u0645 \u0639\u0645\u064a\u0644",
    "\u0625\u0634\u0639\u0627\u0631 \u0625\u0636\u0627\u0641\u0629 \u0639\u0645\u064a\u0644",
    "\u0625\u0634\u0639\u0627\u0631 \u062e\u0635\u0645 \u0645\u0648\u0631\u062f",
    "\u0625\u0634\u0639\u0627\u0631 \u0625\u0636\u0627\u0641\u0629 \u0645\u0648\u0631\u062f"
  ];
  let reason = (frm.doc.remark || "").trim();
  previousLabels.forEach(old => {
    if (reason.startsWith(old)) reason = reason.slice(old.length).replace(/^\s*[-:\u2014]?\s*/, "");
  });
  frm.set_value("remark", reason ? label + " \u2014 " + reason : label);
}
