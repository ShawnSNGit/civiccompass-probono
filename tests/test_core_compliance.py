"""
Unit Test Suite for CivicCompass Core Compliance Calculators & Data Integrity.
"""

import contextlib
from datetime import date
import io
import json
import os
import unittest

from cli import main as cli_main
from core.articles_linter import lint_articles_of_incorporation, SAFE_HARBOR_CLAUSES
from core.donor_receipts import DonorReceiptInput, generate_donor_acknowledgment
from core.form1023_eligibility import Form1023Profile, evaluate_1023_eligibility
from core.form990_determiner import Form990Input, determine_form990_requirement
from core.lobbying_501h import calculate_501h_limits, compute_lobbying_nontaxable_amount
from core.public_support import calculate_public_support_schedule_a
from core.reinstatement_advisor import ReinstatementInput, evaluate_reinstatement_pathway
from core.uniform_guidance import evaluate_uniform_guidance_award, GRANT_PROGRAMS


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestForm1023Eligibility(unittest.TestCase):
    def test_small_corporation_qualifies_for_1023_ez(self):
        profile = Form1023Profile(
            entity_type="corporation",
            gross_receipts_past_3_years=[12_000, 24_000, 35_000],
            gross_receipts_projected_3_years=[40_000, 45_000, 49_000],
            total_assets_fair_market_value=80_000,
            formation_date=date(2025, 6, 1),
            submission_date=date(2026, 6, 1),
        )
        res = evaluate_1023_eligibility(profile)
        self.assertTrue(res["eligible_for_1023_ez"])
        self.assertEqual(res["recommended_form"], "Form 1023-EZ")
        self.assertEqual(res["irs_user_fee_usd"], 275)
        self.assertTrue(res["retroactive_exemption"]["within_27_month_window"])

    def test_gross_receipts_above_50k_requires_full_1023(self):
        profile = Form1023Profile(
            gross_receipts_past_3_years=[10_000, 55_000, 30_000],
            total_assets_fair_market_value=50_000,
        )
        res = evaluate_1023_eligibility(profile)
        self.assertFalse(res["eligible_for_1023_ez"])
        self.assertEqual(res["recommended_form"], "Form 1023 (Full Application)")
        self.assertEqual(res["irs_user_fee_usd"], 600)

    def test_llc_and_hospital_disqualifiers(self):
        profile = Form1023Profile(
            entity_type="llc",
            is_hospital_or_medical_research=True,
        )
        res = evaluate_1023_eligibility(profile)
        self.assertFalse(res["eligible_for_1023_ez"])
        self.assertEqual(len(res["disqualifiers"]), 2)

    def test_27_month_retroactive_window_expired(self):
        profile = Form1023Profile(
            formation_date=date(2023, 1, 10),
            submission_date=date(2026, 6, 15),
        )
        res = evaluate_1023_eligibility(profile)
        self.assertFalse(res["retroactive_exemption"]["within_27_month_window"])
        self.assertEqual(res["retroactive_exemption"]["retroactive_deadline"], "2025-04-30")
        self.assertGreater(res["retroactive_exemption"]["months_since_formation"], 27)

    def test_27_month_end_of_month_deadline_boundary(self):
        # Formed March 10, 2025 -> 27th month after March 2025 is June 2027 -> June 30, 2027
        on_deadline = evaluate_1023_eligibility(
            Form1023Profile(formation_date=date(2025, 3, 10), submission_date=date(2027, 6, 30))
        )
        self.assertTrue(on_deadline["retroactive_exemption"]["within_27_month_window"])
        self.assertEqual(on_deadline["retroactive_exemption"]["retroactive_deadline"], "2027-06-30")

        day_after = evaluate_1023_eligibility(
            Form1023Profile(formation_date=date(2025, 3, 10), submission_date=date(2027, 7, 1))
        )
        self.assertFalse(day_after["retroactive_exemption"]["within_27_month_window"])

    def test_form_1023_rejects_negative_inputs(self):
        with self.assertRaises(ValueError):
            evaluate_1023_eligibility(Form1023Profile(total_assets_fair_market_value=-1.0))
        with self.assertRaises(ValueError):
            evaluate_1023_eligibility(Form1023Profile(gross_receipts_past_3_years=[-100.0]))
        with self.assertRaises(ValueError):
            evaluate_1023_eligibility(Form1023Profile(gross_receipts_projected_3_years=[-50.0]))


