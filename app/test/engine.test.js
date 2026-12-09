// Run: node test/engine.test.js
const assert = require('assert');
const E = require('../js/engine.js');
const rules = require('../rules/rules.json');
const M = 1e6;
// Same example insurer as the workbook's Calculator sheet.
const base = () => ({
  inputs: { surplus: 100*M, capital: 5*M, uf: 60*M, ug: 8*M, ug_change: 2*M, avr_eq: 0, tac: 100*M, acl: 15*M,
            paid_12m: 0, paid_cy: 0, fl_np_rg: 12*M, fl_surplus_realized: 50*M, fl_min_surplus: 20*M, ut_min_capital: 10*M },
  history: { ni: [12*M,10*M,8*M,9*M], rcg: [2*M,1*M,0.5*M,1*M], ngfo: [11*M,9*M,8*M,7*M], nii: [6*M,5.5*M,5*M,5*M], div: [4*M,3*M,3*M,2*M] }
});
const cap = (code, type, id, ctx) => {
  const p = E.pathwaysFor(rules, code, type).find(x => x.id === id);
  const r = E.run(p, ctx || base()); assert.ok(r.ok, JSON.stringify(r.errors)); return r.capacity;
};
let n = 0; const t = (name, fn) => { fn(); n++; console.log('ok', name); };

