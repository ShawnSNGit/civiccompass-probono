"""
Donor Gift Acknowledgment & Quid Pro Quo Receipt Generator.

Generates compliant written acknowledgments and calculates deductible amounts
for charitable contributions received by 501(c)(3) organizations under the
Internal Revenue Code and IRS Publication 1771.

Statutory & Regulatory References:
- 26 U.S.C. § 170(f)(8) (Contemporaneous written acknowledgment for contributions of $250 or more)
- 26 U.S.C. § 170(f)(11)(B)–(C) (Form 8283 > $500 and qualified appraisal > $5,000 for noncash property)
- 26 U.S.C. § 6115 (Written disclosure statement for quid pro quo contributions over $75)
- 26 U.S.C. § 6714 ($10 per contribution / $5,000 per fundraising event penalty for missing § 6115 disclosures)
- 26 C.F.R. §§ 1.170A-13(f), 1.6115-1
- IRS Publication 1771 (Charitable Contributions—Substantiation and Disclosure Requirements)
"""

from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Optional


CWA_THRESHOLD_170F8 = 250.0
QUID_PRO_QUO_THRESHOLD_6115 = 75.0
NONCASH_FORM_8283_THRESHOLD = 500.0
NONCASH_APPRAISAL_THRESHOLD = 5_000.0
QUID_PRO_QUO_PENALTY_PER_CONTRIBUTION = 10.0
QUID_PRO_QUO_PENALTY_EVENT_CAP = 5_000.0


@dataclass
class DonorReceiptInput:
    """Parameters for generating an IRC §§ 170(f)(8) / 6115 donor acknowledgment."""

    organization_name: str
    organization_ein: str
    donor_name: str
    contribution_date: date
    contribution_type: str = "cash"
    cash_amount: float = 0.0
    fmv_goods_or_services_provided: float = 0.0
    goods_or_services_description: str = ""
    noncash_property_description: str = ""
    donor_estimated_noncash_value: float = 0.0
    is_intangible_religious_benefit_only: bool = False


