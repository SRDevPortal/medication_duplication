import frappe

def create_template():
    if not frappe.db.exists("SR Medication Template", "Previous Visit Medications"):
        doc = frappe.new_doc("SR Medication Template")
        doc.sr_template_name = "Previous Visit Medications"
        doc.is_active = 1
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        print("Created Previous Visit Medications template")
    else:
        print("Template already exists")
