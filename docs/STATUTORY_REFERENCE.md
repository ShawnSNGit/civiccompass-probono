# Statutory & Regulatory Reference Guide

This document summarizes the federal tax and grant administration authorities implemented in CivicCompass Pro Bono.

## 1. IRS Form 1023 vs. Form 1023-EZ Eligibility (`core/form1023_eligibility.py`)

* **Governing Authority:** 26 U.S.C. §§ 501(c)(3), 508(a); 26 C.F.R. § 1.501(c)(3)-1; IRS Revenue Procedure 2024-5.
* **Financial Thresholds for Form 1023-EZ:**
  * Annual gross receipts must not have exceeded **\$50,000** in any of the past 3 years and must not be projected to exceed **\$50,000** in any of the next 3 years.
  * Fair market value of total assets must not exceed **\$250,000**.
* **Mandatory Full Form 1023 Disqualifiers:** Churches (`§ 170(b)(1)(A)(i)`), schools/colleges (`§ 170(b)(1)(A)(ii)`), hospitals and medical research organizations (`§ 170(b)(1)(A)(iii)` / `§ 501(r)`), supporting organizations (`§ 509(a)(3)`), credit counseling organizations (`§ 501(q)`), donor-advised fund sponsors (`§ 4966`), Limited Liability Companies (`Notice 2021-56`), foreign-formed entities, and successors to for-profit businesses.
* **27-Month Retroactive Rule:** Under 26 U.S.C. § 508(a) and 26 C.F.R. §§ 1.508-1(a)(2)(i), 301.9100-2(a)(2)(iv), filing on or before the **last day of the 27th calendar month** after the month in which the entity was legally formed makes tax-exempt status retroactive to the date of incorporation.

## 2. Organizational Test & Articles Linter (`core/articles_linter.py`)

Under 26 C.F.R. § 1.501(c)(3)-1(b)(1)–(4) and IRS Publication 557, an applicant's Articles of Incorporation must contain:
1. **Express Purpose Limitation:** Limiting corporate purposes exclusively to one or more exempt purposes in IRC § 501(c)(3);
2. **Private Inurement Prohibition:** Prohibiting net earnings from inuring to the benefit of any private shareholder or individual;
3. **Lobbying & Political Campaign Clause:** Restricting substantial legislative lobbying and prohibiting political campaign intervention on behalf of or in opposition to any candidate for public office;
4. **Dedicated Dissolution Clause:** Permanently dedicating remaining assets upon dissolution to § 501(c)(3) exempt purposes or to the federal, state, or local government for a public purpose.

## 3. Annual IRS Form 990 Series Thresholds (`core/form990_determiner.py`)

| Return | Financial Threshold | Statutory / Regulatory Authority |
| :--- | :--- | :--- |
| **Form 990-N (e-Postcard)** | Gross receipts normally $\le \$50,000$ | 26 U.S.C. § 6033(i); Rev. Proc. 2011-15 |
| **Form 990-EZ** | Gross receipts $< \$200,000$ **and** Total assets $< \$500,000$ | IRS Form 990-EZ Instructions |
| **Form 990 (Full)** | Gross receipts $\ge \$200,000$ **or** Total assets $\ge \$500,000$ | 26 U.S.C. § 6033(a); 26 C.F.R. § 1.6033-2 |
| **Form 990-PF** | All Private Foundations regardless of size | 26 U.S.C. § 6033(d) |
| **Form 990-T (UBIT)** | Gross unrelated business income $\ge \$1,000$ | 26 U.S.C. §§ 511–513, 6012(a)(2) |

* **Filing Deadlines:** Due on the **15th day of the 5th calendar month** after the close of the fiscal year (May 15 for calendar-year entities) under 26 C.F.R. § 1.6033-2(e). Form 8868 grants an automatic 6-month extension (November 15 for calendar-year entities) for Forms 990, 990-EZ, 990-PF, and 990-T. Under **26 U.S.C. § 7503**, deadlines falling on a Saturday, Sunday, or legal holiday shift to the next succeeding business day.
* **Three-Year Automatic Revocation:** Under 26 U.S.C. § 6033(j), failure to file for 3 consecutive years revokes tax-exempt status automatically on the due date of the third return.

## 4. IRC §§ 501(h) & 4911 Lobbying Expenditure Test (`core/lobbying_501h.py`)

