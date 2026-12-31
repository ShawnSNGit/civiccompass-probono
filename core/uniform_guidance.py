"""
OMB Uniform Guidance (2 C.F.R. Part 200) Federal Grant Compliance Evaluator.

Updated for the OMB Uniform Guidance Final Rule revisions (89 FR 30046,
effective October 1, 2024), while preserving side-by-side comparison with
pre-October 2024 legacy thresholds for older multi-year awards.

Key 2024 Uniform Guidance Revisions Reflected:
- Single Audit Threshold (2 C.F.R. § 200.501(a)): Increased from $750,000 to $1,000,000
- De Minimis Indirect Cost Rate (2 C.F.R. § 200.414(f)): Increased from 10% to 15% of MTDC
- Subaward MTDC Inclusion Cap (2 C.F.R. § 200.1): Increased from $25,000 to $50,000 per subaward
- Equipment Capitalization Threshold (2 C.F.R. § 200.313(e)): Increased from $5,000 to $10,000
- Unused Supplies Disposition Threshold (2 C.F.R. § 200.314(a)): Increased from $5,000 to $10,000
"""

from typing import Dict, List


SINGLE_AUDIT_THRESHOLD_CURRENT = 1_000_000.0
SINGLE_AUDIT_THRESHOLD_LEGACY = 750_000.0

DE_MINIMIS_RATE_CURRENT = 0.15
DE_MINIMIS_RATE_LEGACY = 0.10

SUBAWARD_MTDC_CAP_CURRENT = 50_000.0
SUBAWARD_MTDC_CAP_LEGACY = 25_000.0

EQUIPMENT_THRESHOLD_CURRENT = 10_000.0
EQUIPMENT_THRESHOLD_LEGACY = 5_000.0

MICRO_PURCHASE_STANDARD = 10_000.0
SIMPLIFIED_ACQUISITION_THRESHOLD = 250_000.0


