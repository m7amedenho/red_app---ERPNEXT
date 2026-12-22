"""Company identity for the REDLINE mobile app.

REDLINE serves many companies, so nothing about any of them is written in the app. Each site keeps its own
"Redline App Settings"; the app stores the answer on the phone at login, for use offline, and asks again with
the version it holds whenever it is online. The images are sent again only when something has changed.
"""

import base64
import hashlib
import mimetypes

import frappe

TEXTS = ("company_name", "tagline", "tax_id", "phone", "email", "website", "primary_color", "light_color")
IMAGES = ("logo", "header_image", "footer_image")


@frappe.whitelist(methods=["GET", "POST"])
def get_app_settings(version: str | None = None):
	settings = frappe.get_cached_doc("Redline App Settings")
	identity = {fieldname: settings.get(fieldname) or "" for fieldname in TEXTS}
	# Server methods that return finished PDF files, given by the site's own app, if it has one.
	hooks = frappe.get_hooks("redline_app_print") or {}
	identity["print_methods"] = {key: methods[-1] for key, methods in hooks.items()}
	images = {fieldname: _image(settings.get(fieldname)) for fieldname in IMAGES}
	images["logo"] = images["logo"] or _company_logo()

	digest = hashlib.sha256(frappe.as_json(identity, indent=0).encode())
	for fieldname in IMAGES:
		digest.update(images[fieldname][1] if images[fieldname] else b"-")
	current = digest.hexdigest()[:16]
	if version == current:
		return {"changed": False, "version": current}
	return {
		"changed": True,
		"version": current,
		**identity,
		**{
			fieldname: {"mime": image[0], "data": base64.b64encode(image[1]).decode()} if image else None
			for fieldname, image in images.items()
		},
	}


def _company_logo():
	"""The logo uploaded on the Company record, unless the settings give the app one of its own."""
	company = frappe.defaults.get_user_default("Company")
	return _image(frappe.get_cached_value("Company", company, "company_logo")) if company else None


def _image(url):
	name = frappe.db.get_value("File", {"file_url": url}, "name") if url else None
	if not name:
		return None
	try:
		content = frappe.get_doc("File", name).get_content()
	except OSError:
		return None
	return (mimetypes.guess_type(url)[0] or "image/png", content) if isinstance(content, bytes) else None
