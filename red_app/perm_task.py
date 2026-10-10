
import frappe
import json

def execute():
    try:
        # Find users with role profile 'مندوب'
        users = frappe.get_all("User", filters={"role_profile_name": ["like", "%مندوب%"]}, fields=["name", "full_name"])
        
        # If none found by profile, fallback to role
        if not users:
            roles = frappe.get_all("Has Role", filters={"role": ["like", "%مندوب%"], "parenttype": "User"}, fields=["parent"])
            user_names = [r.parent for r in roles]
            if user_names:
                users = frappe.get_all("User", filters={"name": ["in", user_names]}, fields=["name", "full_name"])

        results = []
        for u in users:
            fname = u.full_name or ""
            first_name = fname.split(" ")[0] if fname else ""
            
            # List of possible treasuries
            targets = [
                f"حساب بنكي - {fname}",
                f"نقدي - {fname}",
                f"محفظه الكتروينة - {fname}",
                f"خزائن {first_name}",
                f"خزائن {fname}" # just in case
            ]
            
            created = []
            for t in targets:
                if frappe.db.exists("Treasury", t):
                    # check if permission exists
                    exists = frappe.db.exists("User Permission", {"user": u.name, "allow": "Treasury", "for_value": t})
                    if not exists:
                        doc = frappe.new_doc("User Permission")
                        doc.user = u.name
                        doc.allow = "Treasury"
                        doc.for_value = t
                        doc.insert(ignore_permissions=True)
                        created.append(t)
            
            # Add company permission
            comp = "اليكس للمستلزمات الزراعية"
            if frappe.db.exists("Company", comp):
                exists = frappe.db.exists("User Permission", {"user": u.name, "allow": "Company", "for_value": comp})
                if not exists:
                    doc = frappe.new_doc("User Permission")
                    doc.user = u.name
                    doc.allow = "Company"
                    doc.for_value = comp
                    doc.insert(ignore_permissions=True)
                    created.append(comp)
                    
            results.append({"user": u.name, "name": fname, "created": created})

        frappe.db.commit()
        
        with open("/tmp/perm_results.json", "w") as f:
            json.dump(results, f, ensure_ascii=False)
            
        print("===SUCCESS===")
    except Exception as e:
        import traceback
        with open("/tmp/perm_error.txt", "w") as f:
            f.write(traceback.format_exc())
        print("===ERROR===")
