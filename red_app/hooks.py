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
            "Sales Invoice", "Sales Order", "Purchase Invoice", "Purchase Order",
            "Payment Entry", "Customer", "Supplier", "Item", "Employee",
            "Salary Slip", "Journal Entry", "Delivery Note", "Purchase Receipt"
        ]
    ]]},

    # ─── Property Setters ─────────────────────────────────────────────────────
    {"dt": "Property Setter", "filters": [[
        "doc_type", "in", [
            "Sales Invoice", "Sales Order", "Purchase Invoice", "Purchase Order",
            "Payment Entry", "Customer", "Supplier", "Item", "Employee",
            "Salary Slip", "Journal Entry", "Delivery Note", "Purchase Receipt"
        ]
    ]]},

    # ─── Customize Form (field-level customizations) ────────────────────────
    {"dt": "Customize Form", "filters": [[
        "name", "in", [
            "Sales Invoice", "Sales Order", "Purchase Invoice", "Purchase Order",
            "Payment Entry", "Customer", "Supplier", "Item", "Employee",
            "Salary Slip", "Journal Entry", "Delivery Note", "Purchase Receipt"
        ]
    ]]},

    # ─── Client Scripts ───────────────────────────────────────────────────────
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

    # ─── Workspaces & Sidebar ─────────────────────────────────────────────────
    "Workspace",
    {"dt": "Workspace Sidebar", "filters": [[
        "name", "in", [
            'Stock', 'Buying', 'Selling', 'Financial Reports', 'Expenses',
            'User Logs', 'Legal Management', 'Organization', 'Accounts Setup',
            'Payments', 'Subcontracting', 'ERPNext Settings', 'Home',
            'Integrations', 'Tax & Benefits', 'Shift & Attendance', 'Payroll',
            'Recruitment', 'HR Setup', 'Taxes', 'Banking', 'Budget',
            'Share Management', 'Subscription', 'Automation', 'Manufacturing',
            'My Workspaces', 'Printing', 'Data', 'Website', 'Users', 'System',
            'Support', 'Quality', 'Projects', 'Performance', 'Leaves',
            'Tenure', 'Email', 'CRM', 'Build', 'Assets', 'Invoicing'
        ]
    ]]},
]
