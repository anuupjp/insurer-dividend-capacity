# Changelog

## 1.2.1 – December 2026

- Map: the square tile grid is replaced by a geographic map of the states (Albers USA projection, Census
  boundaries via us-atlas), with Alaska and Hawaii as insets. Vermont, New Hampshire, Massachusetts, Rhode
  Island, Connecticut, New Jersey, Delaware, Maryland and DC are also shown as labelled boxes to the right,
  joined to the state by a leader line.
- Map: the "No restriction" source-of-funds group had no colour and showed as black; it now has its own.

## 1.2.0 – December 2026

- New: Dividend Capacity Calculator (`app/`, served from `docs/calculator/`). Covers all 50 states and DC,
  with a work paper showing each step and its citation. Where a statute allows more than one reading, the
  user picks the pathway: New York life (a)(2)/(a)(3), Florida tests (a)–(c) or safe harbor, Vermont life
  (lesser-of, unassigned-surplus, stacking), Mississippi § 83-6-21(7) or § 83-6-25, and a "count once"
  alternative in every carryforward state. Default pathways match the workbook in 408 test cases.
  Custom pathways described in plain English are available only in the Claude-hosted version.
- New York life and Florida: dividends already paid are aggregated by calendar year.
- Florida safe harbor: 10% of surplus derived from realized net operating profits and realized gains.

## 1.1.0 – December 2026

- Source-of-funds citations now link to the statute on the official legislature site (50 of 52 rows).
  Arkansas, Colorado, Georgia, Mississippi and Tennessee link to the state's Lexis public-access page,
  because those codes have no stable section-level links. North Carolina has no link (official site
  blocks automated access).
- Map: the source-of-funds citation in each state's card is now a link.
- Verification checklist: Maryland note added (§ 7-706 checked 7 December 2026); Louisiana note moved to
  its own row; references to the earlier survey removed.

## 1.0.0 – December 2026

First public release.

- 50-state + DC survey of ordinary/extraordinary dividend rules and source-of-funds restrictions,
  verified against official legislature sites on 5–6 December 2026 (North Carolina: secondary source).
- Rule codes for every jurisdiction (`data/parameters.csv`).
- Excel template: single-company Calculator, P&C batch (3,000 rows) and Life batch (1,500 rows), with the
  final result in column AZ.
- Special handling: Alaska NII base with net-income carryforward; Florida tests (a)–(c) plus safe harbor;
  Louisiana capital cushion; Maryland 3-year NII carryforward; New York P&C adjusted NII and life path
  choice; Oregon capital-and-surplus base; South Dakota realized-gain inclusion; Utah RBC and
  excess-surplus limits; Vermont life exception; Wisconsin 3-year alternative.
- Build script, automated test, and interactive state map.
