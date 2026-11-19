from __future__ import unicode_literals
import frappe
from frappe import _
from frappe.utils import nowdate, cint, flt, now
from erpnext.hr.doctype.approver_settings.approver_settings import get_final_approver
from erpnext.hr.hr_custom_functions import get_officiating_employee
from frappe.utils.nestedset import get_ancestors_of

class CustomWorkflow:
	def __init__(self, doc):
		self.doc = doc
		self.new_state = self.doc.workflow_state
		self.old_state = self.doc.get_db_value("workflow_state")
		self.field_list	= ["user_id","employee_name","designation","name"]
		settings = frappe.get_single("SWS Settings")
		self.verifier = settings.verifier
		self.treasurer = settings.treasurer
		self.secretary = settings.secretary

	def get_user_by_role(self, role):
		return frappe.db.get_value("Has Role", {"role": role}, "parent")

	def get_employee_details(self, employee = None, user_id = None):
		if not (employee or user_id): return None

		if employee:
			return frappe.db.get_value("Employee", employee, self.field_list, as_dict=True)
		else:
			return frappe.db.get_value("Employee", {"user_id": user_id}, self.field_list, as_dict=True)

	def get_reports_to(self, employee):
		return frappe.db.get_value("Employee", frappe.db.get_value("Employee", employee, \
			"reports_to"), self.field_list, as_dict=True)

	def apply_workflow(self):
		if not frappe.db.exists("Workflow", {"document_type": self.doc.doctype, "is_active": 1}):
			return

		if self.doc.doctype == "Membership Application":
			self.membership_application()
		elif self.doc.doctype == "Nominee Registration":
			self.membership_application()
		elif self.doc.doctype == "Semso Application":
			self.semso_application()
		elif self.doc.doctype == "Contribution Refund":
			self.contribution_refund()
		elif self.doc.doctype == "Loan Application":
			self.loan_application()
		

	def make_workflow_approver_entry(self, approver):
		current_user = self.get_employee_details(user_id=frappe.session.user)
		for d in self.doc.get("approver"):
			# if d.workflow_state == self.old_state and d.approver == current_user.name:
			if d.workflow_state == self.old_state and d.approved_on == None:
				d.approved_by = frappe.session.user
				d.approved_on = now()

		if approver:
			self.doc.append('approver',{
				'workflow_state': self.new_state,
				'reference_type': self.doc.doctype,
				'reference_name': self.doc.name,
				'approver': approver.name,
				'approver_id': approver.user_id,
				'approver_name': approver.employee_name,
				'approver_designation': approver.designation
			})

	def get_officiating(self, employee):
		return get_officiating_employee(employee)

	def set_approver(self, approver_type=None, employee=None):
		approver = None
		if approver_type == "Supervisor":
			reports_to = self.get_reports_to(employee or self.doc.employee)
			officiating = self.get_officiating(reports_to.name)
			if officiating:
				officiating = self.get_employee_details(officiating[0].officiate)
			approver = officiating or reports_to
		elif approver_type == 'Secretary':
			approver = self.get_employee_details(self.secretary)
		elif approver_type == 'Verifier':
			approver = self.get_employee_details(self.verifier)
		elif approver_type == 'Treasurer':
			approver = self.get_employee_details(self.treasurer)
		self.make_workflow_approver_entry(approver)

	def membership_application(self):
		if not self.old_state or self.new_state == "Draft":
			self.doc.set('approver',[])
			return
		elif self.old_state and self.old_state == self.new_state: 
			return

		if self.new_state == 'Waiting Supervisor Approval':
			self.set_approver('Supervisor')
		elif self.new_state == 'Waiting Secretary Approval':
			self.set_approver('Secretary')
		elif self.new_state == 'Approved':
			self.set_approver()

	def nominee_registration(self):
		if self.old_state and self.old_state == self.new_state: return
		if self.new_state == 'Waiting Supervisor Approval':
			self.set_approver('Supervisor')
		elif self.new_state == 'Waiting Secretary Approval':
			self.set_approver('Secretary')
		elif self.new_state == 'Approved':
			self.set_approver()

	def semso_application(self):
		if self.old_state and self.old_state == self.new_state: return
		if self.new_state == 'Waiting Approval':
			self.set_approver('Verifier')
		elif self.new_state == 'Waiting Treasurer Approval':
			self.set_approver('Treasurer')
		elif self.new_state == 'Waiting Secretary Approval':
			self.set_approver('Secretary')
		elif self.new_state == 'Approved':
			self.set_approver()

	def contribution_refund(self):
		if self.old_state and self.old_state == self.new_state: return
		if self.new_state == 'Waiting Treasurer Approval':
			self.set_approver('Treasurer')
		elif self.new_state == 'Waiting Secretary Approval':
			self.set_approver('Secretary')
		elif self.new_state == 'Approved':
			self.set_approver()

	def loan_application(self):
		if self.old_state and self.old_state == self.new_state: return
		if self.new_state == 'Waiting Supervisor Approval':
			self.set_approver('Supervisor', self.doc.applicant)
		elif self.new_state == 'Waiting Secretary Approval':
			self.set_approver('Secretary')
		elif self.new_state == 'Waiting Treasurer Approval':
			self.set_approver('Treasurer')
		elif self.new_state == 'Approved':
			self.set_approver()

def validate_workflow_states(doc):
	wf = CustomWorkflow(doc)
	wf.apply_workflow()

# def notify_workflow_states(doc):
# 	wf = NotifyCustomWorkflow(doc)
# 	wf.send_notification()