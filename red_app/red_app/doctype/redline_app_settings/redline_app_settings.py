import frappe
from frappe.model.document import Document


class RedlineAppSettings(Document):
	def validate(self):
		for fieldname in ("logo", "header_image", "footer_image"):
			url = self.get(fieldname)
			if url and not url.lower().split("?")[0].endswith((".png", ".jpg", ".jpeg")):
				frappe.throw(f"يجب أن يكون الحقل «{self.meta.get_label(fieldname)}» صورة بصيغة PNG أو JPG.")