t('every pathway validates', () => {
  for (const [code, j] of Object.entries(rules.jurisdictions)) for (const [type, v] of Object.entries(j.types))
    for (const p of v.pathways) assert.deepStrictEqual(E.validate(p), [], code + ' ' + type + ' ' + p.id);
});
t('one default pathway per state and type', () => {
  for (const j of Object.values(rules.jurisdictions)) for (const v of Object.values(j.types))
    assert.strictEqual(v.pathways.filter(p => p.default).length, 1);
});
// Matches the workbook (P&C FL $12M via safe harbor, NY P&C $10M, NY life $11M greater-of path)
t('NY P&C § 4105 = 10M', () => assert.strictEqual(cap('NY','pc','ny-pc-4105'), 10*M));
t('NY life (a)(2) greater-of = 11M', () => assert.strictEqual(cap('NY','life','ny-life-a2'), 11*M));
t('NY life (a)(3) lesser-of = 10M', () => assert.strictEqual(cap('NY','life','ny-life-a3'), 10*M));
t('FL P&C (2) tests (a)-(c) = 10M', () => assert.strictEqual(cap('FL','pc','fl-2-pc'), 10*M));
t('FL P&C (3) safe harbor = 12M (workbook picks this)', () => assert.strictEqual(cap('FL','pc','fl-3'), 12*M));
t('FL life (2) = 10M', () => assert.strictEqual(cap('FL','life','fl-2-life'), 10*M));
t('NY life (a)(2) is zero after a negative-NGFO year', () => {
  const c = base(); c.history.ngfo[0] = -1*M; assert.strictEqual(cap('NY','life','ny-life-a2',c), 0);
});
t('NY life deducts calendar-year dividends, NY P&C deducts 12-month dividends', () => {
  const c = base(); c.inputs.paid_cy = 4*M; c.inputs.paid_12m = 3*M;
  assert.strictEqual(cap('NY','life','ny-life-a2',c), 7*M);
  assert.strictEqual(cap('NY','pc','ny-pc-4105',c), 7*M);
});
t('FL safe harbor limited by 115% floor', () => {
  const c = base(); c.inputs.fl_min_surplus = 80*M;       // 100 − 92 = 8
  assert.strictEqual(cap('FL','pc','fl-3',c), 8*M);
});
t('capacity never negative', () => {
  const c = base(); c.inputs.paid_12m = 50*M; assert.strictEqual(cap('NY','pc','ny-pc-4105',c), 0);
});
t('validation catches bad custom pathways', () => {
  const bad = { steps: [{ id: 'a', expr: { op: 'max', args: [{ in: 'surplus' }, { in: 'foo' }] } },
                        { id: 'b', expr: { ref: 'zzz' } }, { id: 'c', expr: { in: 'ni' } }], result: 'q' };
  const errs = E.validate(bad);
  assert.ok(errs.some(e => /unknown input "foo"/.test(e)));
  assert.ok(errs.some(e => /"zzz"/.test(e)));
  assert.ok(errs.some(e => /needs a year/.test(e)));
  assert.ok(errs.some(e => /result step "q"/.test(e)));
});
t('custom pathway runs', () => {
  const p = { lookback: '12m', result: 'lim', steps: [
    { id: 'g', expr: { op: 'max', args: [{ op: '*', args: [0.1, { in: 'surplus' }] }, { op: '-', args: [{ in: 'ni', y: 1 }, { in: 'rcg', y: 1 }] }] } },
    { id: 'lim', expr: { op: 'pos', args: [{ op: 'min', args: [{ ref: 'g' }, { op: '*', args: [0.8, { op: '-', args: [{ in: 'uf' }, { in: 'ug' }] }] }] }] } }] };
  const r = E.run(p, base()); assert.ok(r.ok); assert.strictEqual(r.capacity, 10*M);
  assert.match(r.steps[1].formula, /lesser of/);
});
t('FL deducts calendar-year dividends, not 12-month', () => {
  const c = base(); c.inputs.paid_cy = 2*M; c.inputs.paid_12m = 6*M;
  assert.strictEqual(cap('FL','pc','fl-2-pc',c), 8*M);
  assert.strictEqual(cap('FL','pc','fl-3',c), 10*M);
});
t('FL safe harbor (3)(a)1 = 10% of realized-profit surplus (weak year)', () => {
  const c = base(); c.inputs.fl_np_rg = 3*M;   // 10% x 50M = 5M beats 3M
  assert.strictEqual(cap('FL','pc','fl-3',c), 5*M);
});
const big = () => { const c = base(); c.inputs.surplus = 200*M; return c; };   // 10% of surplus = 20M
t('VT life: lesser-of 11M vs unassigned-surplus greater-of 20M', () => {
  assert.strictEqual(cap('VT','life','vt-life-lesser',big()), 11*M);
  assert.strictEqual(cap('VT','life','vt-life-unassigned',big()), 20*M);
});
t('VT P&C lesser of 20M and NI less RCG + carryforward 19.5M', () => assert.strictEqual(cap('VT','pc','vt-pc',big()), 19.5*M));
t('VT P&C count-once adds back the overlapping year −1 dividend', () => {
  const c = big(); c.inputs.surplus = 400*M; c.inputs.paid_12m = 4*M; c.inputs.div1_in_12m = 4*M;   // year −1 dividend 4M, all inside the window
  c.history = JSON.parse(JSON.stringify(c.history));
  const lit = cap('VT','pc','vt-pc',c), once = cap('VT','pc','vt-pc-once',c);
  assert.strictEqual(once - lit, 4*M);
  c.inputs.div1_in_12m = 9*M; assert.strictEqual(cap('VT','pc','vt-pc-once',c), once);   // overlap capped at year −1 dividends
  c.inputs.div1_in_12m = 0; assert.strictEqual(cap('VT','pc','vt-pc-once',c), lit);
});
t('VT life stacking: ordinary 11M + unassigned 20M, less 5M paid either way = 26M', () => {
  const c = big(); c.inputs.paid_12m = 5*M;
  assert.strictEqual(cap('VT','life','vt-life-stacking',c), 26*M);
  c.inputs.vt_unassigned_12m = 5*M; assert.strictEqual(cap('VT','life','vt-life-stacking',c), 26*M);
  c.inputs.uf = 8*M; assert.strictEqual(cap('VT','life','vt-life-stacking',c), 11*M + 3*M);   // unassigned part capped at UF
});
t('WI P&C uses the 3-year measure (20.5M) -> 20M; life uses NI less RCG (10M)', () => {
  assert.strictEqual(cap('WI','pc','wi-pc',big()), 20*M);
  assert.strictEqual(cap('WI','life','wi-life',big()), 10*M);
});
t('UT P&C lesser-of 19.5M within RBC limits; RBC room binds when TAC is low', () => {
  assert.strictEqual(cap('UT','pc','ut-pc',big()), 19.5*M);
  const c = big(); c.inputs.tac = 40*M;               // TAC − 2×ACL = 10M; excess surplus 0 -> larger of 12M NI and 0 = 12M
  assert.strictEqual(cap('UT','pc','ut-pc',c), 10*M);
  assert.strictEqual(cap('UT','pc','ut-pc',base()), 10*M);   // workbook example limit
});
t('MS life: § 83-6-21(7) 11M vs § 83-6-25 with carryforward 20M; P&C the same on both', () => {
  assert.strictEqual(cap('MS','life','ms-21-life',big()), 11*M);
  assert.strictEqual(cap('MS','life','ms-25-life',big()), 20*M);
  assert.strictEqual(cap('MS','pc','ms-21-pc',big()), cap('MS','pc','ms-25-pc',big()));
});
// ---- all jurisdictions
const FIX = require('./workbook_fixture.json');
t('every jurisdiction and type has exactly one default pathway, and all pathways validate', () => {
  assert.strictEqual(Object.keys(rules.jurisdictions).length, 51);
  for (const [code, j] of Object.entries(rules.jurisdictions)) for (const t of ['pc','life']) {
    const ps = j.types[t].pathways;
    assert.strictEqual(ps.filter(p => p.default).length, 1, code + ' ' + t);
    ps.forEach(p => assert.strictEqual(E.validate(p).length, 0, p.id));
  }
});
t('default pathways match the workbook batch sheets in 4 scenarios (408 cases)', () => {
  let n = 0;
  for (const [code, j] of Object.entries(rules.jurisdictions)) for (const t of ['pc','life']) FIX.scenarios.forEach((s, si) => {
    const ctx = { inputs: Object.assign({}, s.in, { paid_12m: s.in.paid, paid_cy: s.in.paid }), history: s.h };
    let ps = j.types[t].pathways.filter(p => p.default);
    if (code === 'FL' || (code === 'VT' && t === 'life')) ps = j.types[t].pathways.filter(p => !/stacking|once/.test(p.id));
    const got = Math.max(...ps.map(p => E.run(p, ctx).capacity));
    assert.ok(Math.abs(got - FIX.workbook[`${code}|${t}|${si}`]) < 1, `${code} ${t} ${s.name}: ${got} vs ${FIX.workbook[`${code}|${t}|${si}`]}`); n++;
  });
  assert.strictEqual(n, 408);
});
t('count-once pathways equal the literal reading with no overlap and add back the overlap otherwise', () => {
  let n = 0;
  for (const [code, j] of Object.entries(rules.jurisdictions)) for (const t of ['pc','life']) for (const p of j.types[t].pathways.filter(p => /-once$/.test(p.id))) {
    const lit = j.types[t].pathways.find(q => q.id === p.id.replace(/-once$/, ''));
    const c = base(); c.inputs.surplus = /greater of/.test(p.label) ? 10*M : 1000*M; c.inputs.uf = 500*M; c.inputs.ug = 0; c.inputs.paid_12m = 4*M; c.inputs.la_code_min = 0;
    assert.strictEqual(E.run(p, c).capacity, E.run(lit, c).capacity, p.id + ' no overlap');
    c.inputs.div1_in_12m = 4*M;
    assert.strictEqual(E.run(p, c).capacity - E.run(lit, c).capacity, 4*M, p.id + ' overlap'); n++;
  }
  assert.ok(n >= 25, 'count-once pathways: ' + n);
});
t('LA cap applies only when surplus is under 2x the Code minimum; ME P&C cap ignores the AVR', () => {
  const c = base(); c.inputs.la_min_surplus = 5*M; c.inputs.capital = 80*M; c.inputs.la_code_min = 100*M;   // cap = 100 - 92 - 5 = 3M
  assert.strictEqual(cap('LA','pc','la-pc',c), 3*M);
  c.inputs.la_code_min = 10*M; assert.strictEqual(cap('LA','pc','la-pc',c), 10*M);
  const m = base(); m.inputs.avr_eq = 50*M;
  assert.strictEqual(cap('ME','pc','me-pc',m), cap('ME','pc','me-pc',base()));
  assert.ok(cap('ME','life','me-life',m) < cap('ME','life','me-life',base()));
});

console.log(n + ' tests passed');
