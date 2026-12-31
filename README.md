# CivicCompass Pro Bono

Open-source statutory and regulatory compliance workbench for 501(c)(3) nonprofit legal clinics, pro bono counsel, and community organizations managing federal grants.

Small nonprofits and volunteer boards routinely lose tax-exempt status or face federal grant disallowances over preventable procedural errors—such as omitting a mandatory dissolution clause in state Articles of Incorporation, missing the three-year Form 990-N filing clock under 26 U.S.C. § 6033(j), miscalculating the 2% single-donor cap on Schedule A public support, or applying pre-2024 OMB Uniform Guidance thresholds to federal awards. CivicCompass provides deterministic, fully cited calculators and checklists that run both in the browser (via Streamlit) and offline from the command line.

## Core Capabilities

1. **IRS Form 1023 vs. Form 1023-EZ Eligibility Evaluator (`core/form1023_eligibility.py`)**
   * Evaluates the 3-year historical and projected \$50,000 gross receipts test, the \$250,000 total assets threshold, entity type rules (including IRS Notice 2021-56 restrictions on LLCs), and statutory activity disqualifiers under Revenue Procedure 2024-5.
   * Computes elapsed calendar months from legal formation to check the 27-month retroactive exemption window under 26 U.S.C. § 508(a) and Rev. Proc. 92-85.

2. **Articles of Incorporation Organizational Test Linter (`core/articles_linter.py`)**
   * Checks draft Articles of Incorporation against 26 C.F.R. § 1.501(c)(3)-1(b)(1)–(4) and IRS Publication 557 for the four required clauses: express § 501(c)(3) purpose limitation, private inurement prohibition, legislative lobbying and campaign intervention restrictions, and a mandatory cy-pres dissolution clause.
   * Outputs ready-to-insert IRS Publication 557 safe-harbor clauses for any missing provision.

3. **Annual Form 990 Series Determiner & Deadline Calculator (`core/form990_determiner.py`)**
   * Determines whether an organization must file `Form 990-N` ($\le \$50,000$), `Form 990-EZ` ($< \$200,000$ gross receipts and $< \$500,000$ assets), full `Form 990`, or `Form 990-PF`, plus `Form 990-T` when gross Unrelated Business Income reaches \$1,000 (26 U.S.C. § 6012(a)(2)).
   * Computes exact original due dates (15th day of the 5th month after fiscal year-end under 26 C.F.R. § 1.6033-2(e)), Form 8868 6-month extended due dates, weekend-adjusted filing dates under 26 U.S.C. § 7503, and IRC § 6033(j) automatic revocation warnings.

4. **IRC §§ 501(h) & 4911 Lobbying Expenditure Calculator (`core/lobbying_501h.py`)**
   * Implements the statutory sliding scale under 26 U.S.C. § 4911(c)(2) (20% / 15% / 10% / 5% tiers up to the \$1,000,000 cap), the 25% grassroots lobbying ceiling (§ 4911(c)(4)), the 25% excess lobbying excise tax (§ 4911(a)(1)), and the 150% multi-year revocation ceiling (26 C.F.R. § 1.501(h)-3(b)).

5. **Schedule A Public Support Calculator (`core/public_support.py`)**
   * Computes the 5-year rolling public support percentage under 26 U.S.C. §§ 509(a)(1) and 170(b)(1)(A)(vi), applying the 2% excess contributor cap per private donor under 26 C.F.R. § 1.170A-9(f)(6) and classifying the result against the $33\frac{1}{3}\%$ safe harbor and the 10% Facts and Circumstances test.

6. **OMB Uniform Guidance (2 C.F.R. Part 200 — 2024 Revisions) Grant Evaluator (`core/uniform_guidance.py`)**
   * Updated for the October 1, 2024 OMB Uniform Guidance Final Rule (89 FR 30046), with side-by-side comparison against pre-October 2024 legacy thresholds:
     * **\$1,000,000** Single Audit threshold (2 C.F.R. § 200.501(a), raised from \$750,000);
     * **15%** *de minimis* indirect cost rate on Modified Total Direct Costs (2 C.F.R. § 200.414(f), raised from 10%);
     * **\$50,000** per-subaward MTDC inclusion cap (2 C.F.R. § 200.1, raised from \$25,000);
     * **\$10,000** equipment capitalization and unused supplies threshold (2 C.F.R. §§ 200.313(e), 200.314(a), raised from \$5,000).
   * Includes agency-specific compliance checklists for HUD CDBG, FEMA Public Assistance, DOJ Byrne JAG, EPA Grants, and DOT Discretionary Infrastructure Grants.
   * Supports additional 2 C.F.R. § 200.1 MTDC exclusions (rent, participant support costs, scholarships/fellowships, tuition remission, and patient care charges).

