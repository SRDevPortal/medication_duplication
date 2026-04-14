// Patient Encounter — Load medications from the patient's LAST encounter
// Triggered by the dedicated Button field: sr_load_last_encounter
// This is completely independent of sr_medication_template (owned by sriaas_clinic).

frappe.ui.form.on('Patient Encounter', {

    sr_load_last_encounter(frm) {
        // Guard: patient must be selected first
        if (!frm.doc.patient) {
            frappe.msgprint(__("Please select a Patient first."));
            return;
        }

        const has_existing_meds = (
            (frm.doc.drug_prescription && frm.doc.drug_prescription.length > 0) ||
            (frm.doc.sr_homeopathy_drug_prescription && frm.doc.sr_homeopathy_drug_prescription.length > 0) ||
            (frm.doc.sr_allopathy_drug_prescription && frm.doc.sr_allopathy_drug_prescription.length > 0)
        );

        const load_medications = () => {
            frappe.call({
                method: "medication_duplication.api.get_last_encounter_medications",
                args: { patient: frm.doc.patient },
                freeze: true,
                freeze_message: __("Loading medications from last encounter…"),
                callback(r) {
                    if (!r.message || Object.keys(r.message).length === 0) {
                        frappe.msgprint(__("No previous medications found for this patient."));
                        return;
                    }

                    const data = r.message;
                    let meds_added = false;

                    // ── Child tables ────────────────────────────────────────────────────
                    // Resolves child doctype via grid (reliable) or meta fallback
                    // to avoid new_row.doctype being undefined.

                    const add_rows = (source_key, target_field) => {
                        if (!data[source_key] || data[source_key].length === 0) return;
                        if (!frm.fields_dict[target_field]) return;

                        frm.clear_table(target_field);

                        const grid = frm.fields_dict[target_field].grid;
                        const child_doctype = (grid && grid.doctype)
                            || (frappe.meta.get_field(frm.doc.doctype, target_field) || {}).options;

                        data[source_key].forEach(row => {
                            const new_row = frm.add_child(target_field);
                            Object.keys(row).forEach(key => {
                                if (
                                    key !== "name" &&
                                    child_doctype &&
                                    frappe.meta.has_field(child_doctype, key)
                                ) {
                                    new_row[key] = row[key];
                                }
                            });
                        });

                        frm.refresh_field(target_field);
                        meds_added = true;
                    };

                    add_rows("drug_prescription",               "drug_prescription");
                    add_rows("sr_homeopathy_drug_prescription", "sr_homeopathy_drug_prescription");
                    add_rows("sr_allopathy_drug_prescription",  "sr_allopathy_drug_prescription");

                    // ── Scalar fields ───────────────────────────────────────────────────

                    const set_scalar_fields = () => {

                        // sr_medication_template: assign SILENTLY via direct doc write
                        // to avoid triggering sriaas_clinic's encounter_medication_template.js
                        // handler which would reload medications from the template and overwrite
                        // everything we just copied.
                        if (data.sr_medication_template && frm.fields_dict["sr_medication_template"]) {
                            frm.doc.sr_medication_template = data.sr_medication_template;
                            frm.refresh_field("sr_medication_template");
                        }

                        // Practitioner links: use set_value() so Frappe's fetch_from
                        // automatically populates the read-only name / reg sibling fields.
                        const practitioner_fields = [
                            "sr_ayurvedic_practitioner",
                            "sr_homeopathy_practitioner",
                            "sr_allopathy_practitioner",
                        ];
                        practitioner_fields.forEach(field => {
                            if (data[field] && frm.fields_dict[field]) {
                                frm.set_value(field, data[field]);
                            }
                        });

                        // Instruction text
                        if (data.sr_pe_instruction && frm.fields_dict["sr_pe_instruction"]) {
                            frm.set_value("sr_pe_instruction", data.sr_pe_instruction);
                        }
                    };

                    set_scalar_fields();

                    // ── Alert ───────────────────────────────────────────────────────────

                    if (meds_added) {
                        frappe.show_alert({
                            message: __("Medications & practitioner info loaded from Encounter: ") + data.encounter_id,
                            indicator: "green"
                        });
                    } else {
                        frappe.msgprint(__("No previous medications found for this patient."));
                    }
                }
            });
        };

        if (has_existing_meds) {
            frappe.confirm(
                __("This will replace existing medications on this form. Do you want to continue?"),
                load_medications  // confirmed
                // cancelled → do nothing
            );
        } else {
            load_medications();
        }
    }

});
