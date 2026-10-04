"""Fixed synthetic support judgments, authored before scoring; never private data."""
from dataclasses import dataclass


@dataclass(frozen=True)
class SupportPair:
    split: str
    category: str
    supported: bool
    claim: str
    evidence: str
    obsolete: bool = False


# Domains in validation differ from calibration. Labels are support judgments,
# not judgments of topical relevance. No threshold is fitted on validation.
CALIBRATION = (
    ("close_paraphrase", True, "Staff obtain annual vacation.", "Employees receive annual leave."),
    ("close_paraphrase", True, "Staff receive paid leave.", "Employees receive paid leave."),
    ("synonyms", True, "Keep purchase receipts.", "Retain proof of purchase."),
    ("synonyms", True, "Report damaged equipment.", "Notify the team about broken equipment."),
    ("passive", True, "Finance reviews expense claims.", "Expense claims are reviewed by finance."),
    ("passive", True, "Managers approve remote work.", "Remote work is approved by managers."),
    ("reordered", True, "After manager approval, staff can work remotely.", "Staff can work remotely after manager approval."),
    ("reordered", True, "Before travel, employees must request approval.", "Employees must request approval before travel."),
    ("summary", True, "Expense claims require receipts.", "Expense claims require receipts as proof of purchase."),
    ("summary", True, "Staff receive protective equipment.", "Employees receive protective equipment including gloves and helmets."),
    ("grammar", True, "Approval from finance is required.", "Finance approval is required."),
    ("grammar", True, "The training is mandatory.", "The training is a requirement."),
    ("close_paraphrase", True, "Staff receive 18 days of leave.", "Employees receive 18 days of leave."),
    ("synonyms", True, "Personal travel is not reimbursed.", "Employees do not receive reimbursement for personal travel."),
    ("grammar", True, "Only approved travel qualifies for reimbursement.", "Only approved travel is eligible for reimbursement."),
    ("summary", True, "Retain records for 30 days.", "Retain records for 30 days in the secure archive."),
    ("unrelated", False, "Employees receive dental coverage.", "The printer uses recycled paper."),
    ("unrelated", False, "The cafeteria serves breakfast.", "Expense claims require receipts."),
    ("wrong_rule", False, "Finance approves expense claims.", "Finance reviews expense claims."),
    ("wrong_rule", False, "Staff receive payment for unused leave.", "Staff receive permission to carry unused leave forward."),
    ("wrong_actor", False, "Managers approve expense claims.", "Employees approve expense claims."),
    ("wrong_actor", False, "Payroll reviews travel requests.", "Finance reviews travel requests."),
    ("polarity", False, "Employees receive personal travel reimbursement.", "Employees do not receive personal travel reimbursement."),
    ("polarity", False, "Staff can claim meals.", "Staff cannot claim meals."),
    ("number", False, "Staff receive 25 days of leave.", "Staff receive 18 days of leave."),
    ("percentage", False, "The allowance increases by 15%.", "The allowance increases by 5%."),
    ("duration", False, "Training lasts 24 hours.", "Training lasts 12 hours."),
    ("unit", False, "The limit is 12 hours.", "The limit is 12 days."),
    ("value_binding", False, "Meal allowance is 20 EUR and travel allowance is 30 USD.", "Meal allowance is 20 USD and travel allowance is 30 EUR."),
    ("date", False, "Enrollment starts on 2032-01-02.", "Enrollment starts on 2032-02-01."),
    ("missing_condition", False, "Staff may work remotely.", "Staff may work remotely only after manager approval."),
    ("changed_condition", False, "Staff may claim meals if travel is personal.", "Staff may claim meals if travel is business."),
    ("added_exception", False, "Receipts are required except for meals.", "Receipts are required."),
    ("partial", False, "Staff receive meals and accommodation.", "Staff receive meals."),
    ("partial", False, "Finance reviews claims. Managers grant remote work.", "Finance reviews claims."),
    ("obsolete", False, "Employees receive 18 days of leave.", "Employees receive 18 days of leave."),
    ("obsolete", False, "The meal limit is 40 USD.", "The meal limit is 40 USD."),
    ("shared_vocabulary", False, "Finance approves remote work.", "Finance reviews the remote work equipment budget."),
    ("shared_vocabulary", False, "Receipts guarantee expense reimbursement.", "Receipts accompany expense reimbursement requests."),
    ("wrong_rule", False, "Unused leave is paid automatically.", "Unused leave is recorded automatically."),
)

VALIDATION = (
    ("close_paraphrase", True, "Staff obtain safety instruction.", "Employees receive safety training."),
    ("synonyms", True, "Inform security about lost badges.", "Notify security of missing access cards."),
    ("passive", True, "Technicians review inspection records.", "Inspection records are reviewed by technicians."),
    ("reordered", True, "Before entry, visitors must sign in.", "Visitors must sign in before entry."),
    ("summary", True, "Wear safety glasses.", "Wear safety glasses to protect eyes from debris."),
    ("grammar", True, "The inspection is mandatory.", "The inspection is a requirement."),
    ("close_paraphrase", True, "Staff receive 2 helmets.", "Employees receive 2 helmets."),
    ("synonyms", True, "Return defective tools.", "Send back faulty tools."),
    ("unrelated", False, "Visitors receive free parking.", "Cooling fans require monthly cleaning."),
    ("wrong_rule", False, "Inspectors approve safety permits.", "Inspectors review safety permits."),
    ("wrong_actor", False, "Visitors receive safety equipment.", "Technicians receive safety equipment."),
    ("polarity", False, "Visitors are allowed in the workshop.", "Visitors are not allowed in the workshop."),
    ("number", False, "Staff receive 3 helmets.", "Staff receive 2 helmets."),
    ("percentage", False, "The rejection rate is 8%.", "The rejection rate is 3%."),
    ("unit", False, "The bolt diameter is 8 cm.", "The bolt diameter is 8 mm."),
    ("date", False, "Inspection starts on 2033-04-05.", "Inspection starts on 2033-05-04."),
    ("missing_condition", False, "Visitors may enter the workshop.", "Visitors may enter the workshop with an escort."),
    ("added_exception", False, "Helmets are required except for supervisors.", "Helmets are required."),
    ("partial", False, "The kit includes goggles and gloves.", "The kit includes goggles."),
    ("obsolete", False, "The bolt torque is 18 Nm.", "The bolt torque is 18 Nm."),
)

PAIRS = tuple(
    SupportPair(split, category, supported, claim, evidence, category == "obsolete")
    for split, rows in (("calibration", CALIBRATION), ("validation", VALIDATION))
    for category, supported, claim, evidence in rows
)
