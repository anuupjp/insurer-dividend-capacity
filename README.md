# Insurer Dividend Capacity – 50 States + DC

**Statutes verified as of December 2026.**

Domestic stock insurers in the US can pay an *ordinary* dividend to their stockholders without regulatory
approval. Above a state-set limit the dividend is *extraordinary* and needs the domiciliary regulator's
approval. The limit, the income measure and the rules on which surplus a dividend may come from all vary
by state.

This repository contains:

- **A cited 50-state + DC survey** of those rules, with a link to the official statute for each state.
- **An Excel template** that calculates, for up to 3,000 P&C and 1,500 life insurers at once, the ordinary
  dividend each can pay without approval, based on its state of domicile.
- **An interactive state map** (`docs/index.html`) that groups states by dividend test and source-of-funds
  rule.
- **A Dividend Capacity Calculator** (`docs/calculator/`, source in `app/`) that works out one insurer's
  ordinary dividend capacity step by step, with a choice of pathway where a statute allows more than one
  reading. Runs in any browser; nothing is sent anywhere.

> **Not legal advice.** This is a research summary current to the verification date shown. Statutes
> change. Confirm any planned dividend with the domiciliary regulator and counsel. See
> [DISCLAIMER.md](DISCLAIMER.md).

## Quick start

```bash
pip install -r requirements.txt
python scripts/build_workbook.py --out "Insurer Dividend Capacity Workbook.xlsx"
python scripts/test_workbook.py        # needs LibreOffice; prints "All checks passed."
```

Options: `--pc-rows 3000 --life-rows 1500` (defaults) and `--examples` (keeps three example insurers per
batch tab). The workbook needs **Excel 2019 or Microsoft 365** (it uses `SWITCH`).

## How the calculation works

```
Capacity = MAX(0, MIN(test result, source-of-funds cap) − dividends paid in the prior 12 months)
```

- **Test result:** the greater of (or lesser of, by state) 10% of surplus as regards policyholders and the
  state's income measure, plus any carryforward. Florida, New York life, Vermont life and Montana have
  state-specific tests.
- **Source-of-funds cap:** earned surplus, unassigned funds, or realized-profits limits, as each state
  defines them.

Each state's rule is stored as short codes in `data/parameters.csv`. Every formula reads those codes, so
correcting a state is a one-row change. The codes and every judgment call are documented in
[docs/rules.md](docs/rules.md).

## Using the workbook

| Tab | Purpose |
| --- | --- |
| P&C batch / Life batch | One insurer per row. Paste inputs into the grey-headed columns from row 11 (rows 5–9 are left free for data-pull formulas). Final result: **column AZ**. Row 3 totals it. |
| Calculator | One company at a time, showing every step |
| Parameters | Rule codes per state (read by all formulas) |
| Survey | The statute research: tests, income measures, carryforwards, source-of-funds rules, citations, currency |
| Verification checklist | Every point checked or still open, with the source to check |
| Read me | Instructions and code dictionary |

Domicile can be a two-letter code or the full state name. Unknown domiciles are flagged.

## Repository layout

```
data/parameters.csv       rule codes per jurisdiction (edit to change a rule)
data/survey.csv           statute research; "text <url>" cells become hyperlinks
data/workbook_spec.json   all other cells, formulas, formats and dropdowns
scripts/build_workbook.py builds the .xlsx
scripts/test_workbook.py  recalculates a test copy and checks known results
docs/rules.md             code dictionary, judgment calls, research method, limitations
docs/index.html           interactive state map (GitHub Pages)
docs/calculator/          Dividend Capacity Calculator as served by GitHub Pages (copy of app/)
app/                      calculator source: index.html, js/engine.js, rules/rules.json,
                          tools/build_rules.py (builds rules.json from data/), test/
SKILL.md                  lets Claude build and maintain the workbook as an Agent Skill
```

## Known limitations

- **North Carolina** relies on a secondary source; the official site blocks automated access.
- **Title and "other" insurers** are not modelled (e.g. Texas title insurers use 20% of surplus).
- **Rolling 12-month windows** are approximated with calendar years.
- **Minimum-surplus floors** in some states (e.g. IL § 13) are not modelled.
- **Conflicting texts:** Mississippi has two conflicting sections (the newer § 83-6-21(7) is followed),
  and Oklahoma's reporting deadline is inconsistent.
- **Undefined terms** required judgment calls: Missouri "earned surplus", Mississippi "actual net
  surplus", Texas "surplus profits", and the South Dakota 20% base. See [docs/rules.md](docs/rules.md).

## Contributing

Found a statute change or an error? Open an issue using the **Rule change / correction** template and
include a link to the official text. Pull requests should update both `data/parameters.csv` and the
matching row of `data/survey.csv`, and `scripts/test_workbook.py` must pass.

## Licence

Code (`scripts/`): [MIT](LICENSE). Data and documentation (`data/`, `docs/`): [CC BY 4.0](LICENSE-DATA).
Statute texts themselves are public law; the survey paraphrases and cites them.
