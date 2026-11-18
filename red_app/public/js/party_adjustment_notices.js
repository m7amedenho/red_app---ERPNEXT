const noticeAccounts = {"خصم عميل":"4130","إضافة عميل":"4140","خصم مورد":"5113","إضافة مورد":"5114"};
frappe.ui.form.on("Journal Entry", {
  refresh(frm) { set_adjustment_account(frm); add_prepare_button(frm); },
  company(frm) { set_adjustment_account(frm); },
  custom_adjustment_notice_type(frm) { set_adjustment_account(frm); set_adjustment_remark(frm); add_prepare_button(frm); }
});
frappe.ui.form.on("Journal Entry Account", {
  account(frm, cdt, cdn) {
    const account = locals[cdt][cdn].account;
    if (!account || frm.doc.custom_adjustment_notice_type) return;
    frappe.db.get_value("Account", account, ["account_number", "company"]).then(r => {
      if (!r.message || r.message.company !== frm.doc.company) return;
      const kind = Object.keys(noticeAccounts).find(k => noticeAccounts[k] === r.message.account_number);
      if (kind) frm.set_value("custom_adjustment_notice_type", kind);
    });
  }
});
function set_adjustment_account(frm) {
  const number = noticeAccounts[frm.doc.custom_adjustment_notice_type];
  if (!number || !frm.doc.company) {
    if (!number && frm.doc.custom_adjustment_offset_account) frm.set_value("custom_adjustment_offset_account", "");
    return;
  }
  frappe.db.get_value("Account", {company: frm.doc.company, account_number: number, is_group: 0}, "name")
    .then(r => { if (frm.doc.custom_adjustment_notice_type && noticeAccounts[frm.doc.custom_adjustment_notice_type] === number) frm.set_value("custom_adjustment_offset_account", r.message?.name || ""); });
}
function add_prepare_button(frm) {
  if (!frm.is_new() && frm.doc.docstatus !== 0) return;
  if (!frm.doc.custom_adjustment_notice_type) return;
  frm.add_custom_button("تجهيز سطري الإشعار", () => prepare_notice(frm));
}
async function prepare_notice(frm) {
  const kind = frm.doc.custom_adjustment_notice_type;
  const party = kind.includes("عميل") ? frm.doc.custom_adjustment_customer : frm.doc.custom_adjustment_supplier;
  const amount = flt(frm.doc.custom_adjustment_amount);
  if (!frm.doc.company || !party || amount <= 0) {
    frappe.msgprint("اختر الشركة والطرف وأدخل قيمة إشعار أكبر من صفر.");
    return;
  }
  if ((frm.doc.accounts || []).length) {
    const confirmed = await new Promise(resolve => frappe.confirm("سيتم استبدال سطور القيد الحالية. هل تريد المتابعة؟", () => resolve(true), () => resolve(false)));
    if (!confirmed) return;
  }
  const result = await frappe.call({method: "red_app.party_adjustment_notices.get_notice_template", args: {company: frm.doc.company, kind, party}});
  const template = result.message;
  if (!template) return;
  frm.clear_table("accounts");
  const make_row = (account, side, with_party) => {
    const row = frm.add_child("accounts");
    row.account = account;
    row[side] = amount;
    row[side + "_in_account_currency"] = amount;
    row.exchange_rate = 1;
    if (with_party) { row.party_type = template.party_type; row.party = party; }
  };
  make_row(template.offset_account, template.offset_side, false);
  make_row(template.party_account, template.party_side, true);
  frm.refresh_field("accounts");
  frm.set_value("custom_adjustment_offset_account", template.offset_account);
  set_adjustment_remark(frm);
}
function set_adjustment_remark(frm) {
  const kind = frm.doc.custom_adjustment_notice_type;
  if (!kind) return;
  const label = "إشعار " + kind;
  const previousLabels = Object.keys(noticeAccounts).map(k => "إشعار " + k);
  let reason = (frm.doc.remark || "").trim();
  previousLabels.forEach(old => { if (reason.startsWith(old)) reason = reason.slice(old.length).replace(/^\s*[-:\u2014]?\s*/, ""); });
  frm.set_value("remark", reason ? label + " — " + reason : label);
}
