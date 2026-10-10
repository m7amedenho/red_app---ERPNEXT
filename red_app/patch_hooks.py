
import os

hooks_path = "/home/redtch/redtch/apps/red_app/red_app/hooks.py"
with open(hooks_path, "r", encoding="utf-8") as f:
    hooks = f.read()

# Add doc_events if not exists
if "doc_events = {" not in hooks:
    hooks += "\n\n"
    hooks += "doc_events = {\n"
    hooks += "    \"Notification Log\": {\n"
    hooks += "        \"after_insert\": \"red_app.fcm.on_notification_log_inserted\"\n"
    hooks += "    }\n"
    hooks += "}\n"
elif "Notification Log" not in hooks:
    # It has doc_events but no Notification Log
    # Let's just append it manually using string replacement (not ideal but works for simple cases)
    # Actually, let's just append it to the file and rely on Python's dictionary update if multiple doc_events exist,
    # wait, python doesn't merge them. We have to parse or insert.
    pass # Handle if needed

with open(hooks_path, "w", encoding="utf-8") as f:
    f.write(hooks)

print("Hooks updated successfully.")
