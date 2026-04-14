import frappe

@frappe.whitelist()
def get_last_encounter_medications(patient):
    """
    Returns drug prescriptions AND scalar clinical fields from the most recent
    encounter that contains medications for the given patient.
    """
    if not patient:
        return {}

    # Fetch all non-cancelled encounters for this patient, newest first
    encounters = frappe.get_all(
        "Patient Encounter",
        filters={"patient": patient, "docstatus": ["!=", 2]},
        order_by="creation desc",
        pluck="name"
    )

    if not encounters:
        return {}

    # Iterate to find the most recent encounter that has at least one medication
    target_encounter = None
    for encounter_name in encounters:
        doc = frappe.get_doc("Patient Encounter", encounter_name)
        has_meds = (
            len(doc.get("drug_prescription", [])) > 0
            or len(doc.get("sr_homeopathy_drug_prescription", [])) > 0
            or len(doc.get("sr_allopathy_drug_prescription", [])) > 0
        )
        if has_meds:
            target_encounter = doc
            break

    if not target_encounter:
        return {}

    def _clean_row(row):
        d = row.as_dict()
        # Strip all metadata/system fields so they don't bleed into the new encounter
        for k in [
            "name", "owner", "creation", "modified", "modified_by",
            "parent", "parentfield", "parenttype", "idx",
            "docstatus", "amended_from", "doctype"
        ]:
            d.pop(k, None)
        return d

    def _scalar(field):
        """Return value only if non-empty, else None."""
        val = target_encounter.get(field)
        return val if val else None

    result = {
        # --- Child tables ---
        "drug_prescription": [
            _clean_row(r) for r in target_encounter.get("drug_prescription", [])
        ],
        "sr_homeopathy_drug_prescription": [
            _clean_row(r) for r in target_encounter.get("sr_homeopathy_drug_prescription", [])
        ],
        "sr_allopathy_drug_prescription": [
            _clean_row(r) for r in target_encounter.get("sr_allopathy_drug_prescription", [])
        ],
        # --- Source reference ---
        "encounter_id": target_encounter.name,
    }

    # --- Scalar fields: only include when non-empty ---
    for field in [
        "sr_medication_template",
        "sr_ayurvedic_practitioner",
        "sr_homeopathy_practitioner",
        "sr_allopathy_practitioner",
        "sr_pe_instruction",
    ]:
        value = _scalar(field)
        if value is not None:
            result[field] = value

    return result
