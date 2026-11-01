"""Site-level Arabic translations that override ambiguous theme entries."""

import json
import os
from datetime import datetime

import frappe


ARABIC_TIME_TRANSLATIONS = {
    "now": "الآن",
    "{0} m": "{0} دقيقة",
    "{0} h": "{0} ساعة",
    "{0} d": "{0} يوم",
    "{0} w": "{0} أسبوع",
    "{0} M": "{0} شهر",
    "{0} y": "{0} سنة",
    "just now": "الآن",
    "1 minute ago": "منذ دقيقة واحدة",
    "{0} minutes ago": "منذ {0} دقائق",
    "1 hour ago": "منذ ساعة واحدة",
    "{0} hours ago": "منذ {0} ساعات",
    "yesterday": "أمس",
    "{0} days ago": "منذ {0} أيام",
    "1 week ago": "منذ أسبوع واحد",
    "{0} weeks ago": "منذ {0} أسابيع",
    "1 month ago": "منذ شهر واحد",
    "{0} months ago": "منذ {0} أشهر",
    "1 year ago": "منذ سنة واحدة",
    "{0} years ago": "منذ {0} سنوات",
}


def install():
    """Upsert reviewed Arabic time translations and keep a rollback copy."""
    sources = tuple(ARABIC_TIME_TRANSLATIONS)
    existing = frappe.get_all(
        "Translation",
        filters={"language": "ar", "source_text": ["in", sources]},
        fields=["name", "source_text", "translated_text", "context"],
        limit=0,
    )
    backup = frappe.get_site_path(
        "private", "backups",
        "redline-arabic-time-translations-"
        + datetime.now().strftime("%Y%m%d-%H%M%S") + ".json",
    )
    os.makedirs(os.path.dirname(backup), exist_ok=True)
    with open(backup, "w", encoding="utf-8") as handle:
        json.dump(existing, handle, ensure_ascii=False, indent=2, default=str)
    os.chmod(backup, 0o600)

    by_source = {row.source_text: row for row in existing if not row.context}
    changed = []
    for source, translated in ARABIC_TIME_TRANSLATIONS.items():
        row = by_source.get(source)
        if row:
            if row.translated_text != translated:
                frappe.db.set_value(
                    "Translation", row.name, "translated_text", translated
                )
                changed.append(source)
        else:
            frappe.get_doc({
                "doctype": "Translation",
                "language": "ar",
                "source_text": source,
                "translated_text": translated,
            }).insert(ignore_permissions=True)
            changed.append(source)

    from frappe.translate import clear_cache
    clear_cache()
    return {"backup": backup, "changed": changed}


def after_migrate():
    if frappe.local.site in ("app.alexasfor.com", "nahda.alexasfor.com"):
        return install()