GRANT_PROGRAMS: Dict[str, Dict[str, object]] = {
    "HUD Community Development Block Grant (CDBG)": {
        "agency": "U.S. Department of Housing and Urban Development (HUD)",
        "cfda_assistance_listing": "14.218 / 14.228",
        "cfr_citations": "24 C.F.R. Part 570; 24 C.F.R. Part 58 (Environmental Review); 2 C.F.R. Part 200",
        "overview": (
            "HUD CDBG awards require grantees to document that at least 70% of aggregate funds "
            "benefit Low- and Moderate-Income (LMI) persons (24 C.F.R. § 570.200(a)(3)). "
            "Obligating or expending any CDBG or non-HUD choice-limiting funds before obtaining a "
            "completed Environmental Review Record (ERR) and Authority to Use Grant Funds (HUD-7015.16) "
            "under 24 C.F.R. § 58.22 triggers mandatory disallowance and repayment."
        ),
        "checks": [
            "Document National Objective compliance (LMI Benefit >= 70% aggregate, Slum/Blight, or Urgent Need under 24 C.F.R. § 570.208)",
            "Complete 24 C.F.R. Part 58 Environmental Review Record (ERR) and obtain HUD-7015.16 Release of Funds prior to any choice-limiting commitment",
            "Collect weekly certified payrolls (Form WH-347) for construction contracts exceeding $2,000 under Davis-Bacon and Related Acts (40 U.S.C. § 3141)",
            "Track Section 3 labor hours (24 C.F.R. Part 75) for housing and public construction projects exceeding $200,000",
            "File Consolidated Annual Performance and Evaluation Report (CAPER) within 90 days of program year close",
        ],
    },
    "FEMA Public Assistance (PA) Disaster Relief Grant": {
        "agency": "Federal Emergency Management Agency (FEMA) / DHS",
        "cfda_assistance_listing": "97.036",
        "cfr_citations": "42 U.S.C. § 5121 et seq. (Stafford Act); 44 C.F.R. Part 206; 2 C.F.R. §§ 200.318–200.327",
        "overview": (
            "FEMA Public Assistance awards are the most frequently de-obligated federal grants by the "
            "DHS Office of Inspector General due to procurement defects under 2 C.F.R. §§ 200.318–200.327. "
            "Noncompetitive emergency/exigent procurement under 2 C.F.R. § 200.320(c)(3) is strictly limited "
            "to the time period of the immediate public threat and still requires a written cost or price analysis."
        ),
        "checks": [
            "Document written cost/price analysis (2 C.F.R. § 200.324) and time-bounded justification for any noncompetitive emergency procurement",
            "Include all required federal contract clauses from 2 C.F.R. Part 200, Appendix II (termination, Equal Employment Opportunity, Clean Air/Water, Byrd Anti-Lobbying)",
            "Conduct affirmative socioeconomic contracting steps (2 C.F.R. § 200.321) and verify contractor SAM.gov debarment status prior to award",
            "Maintain contemporaneous Force Account labor timesheets, equipment usage logs, and Cradle-to-Grave debris load tickets",
            "Verify zero Duplication of Benefits (Stafford Act § 312, 42 U.S.C. § 5155) against commercial insurance proceeds and SBA loans",
        ],
    },
    "DOJ Edward Byrne Memorial Justice Assistance Grant (JAG)": {
        "agency": "U.S. Department of Justice (DOJ) — Bureau of Justice Assistance (BJA)",
        "cfda_assistance_listing": "16.738",
        "cfr_citations": "34 U.S.C. §§ 10151–10158; 28 C.F.R. Part 42; 2 C.F.R. Part 2800",
        "overview": (
            "Byrne JAG recipients and subrecipients must comply with DOJ Office for Civil Rights (OCR) "
            "regulations under 28 C.F.R. Part 42 and strict anti-supplanting rules requiring JAG funds to "
            "supplement, not replace, state or local funds that would otherwise be available."
        ),
        "checks": [
            "Maintain Equal Employment Opportunity Plan (EEOP) Certification or Utilization Report with the DOJ Office for Civil Rights (28 C.F.R. § 42.301 et seq.)",
            "Submit quarterly Performance Measurement Tool (PMT) data and semi-annual JustGrants narrative reports",
            "Submit quarterly Federal Financial Reports (SF-425) within 30 days after the end of each calendar quarter",
            "Document non-supplanting compliance proving federal funds do not replace budgeted local resources",
            "Maintain active SAM.gov Unique Entity Identifier (UEI) registration throughout the period of performance (2 C.F.R. Part 25)",
        ],
    },
    "EPA Environmental Education & Community Change Grants": {
        "agency": "U.S. Environmental Protection Agency (EPA)",
        "cfda_assistance_listing": "66.951 / 66.616",
        "cfr_citations": "20 U.S.C. § 5505 (National Environmental Education Act); 2 C.F.R. Part 1500; 2 C.F.R. Part 200",
        "overview": (
            "EPA assistance agreements under 2 C.F.R. Part 1500 enforce strict pre-collection Quality Assurance "
            "requirements and statutory subaward/matching caps. Under the National Environmental Education Act, "
            "non-federal matching funds must cover at least 25% of total project costs."
        ),
        "checks": [
            "Obtain written EPA approval of a Quality Assurance Project Plan (QAPP) prior to collecting or analyzing any environmental measurements (2 C.F.R. § 1500.12)",
            "Document the mandatory 25% non-federal cost share / match using verifiable third-party in-kind or cash records (2 C.F.R. § 200.306)",
            "Comply with EPA individual consultant daily fee cap (2 C.F.R. § 1500.10 — capped at Executive Schedule Level IV daily equivalent)",
            "File Disadvantaged Business Enterprise (DBE) utilization reports (EPA Form 5700-52A) under 40 C.F.R. Part 33",
            "Submit anti-lobbying certification (SF-LLL / 40 C.F.R. Part 34) for awards exceeding $100,000",
        ],
    },
    "DOT RAISE / Discretionary Infrastructure Grants": {
        "agency": "U.S. Department of Transportation (DOT)",
        "cfda_assistance_listing": "20.933",
        "cfr_citations": "Pub. L. 117-58 (IIJA / BABA); 49 C.F.R. Parts 21 & 26; 23 C.F.R. Part 771; 2 C.F.R. Part 1201",
        "overview": (
            "DOT discretionary grants require strict adherence to the Build America, Buy America Act (BABA), "
            "National Environmental Policy Act (NEPA) clearance prior to right-of-way acquisition or construction, "
            "and Title VI / Disadvantaged Business Enterprise (DBE) civil rights plans."
        ),
        "checks": [
            "Obtain signed NEPA Categorical Exclusion (CE), FONSI, or Record of Decision (23 C.F.R. Part 771) before final design or physical construction",
            "Collect manufacturer certifications for domestic iron, steel, manufactured products, and construction materials under Build America, Buy America (Pub. L. 117-58, §§ 70901–70927)",
            "Maintain approved Title VI Nondiscrimination Implementation Plan (49 C.F.R. Part 21) and Limited English Proficiency (LEP) access plan",
            "Track Disadvantaged Business Enterprise (DBE) participation goals and Good Faith Efforts under 49 C.F.R. Part 26",
            "Comply with Davis-Bacon prevailing wage and Cargo Preference Act requirements in all bid specifications",
        ],
    },
}


