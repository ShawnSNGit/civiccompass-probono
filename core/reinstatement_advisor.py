"""
IRS Revenue Procedure 2014-11 Automatic Revocation Reinstatement Advisor.

Determines which of the four reinstatement pathways applies to an organization
whose tax-exempt status was automatically revoked for failing to file annual
Form 990 series returns for three consecutive years under 26 U.S.C. § 6033(j).

Statutory & Regulatory References:
- 26 U.S.C. § 6033(j)(1)–(3) (Automatic revocation and reinstatement requirements)
- IRS Revenue Procedure 2014-11, 2014-3 I.R.B. 411:
  - Section 4: Streamlined Retroactive Reinstatement (within 15 months, 990-EZ/990-N eligible, first revocation)
  - Section 5: Retroactive Reinstatement Within 15 Months (reasonable cause for at least 1 of the 3 missed years)
  - Section 6: Retroactive Reinstatement After 15 Months (reasonable cause for all 3 missed years)
  - Section 7: Post-Mark Date / Prospective Reinstatement (effective as of application submission date)
"""

import calendar
from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional


REVOCATION_WINDOW_MONTHS = 15
FORM_1023_EZ_FEE_USD = 275
FORM_1023_FULL_FEE_USD = 600


@dataclass
class ReinstatementInput:
    """Inputs for evaluating Rev. Proc. 2014-11 reinstatement eligibility."""

    revocation_letter_date: date
    revocation_list_post_date: Optional[date] = None
    planned_application_date: date = date(2026, 12, 31)
    eligible_for_990ez_or_990n_all_3_years: bool = True
    previously_auto_revoked: bool = False
    eligible_for_form_1023_ez: bool = True
    can_show_reasonable_cause_one_year: bool = True
    can_show_reasonable_cause_all_three_years: bool = False


def _add_calendar_months(start: date, months: int) -> date:
    """Add calendar months to a date, clamping the day to the target month's last day."""
    total_months = (start.year * 12 + (start.month - 1)) + months
    target_year = total_months // 12
    target_month = (total_months % 12) + 1
    last_day = calendar.monthrange(target_year, target_month)[1]
    return date(target_year, target_month, min(start.day, last_day))


