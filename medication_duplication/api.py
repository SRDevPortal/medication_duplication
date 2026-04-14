import frappe

@frappe.whitelist()
def get_last_encounter_medications(patient):
    """
    Returns the drug prescriptions from the last encounter that has medications.
    """
    if not patient:
        return {}
        
    last_encounter = frappe.db.get_value(
        "Patient Encounter",
        {
            "patient": patient,
            "docstatus": ["!=", 2],
        },
        "name",
        order_by="creation desc"
    )

    if not last_encounter:
        # Check if there are ANY encounters for the patient, and find the last one with medications?
        # A broader search
        encounters = frappe.get_all(
            "Patient Encounter",
            filters={"patient": patient, "docstatus": ["!=", 2]},
            order_by="creation desc",
            pluck="name"
        )
    else:
        encounters = [last_encounter]
        
    # We will search the most recent encounter that actually has medications
    if not encounters:
        return {}
        
    # Try to find recent encounter with medications
    target_encounter = None
    for encounter_name in encounters:
        doc = frappe.get_doc("Patient Encounter", encounter_name)
        has_meds = len(doc.get("drug_prescription", [])) > 0 \
            or len(doc.get("sr_homeopathy_drug_prescription", [])) > 0 \
            or len(doc.get("sr_allopathy_drug_prescription", [])) > 0
            
        if has_meds:
            target_encounter = doc
            break

    if not target_encounter:
        return {}
        
    def _clean_row(row):
        d = row.as_dict()
        for k in ["name", "owner", "creation", "modified", "modified_by", "parent", "parentfield", "parenttype", "idx"]:
            d.pop(k, None)
        return d
    
    return {
        "drug_prescription": [_clean_row(r) for r in target_encounter.get("drug_prescription", [])],
        "sr_homeopathy_drug_prescription": [_clean_row(r) for r in target_encounter.get("sr_homeopathy_drug_prescription", [])],
        "sr_allopathy_drug_prescription": [_clean_row(r) for r in target_encounter.get("sr_allopathy_drug_prescription", [])],
        "encounter_id": target_encounter.name
    }