def generate_donor_acknowledgment(inp: DonorReceiptInput) -> Dict[str, object]:
    """
    Validate contribution parameters, determine applicable IRC §§ 170(f)(8),
    170(f)(11), 6115, and 6714 requirements, and produce a ready-to-send
    written acknowledgment letter.
    """
    contrib_type = (inp.contribution_type or "").strip().lower()
    if contrib_type not in ("cash", "noncash"):
        raise ValueError("contribution_type must be 'cash' or 'noncash'")

    if (
        inp.cash_amount < 0
        or inp.fmv_goods_or_services_provided < 0
        or inp.donor_estimated_noncash_value < 0
    ):
        raise ValueError("Contribution and fair market value amounts cannot be negative")

    is_cash = contrib_type == "cash"
    cash_amt = round(float(inp.cash_amount), 2)
    goods_fmv = round(float(inp.fmv_goods_or_services_provided), 2)
    noncash_est = round(float(inp.donor_estimated_noncash_value), 2)

    compliance_alerts: List[str] = []

    if is_cash:
        cwa_required = cash_amt >= CWA_THRESHOLD_170F8
        quid_pro_quo_required = (
            cash_amt > QUID_PRO_QUO_THRESHOLD_6115
            and goods_fmv > 0.0
            and not inp.is_intangible_religious_benefit_only
        )
        deductible_amount: Optional[float] = round(max(0.0, cash_amt - goods_fmv), 2)
    else:
        cwa_required = noncash_est >= CWA_THRESHOLD_170F8
        quid_pro_quo_required = False
        deductible_amount = None

        if noncash_est == 0.0:
            compliance_alerts.append(
                "Noncash Valuation Not Supplied: Under 26 U.S.C. § 170(f)(8)(B)(i), a "
                "contemporaneous written acknowledgment is required if the donor claims a "
                "deduction of $250 or more. The charity should describe the property in detail "
                "without assigning a dollar value."
            )
        if noncash_est > NONCASH_FORM_8283_THRESHOLD:
            compliance_alerts.append(
                "IRS Form 8283 Notice (26 U.S.C. § 170(f)(11)(B)): For noncash charitable "
                "contributions exceeding $500, the donor must complete and attach IRS Form 8283 "
                "(Section A) to their federal tax return."
            )
        if noncash_est > NONCASH_APPRAISAL_THRESHOLD:
            compliance_alerts.append(
                "Qualified Appraisal Notice (26 U.S.C. § 170(f)(11)(C)): For noncash property "
                "or groups of similar items exceeding $5,000 (excluding publicly traded securities), "
                "the donor must obtain a qualified appraisal and complete Form 8283, Section B, "
                "including the donee organization's acknowledgment signature."
            )

    if quid_pro_quo_required:
        compliance_alerts.append(
            f"Quid Pro Quo Disclosure Required (26 U.S.C. §§ 6115 & 6714): Because the cash payment "
            f"(${cash_amt:,.2f}) exceeds ${QUID_PRO_QUO_THRESHOLD_6115:,.0f} and goods or services "
            f"(estimated FMV ${goods_fmv:,.2f}) were provided in return, failure to issue this written "
            f"disclosure exposes the organization to a penalty of "
            f"${QUID_PRO_QUO_PENALTY_PER_CONTRIBUTION:,.0f} per contribution, capped at "
            f"${QUID_PRO_QUO_PENALTY_EVENT_CAP:,.0f} per fundraising event or mailing."
        )

    # Statutory goods-or-services clause (26 U.S.C. § 170(f)(8)(B)(ii)–(iii))
    if inp.is_intangible_religious_benefit_only:
        goods_clause = (
            "No goods or services were provided in exchange for this contribution other than "
            "intangible religious benefits, which consist solely of benefits provided by a "
            "religious organization that generally are not sold in a commercial transaction "
            "outside the donative context (26 U.S.C. § 170(f)(8)(B)(iii))."
        )
    elif goods_fmv > 0.0:
        desc = (inp.goods_or_services_description or "").strip() or "goods or services"
        if is_cash:
            goods_clause = (
                f"In exchange for your contribution, {inp.organization_name} provided the following "
                f"goods or services: {desc}. The good-faith estimate of the fair market value of "
                f"these goods or services is ${goods_fmv:,.2f}. For federal income tax purposes, "
                f"your deductible charitable contribution is limited to the excess of the amount "
                f"contributed over the fair market value of the goods or services provided: "
                f"${deductible_amount:,.2f} (26 U.S.C. § 6115)."
            )
        else:
            goods_clause = (
                f"In exchange for your noncash contribution, {inp.organization_name} provided the "
                f"following goods or services: {desc}. The good-faith estimate of the fair market "
                f"value of these goods or services is ${goods_fmv:,.2f}."
            )
    else:
        goods_clause = (
            "No goods or services were provided to you by the organization in whole or partial "
            "consideration for this contribution (26 U.S.C. § 170(f)(8)(B)(ii))."
        )

    if is_cash:
        contribution_line = f"Cash Contribution Amount: ${cash_amt:,.2f}"
    else:
        prop_desc = (inp.noncash_property_description or "").strip() or "[Insert detailed description of donated property]"
        contribution_line = (
            f"Noncash Property Description: {prop_desc}\n"
            "(Per IRS Publication 1771, the recipient organization does not assign a dollar "
            "value to noncash property. Responsibility for valuing donated property for tax "
            "deduction purposes rests with the donor.)"
        )

    receipt_lines = [
        inp.organization_name.strip(),
        f"EIN: {inp.organization_ein.strip()}",
        "501(c)(3) Charitable Contribution Written Acknowledgment",
        "-" * 60,
        f"Donor Name: {inp.donor_name.strip()}",
        f"Date of Contribution: {inp.contribution_date.isoformat()}",
        contribution_line,
        "",
        goods_clause,
        "",
        f"{inp.organization_name.strip()} is a tax-exempt organization described in Section 501(c)(3) "
        "of the Internal Revenue Code. Contributions are deductible to the extent allowed by law. "
        "Please retain this contemporaneous written acknowledgment with your federal tax records.",
    ]
    receipt_text = "\n".join(receipt_lines)

    return {
        "organization_name": inp.organization_name.strip(),
        "organization_ein": inp.organization_ein.strip(),
        "donor_name": inp.donor_name.strip(),
        "contribution_date": inp.contribution_date.isoformat(),
        "contribution_type": contrib_type,
        "cash_amount_usd": cash_amt if is_cash else None,
        "fmv_goods_or_services_usd": goods_fmv,
        "deductible_amount_usd": deductible_amount,
        "cwa_required_170f8": cwa_required,
        "quid_pro_quo_disclosure_required_6115": quid_pro_quo_required,
        "compliance_alerts": compliance_alerts,
        "receipt_text": receipt_text,
        "authority": "26 U.S.C. §§ 170(f)(8), 170(f)(11), 6115, 6714; 26 C.F.R. §§ 1.170A-13(f), 1.6115-1; IRS Publication 1771",
    }
