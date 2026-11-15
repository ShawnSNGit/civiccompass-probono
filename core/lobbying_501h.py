"""
IRC Section 501(h) & Section 4911 Lobbying Expenditure Test Calculator.

Computes exact statutory lobbying ceilings for electing 501(c)(3) public
charities that have filed IRS Form 5768, replacing the vague "no substantial
part" test with bright-line dollar limits under 26 U.S.C. §§ 501(h) and 4911.

Statutory Formula (26 U.S.C. § 4911(c)(2)):
- 20% of the first $500,000 of Exempt Purpose Expenditures (EPE)
- + 15% of the next $500,000 of EPE ($500,000.01 to $1,000,000)
- + 10% of the next $500,000 of EPE ($1,000,000.01 to $1,500,000)
- + 5% of EPE over $1,500,000
- Hard statutory ceiling: $1,000,000 total Lobbying Nontaxable Amount (reached at $17,000,000 EPE)
- Grassroots Nontaxable Amount (26 U.S.C. § 4911(c)(4)): 25% of the Lobbying Nontaxable Amount (max $250,000)
- Excess Lobbying Excise Tax (26 U.S.C. § 4911(a)(1)): 25% of the greater of excess total lobbying or excess grassroots lobbying expenditures
"""

from typing import Dict


HARD_CAP_TOTAL_LOBBYING = 1_000_000.0
GRASSROOTS_FRACTION = 0.25
EXCISE_TAX_RATE = 0.25
REVOCATION_CEILING_MULTIPLIER = 1.50


def compute_lobbying_nontaxable_amount(exempt_purpose_expenditures: float) -> float:
    """
    Calculate the Lobbying Nontaxable Amount under 26 U.S.C. § 4911(c)(2).
    """
    if exempt_purpose_expenditures < 0:
        raise ValueError("exempt_purpose_expenditures cannot be negative")

    epe = float(exempt_purpose_expenditures)
    if epe <= 500_000.0:
        limit = 0.20 * epe
    elif epe <= 1_000_000.0:
        limit = 100_000.0 + 0.15 * (epe - 500_000.0)
    elif epe <= 1_500_000.0:
        limit = 175_000.0 + 0.10 * (epe - 1_000_000.0)
    else:
        limit = 225_000.0 + 0.05 * (epe - 1_500_000.0)

    return round(min(limit, HARD_CAP_TOTAL_LOBBYING), 2)


def calculate_501h_limits(
    exempt_purpose_expenditures: float,
    direct_lobbying_spent: float = 0.0,
    grassroots_lobbying_spent: float = 0.0,
) -> Dict[str, object]:
    """
    Compute IRC § 501(h) lobbying limits, remaining capacity, excess lobbying
    expenditures, and any IRC § 4911(a) 25% excise tax liability.
    """
    if direct_lobbying_spent < 0 or grassroots_lobbying_spent < 0:
        raise ValueError("Lobbying expenditure inputs cannot be negative")

    total_nontaxable = compute_lobbying_nontaxable_amount(exempt_purpose_expenditures)
    grassroots_nontaxable = round(total_nontaxable * GRASSROOTS_FRACTION, 2)

    total_lobbying_spent = round(direct_lobbying_spent + grassroots_lobbying_spent, 2)

    excess_total = round(max(0.0, total_lobbying_spent - total_nontaxable), 2)
    excess_grassroots = round(max(0.0, grassroots_lobbying_spent - grassroots_nontaxable), 2)

    # Under 26 U.S.C. § 4911(b), "excess lobbying expenditures" is the GREATER of:
    # (1) total lobbying expenditures minus the lobbying nontaxable amount, OR
    # (2) grassroots expenditures minus the grassroots nontaxable amount.
    taxable_excess = max(excess_total, excess_grassroots)
    excise_tax_4911 = round(taxable_excess * EXCISE_TAX_RATE, 2)

    # Under 26 C.F.R. § 1.501(h)-3(b), an electing public charity jeopardizes its
    # 501(c)(3) status only if its lobbying or grassroots expenditures normally
    # (averaged over a 4-year measuring period) exceed 150% of the respective ceiling.
    total_ceiling_150 = round(total_nontaxable * REVOCATION_CEILING_MULTIPLIER, 2)
    grassroots_ceiling_150 = round(grassroots_nontaxable * REVOCATION_CEILING_MULTIPLIER, 2)

    compliant = taxable_excess == 0.0
    exceeds_150_ceiling_single_year = (
        total_lobbying_spent > total_ceiling_150
        or grassroots_lobbying_spent > grassroots_ceiling_150
    )

    return {
        "exempt_purpose_expenditures": round(float(exempt_purpose_expenditures), 2),
        "lobbying_nontaxable_amount": total_nontaxable,
        "grassroots_nontaxable_amount": grassroots_nontaxable,
        "direct_lobbying_spent": round(float(direct_lobbying_spent), 2),
        "grassroots_lobbying_spent": round(float(grassroots_lobbying_spent), 2),
        "total_lobbying_spent": total_lobbying_spent,
        "remaining_total_capacity": round(max(0.0, total_nontaxable - total_lobbying_spent), 2),
        "remaining_grassroots_capacity": round(max(0.0, grassroots_nontaxable - grassroots_lobbying_spent), 2),
        "excess_total_lobbying": excess_total,
        "excess_grassroots_lobbying": excess_grassroots,
        "taxable_excess_expenditures_4911b": taxable_excess,
        "excise_tax_due_4911a": excise_tax_4911,
        "revocation_ceiling_total_150pct": total_ceiling_150,
        "revocation_ceiling_grassroots_150pct": grassroots_ceiling_150,
        "within_annual_safe_harbor": compliant,
        "exceeds_150pct_single_year_threshold": exceeds_150_ceiling_single_year,
        "election_form": "IRS Form 5768 (Election/Revocation of Election by an Eligible Section 501(c)(3) Organization To Make Expenditures To Influence Legislation)",
        "reporting_schedule": "IRS Form 990, Schedule C, Part II-A",
        "authority": "26 U.S.C. §§ 501(h), 4911(a)–(d); 26 C.F.R. §§ 1.501(h)-1 to -3, 56.4911-1",
    }
