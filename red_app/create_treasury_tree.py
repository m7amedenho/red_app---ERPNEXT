import frappe

def run():
    frappe.flags.in_test = True
    company = "اليكس للمستلزمات الزراعية"
    
    # 1. Clean up existing test data
    treasuries_to_delete = ["نقدي - رشاد سعيد", "خزائن التوزيع", "الخزائن والحسابات النقدية"]
    
    for t_name in treasuries_to_delete:
        if frappe.db.exists("Treasury", t_name):
            doc = frappe.get_doc("Treasury", t_name)
            
            # Delete Mode of Payment if exists
            if doc.mode_of_payment and frappe.db.exists("Mode of Payment", doc.mode_of_payment):
                # Remove links in accounts table for Mode of Payment
                mop = frappe.get_doc("Mode of Payment", doc.mode_of_payment)
                mop.accounts = []
                mop.save(ignore_permissions=True)
                frappe.delete_doc("Mode of Payment", doc.mode_of_payment, ignore_permissions=True, force=True)
                
            # Mode of Payment for group treasuries if any was created by the old patch
            if frappe.db.exists("Mode of Payment", t_name):
                mop = frappe.get_doc("Mode of Payment", t_name)
                mop.accounts = []
                mop.save(ignore_permissions=True)
                frappe.delete_doc("Mode of Payment", t_name, ignore_permissions=True, force=True)
            
            # Clear Treasury link to Account so we can delete Account
            if doc.account:
                frappe.db.set_value("Treasury", doc.name, "account", None)
                # Delete Account
                if frappe.db.exists("Account", doc.account):
                    frappe.delete_doc("Account", doc.account, ignore_permissions=True, force=True)
            
            frappe.delete_doc("Treasury", doc.name, ignore_permissions=True, force=True)
    
    print("Cleanup done.")
    
    # 2. Build the tree
    def create_treasury(name, is_group, parent=None, t_type="General"):
        if frappe.db.exists("Treasury", name):
            return name
            
        doc = frappe.get_doc({
            "doctype": "Treasury",
            "treasury_name": name,
            "is_group": is_group,
            "parent_treasury": parent,
            "company": company,
            "treasury_type": t_type
        })
        doc.insert(ignore_permissions=True)
        return doc.name

    # Root
    root = create_treasury("الخزائن", 1)
    
    # Branch 1
    dist_group = create_treasury("خزائن التوزيع", 1, root)
    
    bahry = create_treasury("خزائن وجه بحري", 1, dist_group)
    qibly = create_treasury("خزائن وجه قبلي", 1, dist_group)
    aswan = create_treasury("جروب اسوان", 1, dist_group)
    
    # Reps data
    reps = {
        bahry: [
            ("خزائن رشاد", "رشاد سعيد"),
            ("خزائن محمد عبداللطيف", "محمد عبداللطيف"),
            ("خزائن احمد سلومة", "احمد سلومة"),
            ("خزائن احمد زهرة", "احمد زهرة")
        ],
        qibly: [
            ("خزائن عماد خميس", "عماد خميس"),
            ("خزائن احمد سامح", "احمد سامح"),
            ("خزائن هاني سعد", "هاني سعد"),
            ("خزائن كريم الصبيحي", "كريم الصبيحي"),
            ("خزائن جمال الهلالى", "جمال الهلالى")
        ],
        aswan: [
            ("خزائن كريم الهلالى", "كريم الهلالى")
        ]
    }
    
    for parent_region, rep_list in reps.items():
        for group_name, rep_name in rep_list:
            rep_group = create_treasury(group_name, 1, parent_region)
            create_treasury(f"نقدي - {rep_name}", 0, rep_group, "General")
            create_treasury(f"محفظه الكتروينة - {rep_name}", 0, rep_group, "General")
            create_treasury(f"حساب بنكي - {rep_name}", 0, rep_group, "General")
            
    # Branch 2
    office_group = create_treasury("خزائن المكاتب", 1, root)
    nahda_branch = create_treasury("فرع النهضة", 1, office_group)
    
    seeds = create_treasury("خزائن البذور", 1, nahda_branch)
    create_treasury("الخزينة الرئيسية - البذور", 0, seeds, "Branch")
    
    pesticides = create_treasury("خزائن المبيدات", 1, nahda_branch)
    create_treasury("الخزينة الرئيسية - المبيدات", 0, pesticides, "Branch")
    
    nursery = create_treasury("خزائن المشتل", 1, nahda_branch)
    create_treasury("الخزينة الرئيسية - المشتل", 0, nursery, "Branch")

    frappe.db.commit()
    print("Treasury tree created successfully.")
