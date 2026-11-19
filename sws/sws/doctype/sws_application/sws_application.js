// Copyright (c) 2023, Frappe Technologies Pvt. Ltd. and contributors
// For license information, please see license.txt

cur_frm.add_fetch("employee", "employee_name", "employee_name")

frappe.ui.form.on('SWS Application', {
	refresh: function(frm) {
		if(!frm.doc.posting_date) {
			frm.set_value("posting_date", get_today())
		}
	}
});
frappe.ui.form.on('SWS Application Item', {
	sws_event: function(frm, cdt, cdn) {
                var row = locals[cdt][cdn];
                if(!row.reference_document){
                        frappe.throw("Please select reference document first.")
                }
                if(row.sws_event == "" || row.sws_event == null){
                        frappe.model.set_value(cdt, cdn, "claim_amount",null);
                        frm.model.set_value(cdt, cdn, "amount", null);
                }
                frappe.call({
                        method: "sws.sws.doctype.sws_application.sws_application.get_event_amount",
                        args: {"sws_event":row.sws_event, "reference":row.reference_document, "employee":frm.doc.employee},
                        callback: function(r){
                                if(r.message){
                                        console.log(r.message)
                                        frappe.model.set_value(cdt, cdn, "claim_amount", r.message[0]['amount']);
                                        frappe.model.set_value(cdt, cdn, "amount", r.message[0]['amount']);
                                        frm.refresh_field("claim_amount");
                                        frm.refresh_field("amount");
                                }
                        }
                })
	},
});

cur_frm.fields_dict["items"].grid
    .get_field("reference_document").get_query = function(doc, cdt, cdn) {
        return {
            query: "sws.sws.doctype.sws_application.sws_application.filter_sws_member_item",
            filters: {
                employee: doc.employee
            }
        };
    };

    frappe.ui.form.on("SWS Application Item", {
        async reference_document(frm, cdt, cdn) {
            const row = locals[cdt][cdn];
    
            await frappe.model.set_value(cdt, cdn, {
                relationship: "",
                cid_no: "",
                full_name: ""
            });
    
            if (!row.reference_document || !frm.doc.employee) {
                return;
            }
    
            const reference = row.reference_document;
    
            const r = await frappe.call({
                method: "sws.sws.doctype.sws_application.sws_application.get_member_details",
                args: {
                    reference: reference,
                    employee: frm.doc.employee
                }
            });
    
            if (r.message && row.reference_document === reference) {
                await frappe.model.set_value(cdt, cdn, r.message);
            }
        }
    });