class TestForm990Determiner(unittest.TestCase):
    def test_form_990n_eligibility_and_deadlines(self):
        res = determine_form990_requirement(
            Form990Input(
                gross_receipts_current_year=32_000,
                gross_receipts_3yr_average=28_000,
                total_assets_end_of_year=45_000,
                fiscal_year_end_month=12,
                tax_year=2026,
            )
        )
        self.assertEqual(res["primary_form"], "Form 990-N (e-Postcard)")
        self.assertEqual(res["original_due_date"], "2027-05-15")
        # 2027-05-15 is a Saturday -> shifts to Monday 2027-05-17 under 26 U.S.C. § 7503
        self.assertEqual(res["original_due_date_irc_7503_weekend_adjusted"], "2027-05-17")
        self.assertFalse(res["form_8868_available"])
        self.assertIsNone(res["extended_due_date_irc_7503_weekend_adjusted"])

    def test_form_990_rejects_negative_inputs(self):
        with self.assertRaises(ValueError):
            determine_form990_requirement(Form990Input(gross_receipts_current_year=-100.0))

    def test_form_990ez_and_990t_trigger(self):
        res = determine_form990_requirement(
            Form990Input(
                gross_receipts_current_year=145_000,
                gross_receipts_3yr_average=120_000,
                total_assets_end_of_year=310_000,
                unrelated_business_gross_income=1_500,
                fiscal_year_end_month=6,
                tax_year=2026,
            )
        )
        self.assertEqual(res["primary_form"], "Form 990-EZ")
        self.assertTrue(res["requires_form_990t"])
        self.assertEqual(res["original_due_date"], "2026-11-15")
        self.assertEqual(res["extended_due_date_form_8868"], "2027-05-15")

    def test_full_form_990_and_3yr_revocation(self):
        res = determine_form990_requirement(
            Form990Input(
                gross_receipts_current_year=180_000,
                total_assets_end_of_year=525_000,
                consecutive_missed_years=3,
            )
        )
        self.assertEqual(res["primary_form"], "Form 990 (Full Return)")
        self.assertEqual(res["revocation_risk_level"], "REVOKED")


class TestLobbying501hCalculator(unittest.TestCase):
    def test_sliding_scale_tiers_and_1m_cap(self):
        # Tier 1: 20% of $400,000 = $80,000
        self.assertEqual(compute_lobbying_nontaxable_amount(400_000), 80_000.0)
        # Tier 2: $100,000 + 15% of $250,000 = $137,500
        self.assertEqual(compute_lobbying_nontaxable_amount(750_000), 137_500.0)
        # Tier 3: $175,000 + 10% of $200,000 = $195,000
        self.assertEqual(compute_lobbying_nontaxable_amount(1_200_000), 195_000.0)
        # Tier 4: $225,000 + 5% of $500,000 = $250,000
        self.assertEqual(compute_lobbying_nontaxable_amount(2_000_000), 250_000.0)
        # Hard cap at $17M+: $1,000,000
        self.assertEqual(compute_lobbying_nontaxable_amount(20_000_000), 1_000_000.0)

    def test_excess_grassroots_triggers_4911_excise_tax(self):
        # At $500,000 EPE: Total limit = $100,000; Grassroots limit = $25,000
        res = calculate_501h_limits(
            exempt_purpose_expenditures=500_000,
            direct_lobbying_spent=40_000,
            grassroots_lobbying_spent=35_000,  # $10,000 over grassroots limit
        )
        self.assertFalse(res["within_annual_safe_harbor"])
        self.assertEqual(res["excess_total_lobbying"], 0.0)
        self.assertEqual(res["excess_grassroots_lobbying"], 10_000.0)
        self.assertEqual(res["excise_tax_due_4911a"], 2_500.0)


