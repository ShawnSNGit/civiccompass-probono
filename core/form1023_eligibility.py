"""
IRS Form 1023 vs. Form 1023-EZ Eligibility Evaluator.

Implements the statutory and procedural rules from IRS Revenue Procedure 2024-5
(updated annually in the first Internal Revenue Bulletin of each year) and the
Form 1023-EZ Eligibility Worksheet (Rev. January 2024).

Statutory & Regulatory References:
- 26 U.S.C. § 501(c)(3) (Exempt purposes)
- 26 U.S.C. § 508(a) (27-month timely filing rule for retroactive exemption)
- 26 C.F.R. § 1.501(c)(3)-1(b) (Organizational test)
- Rev. Proc. 2024-5, § 6.05 (Form 1023-EZ eligibility & disqualifiers)
"""

import calendar
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional


GROSS_RECEIPTS_EZ_LIMIT = 50_000.0
TOTAL_ASSETS_EZ_LIMIT = 250_000.0
RETROACTIVE_FILING_MONTHS = 27

ENTITY_TYPES = (
    "corporation",
    "unincorporated_association",
    "trust",
    "llc",
)


@dataclass
class Form1023Profile:
    """Applicant profile for Form 1023 / Form 1023-EZ determination."""

    entity_type: str = "corporation"
    incorporated_in_us: bool = True
    mailing_address_in_us: bool = True
    gross_receipts_past_3_years: List[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    gross_receipts_projected_3_years: List[float] = field(default_factory=lambda: [0.0, 0.0, 0.0])
    total_assets_fair_market_value: float = 0.0
    is_church_or_convention: bool = False
    is_school_college_university: bool = False
    is_hospital_or_medical_research: bool = False
    is_supporting_organization_509a3: bool = False
    is_credit_counseling_org: bool = False
    maintains_donor_advised_funds: bool = False
    is_successor_to_for_profit: bool = False
    was_previously_revoked_other_than_nonfiling: bool = False
    requests_private_operating_foundation_status: bool = False
    formation_date: Optional[date] = None
    submission_date: Optional[date] = None


def _months_between(start: date, end: date) -> int:
    """Compute whole elapsed calendar months between two dates."""
    if end < start:
        return 0
    months = (end.year - start.year) * 12 + (end.month - start.month)
    if end.day < start.day:
        months -= 1
    return max(0, months)


def _twenty_seven_month_deadline(formation_date: date) -> date:
    """
    Compute the last day of the 27th calendar month after the month of legal
    formation under 26 C.F.R. § 1.508-1(a)(2)(i) and § 301.9100-2(a)(2)(iv).
    """
    total_months = (
        formation_date.year * 12 + (formation_date.month - 1)
    ) + RETROACTIVE_FILING_MONTHS
    target_year = total_months // 12
    target_month = (total_months % 12) + 1
    last_day = calendar.monthrange(target_year, target_month)[1]
    return date(target_year, target_month, last_day)


def evaluate_1023_eligibility(profile: Form1023Profile) -> Dict[str, object]:
    """
    Evaluate whether an organization qualifies to file IRS Form 1023-EZ
    or must file the full IRS Form 1023 on Pay.gov.
    """
    disqualifiers: List[Dict[str, str]] = []
    warnings: List[str] = []

    if (
        profile.total_assets_fair_market_value < 0
        or any(float(x) < 0 for x in profile.gross_receipts_past_3_years)
        or any(float(x) < 0 for x in profile.gross_receipts_projected_3_years)
    ):
        raise ValueError("Gross receipts and total assets cannot be negative")

    # 1. Gross receipts check (past 3 years and projected 3 years)
    max_past = max(profile.gross_receipts_past_3_years) if profile.gross_receipts_past_3_years else 0.0
    max_proj = max(profile.gross_receipts_projected_3_years) if profile.gross_receipts_projected_3_years else 0.0

    if max_past > GROSS_RECEIPTS_EZ_LIMIT:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q1–Q2 (Gross Receipts History)",
            "reason": (
                f"Annual gross receipts in at least one of the past 3 years (${max_past:,.2f}) "
                f"exceeded the ${GROSS_RECEIPTS_EZ_LIMIT:,.0f} ceiling."
            ),
        })

    if max_proj > GROSS_RECEIPTS_EZ_LIMIT:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q1 (Projected Gross Receipts)",
            "reason": (
                f"Projected annual gross receipts in at least one of the next 3 years (${max_proj:,.2f}) "
                f"exceed the ${GROSS_RECEIPTS_EZ_LIMIT:,.0f} ceiling."
            ),
        })

    # 2. Fair market value of total assets check
    if profile.total_assets_fair_market_value > TOTAL_ASSETS_EZ_LIMIT:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q3 (Total Assets Limit)",
            "reason": (
                f"Total assets fair market value (${profile.total_assets_fair_market_value:,.2f}) "
                f"exceeds the ${TOTAL_ASSETS_EZ_LIMIT:,.0f} threshold."
            ),
        })

    # 3. Domestic formation and mailing address checks
    if not profile.incorporated_in_us:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q4 (Domestic Formation)",
            "reason": "Organizations formed under the laws of a foreign country or territory outside the United States must file full Form 1023.",
        })

    if not profile.mailing_address_in_us:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q5 (U.S. Mailing Address)",
            "reason": "Organizations without a mailing address within the United States must file full Form 1023.",
        })

    # 4. Entity structure check (LLCs are ineligible for 1023-EZ)
    norm_entity = profile.entity_type.strip().lower()
    if norm_entity == "llc":
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q8 / Notice 2021-56 (Limited Liability Companies)",
            "reason": (
                "Limited Liability Companies (LLCs) cannot file Form 1023-EZ; LLCs must file full Form 1023 "
                "and satisfy the member and operating agreement requirements of IRS Notice 2021-56."
            ),
        })
    elif norm_entity not in ENTITY_TYPES:
        warnings.append(
            f"Unrecognized entity type '{profile.entity_type}'. Standard 501(c)(3) structures are "
            "corporations, unincorporated associations, or trusts."
        )

    # 5. Statutory activity/classification disqualifiers
    if profile.is_successor_to_for_profit:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q6–Q7 (For-Profit Successor)",
            "reason": "Successors to for-profit entities must file full Form 1023 so the IRS can review asset transfer valuation and private benefit safeguards.",
        })

    if profile.is_church_or_convention:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q11 (26 U.S.C. § 170(b)(1)(A)(i))",
            "reason": (
                "Churches, synagogues, mosques, conventions, or associations of churches cannot file Form 1023-EZ. "
                "Note: Under 26 U.S.C. § 508(c)(1)(A), bona fide churches are exempt automatically without filing, "
                "or may file full Form 1023 for an official IRS determination letter."
            ),
        })

    if profile.is_school_college_university:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q12 (26 U.S.C. § 170(b)(1)(A)(ii))",
            "reason": "Schools, colleges, and universities must file full Form 1023 along with Schedule B (Schools, Colleges, and Universities) and racial nondiscrimination policy proof under Rev. Proc. 75-50.",
        })

    if profile.is_hospital_or_medical_research:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q13 (26 U.S.C. § 170(b)(1)(A)(iii) & § 501(r))",
            "reason": "Hospitals and medical research organizations must file full Form 1023 with Schedule C to demonstrate compliance with IRC § 501(r) community health needs assessments and financial assistance policies.",
        })

    if profile.is_supporting_organization_509a3:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q15 (26 U.S.C. § 509(a)(3))",
            "reason": "Type I, Type II, and Type III supporting organizations under IRC § 509(a)(3) must file full Form 1023 with Schedule D.",
        })

    if profile.is_credit_counseling_org:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q16 (26 U.S.C. § 501(q))",
            "reason": "Organizations providing credit counseling or debt management services as a substantial activity must file full Form 1023.",
        })

    if profile.maintains_donor_advised_funds:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q18 (26 U.S.C. § 4966)",
            "reason": "Organizations that maintain or intend to maintain Donor Advised Funds (DAFs) must file full Form 1023.",
        })

    if profile.requests_private_operating_foundation_status:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q19 (26 U.S.C. § 4942(j)(3))",
            "reason": "Private operating foundations must file full Form 1023 to submit financial income, asset, endowment, or support test schedules.",
        })

    if profile.was_previously_revoked_other_than_nonfiling:
        disqualifiers.append({
            "rule": "Form 1023-EZ Eligibility Worksheet Q21 (Prior Substantive Revocation)",
            "reason": "Organizations previously revoked for reasons other than automatic three-year non-filing under IRC § 6033(j) must file full Form 1023.",
        })

    # 6. 27-month retroactive effective date check under IRC § 508(a)
    retroactive_status = None
    if profile.formation_date and profile.submission_date:
        months_elapsed = _months_between(profile.formation_date, profile.submission_date)
        retroactive_deadline = _twenty_seven_month_deadline(profile.formation_date)
        within_27_months = profile.submission_date <= retroactive_deadline
        retroactive_status = {
            "months_since_formation": months_elapsed,
            "retroactive_deadline": retroactive_deadline.isoformat(),
            "within_27_month_window": within_27_months,
            "effective_date_rule": (
                "Timely under 26 U.S.C. § 508(a) and 26 C.F.R. § 1.508-1(a)(2)(i) "
                f"(deadline: {retroactive_deadline.isoformat()}): tax-exempt status will be retroactive "
                f"to the legal formation date ({profile.formation_date.isoformat()})."
                if within_27_months
                else (
                    f"Filed {months_elapsed} months after formation (after the 27-month deadline of "
                    f"{retroactive_deadline.isoformat()} under 26 U.S.C. § 508(a)). "
                    "Unless Schedule E reasonable-cause relief applies on full Form 1023, tax-exempt status is effective "
                    f"only as of the Pay.gov submission date ({profile.submission_date.isoformat()})."
                )
            ),
        }

    eligible_for_ez = len(disqualifiers) == 0
    recommended_form = "Form 1023-EZ" if eligible_for_ez else "Form 1023 (Full Application)"
    irs_user_fee = 275 if eligible_for_ez else 600

    return {
        "eligible_for_1023_ez": eligible_for_ez,
        "recommended_form": recommended_form,
        "irs_user_fee_usd": irs_user_fee,
        "filing_portal": "https://www.pay.gov",
        "disqualifiers": disqualifiers,
        "warnings": warnings,
        "retroactive_exemption": retroactive_status,
        "authority": "26 U.S.C. §§ 501(c)(3), 508(a); 26 C.F.R. § 1.501(c)(3)-1; IRS Rev. Proc. 2024-5",
    }
