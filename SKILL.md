---
name: dividend-capacity-workbook
description: Build, update or test the 50-state + DC insurer ordinary dividend capacity workbook (Excel) that calculates the dividend each P&C or life insurer can pay without regulator approval, by state of domicile.
---

# Insurer dividend capacity workbook

Builds an Excel workbook that calculates, for each US stock insurer, the **ordinary dividend it can pay
its stockholders without its domiciliary regulator's approval**, with P&C and Life kept separate.
The rules for all 50 states + DC are already researched and coded in `data/`. Do not re-derive them;
build from the data, and change the data only when the user asks for a rule update.

## Files
- `scripts/build_workbook.py` – generates the workbook from `data/` (deterministic).
- `scripts/test_workbook.py` – builds a small copy with example insurers, recalculates it with
  LibreOffice, checks for formula errors and the six expected results. Run after any change.
- `data/parameters.csv` – rule codes per jurisdiction (Parameters tab). Edit to change a state's rule.
- `data/survey.csv` – statute research (Survey tab); `text <url>` cells become hyperlinks.
- `data/workbook_spec.json` – every other cell, formula, format, width, freeze pane and dropdown.
- `docs/rules.md` – code dictionary, every judgment call, research method, limitations. Read it
  before changing any rule or answering a question about why a state is treated a certain way.

## Tasks

### Build the workbook
```
python scripts/build_workbook.py --out "Insurer Dividend Capacity Workbook.xlsx" --pc-rows 3000 --life-rows 1500
```
Add `--examples` to keep three example insurers per batch tab (for demos/testing). Then run
`python scripts/test_workbook.py`; deliver only if it prints "All checks passed."

Tabs produced: Survey, Read me, Calculator (one company), Parameters, Verification checklist,
P&C batch, Life batch, Dropdown options (lists for the dropdowns – keep it).

Batch tabs: rows 5–9 blank for data-pull formulas, headers row 10, insurers from row 11.
Inputs P&C A–AF, Life A–AE; final result is column **AZ** ("Ordinary dividend capacity – payable
without approval"); row 3 totals it. Needs Excel 2019 / Microsoft 365 (SWITCH).

### Change a state's rule
1. Confirm the change against the official statute text (method in `docs/rules.md`).
2. Edit the state's row in `data/parameters.csv` (codes only from the dictionary) and the matching
   row in `data/survey.csv` (citation, currency, confidence with date).
3. If the rule needs a code that does not exist, add it to every SWITCH that uses that code type in
   `data/workbook_spec.json` (Calculator and both batch tabs, row 11) and to `docs/rules.md`.
4. Rebuild and run the test; add a test case to `test_workbook.py` for the changed state.

### Answer questions
Explain capacity from the formula: MAX(0, MIN(test result, source-of-funds cap) − dividends paid in the
prior 12 months). Use `docs/rules.md` for state specifics. Never present results as legal advice.

## Guardrails
- Do not change rule codes or formulas unless the user asks; the data reflects statutes verified in
  Dec 2026 plus documented modelling decisions (listed in `docs/rules.md`).
- Keep column positions: formulas reference them by letter.
- Leave North Carolina marked as a secondary source until the official text is read.