7. **Donor Gift Acknowledgment & Quid Pro Quo Receipt Generator (`core/donor_receipts.py`)**
   * Generates copy-pasteable contemporaneous written acknowledgments compliant with 26 U.S.C. § 170(f)(8) (\$250+ threshold) and IRS Publication 1771.
   * Calculates deductible portions for quid pro quo cash contributions over \$75 under 26 U.S.C. § 6115, surfaces § 6714 penalty alerts (\$10 per contribution, \$5,000 per event cap), omits dollar valuations for noncash property, and flags Form 8283 (\$500+) and qualified appraisal (\$5,000+) rules under § 170(f)(11).

8. **Rev. Proc. 2014-11 Automatic Revocation Reinstatement Advisor (`core/reinstatement_advisor.py`)**
   * Evaluates all four IRS Revenue Procedure 2014-11 pathways after automatic revocation under 26 U.S.C. § 6033(j): Section 4 (Streamlined Retroactive within 15 months), Section 5 (Retroactive within 15 months with reasonable cause for 1+ year), Section 6 (Retroactive after 15 months with reasonable cause for all 3 years), and Section 7 (Post-Mark Date prospective reinstatement).

## Repository Structure

```text
civiccompass-probono/
├── .github/workflows/ci.yml       # Python 3.10–3.12 unittest & CLI CI matrix
├── app.py                         # Streamlit compliance workbench UI
├── cli.py                         # Zero-dependency command-line interface
├── requirements.txt               # Python dependency list (streamlit)
├── LICENSE                        # MIT License
├── CONTRIBUTING.md                # Contribution & statutory citation standards
├── assets/
│   └── styles.css                 # Editorial stylesheet
├── core/
│   ├── __init__.py
│   ├── form1023_eligibility.py    # Rev. Proc. 2024-5 & IRC § 508(a) evaluator
│   ├── articles_linter.py         # 26 C.F.R. § 1.501(c)(3)-1(b) clause linter
│   ├── form990_determiner.py      # Form 990/990-EZ/990-N/990-T & IRC § 7503 dates
│   ├── lobbying_501h.py           # IRC §§ 501(h) & 4911 sliding-scale calculator
│   ├── public_support.py          # Schedule A Part II 2% cap & support fraction
│   ├── uniform_guidance.py        # 2 C.F.R. Part 200 (2024 revisions) calculator
│   ├── donor_receipts.py          # IRC §§ 170(f)(8) & 6115 acknowledgment generator
│   └── reinstatement_advisor.py   # IRS Rev. Proc. 2014-11 pathway advisor
├── data/
│   ├── guides_content.json        # 50 statutory reference guides
│   ├── irs_dos_donts.json         # 4-phase formation checklists
│   └── quiz_bank.json             # 36 statutory compliance practice questions
├── docs/
│   └── STATUTORY_REFERENCE.md     # Summary of statutory formulas and citations
└── tests/
    └── test_core_compliance.py    # Unit test suite (26 tests)
```

## Quick Start

### 1. Run Unit Tests & CLI (No External Packages Required)

The core statutory engine (`core/` and `cli.py`) uses only the Python standard library:

```bash
# Run the full unit test suite
python3 -m unittest discover -s tests -v

# Check IRS Form 1023 vs. Form 1023-EZ eligibility
python3 cli.py eligibility --receipts 35000 --assets 40000 --entity corporation

# Determine annual Form 990 filing requirement and deadlines
python3 cli.py form990 --receipts 145000 --assets 310000 --ubi 1500 --fye 6 --year 2026

# Calculate IRC § 501(h) lobbying ceilings and § 4911 excise tax
python3 cli.py lobbying --epe 750000 --direct 60000 --grassroots 20000

# Calculate Schedule A 5-year public support percentage with 2% donor cap
python3 cli.py support --gifts 600000 --investment 25000 --donors 120000,80000,45000

# Calculate 2 CFR Part 200 Single Audit applicability and 15% MTDC indirect cost recovery
python3 cli.py uniform-guidance --federal-expended 850000 --direct 500000 --equipment 30000 --subawards 80000,35000 --other-exclusions 10000

# Audit draft Articles of Incorporation against 26 CFR § 1.501(c)(3)-1(b)
python3 cli.py lint-articles --sample

# Generate an IRC §§ 170(f)(8) / 6115 donor gift acknowledgment or quid pro quo receipt
python3 cli.py donor-receipt --org-name "Neighborhood Legal Aid" --ein 12-3456789 --donor "Sam Patel" --date 2026-10-20 --amount 150 --fmv-goods 60 --goods-desc "Annual benefit dinner"

# Evaluate IRS Rev. Proc. 2014-11 automatic revocation reinstatement pathways
python3 cli.py reinstatement --revocation-date 2026-05-15 --apply-date 2026-11-01

# List or search the offline 50-guide nonprofit statutory reference library
python3 cli.py guides --list
python3 cli.py guides --query UBIT
python3 cli.py guides --index 1
```

### 2. Launch the Interactive Web Workbench

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Disclaimer

This software provides statutory calculations and reference checklists for educational and legal clinic intake purposes. It does not constitute formal legal representation or tax advice.