def evaluate_reinstatement_pathway(inp: ReinstatementInput) -> Dict[str, object]:
    """
    Determine the applicable IRS Revenue Procedure 2014-11 reinstatement pathway,
    deadline, required application form, user fee, and action steps.
    """
    if inp.revocation_list_post_date is not None:
        reference_date = max(inp.revocation_letter_date, inp.revocation_list_post_date)
    else:
        reference_date = inp.revocation_letter_date

    fifteen_month_deadline = _add_calendar_months(reference_date, REVOCATION_WINDOW_MONTHS)
    within_15_months = inp.planned_application_date <= fifteen_month_deadline

    warnings: List[str] = []

    if (
        within_15_months
        and inp.eligible_for_990ez_or_990n_all_3_years
        and not inp.previously_auto_revoked
    ):
        pathway_code = "SECTION_4_STREAMLINED"
        pathway_name = "Section 4 — Streamlined Retroactive Reinstatement"
        if inp.eligible_for_form_1023_ez:
            recommended_form = "Form 1023-EZ"
            user_fee = FORM_1023_EZ_FEE_USD
        else:
            recommended_form = "Form 1023 (Full Application)"
            user_fee = FORM_1023_FULL_FEE_USD
        retroactive = True
        requires_rc = False
        requires_delinquent = False
        action_steps = [
            f"Submit {recommended_form} on Pay.gov (user fee: ${user_fee}) on or before {fifteen_month_deadline.isoformat()}.",
            "On the application, attest that the organization was eligible to file Form 990-EZ or Form 990-N for each of the three consecutive missed years and has not been previously automatically revoked.",
            "Do not attach delinquent Form 990-EZ/990-N returns or a reasonable cause statement to the reinstatement application (retain internal records for future filings).",
            "Resume timely annual Form 990-N/990-EZ/990 filing for subsequent tax years to avoid a second revocation (which forfeits Section 4 eligibility).",
        ]
    elif within_15_months and inp.can_show_reasonable_cause_one_year:
        pathway_code = "SECTION_5_RETROACTIVE_15MO"
        pathway_name = "Section 5 — Retroactive Reinstatement Within 15 Months"
        recommended_form = "Form 1023 (Full Application)"
        user_fee = FORM_1023_FULL_FEE_USD
        retroactive = True
        requires_rc = True
        requires_delinquent = True
        action_steps = [
            f"Submit full Form 1023 on Pay.gov (user fee: ${user_fee}) on or before {fifteen_month_deadline.isoformat()} (Form 1023-EZ is not available under Section 5).",
            "Attach a written Reasonable Cause Statement establishing ordinary business care and prudence for at least ONE of the three consecutive missed tax years.",
            "Include a written statement confirming that the organization has filed completed and accurate annual returns (Forms 990 or 990-EZ) for all three missed tax years.",
            "File any delinquent paper/electronic returns marked 'Retroactive Reinstatement' in accordance with Rev. Proc. 2014-11, Section 5.",
        ]
    elif (not within_15_months) and inp.can_show_reasonable_cause_all_three_years:
        pathway_code = "SECTION_6_RETROACTIVE_POST_15MO"
        pathway_name = "Section 6 — Retroactive Reinstatement After 15 Months"
        recommended_form = "Form 1023 (Full Application)"
        user_fee = FORM_1023_FULL_FEE_USD
        retroactive = True
        requires_rc = True
        requires_delinquent = True
        action_steps = [
            f"Submit full Form 1023 on Pay.gov (user fee: ${user_fee}) — Form 1023-EZ is not available under Section 6.",
            "Attach a detailed Reasonable Cause Statement establishing ordinary business care and prudence for ALL THREE consecutive missed tax years.",
            "Include a written statement confirming that completed annual returns (Forms 990 or 990-EZ) have been filed for all three missed tax years and any subsequent required years.",
            "Mark delinquent returns 'Retroactive Reinstatement' and retain proof of submission.",
        ]
    else:
        pathway_code = "SECTION_7_POSTMARK_DATE"
        pathway_name = "Section 7 — Post-Mark Date (Prospective) Reinstatement"
        if inp.eligible_for_form_1023_ez:
            recommended_form = "Form 1023-EZ"
            user_fee = FORM_1023_EZ_FEE_USD
        else:
            recommended_form = "Form 1023 (Full Application)"
            user_fee = FORM_1023_FULL_FEE_USD
        retroactive = False
        requires_rc = False
        requires_delinquent = False
        warnings.append(
            "Taxable Gap Period Warning: Reinstatement under Section 7 is effective only as of the "
            "Pay.gov submission (post-mark) date—NOT retroactively to the revocation date. Between "
            "revocation and reinstatement, the organization is treated as a taxable entity (Form 1120 "
            "or Form 1041 filing exposure) and contributions are not deductible under IRC § 170."
        )
        action_steps = [
            f"Submit {recommended_form} on Pay.gov (user fee: ${user_fee}).",
            "Request Post-Mark Date Reinstatement effective from the submission date.",
            "Consult qualified tax counsel regarding federal/state income tax returns for the interim non-exempt gap period between the revocation date and the Pay.gov submission date.",
            "Establish an automated board compliance calendar for annual Form 990 series filings going forward.",
        ]

    return {
        "pathway_code": pathway_code,
        "pathway_name": pathway_name,
        "reference_date": reference_date.isoformat(),
        "fifteen_month_deadline": fifteen_month_deadline.isoformat(),
        "within_15_months": within_15_months,
        "recommended_form": recommended_form,
        "irs_user_fee_usd": user_fee,
        "retroactive_to_revocation_date": retroactive,
        "requires_reasonable_cause_statement": requires_rc,
        "requires_delinquent_returns": requires_delinquent,
        "required_action_steps": action_steps,
        "warnings": warnings,
        "authority": "26 U.S.C. § 6033(j); IRS Revenue Procedure 2014-11 (2014-3 I.R.B. 411)",
    }
