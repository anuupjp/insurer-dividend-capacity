#!/usr/bin/env python3
"""Build the Insurer Dividend Capacity workbook (.xlsx) from the skill's data files.

Usage:
  python build_workbook.py --out "Insurer Dividend Capacity Workbook.xlsx" \
      [--pc-rows 3000] [--life-rows 1500] [--examples]

Data sources (in ../data):
  workbook_spec.json  every tab's cells, formulas, formats, widths, freeze panes, dropdowns
  parameters.csv      the Parameters tab (rule codes) - edit this to change a state's rules
  survey.csv          the Survey tab (statute research) - "text <url>" becomes a hyperlink

The batch tabs are stored as rows 1-13 (headers + row-11 formulas + 3 example rows);
the script fills the row-11 formulas down to the requested number of insurer rows.
"""
import argparse, csv, json, os, re
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formula.translate import Translator
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter, column_index_from_string, coordinate_to_tuple

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
FIRST = 11                      # first insurer row on the batch tabs
BATCH = {'P&C batch': {'code_col': 'AG', 'last_input': 'AF'},
         'Life batch': {'code_col': 'AF', 'last_input': 'AE'}}
LINK = re.compile(r'^(.*) <(https?://[^>]+)>$', re.S)


def style(cell, sp):
    if 'nf' in sp: cell.number_format = sp['nf']
    cell.font = Font(name='Arial', size=sp.get('sz', 10), bold=bool(sp.get('b')),
                     italic=bool(sp.get('i')), color='0563C1' if 'link' in sp else None,
                     underline='single' if 'link' in sp else None)
    if 'fill' in sp: cell.fill = PatternFill('solid', fgColor=sp['fill'])
    if sp.get('wrap'): cell.alignment = Alignment(wrap_text=True, vertical='top')


def coerce(v):
    """CSV text back to numbers where it is one."""
    if v == '': return None
    try:
        f = float(v)
        return int(f) if f.is_integer() and '.' not in v else f
    except ValueError:
        return v


def load_csv_sheet(spec, name, fn, pct_cols=()):
    """Replace a sheet's cell values with the CSV, keeping the stored formats."""
    cells = spec[name]['cells']
    with open(os.path.join(DATA, fn), newline='', encoding='utf-8') as f:
        for r, row in enumerate(csv.reader(f), start=1):
            for c, raw in enumerate(row, start=1):
                coord = f'{get_column_letter(c)}{r}'
                sp = dict(cells.get(coord, {}))
                sp.pop('link', None)
                m = LINK.match(raw)
                if m:
                    sp['v'], sp['link'] = m.group(1), m.group(2)
                else:
                    sp['v'] = coerce(raw)
                if r > 1 and c in pct_cols and isinstance(sp['v'], (int, float)):
                    sp['nf'] = '0%'
                if sp['v'] is None and len(sp) == 1:
                    cells.pop(coord, None)
                else:
                    cells[coord] = sp


def build(out, pc_rows, life_rows, examples):
    spec = json.load(open(os.path.join(DATA, 'workbook_spec.json'), encoding='utf-8'))
    load_csv_sheet(spec, 'Parameters', 'parameters.csv', pct_cols=(5,))
    load_csv_sheet(spec, 'Survey', 'survey.csv', pct_cols=(3,))
    last_row = {'P&C batch': FIRST + pc_rows - 1, 'Life batch': FIRST + life_rows - 1}

    wb = Workbook(); wb.remove(wb.active)
    for name, sh in spec.items():
        ws = wb.create_sheet(name)
        for coord, sp in sh['cells'].items():
            cell = ws[coord]
            cell.value = sp['v']
            if 'link' in sp: cell.hyperlink = sp['link']
            style(cell, sp)
        for col, w in sh['widths'].items(): ws.column_dimensions[col].width = w
        if sh['freeze']: ws.freeze_panes = sh['freeze']
        for m in sh['merges']: ws.merge_cells(m)

        if name in BATCH:
            last = last_row[name]; cfg = BATCH[name]
            in_last = column_index_from_string(cfg['last_input'])
            row11 = {c: sh['cells'].get(f'{get_column_letter(c)}{FIRST}', {})
                     for c in range(1, 54)}
            if not examples:                         # clear the 3 example insurers
                for r in range(FIRST, FIRST + 3):
                    for c in range(1, in_last + 1):
                        ws.cell(r, c).value = None
            for r in range(FIRST + 1, last + 1):
                for c, sp in row11.items():
                    v = sp.get('v')
                    cell = ws.cell(r, c)
                    if c > in_last and isinstance(v, str) and v.startswith('='):
                        cell.value = Translator(v, origin=f'{get_column_letter(c)}{FIRST}') \
                            .translate_formula(f'{get_column_letter(c)}{r}')
                    elif r > FIRST + 2 or c > in_last:
                        cell.value = cell.value if r <= FIRST + 2 else None
                    style(cell, {k: x for k, x in sp.items() if k != 'v'})
            ws['B3'] = f'=COUNTA(A{FIRST}:A{last})'
            ws['D3'] = f'=SUM(AZ{FIRST}:AZ{last})'
            ws['F3'] = f'=COUNTIF({cfg["code_col"]}{FIRST}:{cfg["code_col"]}{last},"Unknown")'

        for dv in sh['dv']:
            sq = dv['sqref']
            if name == 'Life batch':
                sq = re.sub(r'(\D+)(\d+):(\D+)\d+', lambda m: f'{m.group(1)}{m.group(2)}:{m.group(3)}{last_row[name]}', sq)
            v = DataValidation(type='list', formula1=dv['formula1'], allow_blank=True)
            v.add(sq); ws.add_data_validation(v)

    wb.save(out)
    print(f'Saved {out}: P&C rows {FIRST}-{last_row["P&C batch"]}, Life rows {FIRST}-{last_row["Life batch"]}, examples={examples}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='Insurer Dividend Capacity Workbook.xlsx')
    ap.add_argument('--pc-rows', type=int, default=3000)
    ap.add_argument('--life-rows', type=int, default=1500)
    ap.add_argument('--examples', action='store_true', help='keep the 3 example insurers per tab')
    a = ap.parse_args()
    build(a.out, a.pc_rows, a.life_rows, a.examples)
