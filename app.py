"""
CivicCompass Pro Bono — Nonprofit & Federal Grant Compliance Workbench.

Interactive statutory calculator and reference suite for nonprofit legal
clinics, pro bono counsel, and community organizations.
"""

from datetime import date
import json
import os
import streamlit as st

from core.articles_linter import lint_articles_of_incorporation, SAFE_HARBOR_CLAUSES
from core.donor_receipts import DonorReceiptInput, generate_donor_acknowledgment
from core.form1023_eligibility import Form1023Profile, evaluate_1023_eligibility
from core.form990_determiner import Form990Input, determine_form990_requirement
from core.lobbying_501h import calculate_501h_limits
from core.public_support import calculate_public_support_schedule_a
from core.reinstatement_advisor import ReinstatementInput, evaluate_reinstatement_pathway
from core.uniform_guidance import GRANT_PROGRAMS, evaluate_uniform_guidance_award


st.set_page_config(
    page_title="CivicCompass Pro Bono | Nonprofit & Grant Compliance",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSS_PATH = os.path.join(BASE_DIR, "assets", "styles.css")
if os.path.exists(CSS_PATH):
    with open(CSS_PATH, "r", encoding="utf-8") as css_file:
        st.markdown(f"<style>{css_file.read()}</style>", unsafe_allow_html=True)

st.markdown(
    """
    <div class="header-banner">
        <div class="header-title">CivicCompass Pro Bono</div>
        <div class="header-subtitle">
            Statutory &amp; Regulatory Compliance Workbench for 501(c)(3) Nonprofits, Legal Aid Clinics, and Federal Grantees
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

SECTIONS = [
    "1. Form 1023 vs. 1023-EZ Eligibility",
    "2. Articles of Incorporation Linter",
    "3. Annual Form 990 & Filing Deadlines",
    "4. IRC 501(h) Lobbying & Schedule A Support",
    "5. Federal Grant Audits (2 CFR Part 200)",
    "6. Donor Receipts & Quid Pro Quo (§§ 170(f)(8), 6115)",
    "7. 50-Guide Reference Library & Checklist",
    "8. Statutory Practice Questions",
]

section = st.sidebar.radio("Compliance Workbench", SECTIONS)
st.sidebar.markdown("---")
st.sidebar.caption(
    "Statutory baseline: IRC §§ 501(c)(3), 501(h), 508(a), 509(a), 4911, 6033; "
    "26 C.F.R. Part 1; OMB Uniform Guidance 2 C.F.R. Part 200 (2024 Revisions, 89 FR 30046)."
)


# ---------------------------------------------------------------------------
# SECTION 1: FORM 1023 VS. 1023-EZ ELIGIBILITY
# ---------------------------------------------------------------------------
if section == "1. Form 1023 vs. 1023-EZ Eligibility":
    st.subheader("IRS Form 1023 vs. Form 1023-EZ Eligibility Evaluator")
    st.write(
        "Evaluates applicant eligibility under IRS Revenue Procedure 2024-5 and the Form 1023-EZ "
        "Eligibility Worksheet, including the 27-month retroactive exemption window under 26 U.S.C. § 508(a)."
    )

    col_left, col_right = st.columns(2)
    with col_left:
        entity_type = st.selectbox(
            "State Legal Entity Type",
            options=["corporation", "unincorporated_association", "trust", "llc"],
            format_func=lambda x: {
                "corporation": "Nonprofit / Nonstock Corporation",
                "unincorporated_association": "Unincorporated Association",
                "trust": "Charitable Trust",
                "llc": "Limited Liability Company (LLC)",
            }[x],
        )
        max_past_receipts = st.number_input(
            "Highest Annual Gross Receipts in Past 3 Years ($)",
            min_value=0.0,
            value=18_000.0,
            step=1_000.0,
        )
        max_proj_receipts = st.number_input(
            "Highest Projected Annual Gross Receipts in Next 3 Years ($)",
            min_value=0.0,
            value=35_000.0,
            step=1_000.0,
        )
        total_assets = st.number_input(
            "Fair Market Value of Total Assets ($)",
            min_value=0.0,
            value=25_000.0,
            step=5_000.0,
        )
        formation_dt = st.date_input("Legal Formation Date (Articles Stamped)", value=date(2026, 3, 15))
        submission_dt = st.date_input("Planned Pay.gov Submission Date", value=date(2026, 11, 15))

    with col_right:
        st.markdown("**Statutory Disqualifier Screen (Rev. Proc. 2024-5)**")
        inc_us = st.checkbox("Formed under United States domestic state/territorial law", value=True)
        addr_us = st.checkbox("Mailing address located within the United States", value=True)
        is_church = st.checkbox("Church, synagogue, mosque, or convention of churches (§ 170(b)(1)(A)(i))")
        is_school = st.checkbox("School, college, or university (§ 170(b)(1)(A)(ii))")
        is_hospital = st.checkbox("Hospital or medical research organization (§ 170(b)(1)(A)(iii) / § 501(r))")
        is_supporting = st.checkbox("Supporting organization (§ 509(a)(3))")
        is_credit = st.checkbox("Credit counseling or debt management organization (§ 501(q))")
        has_daf = st.checkbox("Maintains Donor Advised Funds (§ 4966)")
        is_successor = st.checkbox("Successor to a for-profit business entity")
        prior_revoked = st.checkbox("Previously revoked for cause other than 3-year non-filing")

    profile = Form1023Profile(
        entity_type=entity_type,
        incorporated_in_us=inc_us,
        mailing_address_in_us=addr_us,
        gross_receipts_past_3_years=[max_past_receipts],
        gross_receipts_projected_3_years=[max_proj_receipts],
        total_assets_fair_market_value=total_assets,
        is_church_or_convention=is_church,
        is_school_college_university=is_school,
        is_hospital_or_medical_research=is_hospital,
        is_supporting_organization_509a3=is_supporting,
        is_credit_counseling_org=is_credit,
        maintains_donor_advised_funds=has_daf,
        is_successor_to_for_profit=is_successor,
        was_previously_revoked_other_than_nonfiling=prior_revoked,
        formation_date=formation_dt,
        submission_date=submission_dt,
    )
    res = evaluate_1023_eligibility(profile)

    st.markdown("---")
    m1, m2, m3 = st.columns(3)
    m1.metric("Recommended IRS Application", res["recommended_form"])
    m2.metric("Pay.gov User Fee", f"${res['irs_user_fee_usd']}")
    if res["retroactive_exemption"]:
        m3.metric(
            "Elapsed Months Since Formation",
            f"{res['retroactive_exemption']['months_since_formation']} mos (Limit: 27 mos)",
            delta=f"Deadline: {res['retroactive_exemption']['retroactive_deadline']}",
        )

    if res["eligible_for_1023_ez"]:
        st.success(
            "Qualifies for IRS Form 1023-EZ under Rev. Proc. 2024-5. All gross receipts, total assets, "
            "entity structure, and activity screens passed."
        )
    else:
        st.warning(
            f"Ineligible for Form 1023-EZ ({len(res['disqualifiers'])} statutory disqualifier(s) triggered). "
            "Must file the full IRS Form 1023 on Pay.gov."
        )
        for d in res["disqualifiers"]:
            st.markdown(f"- **{d['rule']}:** {d['reason']}")

    if res["retroactive_exemption"]:
        st.info(f"**IRC § 508(a) Effective Date Rule:** {res['retroactive_exemption']['effective_date_rule']}")


# ---------------------------------------------------------------------------
# SECTION 2: ARTICLES OF INCORPORATION LINTER
# ---------------------------------------------------------------------------
elif section == "2. Articles of Incorporation Linter":
    st.subheader("Articles of Incorporation Organizational Test Linter (26 C.F.R. § 1.501(c)(3)-1(b))")
    st.write(
        "Audits draft Articles of Incorporation against IRS Publication 557 and 26 C.F.R. § 1.501(c)(3)-1(b) "
        "for the four mandatory organizational test clauses."
    )

    default_sample = (
        f"{SAFE_HARBOR_CLAUSES['purpose_clause']}\n\n"
        f"{SAFE_HARBOR_CLAUSES['inurement_and_lobbying_clause']}\n\n"
        f"{SAFE_HARBOR_CLAUSES['dissolution_clause']}"
    )
    draft_text = st.text_area(
        "Paste Draft Articles of Incorporation (Purpose, Inurement, Lobbying, and Dissolution Articles):",
        value=default_sample,
        height=220,
    )

    audit = lint_articles_of_incorporation(draft_text)
    if audit["passes_organizational_test"]:
        st.success(
            f"Organizational Test Passed ({audit['passed_checks']}/{audit['total_checks']} mandatory clauses verified)."
        )
    else:
        st.error(
            f"Organizational Test Incomplete ({audit['passed_checks']}/{audit['total_checks']} checks passed). "
            "Filing Articles without the missing clauses below will stall Form 1023 review."
        )

    for item in audit["checks"]:
        status_label = "[PASS]" if item["passed"] else "[MISSING]"
        st.markdown(f"- **{status_label} {item['requirement']}:** {item['detail']}")

    if audit["recommended_irs_pub557_clauses"]:
        st.markdown("#### Recommended IRS Publication 557 Safe-Harbor Language")
        for key, clause_text in audit["recommended_irs_pub557_clauses"].items():
            st.code(clause_text, language="text")


# ---------------------------------------------------------------------------
# SECTION 3: ANNUAL FORM 990 & DEADLINES / REINSTATEMENT ADVISOR
# ---------------------------------------------------------------------------
elif section == "3. Annual Form 990 & Filing Deadlines":
    tab_990, tab_rein = st.tabs([
        "Annual Form 990 & Deadlines",
        "Rev. Proc. 2014-11 Reinstatement Advisor",
    ])

    with tab_990:
        st.subheader("Annual IRS Form 990 Series Determiner & Deadline Calculator")
        st.write(
            "Determines the required annual information return (`Form 990-N`, `Form 990-EZ`, `Form 990`, "
            "`Form 990-PF`, and `Form 990-T` for Unrelated Business Income) and computes filing due dates under "
            "26 C.F.R. § 1.6033-2(e) (with 26 U.S.C. § 7503 weekend adjustment)."
        )

        c1, c2 = st.columns(2)
        with c1:
            gr_curr = st.number_input("Current Tax Year Gross Receipts ($)", min_value=0.0, value=85_000.0, step=5_000.0)
            gr_avg = st.number_input("3-Year Average Annual Gross Receipts ($)", min_value=0.0, value=62_000.0, step=5_000.0)
            assets_eoy = st.number_input("End-of-Year Total Assets ($)", min_value=0.0, value=140_000.0, step=10_000.0)
            ubi_gross = st.number_input("Gross Unrelated Business Income (UBI) ($)", min_value=0.0, value=0.0, step=250.0)

        with c2:
            fye_month = st.selectbox(
                "Fiscal Year-End Month",
                options=list(range(1, 13)),
                index=11,
                format_func=lambda m: date(2026, m, 1).strftime("%B (%m)"),
            )
            tax_yr = st.number_input("Tax Year", min_value=2020, max_value=2035, value=2026, step=1)
            missed_yrs = st.number_input("Consecutive Prior Years Unfiled", min_value=0, max_value=5, value=0, step=1)
            is_pf = st.checkbox("Classified as a Private Foundation (§ 509(a))")
            is_sup = st.checkbox("Classified as a § 509(a)(3) Supporting Organization")
            is_hosp = st.checkbox("Operates a Hospital Facility (Schedule H)")
            is_daf_sponsor = st.checkbox("Sponsors Donor Advised Funds (§ 4966)")

        res990 = determine_form990_requirement(
            Form990Input(
                is_private_foundation=is_pf,
                maintains_donor_advised_funds=is_daf_sponsor,
                operates_hospital_facility=is_hosp,
                is_supporting_org_509a3=is_sup,
                gross_receipts_current_year=gr_curr,
                gross_receipts_3yr_average=gr_avg,
                total_assets_end_of_year=assets_eoy,
                unrelated_business_gross_income=ubi_gross,
                fiscal_year_end_month=fye_month,
                tax_year=int(tax_yr),
                consecutive_missed_years=int(missed_yrs),
            )
        )

        st.markdown("---")
        k1, k2, k3 = st.columns(3)
        orig_delta = (
            "Weekend-adjusted (§ 7503)"
            if res990["original_due_date_irc_7503_weekend_adjusted"] != res990["original_due_date"]
            else None
        )
        ext_delta = (
            "Weekend-adjusted (§ 7503)"
            if res990["extended_due_date_irc_7503_weekend_adjusted"]
            and res990["extended_due_date_irc_7503_weekend_adjusted"] != res990["extended_due_date_form_8868"]
            else None
        )
        k1.metric("Required Annual Return", res990["primary_form"])
        k2.metric("Original Statutory Due Date", res990["original_due_date_irc_7503_weekend_adjusted"], delta=orig_delta)
        k3.metric(
            "Form 8868 Extended Due Date",
            res990["extended_due_date_irc_7503_weekend_adjusted"] or "N/A (990-N not extendable)",
            delta=ext_delta,
        )

        st.info(f"**Statutory Basis:** {res990['rationale']}")
        for filing in res990["additional_filings"]:
            st.warning(filing)
        for note in res990["notes"]:
            st.error(note) if res990["revocation_risk_level"] in ("CRITICAL", "REVOKED") else st.warning(note)

    with tab_rein:
        st.subheader("IRS Rev. Proc. 2014-11 Automatic Revocation Reinstatement Advisor")
        st.write(
            "Determines the applicable reinstatement pathway (Sections 4, 5, 6, or 7 of IRS Rev. Proc. 2014-11) "
            "after automatic revocation under **26 U.S.C. § 6033(j)** for three consecutive missed annual filings."
        )
        ra1, ra2 = st.columns(2)
        with ra1:
            rev_letter_dt = st.date_input("IRS Revocation Letter Date (CP 120A)", value=date(2026, 5, 15))
            use_list_dt = st.checkbox("Include IRS Revocation List Posting Date", value=False)
            rev_list_dt = (
                st.date_input("IRS Revocation List Post Date", value=date(2026, 6, 1))
                if use_list_dt
                else None
            )
            planned_apply_dt = st.date_input("Planned Pay.gov Application Date", value=date(2026, 12, 31))
        with ra2:
            elig_ez_n = st.checkbox("Eligible for Form 990-EZ or 990-N in all 3 missed years", value=True)
            prev_rev = st.checkbox("Previously automatically revoked under § 6033(j)", value=False)
            elig_1023ez = st.checkbox("Currently eligible to file Form 1023-EZ", value=True)
            rc_1yr = st.checkbox("Can show reasonable cause for at least 1 missed year", value=True)
            rc_3yr = st.checkbox("Can show reasonable cause for ALL 3 missed years", value=False)

        rein = evaluate_reinstatement_pathway(
            ReinstatementInput(
                revocation_letter_date=rev_letter_dt,
                revocation_list_post_date=rev_list_dt,
                planned_application_date=planned_apply_dt,
                eligible_for_990ez_or_990n_all_3_years=elig_ez_n,
                previously_auto_revoked=prev_rev,
                eligible_for_form_1023_ez=elig_1023ez,
                can_show_reasonable_cause_one_year=rc_1yr,
                can_show_reasonable_cause_all_three_years=rc_3yr,
            )
        )

        st.markdown("---")
        rm1, rm2, rm3 = st.columns(3)
        rm1.metric("Recommended Form", rein["recommended_form"])
        rm2.metric("Pay.gov User Fee", f"${rein['irs_user_fee_usd']}")
        rm3.metric("15-Month Window Deadline", rein["fifteen_month_deadline"])

        if rein["retroactive_to_revocation_date"]:
            st.success(f"**{rein['pathway_name']}** — Eligible for retroactive reinstatement.")
        else:
            st.warning(f"**{rein['pathway_name']}** — Prospective reinstatement only.")

        for w in rein["warnings"]:
            st.error(w)

        st.markdown("**Required Action Steps**")
        for step in rein["required_action_steps"]:
            st.markdown(f"- {step}")


# ---------------------------------------------------------------------------
# SECTION 4: IRC 501(h) LOBBYING & SCHEDULE A PUBLIC SUPPORT
# ---------------------------------------------------------------------------
elif section == "4. IRC 501(h) Lobbying & Schedule A Support":
    tab_lobby, tab_support = st.tabs([
        "IRC §§ 501(h) & 4911 Lobbying Calculator",
        "Schedule A Public Support Calculator (§ 170(b)(1)(A)(vi))",
    ])

    with tab_lobby:
        st.subheader("IRC §§ 501(h) & 4911 Lobbying Expenditure Calculator")
        st.write(
            "Computes the sliding-scale Lobbying Nontaxable Amount (26 U.S.C. § 4911(c)(2)), "
            "the 25% Grassroots Nontaxable Amount (§ 4911(c)(4)), and any 25% excess lobbying excise tax (§ 4911(a))."
        )
        l1, l2, l3 = st.columns(3)
        epe = l1.number_input("Exempt Purpose Expenditures (EPE) ($)", min_value=0.0, value=750_000.0, step=25_000.0)
        direct_spent = l2.number_input("Direct Lobbying Expenditures ($)", min_value=0.0, value=60_000.0, step=5_000.0)
        grass_spent = l3.number_input("Grassroots Lobbying Expenditures ($)", min_value=0.0, value=20_000.0, step=2_500.0)

        lob = calculate_501h_limits(epe, direct_spent, grass_spent)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Lobbying Ceiling", f"${lob['lobbying_nontaxable_amount']:,.2f}")
        m2.metric("Grassroots Ceiling (25%)", f"${lob['grassroots_nontaxable_amount']:,.2f}")
        m3.metric("Total Lobbying Spent", f"${lob['total_lobbying_spent']:,.2f}")
        m4.metric("§ 4911 Excise Tax Due", f"${lob['excise_tax_due_4911a']:,.2f}")

        if lob["within_annual_safe_harbor"]:
            st.success(
                f"Within IRC § 501(h) safe harbor. Remaining total capacity: "
                f"${lob['remaining_total_capacity']:,.2f} (Grassroots remaining: ${lob['remaining_grassroots_capacity']:,.2f})."
            )
        else:
            st.error(
                f"Exceeds annual nontaxable ceiling by ${lob['taxable_excess_expenditures_4911b']:,.2f}. "
                f"Triggers a 25% excise tax of ${lob['excise_tax_due_4911a']:,.2f} on Form 4720."
            )

    with tab_support:
        st.subheader("Schedule A Public Support Fraction Calculator (26 U.S.C. § 170(b)(1)(A)(vi))")
        st.write(
            "Calculates the 5-year rolling public support percentage and applies the 2% single-donor "
            "cap under 26 C.F.R. § 1.170A-9(f)(6) (note: government grants and grants from other "
            "§ 170(b)(1)(A)(vi) public charities are uncapped)."
        )
        s1, s2 = st.columns(2)
        with s1:
            gifts_5yr = st.number_input(
                "5-Year Gifts, Grants, and Contributions ($)", min_value=0.0, value=600_000.0, step=25_000.0
            )
            gov_services = st.number_input(
                "5-Year Tax Revenues & Gov Facilities Furnished ($)", min_value=0.0, value=0.0, step=10_000.0
            )
            inv_inc = st.number_input(
                "5-Year Gross Investment Income ($)", min_value=0.0, value=25_000.0, step=5_000.0
            )
        with s2:
            ubi_net = st.number_input(
                "5-Year Net Unrelated Business Income ($)", min_value=0.0, value=0.0, step=5_000.0
            )
            other_inc = st.number_input(
                "5-Year Other Non-Exempt Income ($)", min_value=0.0, value=0.0, step=5_000.0
            )
            donors_raw = st.text_input(
                "Major Private Donor 5-Year Totals (comma-separated $, exclude gov/public charities)",
                value="120000, 80000, 45000",
            )

        donor_list = []
        for token in donors_raw.split(","):
            token = token.strip().replace("$", "")
            if token:
                try:
                    donor_list.append(float(token))
                except ValueError:
                    pass

        sup = calculate_public_support_schedule_a(
            five_year_gifts_grants_contributions=gifts_5yr,
            five_year_tax_revenues_and_gov_services=gov_services,
            five_year_gross_investment_income=inv_inc,
            five_year_net_unrelated_business_income=ubi_net,
            five_year_other_income=other_inc,
            major_private_donor_5yr_totals=donor_list,
        )

        p1, p2, p3, p4 = st.columns(4)
        p1.metric("Total 5-Year Support", f"${sup['total_support_5yr']:,.2f}")
        p2.metric("2% Single-Donor Cap", f"${sup['two_percent_donor_cap_amount']:,.2f}")
        p3.metric("Excluded Excess (>2%)", f"${sup['excess_contributions_excluded']:,.2f}")
        p4.metric("Public Support %", f"{sup['public_support_percentage']:.2f}%")

        if sup["classification"] == "PUBLIC_CHARITY_33_PCT_SAFE_HARBOR":
            st.success(sup["status_summary"])
        elif sup["classification"] == "FACTS_AND_CIRCUMSTANCES_10_TO_33_PCT":
            st.warning(sup["status_summary"])
        else:
            st.error(sup["status_summary"])


# ---------------------------------------------------------------------------
# SECTION 5: FEDERAL GRANT AUDITS (2 CFR PART 200)
# ---------------------------------------------------------------------------
elif section == "5. Federal Grant Audits (2 CFR Part 200)":
    st.subheader("OMB Uniform Guidance (2 C.F.R. Part 200) Calculator & Program Audit Checklists")
    st.write(
        "Reflects the **October 1, 2024 OMB Uniform Guidance revisions (89 FR 30046)**: "
        "$1,000,000 Single Audit threshold (§ 200.501), 15% de minimis indirect cost rate (§ 200.414(f)), "
        "$50,000 subaward MTDC cap (§ 200.1), and $10,000 equipment threshold (§ 200.313(e))."
    )

    g1, g2 = st.columns(2)
    with g1:
        use_2024 = st.checkbox("Apply Oct. 1, 2024 OMB Final Rule Thresholds (89 FR 30046)", value=True)
        fy_fed_exp = st.number_input(
            "Total Federal Awards Expended in Fiscal Year ($)", min_value=0.0, value=850_000.0, step=50_000.0
        )
        direct_total = st.number_input(
            "Award Total Direct Costs ($)", min_value=0.0, value=500_000.0, step=25_000.0
        )
    with g2:
        equip_cap = st.number_input(
            "Equipment & Capital Expenditures Included in Direct Costs ($)",
            min_value=0.0,
            value=30_000.0,
            step=5_000.0,
        )
        subawards_str = st.text_input(
            "Individual Subaward Amounts Included in Direct Costs (comma-separated $)",
            value="80000, 35000",
        )
        other_exclusions = st.number_input(
            "Other 2 CFR § 200.1 MTDC Exclusions (Rent, Participant Support, Scholarships) ($)",
            min_value=0.0,
            value=0.0,
            step=2_500.0,
        )

    sub_list = []
    for tok in subawards_str.split(","):
        tok = tok.strip().replace("$", "")
        if tok:
            try:
                sub_list.append(float(tok))
            except ValueError:
                pass

    ug = evaluate_uniform_guidance_award(
        total_federal_expenditures_fy=fy_fed_exp,
        direct_costs_total=direct_total,
        equipment_capital_expenditures=equip_cap,
        subaward_amounts=sub_list,
        apply_2024_revisions=use_2024,
        other_mtdc_exclusions=other_exclusions,
    )

    u1, u2, u3, u4 = st.columns(4)
    u1.metric(
        "Single Audit Required?",
        "YES" if ug["requires_single_audit_2cfr200_501"] else "NO",
        f"Threshold: ${ug['single_audit_threshold']:,.0f}",
    )
    u2.metric("MTDC Base (§ 200.1)", f"${ug['modified_total_direct_costs_mtdc']:,.2f}")
    u3.metric(
        "De Minimis Indirect Rate",
        f"{ug['applied_indirect_rate'] * 100:.0f}%",
        f"${ug['indirect_cost_recovery_usd']:,.2f}",
    )
    u4.metric("Equipment Cap Threshold", f"${ug['equipment_capitalization_threshold_2cfr200_313']:,.0f}")

    st.markdown("---")
    st.markdown("#### Program-Specific Federal Award Compliance Checklists")
    grant_choice = st.selectbox("Select Federal Grant Program:", list(GRANT_PROGRAMS.keys()))
    g_info = GRANT_PROGRAMS[grant_choice]
    st.caption(
        f"**Agency:** {g_info['agency']} | **Assistance Listing (CFDA):** {g_info['cfda_assistance_listing']} | "
        f"**Citations:** {g_info['cfr_citations']}"
    )
    st.info(g_info["overview"])
    for idx, item in enumerate(g_info["checks"]):
        st.checkbox(item, key=f"grant_check_{grant_choice}_{idx}")


# ---------------------------------------------------------------------------
# SECTION 6: DONOR RECEIPTS & QUID PRO QUO DISCLOSURES
# ---------------------------------------------------------------------------
elif section == "6. Donor Receipts & Quid Pro Quo (§§ 170(f)(8), 6115)":
    st.subheader("Donor Gift Acknowledgment & Quid Pro Quo Receipt Generator")
    st.write(
        "Generates contemporaneous written acknowledgments under **26 U.S.C. § 170(f)(8)** ($250+ gifts), "
        "quid pro quo disclosure statements under **26 U.S.C. § 6115** (cash payments over $75 where goods "
        "or services are provided), and noncash property threshold alerts under **26 U.S.C. § 170(f)(11)**."
    )

    d1, d2 = st.columns(2)
    with d1:
        org_name = st.text_input("Organization Legal Name", value="Community Legal Aid Project")
        org_ein = st.text_input("Organization EIN", value="00-0000000")
        donor_name = st.text_input("Donor Name", value="Jordan Rivera")
        contrib_date = st.date_input("Contribution Date", value=date(2026, 12, 1))
        contrib_type = st.selectbox("Contribution Type", options=["cash", "noncash"])
    with d2:
        cash_amt = st.number_input("Cash Contribution Amount ($)", min_value=0.0, value=250.0, step=25.0)
        fmv_goods = st.number_input("FMV of Goods/Services Provided ($)", min_value=0.0, value=0.0, step=10.0)
        goods_desc = st.text_input("Description of Goods/Services (if any)", value="")
        prop_desc = st.text_input("Noncash Property Description (if noncash)", value="")
        donor_est = st.number_input(
            "Donor-Estimated Noncash Value ($) (for threshold checks only — omitted from letter)",
            min_value=0.0,
            value=0.0,
            step=100.0,
        )
        intangible_rel = st.checkbox("Intangible religious benefits only (§ 170(f)(8)(B)(iii))")

    rcpt = generate_donor_acknowledgment(
        DonorReceiptInput(
            organization_name=org_name,
            organization_ein=org_ein,
            donor_name=donor_name,
            contribution_date=contrib_date,
            contribution_type=contrib_type,
            cash_amount=cash_amt,
            fmv_goods_or_services_provided=fmv_goods,
            goods_or_services_description=goods_desc,
            noncash_property_description=prop_desc,
            donor_estimated_noncash_value=donor_est,
            is_intangible_religious_benefit_only=intangible_rel,
        )
    )

    st.markdown("---")
    r1, r2, r3 = st.columns(3)
    r1.metric("§ 170(f)(8) CWA Required?", "YES" if rcpt["cwa_required_170f8"] else "NO")
    r2.metric(
        "§ 6115 Quid Pro Quo Required?",
        "YES" if rcpt["quid_pro_quo_disclosure_required_6115"] else "NO",
    )
    r3.metric(
        "Estimated Deductible Portion",
        f"${rcpt['deductible_amount_usd']:,.2f}" if rcpt["deductible_amount_usd"] is not None else "Donor Determines",
    )

    for alert in rcpt["compliance_alerts"]:
        st.warning(alert)

    st.markdown("#### Ready-to-Send Written Acknowledgment")
    st.code(rcpt["receipt_text"], language="text")


# ---------------------------------------------------------------------------
# SECTION 7: 50-GUIDE REFERENCE LIBRARY & IRS FORMATION CHECKLIST
# ---------------------------------------------------------------------------
elif section == "7. 50-Guide Reference Library & Checklist":
    tab_lib, tab_irs = st.tabs([
        "50-Guide Statutory Reference Library",
        "IRS 501(c)(3) Formation Do's & Don'ts",
    ])

    with tab_lib:
        st.subheader("Nonprofit & Public Interest Legal Reference Library")
        guides_path = os.path.join(BASE_DIR, "data", "guides_content.json")
        with open(guides_path, "r", encoding="utf-8") as f:
            guides_content = json.load(f)

        search_q = st.text_input("Filter guides by topic, statute, or form (e.g., '990', 'UBIT', '501(h)', '2 CFR 200'):", "")
        for title, paragraphs in guides_content.items():
            combined = title + " " + " ".join(paragraphs)
            if search_q.strip() and search_q.lower() not in combined.lower():
                continue
            with st.expander(title):
                for p in paragraphs:
                    st.write(p)

    with tab_irs:
        st.subheader("501(c)(3) Formation & Application Checklist")
        dd_path = os.path.join(BASE_DIR, "data", "irs_dos_donts.json")
        with open(dd_path, "r", encoding="utf-8") as f:
            dos_donts = json.load(f)

        steps_meta = [
            ("step1", "Phase 1: State Articles of Incorporation (26 C.F.R. § 1.501(c)(3)-1(b))"),
            ("step2", "Phase 2: Federal Employer Identification Number (IRS Form SS-4 / CP 575)"),
            ("step3", "Phase 3: Corporate Bylaws, Independent Board & Conflict of Interest Policy"),
            ("step4", "Phase 4: Pay.gov Form 1023 / Form 1023-EZ Filing & Public Inspection File"),
        ]
        completed = 0
        for key, label in steps_meta:
            if st.checkbox(label, key=f"chk_{key}"):
                completed += 1
            with st.expander(f"View Statutory Do's and Don'ts — {label}"):
                col_do, col_dont = st.columns(2)
                with col_do:
                    st.markdown("**Do's**")
                    for item in dos_donts[key]["dos"]:
                        st.markdown(f"- {item}")
                with col_dont:
                    st.markdown("**Don'ts**")
                    for item in dos_donts[key]["donts"]:
                        st.markdown(f"- {item}")
        st.progress(completed * 25, text=f"Formation Checklist Progress: {completed * 25}%")


# ---------------------------------------------------------------------------
# SECTION 8: STATUTORY PRACTICE QUESTIONS
# ---------------------------------------------------------------------------
elif section == "8. Statutory Practice Questions":
    st.subheader("Nonprofit & Federal Grant Compliance Practice Questions")
    quiz_path = os.path.join(BASE_DIR, "data", "quiz_bank.json")
    with open(quiz_path, "r", encoding="utf-8") as f:
        quiz_bank = json.load(f)

    if "quiz_offset" not in st.session_state:
        st.session_state.quiz_offset = 0

    start = st.session_state.quiz_offset
    batch = quiz_bank[start : start + 5]

    st.caption(f"Showing questions {start + 1}–{min(start + len(batch), len(quiz_bank))} of {len(quiz_bank)}")

    answers = {}
    for idx, q in enumerate(batch):
        st.markdown(f"**{start + idx + 1}. {q['q']}**")
        answers[idx] = st.radio(
            "Select answer:",
            options=q["options"],
            key=f"q_{start}_{idx}",
            index=None,
            label_visibility="collapsed",
        )
        st.markdown("---")

    col_sub, col_next = st.columns([1, 1])
    if col_sub.button("Check Answers"):
        correct = 0
        for idx, q in enumerate(batch):
            if answers.get(idx) == q["ans"]:
                correct += 1
            else:
                st.markdown(f"- **Q{start + idx + 1} Correct Answer:** `{q['ans']}`")
        st.info(f"Score: {correct} / {len(batch)}")

    if col_next.button("Next 5 Questions"):
        nxt = start + 5
        st.session_state.quiz_offset = 0 if nxt >= len(quiz_bank) else nxt
        st.rerun()
