app_name = "red_app"
app_title = "Red App"
app_publisher = "Red Technology"
app_description = "نظام Red Technology لإدارة شركات التوزيع"
app_email = "m7amedenho@hotmail.com"
app_license = "gpl-3.0"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "red_app",
# 		"logo": "/assets/red_app/logo.png",
# 		"title": "Red App",
# 		"route": "/red_app",
# 		"has_permission": "red_app.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/red_app/css/red_app.css"
app_include_js = "/assets/red_app/js/red_app.js"

# include js, css files in header of web template
# web_include_css = "/assets/red_app/css/red_app.css"
# web_include_js = "/assets/red_app/js/red_app.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "red_app/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "red_app/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "red_app.utils.jinja_methods",
# 	"filters": "red_app.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "red_app.install.before_install"
# after_install = "red_app.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "red_app.uninstall.before_uninstall"
# after_uninstall = "red_app.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "red_app.utils.before_app_install"
# after_app_install = "red_app.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "red_app.utils.before_app_uninstall"
# after_app_uninstall = "red_app.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "red_app.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "red_app.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"red_app.tasks.all"
# 	],
# 	"daily": [
# 		"red_app.tasks.daily"
# 	],
# 	"hourly": [
# 		"red_app.tasks.hourly"
# 	],
# 	"weekly": [
# 		"red_app.tasks.weekly"
# 	],
# 	"monthly": [
# 		"red_app.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "red_app.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "red_app.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "red_app.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "red_app.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["red_app.utils.before_request"]
# after_request = ["red_app.utils.after_request"]

# Job Events
# ----------
# before_job = ["red_app.utils.before_job"]
# after_job = ["red_app.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"red_app.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

permission_query_conditions = {
    "Treasury": "red_app.red_app.doctype.treasury.treasury.get_permission_query_conditions"
}

fixtures = [
    # Safety net against an ERPNext reinstall/wipe: everything here is a
    # real business customization living only in the database, not in any
    # app's own source code, so nothing outside this list would survive
    # `bench uninstall-app erpnext` + reinstall. `bench migrate` re-syncs
    # all of these from this app's fixtures folder automatically. No
    # `filters` on most of these deliberately — better to capture
    # everything (including a few rows that may technically belong to
    # another installed app's own install) than risk silently missing one
    # of ours.
    {"doctype": "Client Script"},
    {"doctype": "Server Script"},
    {"doctype": "Custom Field"},
    {"doctype": "Property Setter"},
    {"doctype": "Custom DocPerm"},
    {"doctype": "Workflow"},
    {
        "doctype": "DocType",
        "filters": [["custom", "=", 1], ["name", "=", "Customer Visit"]]
    },
    {
        "doctype": "Print Format",
        "filters": [["standard", "=", "No"]],
    },
    {
        "doctype": "Letter Head",
        "filters": [["name", "in", ["الترويسة الرئيسية", "Company Letterhead - Grey", "Company Letterhead"]]],
    },
    {
        "doctype": "Report",
        "filters": [["is_standard", "=", "No"]],
    },
    {
        "doctype": "Workspace Sidebar",
        "filters": [["name", "in", ["Stock", "Financial Reports", "Selling", "Buying", "Expenses", "المندوبين"]]],
    },
    {
        # Workspace.roles (Has Role child table) controls WHICH USERS SEE
        # this workspace at all in the sidebar — no filter, all 29 tracked,
        # since this is now the main access-control layer keeping each role
        # scoped to only the workspaces it actually needs.
        "doctype": "Workspace",
    },
    {
        # Controls the legacy Desktop Icons module grid — separate
        # mechanism from Workspace.roles above (that's the sidebar, this
        # is the home-screen icon grid). Both must persist for a user's
        # visibility to actually be scoped correctly.
        "doctype": "Module Profile",
    },
    {
        # Custom deduction component for long-term employee advances
        # (paired with a recurring Additional Salary per employee — that
        # part is business data, not a fixture, created per real advance).
        "doctype": "Salary Component",
        "filters": [["name", "=", "سلفة طويلة الأجل"]],
    },
    {
        "doctype": "Role",
        "filters": [
            [
                "name",
                "in",
                [
                    "WF - Sales Rep",
                    "WF - Region Manager",
                    "WF - General Manager",
                    "WF - Accounts Manager",
                    "Field Sales Rep",
                    "Region Manager",
                    "Pesticides Accounts User",
                    "Seeds Warehouse User",
                    "Nursery Warehouse User",
                    "Tower Office User",
                ],
            ]
        ],
    },
]

doc_events = {
	"Notification Log": {
		"after_insert": "red_app.fcm.on_notification_log_inserted"
	}
}

doctype_list_js = {"Sales Invoice": "public/js/sales_invoice_list.js"}