def evaluate_uniform_guidance_award(
    total_federal_expenditures_fy: float,
    direct_costs_total: float,
    equipment_capital_expenditures: float = 0.0,
    subaward_amounts: List[float] = None,
    apply_2024_revisions: bool = True,
    negotiated_indirect_rate: float = None,
    other_mtdc_exclusions: float = 0.0,
) -> Dict[str, object]:
    """
    Calculate Single Audit applicability, Modified Total Direct Costs (MTDC),
    and maximum allowable indirect cost recovery under 2 C.F.R. Part 200.

    Under 2 C.F.R. § 200.1, MTDC excludes equipment, capital expenditures,
    charges for patient care, rental costs, tuition remission, scholarships and
    fellowships, participant support costs, and the portion of each subaward in
    excess of $50,000 ($25,000 under pre-Oct 2024 rules).
    """
    if subaward_amounts is None:
        subaward_amounts = []

    if (
        total_federal_expenditures_fy < 0
        or direct_costs_total < 0
        or equipment_capital_expenditures < 0
        or other_mtdc_exclusions < 0
        or any(float(x) < 0 for x in subaward_amounts)
    ):
        raise ValueError("Federal grant monetary inputs cannot be negative")
    if negotiated_indirect_rate is not None and negotiated_indirect_rate < 0:
        raise ValueError("negotiated_indirect_rate cannot be negative")

    single_audit_limit = SINGLE_AUDIT_THRESHOLD_CURRENT if apply_2024_revisions else SINGLE_AUDIT_THRESHOLD_LEGACY
    de_minimis_rate = DE_MINIMIS_RATE_CURRENT if apply_2024_revisions else DE_MINIMIS_RATE_LEGACY
    subaward_cap = SUBAWARD_MTDC_CAP_CURRENT if apply_2024_revisions else SUBAWARD_MTDC_CAP_LEGACY
    equip_threshold = EQUIPMENT_THRESHOLD_CURRENT if apply_2024_revisions else EQUIPMENT_THRESHOLD_LEGACY

    requires_single_audit = float(total_federal_expenditures_fy) >= single_audit_limit

    subawards_total = sum(float(x) for x in subaward_amounts)
    subawards_included_in_mtdc = sum(min(float(x), subaward_cap) for x in subaward_amounts)
    subawards_excluded_from_mtdc = subawards_total - subawards_included_in_mtdc

    mtdc_base = max(
        0.0,
        float(direct_costs_total)
        - float(equipment_capital_expenditures)
        - subawards_excluded_from_mtdc
        - float(other_mtdc_exclusions),
    )

    effective_indirect_rate = (
        float(negotiated_indirect_rate) if negotiated_indirect_rate is not None else de_minimis_rate
    )
    indirect_cost_recovery = round(mtdc_base * effective_indirect_rate, 2)

    return {
        "regime": "OMB 2024 Final Rule (Effective Oct. 1, 2024)" if apply_2024_revisions else "Pre-Oct. 2024 Legacy Uniform Guidance",
        "total_federal_expenditures_fy": round(float(total_federal_expenditures_fy), 2),
        "single_audit_threshold": single_audit_limit,
        "requires_single_audit_2cfr200_501": requires_single_audit,
        "equipment_capitalization_threshold_2cfr200_313": equip_threshold,
        "subaward_mtdc_inclusion_cap_2cfr200_1": subaward_cap,
        "direct_costs_total": round(float(direct_costs_total), 2),
        "excluded_equipment_and_capital": round(float(equipment_capital_expenditures), 2),
        "excluded_subaward_excess": round(subawards_excluded_from_mtdc, 2),
        "excluded_other_mtdc_costs": round(float(other_mtdc_exclusions), 2),
        "modified_total_direct_costs_mtdc": round(mtdc_base, 2),
        "applied_indirect_rate": round(effective_indirect_rate, 4),
        "indirect_cost_recovery_usd": indirect_cost_recovery,
        "total_allowable_award_cost": round(float(direct_costs_total) + indirect_cost_recovery, 2),
        "procurement_thresholds_2cfr200_320": {
            "micro_purchase_standard_usd": MICRO_PURCHASE_STANDARD,
            "simplified_acquisition_threshold_usd": SIMPLIFIED_ACQUISITION_THRESHOLD,
        },
        "authority": "2 C.F.R. §§ 200.1, 200.313, 200.314, 200.320, 200.414(f), 200.501(a) (89 FR 30046)",
    }