class TestPublicSupportScheduleA(unittest.TestCase):
    def test_two_percent_donor_cap_and_safe_harbor(self):
        # Total support = $500,000 -> 2% cap = $10,000 per private donor
        # Two major private donors gave $60,000 each -> $50,000 excess each ($100,000 excluded)
        # Qualifying public support = $480,000 - $100,000 = $380,000 -> 76.0%
        res = calculate_public_support_schedule_a(
            five_year_gifts_grants_contributions=480_000,
            five_year_gross_investment_income=20_000,
            major_private_donor_5yr_totals=[60_000, 60_000],
        )
        self.assertEqual(res["total_support_5yr"], 500_000.0)
        self.assertEqual(res["two_percent_donor_cap_amount"], 10_000.0)
        self.assertEqual(res["excess_contributions_excluded"], 100_000.0)
        self.assertEqual(res["qualifying_public_support_numerator"], 380_000.0)
        self.assertEqual(res["public_support_percentage"], 76.0)
        self.assertEqual(res["classification"], "PUBLIC_CHARITY_33_PCT_SAFE_HARBOR")

    def test_facts_and_circumstances_band(self):
        # One private founder gave $450,000 out of $500,000 total support
        # 2% cap = $10,000 -> $440,000 excluded -> numerator = $60,000 -> 12.0%
        res = calculate_public_support_schedule_a(
            five_year_gifts_grants_contributions=500_000,
            major_private_donor_5yr_totals=[450_000],
        )
        self.assertEqual(res["public_support_percentage"], 12.0)
        self.assertEqual(res["classification"], "FACTS_AND_CIRCUMSTANCES_10_TO_33_PCT")

    def test_public_support_rejects_negative_inputs(self):
        with self.assertRaises(ValueError):
            calculate_public_support_schedule_a(five_year_gifts_grants_contributions=-100.0)
        with self.assertRaises(ValueError):
            calculate_public_support_schedule_a(
                five_year_gifts_grants_contributions=100_000.0,
                major_private_donor_5yr_totals=[-10.0],
            )


class TestUniformGuidance2024Revisions(unittest.TestCase):
    def test_2024_vs_legacy_thresholds(self):
        # $850,000 federal expenditures is below the Oct 2024 $1M Single Audit threshold
        # but above the pre-Oct 2024 $750k legacy threshold.
        res_2024 = evaluate_uniform_guidance_award(
            total_federal_expenditures_fy=850_000,
            direct_costs_total=500_000,
            equipment_capital_expenditures=30_000,
            subaward_amounts=[80_000, 35_000],
            apply_2024_revisions=True,
        )
        self.assertFalse(res_2024["requires_single_audit_2cfr200_501"])
        # Subaward 1 ($80k) has $30k excluded above $50k cap; Equipment ($30k) excluded -> MTDC = $440,000
        self.assertEqual(res_2024["modified_total_direct_costs_mtdc"], 440_000.0)
        # 15% de minimis on $440,000 = $66,000
        self.assertEqual(res_2024["indirect_cost_recovery_usd"], 66_000.0)

        res_legacy = evaluate_uniform_guidance_award(
            total_federal_expenditures_fy=850_000,
            direct_costs_total=500_000,
            equipment_capital_expenditures=30_000,
            subaward_amounts=[80_000, 35_000],
            apply_2024_revisions=False,
        )
        self.assertTrue(res_legacy["requires_single_audit_2cfr200_501"])
        # Legacy $25k subaward cap excludes ($55k + $10k = $65k) + $30k equipment -> MTDC = $405,000
        self.assertEqual(res_legacy["modified_total_direct_costs_mtdc"], 405_000.0)
        # 10% legacy de minimis on $405,000 = $40,500
        self.assertEqual(res_legacy["indirect_cost_recovery_usd"], 40_500.0)

    def test_other_mtdc_exclusions(self):
        # Direct costs $500k - $30k equipment - $30k subaward excess - $40k rent/participant support = $400k MTDC
        res = evaluate_uniform_guidance_award(
            total_federal_expenditures_fy=500_000,
            direct_costs_total=500_000,
            equipment_capital_expenditures=30_000,
            subaward_amounts=[80_000],
            apply_2024_revisions=True,
            other_mtdc_exclusions=40_000,
        )
        self.assertEqual(res["excluded_other_mtdc_costs"], 40_000.0)
        self.assertEqual(res["modified_total_direct_costs_mtdc"], 400_000.0)
        self.assertEqual(res["indirect_cost_recovery_usd"], 60_000.0)
        with self.assertRaises(ValueError):
            evaluate_uniform_guidance_award(
                total_federal_expenditures_fy=100_000,
                direct_costs_total=100_000,
                other_mtdc_exclusions=-500,
            )


