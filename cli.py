#!/usr/bin/env python3
"""
CivicCompass CLI — Command-Line Interface for Nonprofit & Grant Compliance.

Usage examples:
  python3 cli.py eligibility --receipts 35000 --assets 40000 --entity corporation
  python3 cli.py form990 --receipts 120000 --assets 250000 --fye 12 --year 2026
  python3 cli.py lobbying --epe 750000 --direct 60000 --grassroots 20000
  python3 cli.py support --gifts 600000 --investment 25000 --donors 120000,80000
  python3 cli.py uniform-guidance --federal-expended 1100000 --direct 500000 --equipment 30000 --subawards 80000,35000
  python3 cli.py lint-articles --file articles.txt
"""

import argparse
from datetime import date
import json
import os
import sys
from typing import List

from core.articles_linter import lint_articles_of_incorporation, SAFE_HARBOR_CLAUSES
from core.donor_receipts import DonorReceiptInput, generate_donor_acknowledgment
from core.form1023_eligibility import Form1023Profile, evaluate_1023_eligibility
from core.form990_determiner import Form990Input, determine_form990_requirement
from core.lobbying_501h import calculate_501h_limits
from core.public_support import calculate_public_support_schedule_a
from core.reinstatement_advisor import ReinstatementInput, evaluate_reinstatement_pathway
from core.uniform_guidance import evaluate_uniform_guidance_award


