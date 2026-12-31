"""
End-to-End Streamlit UI Test Suite for CivicCompass Pro Bono.

Skipped automatically when Streamlit is not installed so the zero-dependency
core test suite continues to run on the Python standard library alone.
"""

import os
import unittest

try:
    from streamlit.testing.v1 import AppTest

    HAS_STREAMLIT = True
except ImportError:
    HAS_STREAMLIT = False


APP_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "app.py",
)


@unittest.skipUnless(HAS_STREAMLIT, "streamlit not installed")
class TestStreamlitAppUI(unittest.TestCase):
    def _load_app(self):
        at = AppTest.from_file(APP_PATH, default_timeout=15)
        at.run()
        self.assertFalse(at.exception, f"Unexpected exception on load: {at.exception}")
        return at

    def test_all_eight_sections_render_and_interact(self):
        at = self._load_app()
        expected_sections = at.sidebar.radio[0].options
        self.assertEqual(len(expected_sections), 8)

        # Section 1: LLC triggers full Form 1023 & disqualifiers; deadline delta shown
        at.selectbox[0].set_value("llc").run()
        self.assertFalse(at.exception)
        self.assertTrue(any("Form 1023" in m.value for m in at.metric))
        self.assertTrue(any("Deadline:" in (m.delta or "") for m in at.metric))

        # Section 2: defective Articles trigger error banner and Pub 557 safe-harbor clauses
        at.sidebar.radio[0].set_value(expected_sections[1]).run()
        at.text_area[0].set_value("Formed for any lawful business.").run()
        self.assertFalse(at.exception)
        self.assertGreaterEqual(len(at.error), 1)
        self.assertGreaterEqual(len(at.code), 1)

        # Section 3: Private Foundation toggle & Revocation List date toggle in Tab 2
        at.sidebar.radio[0].set_value(expected_sections[2]).run()
        self.assertFalse(at.exception)
        self.assertTrue(any("Weekend-adjusted" in (m.delta or "") for m in at.metric))
        at.checkbox[0].set_value(True).run()
        self.assertFalse(at.exception)
        for cb in at.checkbox:
            if "Revocation List" in cb.label:
                cb.set_value(True).run()
                self.assertFalse(at.exception)

        # Section 4: excess direct lobbying & invalid donor token tolerance
        at.sidebar.radio[0].set_value(expected_sections[3]).run()
        at.number_input[1].set_value(200_000.0).run()
        self.assertFalse(at.exception)
        self.assertGreaterEqual(len(at.error), 1)
        at.text_input[0].set_value("120000, invalid_token, 45000").run()
        self.assertFalse(at.exception)

        # Section 5: legacy 2024 toggle & switching federal grant program
        at.sidebar.radio[0].set_value(expected_sections[4]).run()
        at.checkbox[0].set_value(False).run()
        self.assertFalse(at.exception)
        at.selectbox[0].set_value(at.selectbox[0].options[1]).run()
        self.assertFalse(at.exception)

        # Section 6: cash quid pro quo (§ 6714) & noncash > $5,000 Form 8283 alerts
        at.sidebar.radio[0].set_value(expected_sections[5]).run()
        at.number_input[1].set_value(60.0).run()
        self.assertFalse(at.exception)
        self.assertTrue(any("6714" in w.value for w in at.warning))
        at.selectbox[0].set_value("noncash").run()
        at.number_input[2].set_value(12_000.0).run()
        self.assertFalse(at.exception)
        self.assertTrue(any("Form 8283" in w.value for w in at.warning))

        # Section 7: search guides & complete all 4 formation checklist boxes
        at.sidebar.radio[0].set_value(expected_sections[6]).run()
        at.text_input[0].set_value("UBIT").run()
        self.assertFalse(at.exception)
        for cb in at.checkbox:
            cb.set_value(True).run()
            self.assertFalse(at.exception)

        # Section 8: select answer, check answers, paginate through full wrap-around
        at.sidebar.radio[0].set_value(expected_sections[7]).run()
        at.radio[0].set_value(at.radio[0].options[0]).run()
        at.button[0].click().run()
        self.assertFalse(at.exception)
        for _ in range(9):
            at.button[1].click().run()
            self.assertFalse(at.exception)


if __name__ == "__main__":
    unittest.main()
