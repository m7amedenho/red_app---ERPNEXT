
import frappe
import requests

def run():
    ip = "192.168.2.6"
    port = "80"
    username = "mhamed"
    password = "!@#$4321"
    
    url = f"http://{ip}:{port}/api-token-auth/"
    payload = {"username": username, "password": password}
    
    resp = requests.post(url, json=payload, timeout=10)
    if resp.status_code == 200:
        token = resp.json().get("token")
        
        # Save to Frappe
        frappe.db.set_single_value("ZKTeco Config", "server_ip", ip)
        frappe.db.set_single_value("ZKTeco Config", "server_port", port)
        frappe.db.set_single_value("ZKTeco Config", "username", username)
        frappe.db.set_single_value("ZKTeco Config", "password", password)
        frappe.db.set_single_value("ZKTeco Config", "token", token)
        frappe.db.commit()
        print(f"Success! Token saved: {token}")
    else:
        print(f"Failed. {resp.status_code}: {resp.text}")