def _parse_csv_floats(raw: str) -> List[float]:
    if not raw:
        return []
    out = []
    for part in raw.split(","):
        part = part.strip().replace("$", "")
        if part:
            out.append(float(part))
    return out


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="civiccompass",
        description="Deterministic 501(c)(3) tax and 2 CFR Part 200 grant compliance calculators.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. Form 1023 vs. 1023-EZ
    p_elig = sub.add_parser("eligibility", help="Evaluate IRS Form 1023 vs. Form 1023-EZ eligibility")
    p_elig.add_argument("--receipts", type=float, default=0.0, help="Max annual gross receipts ($)")
    p_elig.add_argument("--assets", type=float, default=0.0, help="Total assets fair market value ($)")
    p_elig.add_argument("--entity", type=str, default="corporation", choices=["corporation", "unincorporated_association", "trust", "llc"])
    p_elig.add_argument("--church", action="store_true", help="Organization is a church or convention of churches")
    p_elig.add_argument("--school", action="store_true", help="Organization is a school, college, or university")
    p_elig.add_argument("--hospital", action="store_true", help="Organization is a hospital or medical research org")
    p_elig.add_argument("--supporting", action="store_true", help="IRC 509(a)(3) supporting organization")
    p_elig.add_argument("--formation-date", type=str, default=None, help="Legal formation date (YYYY-MM-DD)")
    p_elig.add_argument("--submission-date", type=str, default=None, help="Planned Pay.gov submission date (YYYY-MM-DD)")

    # 2. Form 990 Determiner
    p_990 = sub.add_parser("form990", help="Determine required annual Form 990 series return and due dates")
    p_990.add_argument("--receipts", type=float, required=True, help="Current tax year gross receipts ($)")
    p_990.add_argument("--avg-receipts", type=float, default=None, help="3-year average gross receipts ($)")
    p_990.add_argument("--assets", type=float, required=True, help="End-of-year total assets ($)")
    p_990.add_argument("--ubi", type=float, default=0.0, help="Gross unrelated business income ($)")
    p_990.add_argument("--fye", type=int, default=12, help="Fiscal year-end month (1-12)")
    p_990.add_argument("--year", type=int, default=2026, help="Tax year")
    p_990.add_argument("--missed-years", type=int, default=0, help="Consecutive prior years unfiled")
    p_990.add_argument("--private-foundation", action="store_true", help="Classified as Private Foundation")
    p_990.add_argument("--church", action="store_true", help="Church or integrated auxiliary of a church")
    p_990.add_argument("--hospital", action="store_true", help="Operates one or more hospital facilities")
    p_990.add_argument("--daf", action="store_true", help="Sponsors Donor Advised Funds (IRC 4966)")
    p_990.add_argument("--supporting", action="store_true", help="IRC 509(a)(3) supporting organization")

    # 3. 501(h) Lobbying Calculator
    p_lob = sub.add_parser("lobbying", help="Calculate IRC 501(h) and 4911 lobbying expenditure ceilings")
    p_lob.add_argument("--epe", type=float, required=True, help="Exempt purpose expenditures ($)")
    p_lob.add_argument("--direct", type=float, default=0.0, help="Direct lobbying expenditures ($)")
    p_lob.add_argument("--grassroots", type=float, default=0.0, help="Grassroots lobbying expenditures ($)")

    # 4. Schedule A Public Support Calculator
    p_sup = sub.add_parser("support", help="Calculate 5-year Schedule A Part II public support percentage")
    p_sup.add_argument("--gifts", type=float, required=True, help="5-year total gifts, grants, and contributions ($)")
    p_sup.add_argument("--gov-services", type=float, default=0.0, help="5-year tax revenues & gov facilities ($)")
    p_sup.add_argument("--investment", type=float, default=0.0, help="5-year gross investment income ($)")
    p_sup.add_argument("--ubi-net", type=float, default=0.0, help="5-year net unrelated business income ($)")
    p_sup.add_argument("--other", type=float, default=0.0, help="5-year other income ($)")
    p_sup.add_argument("--donors", type=str, default="", help="Comma-separated 5-year private donor totals ($)")

    # 5. OMB Uniform Guidance (2 CFR Part 200)
    p_ug = sub.add_parser("uniform-guidance", help="Evaluate 2 CFR Part 200 Single Audit and MTDC indirect costs")
    p_ug.add_argument("--federal-expended", type=float, required=True, help="Total FY federal awards expended ($)")
    p_ug.add_argument("--direct", type=float, required=True, help="Award total direct costs ($)")
    p_ug.add_argument("--equipment", type=float, default=0.0, help="Equipment and capital expenditures ($)")
    p_ug.add_argument("--subawards", type=str, default="", help="Comma-separated individual subaward amounts ($)")
    p_ug.add_argument("--other-exclusions", type=float, default=0.0, help="Other 2 CFR 200.1 MTDC exclusions (rent, participant support, scholarships) ($)")
    p_ug.add_argument("--legacy-pre-2024", action="store_true", help="Use pre-Oct 2024 thresholds ($750k / 10% / $25k)")

    # 6. Articles of Incorporation Linter
    p_lint = sub.add_parser("lint-articles", help="Audit draft Articles of Incorporation against 26 CFR 1.501(c)(3)-1(b)")
    p_lint.add_argument("--file", type=str, default=None, help="Path to text file containing draft Articles")
    p_lint.add_argument("--sample", action="store_true", help="Run linter against IRS Pub 557 safe-harbor clauses")

    # 7. Donor Gift Acknowledgment & Quid Pro Quo Receipt Generator
    p_rcpt = sub.add_parser("donor-receipt", help="Generate IRC 170(f)(8) / 6115 donor acknowledgment receipt")
    p_rcpt.add_argument("--org-name", type=str, required=True, help="Legal name of the 501(c)(3) organization")
    p_rcpt.add_argument("--ein", type=str, required=True, help="Organization EIN (XX-XXXXXXX)")
    p_rcpt.add_argument("--donor", type=str, required=True, help="Donor full name")
    p_rcpt.add_argument("--date", type=str, required=True, help="Contribution date (YYYY-MM-DD)")
    p_rcpt.add_argument("--type", type=str, default="cash", choices=["cash", "noncash"], help="Contribution type")
    p_rcpt.add_argument("--amount", type=float, default=0.0, help="Cash contribution amount ($)")
    p_rcpt.add_argument("--fmv-goods", type=float, default=0.0, help="FMV of goods or services provided ($)")
    p_rcpt.add_argument("--goods-desc", type=str, default="", help="Description of goods or services provided")
    p_rcpt.add_argument("--property-desc", type=str, default="", help="Description of noncash property donated")
    p_rcpt.add_argument("--donor-est-value", type=float, default=0.0, help="Donor-estimated noncash value ($) for IRS threshold checks only")
    p_rcpt.add_argument("--intangible-religious", action="store_true", help="Only intangible religious benefits were provided")

    # 8. Rev. Proc. 2014-11 Automatic Revocation Reinstatement Advisor
    p_rein = sub.add_parser("reinstatement", help="Evaluate IRS Rev. Proc. 2014-11 reinstatement pathways")
    p_rein.add_argument("--revocation-date", type=str, required=True, help="Date on IRS Revocation Letter (YYYY-MM-DD)")
    p_rein.add_argument("--list-date", type=str, default=None, help="Date posted on IRS Revocation List (YYYY-MM-DD)")
    p_rein.add_argument("--apply-date", type=str, default="2026-12-31", help="Planned Pay.gov application date (YYYY-MM-DD)")
    p_rein.add_argument("--required-full-990", action="store_true", help="Required full Form 990 in at least one of the 3 missed years")
    p_rein.add_argument("--previously-revoked", action="store_true", help="Previously automatically revoked under IRC 6033(j)")
    p_rein.add_argument("--ineligible-1023ez", action="store_true", help="Ineligible to file Form 1023-EZ")
    p_rein.add_argument("--no-reasonable-cause-1yr", action="store_true", help="Cannot establish reasonable cause for even 1 missed year")
    p_rein.add_argument("--reasonable-cause-all-3yrs", action="store_true", help="Can establish reasonable cause for all 3 missed years")

    # 9. Offline 50-Guide Reference Library Search
    p_guides = sub.add_parser("guides", help="List or search the 50-guide nonprofit statutory reference library")
    p_guides.add_argument("--list", action="store_true", help="List all 50 guide titles with 1-based index numbers")
    p_guides.add_argument("--query", type=str, default=None, help="Case-insensitive keyword filter across titles and body text")
    p_guides.add_argument("--index", type=int, default=None, help="Retrieve a single guide by 1-based index (1-50)")

    return parser


