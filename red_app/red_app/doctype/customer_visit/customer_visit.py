# Copyright (c) 2026, Red Technology and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class CustomerVisit(Document):
	def validate(self):
		from red_app.field_operations import visit_type_options

		unchanged = not self.is_new() and not self.has_value_changed("visit_type")
		if not unchanged and self.visit_type not in visit_type_options():
			frappe.throw(_("نوع الزيارة غير صحيح"))
		if self.reference_name and not self.reference_doctype:
			frappe.throw(_("حدد نوع المستند المرتبط"))
		if self.reference_doctype and self.reference_name:
			if not frappe.db.exists(self.reference_doctype, self.reference_name):
				frappe.throw(_("المستند المرتبط غير موجود"))