class TestArticlesLinterAndDataIntegrity(unittest.TestCase):
    def test_safe_harbor_clauses_pass_linter(self):
        full_text = "\n\n".join(SAFE_HARBOR_CLAUSES.values())
        audit = lint_articles_of_incorporation(full_text)
        self.assertTrue(audit["passes_organizational_test"])
        self.assertEqual(audit["passed_checks"], 4)

    def test_defective_articles_flagged(self):
        bad_text = "This corporation is formed to engage in any lawful business in the State."
        audit = lint_articles_of_incorporation(bad_text)
        self.assertFalse(audit["passes_organizational_test"])
        self.assertEqual(audit["passed_checks"], 0)
        self.assertIn("purpose_clause", audit["recommended_irs_pub557_clauses"])
        self.assertIn("dissolution_clause", audit["recommended_irs_pub557_clauses"])

    def test_json_datasets_have_zero_duplicates(self):
        with open(os.path.join(BASE_DIR, "data", "quiz_bank.json"), encoding="utf-8") as f:
            quiz = json.load(f)
        questions = [q["q"] for q in quiz]
        self.assertEqual(len(questions), len(set(questions)), "Duplicate questions found in quiz_bank.json")

        with open(os.path.join(BASE_DIR, "data", "irs_dos_donts.json"), encoding="utf-8") as f:
            dd = json.load(f)
        for step_key, step_val in dd.items():
            self.assertEqual(len(step_val["dos"]), len(set(step_val["dos"])), f"Duplicate DOs in {step_key}")
            self.assertEqual(len(step_val["donts"]), len(set(step_val["donts"])), f"Duplicate DONTs in {step_key}")

        with open(os.path.join(BASE_DIR, "data", "guides_content.json"), encoding="utf-8") as f:
            guides = json.load(f)
        self.assertEqual(len(guides), 50)
        first_sentences = [v[0] for v in guides.values()]
        self.assertEqual(len(first_sentences), len(set(first_sentences)), "Duplicate guide openings found")

    def _run_cli_json(self, argv):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli_main(argv)
        self.assertEqual(rc, 0, f"CLI failed for {argv}: {err.getvalue()}")
        return json.loads(out.getvalue())

    def test_cli_entrypoints(self):
        elig = self._run_cli_json([
            "eligibility",
            "--receipts", "35000",
            "--assets", "40000",
            "--entity", "corporation",
            "--formation-date", "2025-03-10",
            "--submission-date", "2027-06-30",
        ])
        self.assertTrue(elig["eligible_for_1023_ez"])
        self.assertEqual(elig["retroactive_exemption"]["retroactive_deadline"], "2027-06-30")

        f990 = self._run_cli_json([
            "form990", "--receipts", "100000", "--assets", "100000", "--church"
        ])
        self.assertIn("Exempt", f990["primary_form"])

        lob = self._run_cli_json(["lobbying", "--epe", "500000", "--direct", "20000", "--grassroots", "5000"])
        self.assertEqual(lob["lobbying_nontaxable_amount"], 100_000.0)

        sup = self._run_cli_json(["support", "--gifts", "600000", "--investment", "25000", "--donors", "120000,80000"])
        self.assertEqual(sup["classification"], "PUBLIC_CHARITY_33_PCT_SAFE_HARBOR")

        ug = self._run_cli_json([
            "uniform-guidance",
            "--federal-expended", "850000",
            "--direct", "500000",
            "--equipment", "30000",
            "--subawards", "80000,35000",
            "--other-exclusions", "10000",
        ])
        self.assertEqual(ug["modified_total_direct_costs_mtdc"], 430_000.0)

        lint = self._run_cli_json(["lint-articles", "--sample"])
        self.assertTrue(lint["passes_organizational_test"])

        rcpt = self._run_cli_json([
            "donor-receipt",
            "--org-name", "Civic Test Org",
            "--ein", "12-3456789",
            "--donor", "Alex Smith",
            "--date", "2026-12-01",
            "--amount", "250",
        ])
        self.assertTrue(rcpt["cwa_required_170f8"])

        rein = self._run_cli_json([
            "reinstatement",
            "--revocation-date", "2026-05-15",
            "--apply-date", "2026-11-01",
        ])
        self.assertEqual(rein["pathway_code"], "SECTION_4_STREAMLINED")

        g_list = self._run_cli_json(["guides", "--list"])
        self.assertEqual(g_list["total_guides"], 50)
        g_q = self._run_cli_json(["guides", "--query", "UBIT"])
        self.assertGreaterEqual(g_q["match_count"], 1)
        g_i = self._run_cli_json(["guides", "--index", "1"])
        self.assertEqual(g_i["index"], 1)

    def test_cli_error_handling_returns_exit_code_2(self):
        bad_cases = [
            ["donor-receipt", "--org-name", "Test", "--ein", "12-3456789", "--donor", "A", "--date", "not-a-date", "--amount", "250"],
            ["form990", "--receipts", "-100", "--assets", "100"],
            ["support", "--gifts", "500000", "--donors", "abc,10000"],
            ["lint-articles", "--file", "/nonexistent/path/articles.txt"],
        ]
        for argv in bad_cases:
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                rc = cli_main(argv)
            self.assertEqual(rc, 2, f"Expected exit code 2 for {argv}, got {rc}")
            self.assertTrue(err.getvalue().startswith("Error:"))


