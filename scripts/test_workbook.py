#!/usr/bin/env python3
"""Build the workbook with its example insurers, recalculate it with LibreOffice,
and check every formula evaluates and the example capacities match the expected values.

Usage: python test_workbook.py [--keep]
Needs LibreOffice (soffice) on PATH. Exits 1 on any failure.
"""
import os, subprocess, sys, tempfile, shutil
from openpyxl import load_workbook
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_workbook import build

EXPECTED = {  # (tab, row): (state code, final capacity in column AZ)
    ('P&C batch', 11): ('FL', 12_000_000),   # safe harbor beats tests (a)-(c)
    ('P&C batch', 12): ('NY', 10_000_000),   # lesser of 10% surplus / adjusted NII
    ('P&C batch', 13): ('UT', 7_000_000),    # 10M limit less 3M already paid
    ('Life batch', 11): ('NY', 11_000_000),  # greater-of path
    ('Life batch', 12): ('IA', 11_000_000),
    ('Life batch', 13): ('VT', 11_000_000),
}
CODE_COL = {'P&C batch': 'AG', 'Life batch': 'AF'}
ERRORS = ('#N/A', '#VALUE!', '#NAME?', '#REF!', '#DIV/0!', '#NUM!', 'Err:')


def main():
    tmp = tempfile.mkdtemp()
    src = os.path.join(tmp, 'test.xlsx')
    build(src, 200, 200, examples=True)          # small row counts keep the test fast
    soffice = shutil.which('soffice') or shutil.which('libreoffice')
    if not soffice:
        sys.exit('LibreOffice (soffice) not found - install it to run the test')
    outdir = os.path.join(tmp, 'calc')
    subprocess.run([soffice, '--headless', '--calc', '--convert-to', 'xlsx', '--outdir', outdir, src],
                   check=True, capture_output=True, timeout=300)
    wb = load_workbook(os.path.join(outdir, 'test.xlsx'), data_only=True)
    fails = []
    for ws in wb:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith(ERRORS):
                    fails.append(f'{ws.title}!{c.coordinate} = {c.value}')
    for (tab, r), (code, cap) in EXPECTED.items():
        ws = wb[tab]
        got_code, got = ws[f'{CODE_COL[tab]}{r}'].value, ws[f'AZ{r}'].value
        status = 'OK' if (got_code == code and got == cap) else 'FAIL'
        print(f'{status}  {tab} row {r}: {got_code} capacity {got} (expected {code} {cap})')
        if status == 'FAIL': fails.append(f'{tab} row {r}')
    if '--keep' not in sys.argv: shutil.rmtree(tmp, ignore_errors=True)
    if fails:
        print('FAILURES:', *fails[:50], sep='\n  '); sys.exit(1)
    print('All checks passed.')


if __name__ == '__main__':
    main()
