/* Dividend Capacity Calculator – calculation engine.
 * Pure functions, no dependencies. Works in the browser (window.DCEngine) and in Node (module.exports).
 *
 * A pathway is a list of named steps. Each step's value is an expression:
 *   number                      a constant, e.g. 0.1
 *   {"in": "surplus"}           a balance-sheet input (prior Dec 31)
 *   {"in": "ni", "y": 2}        a history input for year −y (1 = prior year)
 *   {"ref": "stepId"}           an earlier step of the same pathway
 *   {"op": "+"|"-"|"*"|"max"|"min", "args": [...]}
 *   {"op": "pos", "args": [x]}  max(0, x)
 *   {"op": "if", "args": [cond, then, else]}, cond = {"op": "<"|"<="|">"|">="|"==", "args": [a, b]}
 * The pathway's "result" step is the ordinary limit before dividends already paid.
 * Capacity = max(0, limit − dividends already paid in the pathway's look-back period).
 */
(function (root) {
  'use strict';

  var INPUTS = {
    surplus:      { label: 'Surplus as regards policyholders, prior Dec 31', group: 'Balance sheet' },
    capital:      { label: 'Capital (common + preferred stock)', group: 'Balance sheet' },
    uf:           { label: 'Unassigned funds (surplus), prior Dec 31', group: 'Balance sheet' },
    ug:           { label: 'Net unrealized capital gains in unassigned funds', group: 'Balance sheet' },
    ug_change:    { label: 'Change in net unrealized capital gains during prior year', group: 'Balance sheet' },
    avr_eq:       { label: 'Asset valuation reserve – equity component', group: 'Balance sheet' },
    tac:          { label: 'Total adjusted capital', group: 'Balance sheet' },
    acl:          { label: 'Authorized control level RBC', group: 'Balance sheet' },
    paid_12m:     { label: 'Dividends paid in the preceding 12 months', group: 'Dividends already paid' },
    paid_cy:      { label: 'Dividends paid so far this calendar year', group: 'Dividends already paid' },
    fl_np_rg:     { label: 'Prior-year net operating profit + net realized capital gains', group: 'Florida' },
    fl_surplus_realized: { label: 'Surplus derived from realized net operating profits and realized capital gains', group: 'Florida' },
    fl_min_surplus: { label: 'Minimum required statutory surplus', group: 'Florida' },
    ut_min_capital: { label: 'Minimum capital or permanent surplus required', group: 'Utah' },
    div1_in_12m: { label: 'Of the 12-month dividends, the amount paid in the preceding calendar year', group: 'Count-once pathways' },
    la_min_surplus: { label: 'Initial minimum surplus required', group: 'Louisiana' },
    la_code_min: { label: 'Minimum paid-in capital and surplus required by the Code', group: 'Louisiana' },
    vt_unassigned_12m: { label: 'Of the 12-month dividends, the amount paid only from unassigned surplus under § 3685(c)(3)', group: 'Vermont' }
  };
  var HISTORY = {
    ni:   'Net income',
    rcg:  'Net realized capital gains (after tax)',
    ngfo: 'Net gain from operations (life)',
    nii:  'Net investment income',
    div:  'Dividends paid to stockholders in the year'
  };
  var MAX_YEARS = 4;
  var LOOKBACK = {
    '12m': { input: 'paid_12m', label: 'dividends paid in the preceding 12 months' },
    'calendar_year': { input: 'paid_cy', label: 'dividends paid so far this calendar year' },
    'none': { input: null, label: 'no deduction' }
  };
  var CMP = { '<': 1, '<=': 1, '>': 1, '>=': 1, '==': 1 };
  var OPS = { '+': 1, '-': 1, '*': 1, max: 1, min: 1, pos: 1, 'if': 1 };

  // ---------- validation (used for custom pathways) ----------
  function validate(pathway) {
    var errors = [], seen = {};
    if (!pathway || !Array.isArray(pathway.steps) || !pathway.steps.length) return ['The pathway has no steps.'];
    pathway.steps.forEach(function (s, i) {
      if (!s.id || !/^[a-z][a-z0-9_]*$/.test(s.id)) errors.push('Step ' + (i + 1) + ' needs an id of lower-case letters, digits or _.');
      if (seen[s.id]) errors.push('Step id "' + s.id + '" is used twice.');
      check(s.expr, 'step "' + s.id + '"', false);
      seen[s.id] = true;
    });
    if (!seen[pathway.result]) errors.push('The result step "' + pathway.result + '" is not one of the steps.');
    if (pathway.lookback && !LOOKBACK[pathway.lookback]) errors.push('Unknown look-back period "' + pathway.lookback + '".');
    return errors;

    function check(e, where, isCond) {
      if (typeof e === 'number') { if (!isFinite(e)) errors.push(where + ': not a finite number.'); return; }
      if (!e || typeof e !== 'object') { errors.push(where + ': empty or invalid expression.'); return; }
      if ('in' in e) {
        if (INPUTS[e['in']]) { if (e.y !== undefined) errors.push(where + ': ' + e['in'] + ' is not a yearly amount.'); return; }
        if (HISTORY[e['in']]) {
          if (!(e.y >= 1 && e.y <= MAX_YEARS && e.y % 1 === 0)) errors.push(where + ': ' + e['in'] + ' needs a year from 1 to ' + MAX_YEARS + '.');
          return;
        }
        errors.push(where + ': unknown input "' + e['in'] + '".'); return;
      }
      if ('ref' in e) { if (!seen[e.ref]) errors.push(where + ': refers to "' + e.ref + '", which is not an earlier step.'); return; }
      if (isCond) {
        if (!CMP[e.op] || !Array.isArray(e.args) || e.args.length !== 2) { errors.push(where + ': a condition must compare two values.'); return; }
        e.args.forEach(function (a) { check(a, where, false); }); return;
      }
      if (!OPS[e.op]) { errors.push(where + ': unknown operation "' + e.op + '".'); return; }
      if (!Array.isArray(e.args) || !e.args.length) { errors.push(where + ': "' + e.op + '" has no arguments.'); return; }
      if (e.op === 'pos' && e.args.length !== 1) errors.push(where + ': "pos" takes one argument.');
      if (e.op === 'if') {
        if (e.args.length !== 3) { errors.push(where + ': "if" takes a condition, a then-value and an else-value.'); return; }
        check(e.args[0], where, true); check(e.args[1], where, false); check(e.args[2], where, false); return;
      }
      if ((e.op === '-') && e.args.length < 2) errors.push(where + ': "-" needs at least two arguments.');
      e.args.forEach(function (a) { check(a, where, false); });
    }
  }

  // ---------- evaluation ----------
  function num(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function evalExpr(e, ctx, vals) {
    if (typeof e === 'number') return e;
    if ('in' in e) return e.y ? num((ctx.history[e['in']] || [])[e.y - 1]) : num(ctx.inputs[e['in']]);
    if ('ref' in e) return vals[e.ref];
    var a = e.args.map(function (x) { return evalExpr(x, ctx, vals); });
    switch (e.op) {
      case '+': return a.reduce(function (s, x) { return s + x; }, 0);
      case '-': return a.slice(1).reduce(function (s, x) { return s - x; }, a[0]);
      case '*': return a.reduce(function (s, x) { return s * x; }, 1);
      case 'max': return Math.max.apply(null, a);
      case 'min': return Math.min.apply(null, a);
      case 'pos': return Math.max(0, a[0]);
      case 'if': return a[0] ? a[1] : a[2];
      case '<': return a[0] < a[1]; case '<=': return a[0] <= a[1];
      case '>': return a[0] > a[1]; case '>=': return a[0] >= a[1]; case '==': return a[0] === a[1];
    }
    throw new Error('Unknown operation ' + e.op);
  }

  function run(pathway, ctx) {
    var errs = validate(pathway);
    if (errs.length) return { ok: false, errors: errs };
    var vals = {}, steps = pathway.steps.map(function (s) {
      vals[s.id] = evalExpr(s.expr, ctx, vals);
      return { id: s.id, label: s.label || s.id, value: vals[s.id], formula: describe(s.expr, pathway), cite: s.cite || null };
    });
    var limit = vals[pathway.result];
    var lb = LOOKBACK[pathway.lookback || '12m'];
    var paid = lb.input ? num(ctx.inputs[lb.input]) : 0;
    return {
      ok: true, steps: steps, limit: limit, paid: paid, lookback: pathway.lookback || '12m', lookbackLabel: lb.label,
      capacity: Math.max(0, limit - paid)
    };
  }

  // ---------- plain-English rendering of an expression ----------
  var SHORT = { surplus: 'surplus', capital: 'capital', uf: 'unassigned funds', ug: 'unrealized gains', ug_change: 'change in unrealized gains',
    avr_eq: 'equity AVR', tac: 'TAC', acl: 'ACL RBC', paid_12m: 'dividends paid (12 months)', paid_cy: 'dividends paid (calendar year)',
    fl_np_rg: 'prior-year net operating profit + realized gains', fl_surplus_realized: 'surplus from realized profits and gains',
    fl_min_surplus: 'minimum required surplus', ut_min_capital: 'Utah minimum capital', div1_in_12m: 'year −1 dividends in 12-month window', la_min_surplus: 'Louisiana initial minimum surplus', la_code_min: 'Louisiana Code minimum', vt_unassigned_12m: 'unassigned-surplus dividends in 12-month window', ni: 'net income', rcg: 'realized gains', ngfo: 'NGFO', nii: 'NII', div: 'dividends' };
  function describe(e, pathway) {
    var labels = {}; (pathway ? pathway.steps : []).forEach(function (s) { labels[s.id] = s.label || s.id; });
    return d(e);
    function d(x) {
      if (typeof x === 'number') return x < 1 && x > 0 ? (+(x * 100).toFixed(4)) + '%' : String(x);
      if ('in' in x) return (SHORT[x['in']] || x['in']) + (x.y ? ' (yr −' + x.y + ')' : '');
      if ('ref' in x) return '[' + (labels[x.ref] || x.ref) + ']';
      var a = x.args.map(d);
      switch (x.op) {
        case '+': return '(' + a.join(' + ') + ')';
        case '-': return '(' + a.join(' − ') + ')';
        case '*': return a.join(' × ');
        case 'max': return 'greater of (' + a.join(', ') + ')';
        case 'min': return 'lesser of (' + a.join(', ') + ')';
        case 'pos': return 'max(0, ' + a[0] + ')';
        case 'if': return 'if ' + a[0] + ' then ' + a[1] + ' else ' + a[2];
        default: return a[0] + ' ' + x.op.replace('<=', '≤').replace('>=', '≥') + ' ' + a[1];
      }
    }
  }

  // ---------- helpers for rules files ----------
  function pathwaysFor(rules, code, type) {
    var j = rules.jurisdictions[code]; if (!j) return [];
    var t = j.types[type]; return t ? t.pathways : [];
  }
  function runAll(rules, code, type, ctx) {
    return pathwaysFor(rules, code, type).map(function (p) { return { pathway: p, result: run(p, ctx) }; });
  }

  var api = { INPUTS: INPUTS, HISTORY: HISTORY, MAX_YEARS: MAX_YEARS, LOOKBACK: LOOKBACK, validate: validate, run: run, describe: describe, pathwaysFor: pathwaysFor, runAll: runAll };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.DCEngine = api;
})(typeof window !== 'undefined' ? window : this);
