import frappe
from erpnext.accounts.party import get_party_details
from erpnext.accounts.utils import get_balance_on

def execute():
    frappe.init(site='app.alexasfor.com')
    frappe.connect()
    
    # Get a real customer and company
    customer = frappe.db.get_value("Customer", {}, "name")
    company = frappe.db.get_value("Company", {}, "name")
    
    print(f"Testing for Customer: {customer}, Company: {company}")
    
    details = get_party_details(customer, party_type="Customer", company=company)
    print("Credit Limit from get_party_details:", details.get('credit_limit'))
    
    balance = get_balance_on(party_type="Customer", party=customer, company=company)
    print("Balance from get_balance_on:", balance)

