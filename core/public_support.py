"""
IRC Sections 509(a)(1) & 170(b)(1)(A)(vi) Public Support Schedule A Calculator.

Computes the 5-year aggregate public support percentage on IRS Form 990,
Schedule A, Part II, including the 2% excess contributor cap per donor and
the exemptions for governmental units and other § 170(b)(1)(A)(vi) public
charities.

Statutory & Regulatory References:
- 26 U.S.C. §§ 509(a)(1), 170(b)(1)(A)(vi)
- 26 C.F.R. § 1.170A-9(f)(2) (33-1/3 percent statutory public support test)
- 26 C.F.R. § 1.170A-9(f)(3) (10 percent facts-and-circumstances test)
- 26 C.F.R. § 1.170A-9(f)(6) (2 percent limitation on contributions from a single person/foundation; exemption for governmental units and other § 170(b)(1)(A)(vi) public charities)
"""

from typing import Dict, List


STATUTORY_PUBLIC_SUPPORT_THRESHOLD = 100.0 / 3.0  # 33.3333...%
FACTS_AND_CIRCUMSTANCES_THRESHOLD = 10.0          # 10.0%
SINGLE_DONOR_CAP_RATE = 0.02                      # 2% of Total Support


def calculate_public_support_schedule_a(
    five_year_gifts_grants_contributions: float,
    five_year_tax_revenues_and_gov_services: float = 0.0,
    five_year_gross_investment_income: float = 0.0,
    five_year_net_unrelated_business_income: float = 0.0,
    five_year_other_income: float = 0.0,
    major_private_donor_5yr_totals: List[float] = None,
) -> Dict[str, object]:
    """
    Calculate the 5-year Schedule A Part II public support percentage and
    determine public charity vs. private foundation status.

    Parameters
    ----------
    five_year_gifts_grants_contributions : float
        Schedule A, Part II, Line 1(f) + Line 3(f) total gifts, grants,
        contributions, and membership fees received over the 5-year period.
    five_year_tax_revenues_and_gov_services : float
        Schedule A, Part II, Line 2(f) + Line 5(f) tax revenues levied for the
        organization's benefit and value of services/facilities furnished by a
        governmental unit without charge.
    five_year_gross_investment_income : float
        Schedule A, Part II, Line 8(f) gross income from interest, dividends,
        payments on securities loans, rents, and royalties.
    five_year_net_unrelated_business_income : float
        Schedule A, Part II, Line 9(f) net income from unrelated business
        activities (whether or not regularly carried on).
    five_year_other_income : float
        Schedule A, Part II, Line 10(f) other income not from exempt functions.
    major_private_donor_5yr_totals : List[float], optional
        5-year cumulative contribution totals for each individual, trust,
        corporation, or private foundation (excluding governmental units and
        other § 170(b)(1)(A)(vi) public charities, whose grants are not subject
        to the 2% cap under 26 C.F.R. § 1.170A-9(f)(6)(i)).
    """
    if major_private_donor_5yr_totals is None:
        major_private_donor_5yr_totals = []

    if (
        five_year_gifts_grants_contributions < 0
        or five_year_tax_revenues_and_gov_services < 0
        or five_year_gross_investment_income < 0
        or five_year_net_unrelated_business_income < 0
        or five_year_other_income < 0
        or any(float(x) < 0 for x in major_private_donor_5yr_totals)
    ):
        raise ValueError("Support and donor contribution amounts cannot be negative")

    section_a_public_base = float(five_year_gifts_grants_contributions) + float(
        five_year_tax_revenues_and_gov_services
    )
    total_support = (
        section_a_public_base
        + float(five_year_gross_investment_income)
        + float(five_year_net_unrelated_business_income)
        + float(five_year_other_income)
    )

    if total_support <= 0:
        return {
            "total_support_5yr": 0.0,
            "two_percent_donor_cap_amount": 0.0,
            "excess_contributions_excluded": 0.0,
            "qualifying_public_support_numerator": 0.0,
            "public_support_percentage": 0.0,
            "classification": "INSUFFICIENT_DATA",
            "status_summary": "Total 5-year support is $0.00; unable to compute Schedule A fraction.",
            "authority": "26 U.S.C. §§ 509(a)(1), 170(b)(1)(A)(vi); 26 C.F.R. § 1.170A-9(f)",
        }

    two_percent_cap = round(total_support * SINGLE_DONOR_CAP_RATE, 2)

    excess_contributions = 0.0
    donor_breakdown = []
    for idx, donor_total in enumerate(major_private_donor_5yr_totals, start=1):
        amt = float(donor_total)
        excess = max(0.0, amt - two_percent_cap)
        counted = amt - excess
        excess_contributions += excess
        donor_breakdown.append({
            "donor_index": idx,
            "five_year_total": round(amt, 2),
            "counted_toward_public_support": round(counted, 2),
            "excluded_excess_above_2pct": round(excess, 2),
        })

    qualifying_public_support = max(0.0, section_a_public_base - excess_contributions)
    support_pct = (qualifying_public_support / total_support) * 100.0

    if support_pct >= STATUTORY_PUBLIC_SUPPORT_THRESHOLD - 1e-9:
        classification = "PUBLIC_CHARITY_33_PCT_SAFE_HARBOR"
        summary = (
            f"Passes the 33-1/3% statutory public support test ({support_pct:.2f}% >= 33.33%) "
            "under 26 U.S.C. § 170(b)(1)(A)(vi) and 26 C.F.R. § 1.170A-9(f)(2)."
        )
    elif support_pct >= FACTS_AND_CIRCUMSTANCES_THRESHOLD - 1e-9:
        classification = "FACTS_AND_CIRCUMSTANCES_10_TO_33_PCT"
        summary = (
            f"Falls between 10% and 33-1/3% ({support_pct:.2f}%). Qualifies as a public charity "
            "only if the organization satisfies the 'Facts and Circumstances' test on Schedule A, "
            "Part IV (26 C.F.R. § 1.170A-9(f)(3)), requiring an active continuous fundraising "
            "program and a representative governing board."
        )
    else:
        classification = "BELOW_10_PCT_PRIVATE_FOUNDATION_RISK"
        summary = (
            f"Below the 10% statutory floor ({support_pct:.2f}% < 10.00%). If the organization "
            "fails the public support test for two consecutive tax years (after its initial 5-year "
            "period), it loses public charity classification and is reclassified as a Private "
            "Foundation subject to Chapter 42 excise taxes (26 U.S.C. §§ 4940–4945)."
        )

    return {
        "total_support_5yr": round(total_support, 2),
        "gross_public_support_before_cap": round(section_a_public_base, 2),
        "two_percent_donor_cap_amount": two_percent_cap,
        "excess_contributions_excluded": round(excess_contributions, 2),
        "qualifying_public_support_numerator": round(qualifying_public_support, 2),
        "public_support_percentage": round(support_pct, 2),
        "classification": classification,
        "status_summary": summary,
        "major_donor_breakdown": donor_breakdown,
        "authority": "26 U.S.C. §§ 509(a)(1), 170(b)(1)(A)(vi); 26 C.F.R. § 1.170A-9(f)(2), (3), (6)",
    }
