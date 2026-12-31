"""
Annual IRS Form 990 Series Filing Determiner & Statutory Deadline Calculator.

Determines which annual return a tax-exempt organization must file (Form 990-N,
Form 990-EZ, Form 990, Form 990-PF, and Form 990-T for Unrelated Business
Income Tax) and computes exact original and extended filing deadlines.

Statutory & Regulatory References:
- 26 U.S.C. § 6033(a) & (i) (Annual information return requirements)
- 26 U.S.C. § 6033(j) (Automatic revocation after 3 consecutive non-filings)
- 26 U.S.C. § 6652(c)(1) (Daily failure-to-file penalty: $20/day or $120/day for large orgs)
- 26 U.S.C. §§ 511–513 & § 6012(a)(2) (Form 990-T required at >= $1,000 gross UBI)
- 26 C.F.R. § 1.6033-2(e) (Due on the 15th day of the 5th calendar month after fiscal year-end)
- Rev. Proc. 2011-15 ($50,000 gross receipts threshold for Form 990-N)
"""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, List


GROSS_RECEIPTS_990N_MAX = 50_000.0
GROSS_RECEIPTS_990EZ_LIMIT = 200_000.0
TOTAL_ASSETS_990EZ_LIMIT = 500_000.0
UBI_GROSS_THRESHOLD = 1_000.0


@dataclass
class Form990Input:
    """Financial and organizational parameters for an annual tax year."""

    is_private_foundation: bool = False
    is_church_or_integrated_auxiliary: bool = False
    maintains_donor_advised_funds: bool = False
    operates_hospital_facility: bool = False
    is_supporting_org_509a3: bool = False
    gross_receipts_current_year: float = 0.0
    gross_receipts_3yr_average: float = 0.0
    total_assets_end_of_year: float = 0.0
    unrelated_business_gross_income: float = 0.0
    fiscal_year_end_month: int = 12
    tax_year: int = 2026
    consecutive_missed_years: int = 0


def _add_months_15th(year: int, month: int, months_to_add: int) -> date:
    """Return the 15th day of the month that is `months_to_add` after (year, month)."""
    total_months = (year * 12 + (month - 1)) + months_to_add
    target_year = total_months // 12
    target_month = (total_months % 12) + 1
    return date(target_year, target_month, 15)


