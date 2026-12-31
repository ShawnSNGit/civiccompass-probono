# Contributing to CivicCompass Pro Bono

Thank you for helping improve free, open-source statutory compliance tools for nonprofit legal clinics, volunteer boards, and community organizations.

## Guiding Principles

1. **Zero-Dependency Core Engine:** Keep everything under `core/` and `cli.py` strictly on the Python standard library so legal aid clinics and community groups can run calculations offline without installing external packages.
2. **Primary Source Verification:** Every statutory threshold, deadline rule, excise tax rate, or regulatory checklist item must cite the exact controlling primary authority:
   - Internal Revenue Code (`26 U.S.C.`)
   - Treasury Regulations (`26 C.F.R.`)
   - IRS Revenue Procedures and Publications (`Rev. Proc.`, `Pub. 557`, `Pub. 1771`)
   - OMB Uniform Guidance (`2 C.F.R. Part 200`, `89 FR 30046`)
   Do not add unverified numbers, estimated inflation adjustments, or informal blog citations.
3. **Deterministic & Testable:** Calculators must return structured dictionaries and raise `ValueError` on invalid or negative numeric inputs. Every new module or rule change requires unit tests in `tests/test_core_compliance.py`.
4. **No Placeholder Files or Duplicates:** Keep `data/guides_content.json`, `data/irs_dos_donts.json`, and `data/quiz_bank.json` free of duplicate entries (enforced by automated tests).

## Local Development & Verification

```bash
# 1. Byte-compile all Python modules
python3 -m py_compile app.py cli.py core/*.py tests/*.py

# 2. Run the full unit test suite (zero external dependencies)
python3 -m unittest discover -s tests -v

# 3. Optional: run the Streamlit UI
pip install -r requirements.txt
streamlit run app.py
```

## Pull Request Checklist

- Cite the controlling federal statute, regulation, or IRS Revenue Procedure in both code docstrings and `docs/STATUTORY_REFERENCE.md`.
- Add unit tests covering boundary thresholds and invalid input handling.
- Update `cli.py` and `README.md` if adding a new calculator or command.
- Confirm all GitHub Actions CI checks pass across Python 3.10–3.12.
