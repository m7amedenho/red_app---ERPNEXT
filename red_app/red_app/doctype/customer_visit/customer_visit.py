# Copyright (c) 2026, Red Technology and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class CustomerVisit(Document):
	def validate(self):
		allowed = {"زيارة", "بيع", "تحصيل", "تنشيط", "متابعة"}
		if self.visit_type not in allowed:
			frappe.throw(_("نوع الزيارة غير صحيح"))
		if self.reference_name and not self.reference_doctype:
			frappe.throw(_("حدد نوع المستند المرتبط"))
		if self.reference_doctype and self.reference_name:
			if not frappe.db.exists(self.reference_doctype, self.reference_name):
				frappe.throw(_("المستند المرتبط غير موجود"))