class TestReinstatementAdvisor(unittest.TestCase):
    def test_section_4_streamlined_within_15_months(self):
        res = evaluate_reinstatement_pathway(
            ReinstatementInput(
                revocation_letter_date=date(2026, 5, 15),
                planned_application_date=date(2027, 8, 15),
                eligible_for_990ez_or_990n_all_3_years=True,
                previously_auto_revoked=False,
                eligible_for_form_1023_ez=True,
            )
        )
        self.assertEqual(res["pathway_code"], "SECTION_4_STREAMLINED")
        self.assertEqual(res["fifteen_month_deadline"], "2027-08-15")
        self.assertTrue(res["retroactive_to_revocation_date"])
        self.assertEqual(res["irs_user_fee_usd"], 275)
        self.assertFalse(res["requires_delinquent_returns"])

    def test_section_5_retroactive_within_15_months(self):
        res = evaluate_reinstatement_pathway(
            ReinstatementInput(
                revocation_letter_date=date(2026, 5, 15),
                revocation_list_post_date=date(2026, 6, 1),
                planned_application_date=date(2027, 8, 25),  # After letter +15mo, before list +15mo (2027-09-01)
                eligible_for_990ez_or_990n_all_3_years=False,
                can_show_reasonable_cause_one_year=True,
            )
        )
        self.assertEqual(res["pathway_code"], "SECTION_5_RETROACTIVE_15MO")
        self.assertEqual(res["reference_date"], "2026-06-01")
        self.assertEqual(res["fifteen_month_deadline"], "2027-09-01")
        self.assertEqual(res["recommended_form"], "Form 1023 (Full Application)")
        self.assertTrue(res["requires_reasonable_cause_statement"])
        self.assertTrue(res["requires_delinquent_returns"])

    def test_section_6_retroactive_after_15_months(self):
        res = evaluate_reinstatement_pathway(
            ReinstatementInput(
                revocation_letter_date=date(2024, 1, 15),
                planned_application_date=date(2026, 12, 1),
                can_show_reasonable_cause_all_three_years=True,
            )
        )
        self.assertEqual(res["pathway_code"], "SECTION_6_RETROACTIVE_POST_15MO")
        self.assertFalse(res["within_15_months"])
        self.assertTrue(res["retroactive_to_revocation_date"])
        self.assertEqual(res["irs_user_fee_usd"], 600)

    def test_section_7_postmark_date_fallback(self):
        res = evaluate_reinstatement_pathway(
            ReinstatementInput(
                revocation_letter_date=date(2024, 1, 15),
                planned_application_date=date(2026, 12, 1),
                can_show_reasonable_cause_all_three_years=False,
                eligible_for_form_1023_ez=True,
            )
        )
        self.assertEqual(res["pathway_code"], "SECTION_7_POSTMARK_DATE")
        self.assertFalse(res["retroactive_to_revocation_date"])
        self.assertEqual(res["recommended_form"], "Form 1023-EZ")
        self.assertTrue(any("Gap Period" in w for w in res["warnings"]))


