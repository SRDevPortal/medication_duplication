frappe.ui.form.on('Patient Encounter', {
    sr_medication_template(frm) {
        if (frm.doc.sr_medication_template === "Previous Visit Medications") {
            if (!frm.doc.patient) {
                frappe.msgprint(__("Please select a Patient first."));
                frm.set_value("sr_medication_template", "");
                return;
            }

            // Small delay to allow standard template loader to fail/clear first
            setTimeout(() => {
                frappe.call({
                    method: "medication_duplication.api.get_last_encounter_medications",
                    args: { patient: frm.doc.patient },
                    callback: function(r) {
                        if (!r.message || Object.keys(r.message).length === 0) {
                            frappe.msgprint(__("No previous medications found for this patient."));
                            return;
                        }

                        let data = r.message;
                        let added = false;

                        // Function to map child tables dynamically
                        const add_rows = (source_table_name, target_table_field) => {
                            if (data[source_table_name] && data[source_table_name].length > 0) {
                                frm.clear_table(target_table_field);
                                data[source_table_name].forEach(row => {
                                    let new_row = frm.add_child(target_table_field);
                                    Object.keys(row).forEach(key => {
                                        if (key !== "name" && frappe.meta.has_field(new_row.doctype, key)) {
                                            new_row[key] = row[key];
                                        }
                                    });
                                });
                                frm.refresh_field(target_table_field);
                                added = true;
                            }
                        };

                        add_rows("drug_prescription", "drug_prescription");
                        add_rows("sr_homeopathy_drug_prescription", "sr_homeopathy_drug_prescription");
                        add_rows("sr_allopathy_drug_prescription", "sr_allopathy_drug_prescription");

                        if (added) {
                            frappe.show_alert({
                                message: __("Medicines loaded from Encounter: ") + data.encounter_id,
                                indicator: 'green'
                            });
                        } else {
                            frappe.msgprint(__("No previous medications found for this patient."));
                        }
                    }
                });
            }, 800);
        }
    }
});
