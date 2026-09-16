def run():
    
    import frappe
    import json
    
    invoice_name = 'ACC-SINV-2026-00012'
    try:
        doc = frappe.get_doc('Sales Invoice', invoice_name)
        
        print("grand_total:", doc.grand_total)
        print("outstanding_amount:", doc.outstanding_amount)
        print("paid_amount:", doc.paid_amount)
        print("base_change_amount:", getattr(doc, 'base_change_amount', 0))
        print("write_off_amount:", getattr(doc, 'write_off_amount', 0))
        print("is_pos:", doc.is_pos)
        print("customer:", doc.customer)
        print("status:", doc.status)
        print("docstatus:", doc.docstatus)
        
        payments = []
        for p in doc.payments:
            payments.append({'mode_of_payment': p.mode_of_payment, 'amount': p.amount})
        print("payments:", payments)
        
        # Check related Payment Entries
        pes = frappe.get_all('Payment Entry Reference', filters={'reference_name': invoice_name}, fields=['parent', 'allocated_amount'])
        for pe in pes:
            pe_doc = frappe.get_doc('Payment Entry', pe.parent)
            print(f"Payment Entry: {pe.parent} | paid_amount: {pe_doc.paid_amount} | unallocated_amount: {pe_doc.unallocated_amount} | allocated to this invoice: {pe.allocated_amount}")
    
        # Check GL Entries
        gles = frappe.get_all('GL Entry', filters={'voucher_no': invoice_name, 'is_cancelled': 0}, fields=['account', 'debit', 'credit', 'party_type', 'party'])
        print("GL Entries:")
        for gle in gles:
            print(f"  {gle.account}: Debit {gle.debit} | Credit {gle.credit} | Party {gle.party}")
            
    except Exception as e:
        print(e)
    