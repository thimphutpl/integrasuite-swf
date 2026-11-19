# Copyright (c) 2015, Frappe Technologies Pvt. Ltd. and Contributors
# License: GNU General Public License v3. See license.txt

from __future__ import unicode_literals
import frappe
import erpnext
from frappe.utils import flt, cstr, cint, comma_and
from frappe import _

def make_gl_entries(gl_map, cancel=False, merge_entries=True, from_repost=False):
	if gl_map:
		if not cancel:
			gl_map = process_gl_map(gl_map, merge_entries)
			if gl_map and len(gl_map) > 1:
				save_entries(gl_map, from_repost)
			else:
				frappe.throw(
					_("Incorrect number of Ledger Entries found. You might have selected a wrong Account in the transaction."))
		else:
			delete_gl_entries(gl_map)

def process_gl_map(gl_map, merge_entries=True):
	if merge_entries:
		gl_map = merge_similar_entries(gl_map)
	for entry in gl_map:
		# toggle debit, credit if negative entry
		if flt(entry.debit) < 0:
			entry.credit = flt(entry.credit) - flt(entry.debit)
			entry.debit = 0.0

		if flt(entry.credit) < 0:
			entry.debit = flt(entry.debit) - flt(entry.credit)
			entry.credit = 0.0

	return gl_map

def merge_similar_entries(gl_map):
	merged_gl_map = []
	for entry in gl_map:
		# if there is already an entry in this account then just add it
		# to that entry
		same_head = check_if_in_list(entry, merged_gl_map)
		if same_head:
			same_head.debit = flt(same_head.debit) + flt(entry.debit)
			same_head.credit = flt(same_head.credit) + flt(entry.credit)
		else:
			merged_gl_map.append(entry)

	company = gl_map[0].company if gl_map else erpnext.get_default_company()
	precision = 2

	# filter zero debit and credit entries
	merged_gl_map = filter(lambda x: flt(x.debit, precision) != 0 or flt(
		x.credit, precision) != 0, merged_gl_map)
	merged_gl_map = list(merged_gl_map)

	return merged_gl_map

def check_if_in_list(gle, gl_map):
	account_head_fieldnames = ['party_type', 'party', 'cost_center']

	for e in gl_map:
		same_head = True
		if e.account != gle.account:
			same_head = False

		for fieldname in account_head_fieldnames:
			if cstr(e.get(fieldname)) != cstr(gle.get(fieldname)):
				same_head = False

		if same_head:
			return e

def save_entries(gl_map, from_repost=False):
	round_off_debit_credit(gl_map)
	for entry in gl_map:
		make_entry(entry, from_repost)

def round_off_debit_credit(gl_map):
	precision = 2

	debit_credit_diff = 0.0
	for entry in gl_map:
		entry.debit = flt(entry.debit, precision)
		entry.credit = flt(entry.credit, precision)
		debit_credit_diff += entry.debit - entry.credit

	debit_credit_diff = flt(debit_credit_diff, precision)

	if abs(debit_credit_diff):
		frappe.throw(_("Debit and Credit not equal for {0} #{1}. Difference is {2}.")
					.format(gl_map[0].voucher_type, gl_map[0].voucher_no, debit_credit_diff))

def make_entry(args, from_repost=False):
	gle = frappe.new_doc("SWS GL Entry")
	gle.update(args)
	gle.flags.ignore_permissions = 1
	gle.flags.from_repost = from_repost
	gle.validate()
	gle.db_insert()
	gle.run_method("on_update_with_args", from_repost)
	gle.flags.ignore_validate = True
	gle.submit()

def delete_gl_entries(gl_entries=None, voucher_type=None, voucher_no=None):
	frappe.db.sql("""delete from `tabSWS GL Entry` where voucher_type=%s and voucher_no=%s""",
				(voucher_type or gl_entries[0]["voucher_type"], voucher_no or gl_entries[0]["voucher_no"]))