For public charities that file IRS Form 5768, the annual **Lobbying Nontaxable Amount** under 26 U.S.C. § 4911(c)(2) is:
* **20%** of the first \$500,000 of Exempt Purpose Expenditures (EPE);
* **+ 15%** of the next \$500,000 of EPE (\$500,000.01 to \$1,000,000);
* **+ 10%** of the next \$500,000 of EPE (\$1,000,000.01 to \$1,500,000);
* **+ 5%** of EPE over \$1,500,000;
* Subject to an absolute annual cap of **\$1,000,000** (reached at \$17,000,000 EPE).
* **Grassroots Ceiling:** 25% of the Lobbying Nontaxable Amount (max \$250,000) under § 4911(c)(4).
* **Excess Lobbying Excise Tax:** 25% of the greater of excess total lobbying or excess grassroots lobbying expenditures under § 4911(a)(1).

## 5. OMB Uniform Guidance — 2024 Revisions (`core/uniform_guidance.py`)

On April 22, 2024, OMB published comprehensive revisions to 2 C.F.R. Part 200 (89 FR 30046, effective October 1, 2024):

| Provision | Pre-Oct. 2024 Legacy Rule | Current Rule (Effective Oct. 1, 2024) | 2 C.F.R. Citation |
| :--- | :--- | :--- | :--- |
| **Single Audit Threshold** | \$750,000 | **\$1,000,000** | 2 C.F.R. § 200.501(a) |
| **De Minimis Indirect Rate** | 10% of MTDC | **Up to 15% of MTDC** | 2 C.F.R. § 200.414(f) |
| **Subaward MTDC Inclusion Cap** | First \$25,000 per subaward | **First \$50,000 per subaward** | 2 C.F.R. § 200.1 |
| **Equipment Capitalization** | \$5,000 per unit | **\$10,000 per unit** | 2 C.F.R. § 200.313(e) |
| **Unused Supplies Residual** | \$5,000 aggregate | **\$10,000 aggregate** | 2 C.F.R. § 200.314(a) |

## 6. Donor Acknowledgments & Quid Pro Quo Disclosures (`core/donor_receipts.py`)

* **Governing Authority:** 26 U.S.C. §§ 170(f)(8), 170(f)(11), 6115, 6714; 26 C.F.R. §§ 1.170A-13(f), 1.6115-1; IRS Publication 1771.
* **\$250 Contemporaneous Written Acknowledgment (§ 170(f)(8)):** Required for any single contribution of \$250 or more; must state whether any goods or services were provided in exchange (or only intangible religious benefits under § 170(f)(8)(B)(iii)).
* **\$75 Quid Pro Quo Written Disclosure (§ 6115):** Required for cash payments **exceeding \$75** partly as a contribution and partly for goods or services; must state the good-faith estimate of FMV of goods/services provided. Failure to disclose triggers penalties under **26 U.S.C. § 6714** (\$10 per contribution, capped at \$5,000 per fundraising event or mailing).
* **Noncash Property Thresholds (§ 170(f)(11)):** Charities describe donated property **without assigning a dollar value**. Donor noncash deductions over **\$500** require Form 8283 (Section A); noncash deductions over **\$5,000** (excluding publicly traded securities) generally require a qualified appraisal and Form 8283 (Section B).

## 7. Automatic Revocation Reinstatement (`core/reinstatement_advisor.py`)

* **Governing Authority:** 26 U.S.C. § 6033(j); IRS Revenue Procedure 2014-11 (2014-3 I.R.B. 411).
* **15-Month Window:** Measured from the later of the date on the IRS Revocation Letter or the date the organization appeared on the IRS Auto-Revocation List.
* **Four Pathways:**
  1. **Section 4 — Streamlined Retroactive Reinstatement:** Within 15 months, eligible for Form 990-EZ or 990-N in all 3 missed years, and not previously automatically revoked. Form 1023-EZ (\$275) or Form 1023 (\$600); no delinquent returns or reasonable cause statement attached.
  2. **Section 5 — Retroactive Reinstatement Within 15 Months:** Full Form 1023 (\$600), completed returns for all 3 missed years, and reasonable cause statement for **at least 1** missed year.
  3. **Section 6 — Retroactive Reinstatement After 15 Months:** Full Form 1023 (\$600), completed returns for all 3 missed years, and reasonable cause statement for **all 3** consecutive missed years.
  4. **Section 7 — Post-Mark Date (Prospective) Reinstatement:** Available when retroactive requirements are not met; effective only from the Pay.gov submission date, creating a taxable gap period after revocation.