class TestDonorReceipts(unittest.TestCase):
    def test_cash_gift_250_no_goods(self):
        res = generate_donor_acknowledgment(
            DonorReceiptInput(
                organization_name="Neighborhood Legal Aid",
                organization_ein="12-3456789",
                donor_name="Pat Lee",
                contribution_date=date(2026, 11, 15),
                contribution_type="cash",
                cash_amount=250.0,
            )
        )
        self.assertTrue(res["cwa_required_170f8"])
        self.assertFalse(res["quid_pro_quo_disclosure_required_6115"])
        self.assertEqual(res["deductible_amount_usd"], 250.0)
        self.assertIn("No goods or services were provided", res["receipt_text"])

    def test_quid_pro_quo_gala_ticket(self):
        res = generate_donor_acknowledgment(
            DonorReceiptInput(
                organization_name="Neighborhood Legal Aid",
                organization_ein="12-3456789",
                donor_name="Sam Patel",
                contribution_date=date(2026, 10, 20),
                contribution_type="cash",
                cash_amount=150.0,
                fmv_goods_or_services_provided=60.0,
                goods_or_services_description="Annual benefit dinner",
            )
        )
        self.assertFalse(res["cwa_required_170f8"])
        self.assertTrue(res["quid_pro_quo_disclosure_required_6115"])
        self.assertEqual(res["deductible_amount_usd"], 90.0)
        self.assertIn("$90.00", res["receipt_text"])
        self.assertTrue(any("6714" in a for a in res["compliance_alerts"]))

    def test_noncash_over_5000_omits_dollar_value_and_alerts(self):
        res = generate_donor_acknowledgment(
            DonorReceiptInput(
                organization_name="Community Arts Center",
                organization_ein="98-7654321",
                donor_name="Taylor Kim",
                contribution_date=date(2026, 9, 10),
                contribution_type="noncash",
                noncash_property_description="One grand piano, Model B, serial #12345",
                donor_estimated_noncash_value=12_000.0,
            )
        )
        self.assertTrue(res["cwa_required_170f8"])
        self.assertFalse(res["quid_pro_quo_disclosure_required_6115"])
        self.assertIsNone(res["deductible_amount_usd"])
        self.assertNotIn("12,000", res["receipt_text"])
        self.assertIn("Model B", res["receipt_text"])
        self.assertTrue(any("Form 8283" in a for a in res["compliance_alerts"]))
        self.assertTrue(any("Qualified Appraisal" in a for a in res["compliance_alerts"]))


if __name__ == "__main__":
    unittest.main()