def _adjust_weekend_irc_7503(d: date) -> date:
    """
    Shift Saturday (+2 days) or Sunday (+1 day) filing deadlines to the next
    Monday under 26 U.S.C. § 7503 (Time for performance of acts where last day
    falls on Saturday, Sunday, or legal holiday).
    """
    if d.weekday() == 5:
        return d + timedelta(days=2)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def determine_form990_requirement(params: Form990Input) -> Dict[str, object]:
    """
    Determine required annual IRS return(s), deadlines, and statutory alerts.
    """
    if not (1 <= params.fiscal_year_end_month <= 12):
        raise ValueError("fiscal_year_end_month must be between 1 and 12")
    if (
        params.gross_receipts_current_year < 0
        or params.gross_receipts_3yr_average < 0
        or params.total_assets_end_of_year < 0
        or params.unrelated_business_gross_income < 0
        or params.consecutive_missed_years < 0
    ):
        raise ValueError("Financial amounts and consecutive_missed_years cannot be negative")

    original_due = _add_months_15th(params.tax_year, params.fiscal_year_end_month, 5)
    extended_due = _add_months_15th(params.tax_year, params.fiscal_year_end_month, 11)
    original_due_adj = _adjust_weekend_irc_7503(original_due)
    extended_due_adj = _adjust_weekend_irc_7503(extended_due)

    additional_filings: List[str] = []
    notes: List[str] = []

    # Check Unrelated Business Income Tax (UBIT)
    requires_990t = params.unrelated_business_gross_income >= UBI_GROSS_THRESHOLD
    if requires_990t:
        additional_filings.append(
            f"Form 990-T (Exempt Organization Business Income Tax Return) — required under "
            f"26 U.S.C. § 6012(a)(2) because gross unrelated business income "
            f"(${params.unrelated_business_gross_income:,.2f}) is at least ${UBI_GROSS_THRESHOLD:,.0f}."
        )

    # Check primary return
    if params.is_church_or_integrated_auxiliary:
        primary_form = "Exempt from Annual Form 990 Series (26 U.S.C. § 6033(a)(3)(A)(i))"
        rationale = (
            "Churches, integrated auxiliaries of churches, and conventions or associations of churches "
            "are statutorily exempt from filing an annual Form 990, 990-EZ, or 990-N."
        )
    elif params.is_private_foundation:
        primary_form = "Form 990-PF"
        rationale = (
            "All private foundations (including nonexempt charitable trusts treated as private foundations) "
            "must file Form 990-PF annually regardless of asset size or gross receipts."
        )
    elif params.operates_hospital_facility:
        primary_form = "Form 990 (Full Return + Schedule H)"
        rationale = (
            "Organizations that operate one or more hospital facilities must file the full Form 990 "
            "and complete Schedule H (Hospitals) regardless of gross receipts or total assets."
        )
    elif params.maintains_donor_advised_funds:
        primary_form = "Form 990 (Full Return + Schedule D)"
        rationale = (
            "Sponsoring organizations of Donor Advised Funds (26 U.S.C. § 4966(d)(1)) cannot file "
            "Form 990-N or Form 990-EZ and must file the full Form 990."
        )
    elif (
        params.gross_receipts_current_year >= GROSS_RECEIPTS_990EZ_LIMIT
        or params.total_assets_end_of_year >= TOTAL_ASSETS_990EZ_LIMIT
    ):
        primary_form = "Form 990 (Full Return)"
        rationale = (
            f"Required because gross receipts (${params.gross_receipts_current_year:,.2f} vs. "
            f"${GROSS_RECEIPTS_990EZ_LIMIT:,.0f} threshold) or end-of-year total assets "
            f"(${params.total_assets_end_of_year:,.2f} vs. ${TOTAL_ASSETS_990EZ_LIMIT:,.0f} threshold) "
            "meet or exceed the Form 990-EZ ceiling."
        )
    elif (
        not params.is_supporting_org_509a3
        and (
            params.gross_receipts_3yr_average <= GROSS_RECEIPTS_990N_MAX
            and params.gross_receipts_current_year <= GROSS_RECEIPTS_990N_MAX
        )
    ):
        primary_form = "Form 990-N (e-Postcard)"
        rationale = (
            f"Eligible for Form 990-N under 26 U.S.C. § 6033(i) and Rev. Proc. 2011-15 because "
            f"annual gross receipts are normally ${GROSS_RECEIPTS_990N_MAX:,.0f} or less. "
            "(Organization may voluntarily file Form 990-EZ or full Form 990 instead.)"
        )
    else:
        primary_form = "Form 990-EZ"
        rationale = (
            f"Eligible for Form 990-EZ because gross receipts (${params.gross_receipts_current_year:,.2f}) "
            f"are under ${GROSS_RECEIPTS_990EZ_LIMIT:,.0f} and total assets (${params.total_assets_end_of_year:,.2f}) "
            f"are under ${TOTAL_ASSETS_990EZ_LIMIT:,.0f}."
        )
        if params.is_supporting_org_509a3:
            notes.append(
                "Supporting organizations under 26 U.S.C. § 509(a)(3) are barred from filing Form 990-N "
                "(26 U.S.C. § 6033(a)(3)(B)) even if gross receipts are $50,000 or less, and must file "
                "Form 990-EZ or Form 990 with Schedule A."
            )

    # Automatic revocation warning under IRC § 6033(j)
    revocation_risk = "LOW"
    if params.consecutive_missed_years >= 3:
        revocation_risk = "REVOKED"
        notes.append(
            "CRITICAL (26 U.S.C. § 6033(j)): Failure to file required annual returns (990, 990-EZ, "
            "990-PF, or 990-N) for 3 consecutive years triggers automatic revocation of tax-exempt "
            "status by operation of law as of the filing due date of the third return. Reinstatement "
            "requires filing a new Form 1023 or Form 1023-EZ under Rev. Proc. 2014-11."
        )
    elif params.consecutive_missed_years == 2:
        revocation_risk = "CRITICAL"
        notes.append(
            "URGENT (26 U.S.C. § 6033(j)): Two consecutive annual returns have been missed. Missing "
            f"the current tax year return by {extended_due.isoformat()} (or {original_due.isoformat()} "
            "for Form 990-N, which cannot be extended via Form 8868) will automatically revoke "
            "501(c)(3) status."
        )
    elif params.consecutive_missed_years == 1:
        revocation_risk = "ELEVATED"
        notes.append(
            "Notice: One prior annual return was missed. Track the 3-year automatic revocation clock "
            "under 26 U.S.C. § 6033(j)."
        )

    can_extend_with_8868 = primary_form not in (
        "Form 990-N (e-Postcard)",
        "Exempt from Annual Form 990 Series (26 U.S.C. § 6033(a)(3)(A)(i))",
    )

    if original_due_adj != original_due or (can_extend_with_8868 and extended_due_adj != extended_due):
        notes.append(
            "Weekend Deadline Adjustment (26 U.S.C. § 7503): When a statutory due date falls on a "
            "Saturday or Sunday, the filing deadline shifts to the next succeeding Monday. Federal "
            "and District of Columbia legal holidays may also shift the due date to the next business day."
        )

    return {
        "primary_form": primary_form,
        "rationale": rationale,
        "requires_form_990t": requires_990t,
        "additional_filings": additional_filings,
        "original_due_date": original_due.isoformat(),
        "original_due_date_irc_7503_weekend_adjusted": original_due_adj.isoformat(),
        "extended_due_date_form_8868": extended_due.isoformat() if can_extend_with_8868 else None,
        "extended_due_date_irc_7503_weekend_adjusted": extended_due_adj.isoformat() if can_extend_with_8868 else None,
        "form_8868_available": can_extend_with_8868,
        "revocation_risk_level": revocation_risk,
        "notes": notes,
        "authority": "26 U.S.C. §§ 6033(a), 6033(i), 6033(j), 6012(a)(2), 7503; 26 C.F.R. § 1.6033-2(e); Rev. Proc. 2011-15",
    }
