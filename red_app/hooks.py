app_name = "red_app"
app_title = "Red App"
app_publisher = "Redtch"
app_description = "Red App"
app_email = "info@redtch.com"
app_license = "mit"

fixtures = [
    # ─── Custom Fields ────────────────────────────────────────────────────────
    {"dt": "Custom Field", "filters": [[
        "dt", "in", [
            "Sales Invoice", "Sales Order", "Purchase Invoice", "Purchase Invoice Item", "Purchase Order",
            "Payment Entry", "Customer", "Supplier", "Item", "Employee",
            "Salary Slip", "Journal Entry", "Delivery Note", "Purchase Receipt", "Company"
        ]
    ]]},

    # ─── Property Setters ─────────────────────────────────────────────────────
    {"dt": "Property Setter", "or_filters": [[
        "doc_type", "in", [
            "Sales Invoice", "Sales Order", "Purchase Invoice", "Purchase Order",
            "Payment Entry", "Customer", "Supplier", "Item", "Employee",
            "Salary Slip", "Journal Entry", "Delivery Note", "Purchase Receipt",
            "POS Invoice", "Quotation", "Stock Reconciliation"
        ]
    ], [
        "name", "in", ["Sales Invoice Item-discount_account-hidden", "Sales Invoice Item-discount_account-mandatory_depends_on"]
    ]]},

# ─── Client Scripts ───────────────────────────────────────────────────────
    {"dt": "Price List", "filters": [["name", "in", ["سعر الشراء", "سعر البيع", "سعر الجملة", "سعر نصف الجملة"]]]},

    "Client Script",

    # ─── Server Scripts ───────────────────────────────────────────────────────
    "Server Script",

    # ─── Workflows ────────────────────────────────────────────────────────────
    "Workflow",
    "Workflow Action Master",
    "Workflow State",

    # ─── Roles ────────────────────────────────────────────────────────────────
    "Role",

    # ─── Print Formats ────────────────────────────────────────────────────────
    "Print Format",

    # ─── Letter Heads ─────────────────────────────────────────────────────────
    "Letter Head",

    # ─── Module Profiles ──────────────────────────────────────────────────────
    "Module Profile",

    # ─── Salary Components ────────────────────────────────────────────────────
    "Salary Component",

    # ─── Reports ──────────────────────────────────────────────────────────────
    "Report",
    {"dt": "Custom Sidebar", "filters": [["module", "=", "Stock"], ["user", "=", ""]]},

    # ─── Workspaces ───────────────────────────────────────────────────────────
    {"dt": "Workspace", "filters": [["module", "=", "Red App"]]},
    {"dt": "Workspace Sidebar", "filters": [["module", "=", "Red App"]]},

]

doctype_list_js = {
    "Customer": "public/js/customer_list.js",
    "Sales Invoice": "public/js/sales_invoice_list.js",
}

doctype_js = {
    "Sales Invoice": "public/js/sales_invoice_direct_ui.js",
    "Purchase Invoice": "public/js/purchase_invoice_company_filters.js",
}


app_include_js = ["/assets/red_app/js/report_customer_titles.js?v=1"]


doc_events = {
    "Notification Log": {
        "after_insert": "red_app.fcm.on_notification_log_inserted"
    },
    "Workflow Action": {
        "after_insert": "red_app.field_delivery.action_created",
        "on_update": "red_app.field_delivery.action_updated",
    },
    "Sales Order": {
        "before_validate": [
            "red_app.workflow_routing.route_document",
            "red_app.location_map.sync_location",
        ],
        "validate": "red_app.sales_team.ensure_sales_team",
        "on_update": "red_app.field_delivery.updated",
        "on_update_after_submit": "red_app.field_delivery.updated",
    },
    "Sales Invoice": {
        "before_validate": [
            "red_app.workflow_routing.route_document",
            "red_app.location_map.sync_location",
        ],
        "validate": [
            "red_app.sales_team.ensure_sales_team",
            "red_app.document_controls.validate_paper_invoice_number",
            "red_app.document_controls.validate_customer_credit_policy",
        ],
        "on_update": "red_app.field_delivery.updated",
        "on_update_after_submit": "red_app.field_delivery.updated",
    },
    "Purchase Invoice": {
        "before_validate": "red_app.purchase_item_discounts.apply_purchase_item_discounts",
        "validate": "red_app.document_controls.validate_purchase_invoice_number",
        "on_submit": "red_app.purchase_item_discounts.sync_discount_registers",
        "on_cancel": "red_app.purchase_item_discounts.cancel_discount_registers",
    },
    "Customer": {
        "before_validate": "red_app.workflow_routing.route_document",
        "after_insert": [
            "red_app.customer_workflow.after_insert",
            "red_app.office_customer_access.share_customer_with_offices",
        ],
        "validate": "red_app.customer_workflow.sync_disabled",
        "on_update": "red_app.field_delivery.updated",
    },
    "User": {
        "after_insert": "red_app.office_customer_access.share_existing_customers_with_offices",
        "on_update": "red_app.office_customer_access.share_existing_customers_with_offices",
    },
    "Material Request": {
        "before_validate": "red_app.workflow_routing.route_document",
        "on_update": "red_app.field_delivery.updated",
        "on_update_after_submit": "red_app.field_delivery.updated",
    },
    "Issue": {
        "on_update": "red_app.issue_notifications.notify_issue_updated"
    },
    "Comment": {
        "after_insert": "red_app.issue_notifications.notify_issue_comment"
    },
    "File": {
        "after_insert": "red_app.issue_notifications.notify_issue_attachment"
    },
}

doc_events.update({
    "Stock Entry": {"on_submit": "red_app.field_delivery.stock_submitted"},
})
permission_query_conditions = {"Expense Claim": "red_app.mobile_permissions.expense_query"}
has_permission = {"Expense Claim": "red_app.mobile_permissions.expense_permission"}
after_migrate = "red_app.setup.after_migrate"

override_whitelisted_methods = {
    "erpnext.setup.utils.get_exchange_rate": "red_app.exchange_rates.get_exchange_rate",
}


permission_query_conditions.setdefault('Customer', 'red_app.customer_visibility.customer_query')
has_permission.setdefault('Customer', 'red_app.customer_visibility.customer_has_permission')

# Field staff may only read their assigned vehicle and its logs.
has_permission["Vehicle"] = "red_app.field_vehicle_access.vehicle_permission"
has_permission["Vehicle Log"] = "red_app.field_vehicle_access.vehicle_permission"
permission_query_conditions["Vehicle Log"] = "red_app.field_vehicle_access.log_query"

before_request = ["red_app.field_operations.guard_desk"]
doc_events.setdefault("Customer Visit", {})["before_insert"] = "red_app.field_operations.before_visit"
permission_query_conditions["Customer"] = "red_app.field_operations.customer_query"
has_permission["Customer"] = "red_app.field_operations.customer_permission"


extend_doctype_class = {
    "Report": ["red_app.inventory_report_permissions.InventoryReportMixin"],
}


override_whitelisted_methods["frappe.desk.query_report.get_script"] = (
    "red_app.inventory_report_permissions.get_script"
)
