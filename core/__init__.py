"""
CivicCompass Core Compliance Modules.

Deterministic statutory and regulatory calculators for 501(c)(3) nonprofit
formation, IRS Form 990 series filing thresholds, IRC Section 501(h) lobbying
expenditure limits, Schedule A public support fractions, and OMB Uniform
Guidance (2 CFR Part 200) grant administration.
"""

from core.form1023_eligibility import (
    Form1023Profile,
    evaluate_1023_eligibility,
)
from core.form990_determiner import (
    Form990Input,
    determine_form990_requirement,
)
from core.lobbying_501h import (
    calculate_501h_limits,
)
from core.public_support import (
    calculate_public_support_schedule_a,
)
from core.uniform_guidance import (
    evaluate_uniform_guidance_award,
    GRANT_PROGRAMS,
)
from core.articles_linter import (
    lint_articles_of_incorporation,
)
from core.donor_receipts import (
    DonorReceiptInput,
    generate_donor_acknowledgment,
)
from core.reinstatement_advisor import (
    ReinstatementInput,
    evaluate_reinstatement_pathway,
)

__all__ = [
    "Form1023Profile",
    "evaluate_1023_eligibility",
    "Form990Input",
    "determine_form990_requirement",
    "calculate_501h_limits",
    "calculate_public_support_schedule_a",
    "evaluate_uniform_guidance_award",
    "GRANT_PROGRAMS",
    "lint_articles_of_incorporation",
    "DonorReceiptInput",
    "generate_donor_acknowledgment",
    "ReinstatementInput",
    "evaluate_reinstatement_pathway",
]