def main(argv: List[str] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "eligibility":
            prof = Form1023Profile(
                entity_type=args.entity,
                gross_receipts_past_3_years=[args.receipts],
                gross_receipts_projected_3_years=[args.receipts],
                total_assets_fair_market_value=args.assets,
                is_church_or_convention=args.church,
                is_school_college_university=args.school,
                is_hospital_or_medical_research=args.hospital,
                is_supporting_organization_509a3=args.supporting,
                formation_date=date.fromisoformat(args.formation_date) if args.formation_date else None,
                submission_date=date.fromisoformat(args.submission_date) if args.submission_date else None,
            )
            result = evaluate_1023_eligibility(prof)
        elif args.command == "form990":
            avg_r = args.avg_receipts if args.avg_receipts is not None else args.receipts
            inp = Form990Input(
                is_private_foundation=args.private_foundation,
                is_church_or_integrated_auxiliary=args.church,
                maintains_donor_advised_funds=args.daf,
                operates_hospital_facility=args.hospital,
                is_supporting_org_509a3=args.supporting,
                gross_receipts_current_year=args.receipts,
                gross_receipts_3yr_average=avg_r,
                total_assets_end_of_year=args.assets,
                unrelated_business_gross_income=args.ubi,
                fiscal_year_end_month=args.fye,
                tax_year=args.year,
                consecutive_missed_years=args.missed_years,
            )
            result = determine_form990_requirement(inp)
        elif args.command == "lobbying":
            result = calculate_501h_limits(
                exempt_purpose_expenditures=args.epe,
                direct_lobbying_spent=args.direct,
                grassroots_lobbying_spent=args.grassroots,
            )
        elif args.command == "support":
            result = calculate_public_support_schedule_a(
                five_year_gifts_grants_contributions=args.gifts,
                five_year_tax_revenues_and_gov_services=args.gov_services,
                five_year_gross_investment_income=args.investment,
                five_year_net_unrelated_business_income=args.ubi_net,
                five_year_other_income=args.other,
                major_private_donor_5yr_totals=_parse_csv_floats(args.donors),
            )
        elif args.command == "uniform-guidance":
            result = evaluate_uniform_guidance_award(
                total_federal_expenditures_fy=args.federal_expended,
                direct_costs_total=args.direct,
                equipment_capital_expenditures=args.equipment,
                subaward_amounts=_parse_csv_floats(args.subawards),
                apply_2024_revisions=not args.legacy_pre_2024,
                other_mtdc_exclusions=args.other_exclusions,
            )
        elif args.command == "lint-articles":
            if args.sample:
                text = "\n\n".join(SAFE_HARBOR_CLAUSES.values())
            elif args.file:
                with open(args.file, "r", encoding="utf-8") as f:
                    text = f.read()
            else:
                text = sys.stdin.read()
            result = lint_articles_of_incorporation(text)
        elif args.command == "donor-receipt":
            result = generate_donor_acknowledgment(
                DonorReceiptInput(
                    organization_name=args.org_name,
                    organization_ein=args.ein,
                    donor_name=args.donor,
                    contribution_date=date.fromisoformat(args.date),
                    contribution_type=args.type,
                    cash_amount=args.amount,
                    fmv_goods_or_services_provided=args.fmv_goods,
                    goods_or_services_description=args.goods_desc,
                    noncash_property_description=args.property_desc,
                    donor_estimated_noncash_value=args.donor_est_value,
                    is_intangible_religious_benefit_only=args.intangible_religious,
                )
            )
        elif args.command == "reinstatement":
            result = evaluate_reinstatement_pathway(
                ReinstatementInput(
                    revocation_letter_date=date.fromisoformat(args.revocation_date),
                    revocation_list_post_date=date.fromisoformat(args.list_date) if args.list_date else None,
                    planned_application_date=date.fromisoformat(args.apply_date),
                    eligible_for_990ez_or_990n_all_3_years=not args.required_full_990,
                    previously_auto_revoked=args.previously_revoked,
                    eligible_for_form_1023_ez=not args.ineligible_1023ez,
                    can_show_reasonable_cause_one_year=not args.no_reasonable_cause_1yr,
                    can_show_reasonable_cause_all_three_years=args.reasonable_cause_all_3yrs,
                )
            )
        elif args.command == "guides":
            guides_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "guides_content.json")
            with open(guides_path, "r", encoding="utf-8") as f:
                guides_data = json.load(f)
            items = list(guides_data.items())
            if args.index is not None:
                if not (1 <= args.index <= len(items)):
                    parser.error(f"--index must be between 1 and {len(items)}")
                title, paragraphs = items[args.index - 1]
                result = {"index": args.index, "title": title, "paragraphs": paragraphs}
            elif args.query:
                needle = args.query.strip().lower()
                matches = [
                    {"index": idx, "title": title, "paragraphs": paragraphs}
                    for idx, (title, paragraphs) in enumerate(items, start=1)
                    if needle in (title + " " + " ".join(paragraphs)).lower()
                ]
                result = {"query": args.query, "match_count": len(matches), "matches": matches}
            else:
                result = {
                    "total_guides": len(items),
                    "guides": [{"index": idx, "title": title} for idx, (title, _) in enumerate(items, start=1)],
                }
        else:
            parser.print_help()
            return 1
    except (ValueError, OSError) as exc:
        sys.stderr.write(f"Error: {exc}\n")
        return 2

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
