def run():
    
    import frappe
    
    new_script = '''
    # 1. تحديد حالة المستند القديمة والجديدة
    old_doc = doc.get_doc_before_save()
    old_state = old_doc.workflow_state if old_doc else ""
    new_state = doc.workflow_state
    
    if new_state and new_state != old_state:
        
        # ==========================================
        # الجزء الأول: إنشاء طلب المواد وإبلاغ أمين المخزن
        # ==========================================
        if new_state == "معتمد نهائيا":
            mr = frappe.new_doc("Material Request")
            mr.material_request_type = "Material Transfer"
            mr.company = doc.company
            mr.customer = doc.customer
            mr.schedule_date = doc.delivery_date or frappe.utils.today()
            mr.remarks = f"طلب مواد آلي تم إنشاؤه بناءً على طلب المبيعات {doc.name} الخاص بالمندوب {doc.owner}"
            
            for item in doc.items:
                mr.append("items", {
                    "item_code": item.item_code,
                    "qty": item.qty,
                    "uom": item.uom,
                    "schedule_date": doc.delivery_date or frappe.utils.today(),
                    "from_warehouse": "مخازن البذور - ALEX",
                    "warehouse": item.warehouse 
                })
                
            mr.insert(ignore_permissions=True)
            mr.db_set('owner', doc.owner)
            mr.db_set("workflow_state", "في انتظار أمين المخزن")
            mr_final = frappe.get_doc("Material Request", mr.name)
            mr_final.submit()
    
            # --- إرسال إيميل فوري لأمين المخزن ---
            mr_url = frappe.utils.get_url_to_form("Material Request", mr.name)
            warehouse_manager_email = "seed.office@redtch.com" 
            
            mr_html = f"""
            <div dir="rtl" style="font-family: Tahoma, Arial; padding: 20px; background: #f4f7f6;">
                <div style="background: #fff; padding: 30px; border-radius: 8px; border-top: 5px solid #ffc107; max-width: 600px; margin: auto; box-shadow: 0 4px 10px rgba(0,0,0,0.05);">
                    <div style="text-align: center; margin-bottom: 20px;">
                        <h3 style="margin: 0; color: #333;">شركة أليكس للمستلزمات الزراعية</h3>
                        <p style="margin: 5px 0; color: #777; font-size: 14px;">إشعار نظام إدارة المخازن</p>
                    </div>
                    <h2 style="color: #2c3e50; text-align: center;">📦 إذن صرف بضاعة جديد!</h2>
                    <p>السيد المحترم / <b>سعد عبدربه</b>،</p>
                    <p>تحية طيبة وبعد،،،</p>
                    <p>نحيط سيادتكم علماً بأنه قد تم اعتماد طلبية مبيعات وإنشاء <b>طلب صرف مواد آلي</b> يتطلب اتخاذ اللازم من جهتكم نحو تحضير البضاعة وصرفها.</p>
                    <table style="width: 100%; margin-top: 15px; background: #f8f9fa; padding: 15px; border-radius: 5px;">
                        <tr><td style="padding: 5px;">رقم المستند:</td><td style="font-weight: bold;">{mr.name}</td></tr>
                        <tr><td style="padding: 5px;">مندوب المبيعات:</td><td style="font-weight: bold;">{doc.owner}</td></tr>
                    </table>
                    <div style="text-align: center; margin-top: 30px;">
                        <a href="{mr_url}" style="background: #ffc107; color: #000; padding: 12px 30px; text-decoration: none; border-radius: 4px; font-weight: bold; font-size: 16px;">📦 عرض المستند والصرف</a>
                    </div>
                </div>
            </div>
            """
            frappe.sendmail(recipients=[warehouse_manager_email], subject=f"إشعار مخازن: إذن صرف جديد للمندوب {doc.owner}", message=mr_html, now=True)
    
        # ==========================================
        # الجزء الثاني: إرسال إيميلات الدورة الشاملة
        # ==========================================
        recipients = []
        subject = ""
        header_title = ""
        header_color = "#007bff"
        target_role = None
        is_region_step = False 
    
        if new_state == "في انتظار مدير المنطقة":
            target_role = "WF - Region Manager"
            is_region_step = True
            subject = f"طلب اعتماد مبدئي: طلبية {doc.name}"
            header_title = "مطلوب اعتماد مدير المنطقة"
        elif new_state == "في انتظار الحسابات":
            target_role = "WF - Accounts Manager"
            subject = f"مراجعة ائتمانية: طلبية {doc.name}"
            header_title = "مطلوب مراجعة الحسابات وسقف الائتمان"
        elif new_state == "في انتظار المدير العام":
            target_role = "WF - General Manager"
            subject = f"اعتماد نهائي مطلوب: طلبية {doc.name}"
            header_title = "مطلوب الاعتماد النهائي للمدير العام"
        elif new_state == "مطلوب تعديل":
            recipients.append(doc.owner) 
            subject = f"عاجل - طلب تعديل على طلبية {doc.name}"
            header_title = "يوجد ملاحظات وتعديلات مطلوبة"
            header_color = "#fd7e14"
        elif new_state == "مرفوض":
            recipients.append(doc.owner) 
            subject = f"إشعار رفض: طلبية {doc.name}"
            header_title = "تم رفض الطلبية"
            header_color = "#dc3545"
        elif new_state == "معتمد نهائيا":
            recipients.append(doc.owner) 
            subject = f"إشعار اعتماد: طلبية {doc.name}"
            header_title = "تم الاعتماد النهائي للطلبية"
            header_color = "#28a745"
    
        if target_role:
            if is_region_step:
                qebli_reps = ["a.sameh@redtch.com", "hany.saad@redtch.com", "k.alsobehey@redtch.com", "g.elhelaly@redtch.com"]
                bahri_reps = ["rashad.saeed@redtch.com", "m.abdelatief@redtch.com", "a.salloma@redtch.com"]
                
                if doc.owner in qebli_reps:
                    recipients.append("emad.khames@redtch.com")
                elif doc.owner in bahri_reps:
                    recipients.append("a.zahra@redtch.com")
            else:
                users = frappe.get_all("Has Role", filters={"role": target_role, "parenttype": "User"}, fields=["parent"])
                for u in users:
                    email = frappe.db.get_value("User", u.parent, "email")
                    if email:
                        recipients.append(email)
    
        if recipients:
            credit_limit = frappe.db.get_value("Customer Credit Limit", {"parent": doc.customer}, "credit_limit") or 0.0
            doc_url = frappe.utils.get_url_to_form("Sales Order", doc.name)
            
            items_html = ""
            for item in doc.items:
                items_html += f"<tr><td style='border: 1px solid #dee2e6; padding: 10px;'>{item.item_name}</td><td style='border: 1px solid #dee2e6; padding: 10px; text-align:center;'>{item.qty} {item.uom}</td><td style='border: 1px solid #dee2e6; padding: 10px; text-align:center;'>{item.rate:,.2f}</td><td style='border: 1px solid #dee2e6; padding: 10px; text-align:center;'>{item.amount:,.2f}</td></tr>"
    
            action_approve = ""
            action_reject = ""
            if new_state == "في انتظار مدير المنطقة":
                action_approve = "موافقة المنطقة"
            elif new_state == "في انتظار الحسابات":
                action_approve = "موافقة الحسابات"
            elif new_state == "في انتظار المدير العام":
                action_approve = "اعتماد نهائي"
                action_reject = "رفض الطلبية"
    
            for recipient in recipients:
                action_buttons_html = ""
                if target_role:
                    try:
                        from frappe.workflow.doctype.workflow_action.workflow_action import get_workflow_action_url
                        approve_url = get_workflow_action_url(action_approve, doc, recipient) if action_approve else doc_url
                        modify_url = get_workflow_action_url("طلب تعديل", doc, recipient)
                        
                        reject_btn = ""
                        if action_reject:
                            reject_url = get_workflow_action_url(action_reject, doc, recipient)
                            reject_btn = f'<a href="{reject_url}" style="background: #dc3545; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; font-weight: bold; display: inline-block; margin: 5px;">❌ رفض</a>'
    
                        action_buttons_html = f"""
                        <div style="margin-top: 30px; text-align: center; background: #f8f9fa; padding: 20px; border-radius: 5px; border: 1px solid #e9ecef;">
                            <p style="margin-top: 0; color: #555; font-weight: bold; font-size: 15px;">برجاء اتخاذ الإجراء المناسب داخل النظام:</p>
                            <a href="{approve_url}" style="background: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; font-weight: bold; display: inline-block; margin: 5px;">✅ اعتماد</a>
                            <a href="{modify_url}" style="background: #ffc107; color: #000; padding: 10px 20px; text-decoration: none; border-radius: 4px; font-weight: bold; display: inline-block; margin: 5px;">⚠️ طلب تعديل</a>
                            {reject_btn}
                        </div>
                        """
                    except Exception:
                        action_buttons_html = f"""
                        <div style="margin-top: 30px; text-align: center; background: #f8f9fa; padding: 20px; border-radius: 5px; border: 1px solid #e9ecef;">
                            <p style="margin-top: 0; color: #555; font-weight: bold; font-size: 15px;">برجاء اتخاذ الإجراء المناسب داخل النظام:</p>
                            <a href="{doc_url}" style="background: #28a745; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; font-weight: bold; display: inline-block; margin: 5px;">✅ اعتماد</a>
                            <a href="{doc_url}" style="background: #ffc107; color: #000; padding: 10px 20px; text-decoration: none; border-radius: 4px; font-weight: bold; display: inline-block; margin: 5px;">⚠️ طلب تعديل</a>
                            <a href="{doc_url}" style="background: #dc3545; color: white; padding: 10px 20px; text-decoration: none; border-radius: 4px; font-weight: bold; display: inline-block; margin: 5px;">❌ رفض</a>
                        </div>
                        """
                else:
                    action_buttons_html = f"""
                    <div style="text-align: center; margin-top: 30px;">
                        <a href="{doc_url}" style="background: {header_color}; color: white; padding: 12px 30px; text-decoration: none; border-radius: 4px; font-weight: bold; font-size: 16px; display: inline-block;">🔍 مراجعة المستند بالنظام</a>
                    </div>
                    """
    
                html_message = f"""
                <div dir="rtl" style="font-family: Tahoma, Arial; padding: 20px; background: #eef2f5;">
                    <div style="background: #fff; padding: 0; border-radius: 8px; max-width: 650px; margin: auto; box-shadow: 0 4px 15px rgba(0,0,0,0.05); overflow: hidden;">
                        <div style="background: {header_color}; color: white; padding: 20px; text-align: center;">
                            <h2 style="margin: 0;">شركة أليكس للمستلزمات الزراعية</h2>
                            <p style="margin: 5px 0 0 0; opacity: 0.9;">إدارة المبيعات والتوزيع</p>
                        </div>
                        <div style="padding: 30px;">
                            <h3 style="color: {header_color}; text-align: center; border-bottom: 2px solid #eee; padding-bottom: 10px;">{header_title}</h3>
                            <p>السيد المحترم،<br>تحية طيبة وبعد،،،</p>
                            <p>برجاء التكرم بمراجعة طلبية المبيعات الموضحة بياناتها أدناه، لاتخاذ الإجراء اللازم من قبلكم.</p>
                            <table style="width: 100%; margin-top: 20px; background: #f8f9fa; border: 1px solid #dee2e6; border-radius: 5px; border-collapse: collapse;">
                                <tr><td style="padding: 10px; border-bottom: 1px solid #dee2e6; width: 30%;"><b>رقم المستند:</b></td><td style="padding: 10px; border-bottom: 1px solid #dee2e6; color: #007bff; font-weight: bold;">{doc.name}</td></tr>
                                <tr><td style="padding: 10px; border-bottom: 1px solid #dee2e6;"><b>مندوب المبيعات:</b></td><td style="padding: 10px; border-bottom: 1px solid #dee2e6;">{doc.owner}</td></tr>
                                <tr><td style="padding: 10px; border-bottom: 1px solid #dee2e6;"><b>اسم العميل:</b></td><td style="padding: 10px; border-bottom: 1px solid #dee2e6; font-weight: bold;">{doc.customer_name}</td></tr>
                                <tr><td style="padding: 10px; border-bottom: 1px solid #dee2e6;"><b>إجمالي الطلبية:</b></td><td style="padding: 10px; border-bottom: 1px solid #dee2e6; color: green; font-weight: bold;">{doc.grand_total:,.2f} جنيه</td></tr>
                                <tr><td style="padding: 10px;"><b>سقف الائتمان المتاح:</b></td><td style="padding: 10px; color: red; font-weight: bold;">{credit_limit:,.2f} جنيه</td></tr>
                            </table>
                            <h4 style="color: #333; margin-top: 30px; border-bottom: 1px solid #eee; padding-bottom: 5px;">تفاصيل الأصناف:</h4>
                            <table style="width: 100%; border-collapse: collapse;">
                                <thead>
                                    <tr style="background: #e9ecef; color: #495057;">
                                        <th style="border: 1px solid #dee2e6; padding: 10px; text-align: right;">المنتج</th>
                                        <th style="border: 1px solid #dee2e6; padding: 10px; text-align: center;">الكمية</th>
                                        <th style="border: 1px solid #dee2e6; padding: 10px; text-align: center;">السعر</th>
                                        <th style="border: 1px solid #dee2e6; padding: 10px; text-align: center;">الإجمالي</th>
                                    </tr>
                                </thead>
                                <tbody>{items_html}</tbody>
                            </table>
                            {action_buttons_html}
                            <p style="margin-top: 30px; text-align: center; color: #777; font-size: 12px;">هذه رسالة آلية من نظام إدارة موارد المؤسسة (ERPNext). برجاء عدم الرد على هذا البريد.</p>
                        </div>
                    </div>
                </div>
                """
                frappe.sendmail(recipients=[recipient], subject=subject, message=html_message, now=True)
    '''
    
    s_doc = frappe.get_doc('Server Script', 'الأتمتة الشاملة لطلبات المبيعات')
    s_doc.script = new_script
    s_doc.save()
    print("Updated successfully")
    