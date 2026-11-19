from __future__ import unicode_literals
import frappe
import erpnext
from frappe.utils import flt, cstr, cint, comma_and, get_last_day
from frappe import _

def post_sws_member_contribution():
	li = frappe.db.sql("""select ss.company, ss.branch, ss.cost_center,
			ss.employee, ss.fiscal_year, ss.month, sd.registration_fee, 
			sd.contribution, ss.name 
		from `tabSalary Slip` ss, `tabSalary Detail` sd
		where ss.fiscal_year in ('2022','2023')
		and ss.docstatus = 1
		and ss.name = sd.parent
		and sd.salary_component = 'TSWF'
		and not exists(select 1 from `tabMember Contribution` mc
			where mc.voucher_no = ss.name and mc.docstatus = 1)
		""", as_dict=True)
	counter = 0
	tot_count = len(li)
	for d in li:
		counter += 1
		print(str(counter).rjust(len(str(tot_count))," ")+'/'+str(tot_count),d.employee,d.name,d.registration_fee,d.contribution)
		doc = frappe.new_doc("Member Contribution")
		posting_date = str(d.fiscal_year) + '-' +str(d.month) + '-' + "01"
		doc.company = d.company
		doc.posting_date = get_last_day(posting_date)
		doc.branch = d.branch
		doc.cost_center = d.cost_center
		doc.employee = d.employee
		doc.fiscal_year = d.fiscal_year
		doc.month = d.month
		doc.registration_fee = d.registration_fee
		doc.contribution = d.contribution
		doc.voucher_type = "Salary Slip"
		doc.voucher_no = d.name
		doc.flags.ignore_permissions = 1
		doc.is_refundable = 1
		doc.submit()
		if (counter % 50) == 0:
			frappe.db.commit()
	frappe.db.commit()