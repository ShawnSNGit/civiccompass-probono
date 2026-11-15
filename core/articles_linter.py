"""
Statutory Articles of Incorporation Linter (26 C.F.R. § 1.501(c)(3)-1(b)).

Audits draft Articles of Incorporation (or Certificate of Formation) against
the mandatory organizational test rules in 26 C.F.R. § 1.501(c)(3)-1(b)(1)–(4)
and IRS Publication 557.

To satisfy the organizational test for 501(c)(3) recognition on Form 1023, the
organizing document must contain:
1. Purpose Clause: Expressly limiting the organization's purposes to one or more
   exempt purposes listed in IRC § 501(c)(3) (26 C.F.R. § 1.501(c)(3)-1(b)(1)(i)(a));
2. Private Inurement Prohibition: Stating that no part of net earnings shall
   inure to the benefit of any private shareholder or individual;
3. Political & Lobbying Restriction: Prohibiting political campaign intervention
   and restricting substantial legislative lobbying;
4. Dissolution Clause: Permanently dedicating assets upon dissolution to another
   § 501(c)(3) organization or to the federal, state, or local government for a
   public purpose (26 C.F.R. § 1.501(c)(3)-1(b)(4)).
"""

import re
from typing import Dict, List


SAFE_HARBOR_CLAUSES = {
    "purpose_clause": (
        "This corporation is organized exclusively for charitable, religious, educational, "
        "and scientific purposes, including, for such purposes, the making of distributions "
        "to organizations that qualify as exempt organizations under section 501(c)(3) of "
        "the Internal Revenue Code, or the corresponding section of any future federal tax code."
    ),
    "inurement_and_lobbying_clause": (
        "No part of the net earnings of the corporation shall inure to the benefit of, or be "
        "distributable to its members, trustees, officers, or other private persons, except that "
        "the corporation shall be authorized and empowered to pay reasonable compensation for "
        "services rendered and to make payments and distributions in furtherance of the purposes "
        "set forth in the Purpose Clause hereof. No substantial part of the activities of the "
        "corporation shall be the carrying on of propaganda, or otherwise attempting to influence "
        "legislation, and the corporation shall not participate in, or intervene in (including the "
        "publishing or distribution of statements) any political campaign on behalf of or in "
        "opposition to any candidate for public office."
    ),
    "dissolution_clause": (
        "Upon the dissolution of the corporation, assets shall be distributed for one or more "
        "exempt purposes within the meaning of section 501(c)(3) of the Internal Revenue Code, "
        "or the corresponding section of any future federal tax code, or shall be distributed "
        "to the federal government, or to a state or local government, for a public purpose."
    ),
}


def lint_articles_of_incorporation(draft_text: str) -> Dict[str, object]:
    """
    Inspect draft Articles of Incorporation text for mandatory IRC § 501(c)(3)
    organizational test language under 26 C.F.R. § 1.501(c)(3)-1(b).
    """
    text = (draft_text or "").strip()
    lower = text.lower()

    checks: List[Dict[str, object]] = []
    missing_clauses: List[str] = []

    # 1. Express Purpose Limitation Check (26 C.F.R. § 1.501(c)(3)-1(b)(1))
    has_exclusively = bool(re.search(r"\b(exclusively|solely)\b", lower))
    has_exempt_purpose = bool(
        re.search(
            r"\b(charitable|educational|scientific|religious|literary|501\s*\(\s*c\s*\)\s*\(\s*3\s*\))\b",
            lower,
        )
    )
    purpose_passed = has_exclusively and has_exempt_purpose
    checks.append({
        "requirement": "Express Exempt Purpose Limitation (26 C.F.R. § 1.501(c)(3)-1(b)(1)(i))",
        "passed": purpose_passed,
        "detail": (
            "Found limiting language ('exclusively'/'solely') paired with IRC § 501(c)(3) exempt purposes."
            if purpose_passed
            else "Missing express limitation ('organized exclusively for...') or explicit reference to IRC § 501(c)(3) exempt purposes."
        ),
    })
    if not purpose_passed:
        missing_clauses.append("purpose_clause")

    # 2. Private Inurement Prohibition Check (26 U.S.C. § 501(c)(3))
    inurement_passed = bool(
        re.search(r"\binure\b", lower)
        or (re.search(r"\bnet earnings\b", lower) and re.search(r"\bprivate\b", lower))
    )
    checks.append({
        "requirement": "Private Inurement Prohibition (26 C.F.R. § 1.501(c)(3)-1(c)(2))",
        "passed": inurement_passed,
        "detail": (
            "Found prohibition against net earnings inuring to private shareholders or individuals."
            if inurement_passed
            else "Missing explicit prohibition stating that no part of net earnings shall inure to the benefit of private individuals."
        ),
    })

    # 3. Lobbying & Political Campaign Prohibition Check
    has_lobbying_limit = bool(
        re.search(r"influence legislation|propaganda", lower)
    )
    has_campaign_ban = bool(
        re.search(r"political campaign|candidate for public office", lower)
    )
    political_passed = has_lobbying_limit and has_campaign_ban
    checks.append({
        "requirement": "Lobbying & Campaign Intervention Restriction (26 C.F.R. § 1.501(c)(3)-1(b)(3))",
        "passed": political_passed,
        "detail": (
            "Found both the substantial legislative lobbying restriction and the political campaign intervention prohibition."
            if political_passed
            else "Missing restriction on influencing legislation and/or absolute prohibition on intervening in political campaigns for candidates."
        ),
    })
    if not (inurement_passed and political_passed):
        missing_clauses.append("inurement_and_lobbying_clause")

    # 4. Mandatory Dissolution Clause Check (26 C.F.R. § 1.501(c)(3)-1(b)(4))
    has_dissolution = bool(re.search(r"\b(dissolution|dissolved|winding up|liquidat)\b", lower))
    has_501c3_dedication = bool(
        re.search(r"501\s*\(\s*c\s*\)\s*\(\s*3\s*\)|exempt purpose|public purpose", lower)
    )
    dissolution_passed = has_dissolution and has_501c3_dedication
    checks.append({
        "requirement": "Dedicated Dissolution Clause (26 C.F.R. § 1.501(c)(3)-1(b)(4))",
        "passed": dissolution_passed,
        "detail": (
            "Found dissolution provision dedicating remaining assets to § 501(c)(3) or governmental public purposes."
            if dissolution_passed
            else "Missing mandatory dissolution clause dedicating remaining assets upon dissolution to § 501(c)(3) or governmental purposes."
        ),
    })
    if not dissolution_passed:
        missing_clauses.append("dissolution_clause")

    passed_count = sum(1 for c in checks if c["passed"])
    overall_passed = passed_count == len(checks)

    recommended_insertions = {k: SAFE_HARBOR_CLAUSES[k] for k in missing_clauses}

    return {
        "passes_organizational_test": overall_passed,
        "passed_checks": passed_count,
        "total_checks": len(checks),
        "checks": checks,
        "recommended_irs_pub557_clauses": recommended_insertions,
        "authority": "26 U.S.C. § 501(c)(3); 26 C.F.R. § 1.501(c)(3)-1(b)(1)–(4); IRS Publication 557",
    }
