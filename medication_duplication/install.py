import frappe

DT = "Patient Encounter"
FIELDNAME = "sr_load_last_encounter"


def after_install():
    _create_load_button_field()


def after_migrate():
    _create_load_button_field()


def _create_load_button_field():
    """
    Add a dedicated Button field to Patient Encounter so that
    medication_duplication can trigger independently of sr_medication_template.

    Placing logic:
      1. Prefer to sit right after sr_medication_template (added by sriaas_clinic).
      2. Fall back to sb_drug_prescription (standard Healthcare field) if
         sr_medication_template is not present on this site.
    """
    if frappe.db.exists("Custom Field", {"dt": DT, "fieldname": FIELDNAME}):
        return  # already installed, nothing to do

    insert_after = _resolve_insert_after()

    cf = frappe.get_doc({
        "doctype": "Custom Field",
        "dt": DT,
        "module": "Medication Duplication",
        "fieldname": FIELDNAME,
        "label": "Load Last Encounter Medications",
        "fieldtype": "Button",
        "insert_after": insert_after,
    })
    cf.insert(ignore_permissions=True)
    frappe.db.commit()
    frappe.logger().info(
        f"[medication_duplication] Custom Button '{FIELDNAME}' created on {DT}."
    )


def _resolve_insert_after():
    """
    Returns the fieldname to insert the button after.
    Checks Custom Fields first, then standard meta fields.
    """
    preferred = "sr_medication_template"
    fallback = "sb_drug_prescription"

    # Check if it exists as a custom field
    if frappe.db.exists("Custom Field", {"dt": DT, "fieldname": preferred}):
        return preferred

    # Check if it exists as a standard meta field
    try:
        meta = frappe.get_meta(DT)
        if meta.get_field(preferred):
            return preferred
    except Exception:
        pass

    return fallback
