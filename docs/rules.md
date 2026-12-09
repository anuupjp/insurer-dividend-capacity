# Rules reference – insurer ordinary dividend capacity

## Core rule
Every state follows a variation of NAIC Model Holding Company Act #440 § 5. A dividend is
extraordinary (needs regulator approval) if, with dividends in the preceding 12 months, it exceeds the
greater (or lesser) of 10% of surplus as regards policyholders at the prior Dec 31, or prior-year net
income (non-life) / net gain from operations (life). Many states also restrict the SOURCE of dividends
(earned surplus, unassigned funds, realized profits) in a separate section.

Capacity = MAX(0, MIN(test result, source-of-funds cap) − dividends paid in prior 12 months)

## Code dictionary (Parameters tab)
| Kind | Code | Meaning |
|---|---|---|
| Test | GREATER / LESSER | greater/lesser of surplus test and income test |
| Test | SURPLUS_ONLY | 10% of surplus only (MT) |
| Test | FL | largest of FL tests (a)-(c), or the s. 628.371(3) safe harbor |
| Test | NY_LIFE | greater-of path (30% and earned-surplus caps; zero after a negative NGFO year) or lesser-of path, per the row's NY path dropdown |
| Test | VT_LIFE | lesser-of, or greater-of up to unassigned funds |
| Income | NI / NI_XRCG / NGFO / NII | net income / net income less realized gains / net gain from operations / net investment income |
| Income | NII_CFNI | AK: year −1 NII; carryforward years use NI less realized gains |
| Income | NI_CFX | OR: year −1 plain NI; carryforward years use NI less realized gains |
| Income | WI3 | WI: greater of yr −1 NI less RCG, or 3-yr NI less RCG less dividends paid in yrs −3 and −2 |
| Income | SD / SDL | SD: NI less RCG / NGFO, plus realized gains up to 20% of the CHANGE in unrealized gains |
| Income | NONE | no income test |
| Carryforward | 0 / 2 / 3 | none / yrs −2,−3 income less dividends yrs −1,−2 / yrs −2..−4 less dividends yrs −1..−3 (floored at 0) |
| Carryforward | NY | yrs −2,−3 NII less dividends paid in yrs −2,−3 (period 36–12 months back) |
| Cap | UF / UF_XUG / UF_25 | unassigned funds / less unrealized gains / less 25% of unrealized gains |
| Cap | UF_85CHG / UF_50AVR | less 85% of change in unrealized gains / less 50% of unrealized gains and equity AVR |
| Cap | LA_CAP | surplus − 1.15 × capital stock − initial minimum surplus; none if surplus ≥ 2× Code minimum |
| Cap | NET_SURPLUS | surplus less capital (unused) |
| Cap | RBC | UT: MIN(TAC − 2×ACL, MAX(prior-year income, excess surplus)); excess surplus = MIN(TAC − 2.5×min capital, TAC − 3×ACL) |
| Cap | FL_IN_TEST / NY_IN_TEST / NONE | built into the test / no cap |

## Global decisions
- Final result = ordinary capacity payable without approval; no proposed-dividend or status columns.
- Earned-surplus and realized-profits states are CAPPED, not just warned.
- "Unassigned funds as reported on the annual statement" includes unrealized gains (statutory accounting).
- Calendar years stand in for rolling 12-month windows; year −1 = latest annual statement.
- Only P&C and Life are modelled (TX title 20%, MO title/other insurers out of scope).

## State decisions (verified 5–6 Dec 2026 against official texts unless noted)
- AK: P&C base = prior-year NII; carryforward = NI less realized gains (AS 21.22.100(b)).
- CO, DC, NH, RI: no earned-surplus rule for stock insurers (CO § 10-12-409 = mutuals only; DC § 31-4428 = life asset test).
- FL: largest of tests (a)-(c) or safe harbor (greater of 10% of the surplus derived from realized profits and gains, or prior-year net operating profit + realized gains; only if surplus after dividend ≥ 115% of minimum required). Safe harbor needs 10 business days' notice + officer certification.
- IL: § 27 earned-surplus cap (excl. unrealized appreciation) on top of § 131.20a; § 13 minimum-surplus floor not modelled.
- LA: R.S. 22:86 modelled as LA_CAP.
- MD: earned-surplus rule applies only to non-life extraordinary dividends → no cap; 3-yr NII carryforward.
- MI, ND, NJ: earned surplus excludes unrealized gains. NM: excludes 25% of unrealized appreciation; life/HMO carryforward too.
- ID, IA, MA, MN, TN (+ DE, GA, KS, NC, OH, PA, VA): earned surplus includes unrealized gains → UF.
- MO: earned surplus undefined → UF.
- MS: follows § 83-6-21(7) (2025; 30 days; non-life carryforward only) over § 83-6-25 (2001; 45 days). "Actual net surplus" undefined → UF_XUG.
- NY P&C: lesser of 10% or adjusted NII (§ 4105). NY Life: path choice (§ 4207 (a)(2) or (a)(3)), can't combine.
- OK: § 1635 says both 2 and 15 business days for reporting (inconsistent); no capacity effect.
- OR: "combined capital and surplus" = surplus as regards policyholders.
- SC: greater-of for dividends from earned surplus (excl. unrealized appreciation) → GREATER + UF_XUG.
- TX: "surplus profits" → UF. UT: see RBC code. VT life: see VT_LIFE. WI: see WI3.
- AZ, CA, CT, IL, IN, KY, MA, OH, PA, TX: plain net income (realized gains NOT excluded).
- NC: secondary source (official site blocks automated access) – verify.

## Research method (for updates)
Read official legislature sites in full (a real browser for JavaScript sites). LexisNexis public-access
portals for AR, CO, GA, MS, TN (`lexisnexis.com/hottopics/<state>code/`). NM: NMOneSource (iframe).
OK: OSCN. WY: Title 26 PDF. NJ: official session law if the statutes database is down. PA: unconsolidated
Insurance Company Law of 1921 (Act 284 §§ 1405, 337.8) on palegis.us. For each state search for
"extraordinary dividend", "earned surplus", "unassigned", "net surplus", "realized net profits".
Record the citation link and the source-of-funds citation link, currency, confidence and verification date in survey.csv.

## Known limitations
NC secondary source; title/other insurers not modelled; calendar-year approximations; minimum-surplus
floors not modelled (IL, ND, SC, HI); MS and OK conflicting texts; judgment calls on undefined terms
(MO, MS, TX, SD base). Not legal advice.
