"""Builds rules/rules.json – the pathway rules the calculator runs. Edit here, then run: python3 rules/build_rules.py"""
import json, os, csv, re
I=lambda k,y=None: ({'in':k,'y':y} if y else {'in':k})
R=lambda k: {'ref':k}
def op(o,*a): return {'op':o,'args':list(a)}
add=lambda *a: op('+',*a); sub=lambda *a: op('-',*a); mul=lambda *a: op('*',*a)
mx=lambda *a: op('max',*a); mn=lambda *a: op('min',*a); pos=lambda a: op('pos',a)
def iff(c,t,e): return op('if',c,t,e)
def step(id,label,expr,cite=None):
    s={'id':id,'label':label,'expr':expr}
    if cite: s['cite']=cite
    return s

NY_4105='https://www.nysenate.gov/legislation/laws/ISC/4105'
NY_4207='https://www.nysenate.gov/legislation/laws/ISC/4207'
FL_371='https://www.leg.state.fl.us/statutes/index.cfm?App_mode=Display_Statute&Search_String=&URL=0600-0699/0628/Sections/0628.371.html'

ny_pc=[{
 'id':'ny-pc-4105','label':'§ 4105(a) – lesser of 10% of surplus or adjusted NII',
 'citation':'N.Y. Ins. Law § 4105(a)','url':NY_4105,'default':True,'lookback':'12m',
 'approval':'Prior approval (on application) above the limit','notice':'None stated in § 4105(a)',
 'steps':[
  step('surplus_test','10% of surplus',mul(0.1,I('surplus'))),
  step('carryforward','NII carryforward (36 to 12 months back)',pos(sub(add(I('nii',2),I('nii',3)),I('div',2),I('div',3))),'§ 4105(a)(2)'),
  step('adj_nii','Adjusted net investment income',add(I('nii',1),R('carryforward')),'§ 4105(a)(2)'),
  step('test','Lesser of the two',mn(R('surplus_test'),R('adj_nii'))),
  step('earned_surplus','Earned surplus (unassigned funds less unrealized appreciation)',sub(I('uf'),I('ug')),'§ 4105(a)(1)'),
  step('limit','Ordinary limit',pos(mn(R('test'),R('earned_surplus'))))],
 'result':'limit',
 'notes':['Calendar years stand in for the rolling periods (12 months, and 36 to 12 months) the statute uses.']}]

ny_life=[{
 'id':'ny-life-a2','label':'§ 4207(a)(2) – greater-of path (with notice)',
 'citation':'N.Y. Ins. Law § 4207(a)(2)','url':NY_4207,'default':True,'lookback':'calendar_year','exclusive_with':['ny-life-a3'],
 'approval':'Superintendent approval needed above the limit, and for any dividend in the year after a negative-NGFO year',
 'notice':'Report within 5 business days after declaration and at least 10 days before payment (§ 4207(a)(6))',
 'steps':[
  step('surplus_test','10% of surplus',mul(0.1,I('surplus'))),
  step('ngfo_capped','NGFO, not more than 30% of surplus',mn(I('ngfo',1),mul(0.3,I('surplus'))),'§ 4207(a)(2)(B)'),
  step('greater','Greater of the two',mx(R('surplus_test'),R('ngfo_capped'))),
  step('earned_surplus','Earned surplus (unassigned funds less 85% of change in unrealized gains)',pos(sub(I('uf'),mul(0.85,I('ug_change')))),'§ 4207(a)(1)'),
  step('limit','Ordinary limit (zero after a negative-NGFO year)',iff(op('<',I('ngfo',1),0),0,pos(mn(R('greater'),R('earned_surplus')))),'§ 4207(a)(2)')],
 'result':'limit',
 'notes':['Earned surplus also deducts capital gains tax on the unrealized-gain change; not modelled.',
          'Paths (a)(2) and (a)(3) cannot both be used in the same calendar year (§ 4207(a)(4)).','Both paths limit dividends per calendar year, so dividends paid earlier this calendar year are deducted (§ 4207(a)(2)–(3); DFS Circular Letter No. 5 (2016)).']},
 {
 'id':'ny-life-a3','label':'§ 4207(a)(3) – lesser-of path (no notice)',
 'citation':'N.Y. Ins. Law § 4207(a)(3)','url':NY_4207,'lookback':'calendar_year','exclusive_with':['ny-life-a2'],
 'approval':'30 days\' advance notice; Superintendent may disapprove (§ 4207(a)(5)) above the limit','notice':'None for dividends within this limit',
 'steps':[
  step('surplus_test','10% of surplus',mul(0.1,I('surplus'))),
  step('limit','Ordinary limit – lesser of 10% of surplus or NGFO',pos(mn(R('surplus_test'),I('ngfo',1))),'§ 4207(a)(3)')],
 'result':'limit','notes':['No earned-surplus or 30% cap in this paragraph; paid from surplus (DFS Circular Letter No. 5 (2016)).','No ordinary dividend under this path in the year after a negative-NGFO year (DFS Circular Letter No. 5 (2016)); the formula gives zero in that case.']}]

def fl_2(life):
    inc_a = I('ngfo',1) if life else add(sub(I('ni',1),I('rcg',1)),pos(sub(add(sub(I('ni',2),I('rcg',2)),sub(I('ni',3),I('rcg',3))),I('div',1),I('div',2))))
    inc_c = add(I('ngfo',1),pos(sub(add(I('ngfo',2),I('ngfo',3)),I('div',1),I('div',2)))) if life else add(I('nii',1),pos(sub(add(I('nii',2),I('nii',3),I('nii',4)),I('div',1),I('div',2),I('div',3))))
    return {
 'id':'fl-2-'+('life' if life else 'pc'),'label':'§ 628.371(2) – larger of tests (a), (b) and (c)',
 'citation':'Fla. Stat. § 628.371(2)','url':FL_371,'default':True,'lookback':'calendar_year',
 'approval':'Prior written approval of the Office above the limit','notice':'None stated for dividends within the limit',
 'steps':[
  step('surplus_test','10% of surplus',mul(0.1,I('surplus'))),
  step('income_a','Test (a) income: '+('NGFO' if life else 'net income less realized gains + 2-yr carryforward'),inc_a,'§ 628.371(2)(a)'),
  step('test_a','Test (a): lesser of 10% of surplus and income',mn(R('surplus_test'),R('income_a')),'§ 628.371(2)(a)'),
  step('uf_adj','Unassigned funds less 25% of unrealized gains',pos(sub(I('uf'),mul(0.25,I('ug')))),'§ 628.371(2)(b)–(c)'),
  step('test_b','Test (b): 10% of surplus, limited to adjusted unassigned funds',mn(R('surplus_test'),R('uf_adj')),'§ 628.371(2)(b)'),
  step('income_c','Test (c) income: '+('NGFO + 2-yr carryforward' if life else 'NII + 3-yr carryforward'),inc_c,'§ 628.371(2)(c)'),
  step('test_c','Test (c): lesser of 10% of surplus and income, limited to adjusted unassigned funds',mn(R('surplus_test'),R('income_c'),R('uf_adj')),'§ 628.371(2)(c)'),
  step('limit','Ordinary limit – largest of tests (a)–(c)',pos(mx(R('test_a'),R('test_b'),R('test_c'))))],
 'result':'limit','notes':['§ 628.371 sets no period for adding up dividends; modelled per calendar year, so dividends paid earlier this calendar year are deducted (modelling decision, 8 Dec 2026).']}
fl_3={
 'id':'fl-3','label':'§ 628.371(3) – safe harbor (notice and officer certification)',
 'citation':'Fla. Stat. § 628.371(3)','url':FL_371,'lookback':'calendar_year',
 'approval':'No approval; the Office cannot disapprove a qualifying dividend',
 'notice':'File notice at least 10 business days before payment, with an officer\'s certification that surplus stays at least 115% of minimum required',
 'steps':[
  step('pct_realized','10% of the surplus derived from realized profits and gains',mul(0.1,I('fl_surplus_realized')),'§ 628.371(3)(a)1'),
  step('amount','Greater of that and prior-year net operating profit + realized gains',mx(R('pct_realized'),I('fl_np_rg')),'§ 628.371(3)(a)'),
  step('room_115','Surplus above 115% of minimum required surplus',sub(I('surplus'),mul(1.15,I('fl_min_surplus'))),'§ 628.371(3)(b)'),
  step('limit','Ordinary limit',pos(mn(R('amount'),R('room_115'))))],
 'result':'limit','notes':['(3)(a)1 is read as 10% of the surplus derived from realized net operating profits and realized capital gains (modelling decision, 8 Dec 2026; same wording as s. 641.365 for HMOs). That surplus is not a single annual-statement line: unassigned funds less unrealized gains is a practical stand-in.',
                          '§ 628.371 sets no period for adding up dividends; modelled per calendar year, so dividends paid earlier this calendar year are deducted (modelling decision, 8 Dec 2026).']}

VT_URL='https://legislature.vermont.gov/statutes/section/08/101/03685'
WI_URL='https://docs.legis.wisconsin.gov/statutes/statutes/600/03/19'
UT_URL='https://le.utah.gov/xcode/Title31A/Chapter5/31A-5-S418.html'
MS_URL='http://www.lexisnexis.com/hottopics/mscode/'
xr=lambda y: sub(I('ni',y),I('rcg',y))          # net income less realized gains, year −y
cf2_pc=pos(sub(add(xr(2),xr(3)),I('div',1),I('div',2)))      # NAIC 2-yr carryforward (non-life)
cf2_life=pos(sub(add(I('ngfo',2),I('ngfo',3)),I('div',1),I('div',2)))

vt_pc=[{'id':'vt-pc','label':'§ 3685(c)(2)–(3) – lesser of 10% of surplus or net income + 2-yr carryforward',
 'citation':'8 V.S.A. § 3685(c)','url':VT_URL,'default':True,'lookback':'12m',
 'approval':'30 days after notice, unless the Commissioner disapproves (§ 3685(c)(1))','notice':'None stated for ordinary dividends',
 'steps':[step('surplus_test','10% of surplus',mul(0.1,I('surplus')),'§ 3685(c)(2)(A)'),
  step('carryforward','Carryforward: net income less realized gains, years −2 and −3, less dividends paid in years −1 and −2',cf2_pc,'§ 3685(c)(3)'),
  step('income','Net income less realized gains + carryforward',add(xr(1),R('carryforward')),'§ 3685(c)(2)(B)'),
  step('limit','Ordinary limit – lesser of the two',pos(mn(R('surplus_test'),R('income'))))],'result':'limit','notes':['No earned-surplus rule for Vermont stock insurers.','Literal reading: a dividend paid in the preceding calendar year that is also within the 12-month window is deducted twice (from the carryforward and in the 12-month test). See the "count once" pathway.']},
 {'id':'vt-pc-once','label':'§ 3685(c)(2)–(3) – same test, dividends counted once (interpretation)',
 'citation':'8 V.S.A. § 3685(c)','url':VT_URL,'lookback':'12m',
 'approval':'30 days after notice, unless the Commissioner disapproves (§ 3685(c)(1))','notice':'None stated for ordinary dividends',
 'steps':[step('surplus_test','10% of surplus',mul(0.1,I('surplus')),'§ 3685(c)(2)(A)'),
  step('cf_div','Dividends deducted from the carryforward: years −1 and −2, less the year −1 dividends already in the 12-month test',add(pos(sub(I('div',1),I('div1_in_12m'))),I('div',2)),'interpretation'),
  step('carryforward','Carryforward: net income less realized gains, years −2 and −3, less those dividends',pos(sub(add(xr(2),xr(3)),R('cf_div'))),'§ 3685(c)(3)'),
  step('income','Net income less realized gains + carryforward',add(xr(1),R('carryforward')),'§ 3685(c)(2)(B)'),
  step('limit','Ordinary limit – lesser of the two',pos(mn(R('surplus_test'),R('income'))))],'result':'limit',
 'notes':['Interpretation, not stated in the statute: a dividend paid in the preceding calendar year that also falls in the 12-month window is deducted only in the 12-month test, not again from the carryforward (modelling decision, 8 Dec 2026). The statute text supports the default pathway; no Vermont guidance settles the point.']}]
vt_life=[{'id':'vt-life-lesser','label':'§ 3685(c)(2) – lesser of 10% of surplus or NGFO',
 'citation':'8 V.S.A. § 3685(c)(2)','url':VT_URL,'default':True,'lookback':'12m',
 'approval':'30 days after notice, unless the Commissioner disapproves (§ 3685(c)(1))','notice':'None stated',
 'steps':[step('surplus_test','10% of surplus',mul(0.1,I('surplus')),'§ 3685(c)(2)(A)'),
  step('limit','Ordinary limit – lesser of 10% of surplus or NGFO',pos(mn(R('surplus_test'),I('ngfo',1))),'§ 3685(c)(2)')],'result':'limit','notes':[]},
 {'id':'vt-life-unassigned','label':'§ 3685(c)(3) – greater-of, paid only from unassigned surplus (with notice)',
 'citation':'8 V.S.A. § 3685(c)(3)','url':VT_URL,'lookback':'12m',
 'approval':'30 days after notice, unless the Commissioner disapproves (§ 3685(c)(1))',
 'notice':'Notify within 5 business days after declaration and at least 10 days before payment',
 'steps':[step('surplus_test','10% of surplus',mul(0.1,I('surplus')),'§ 3685(c)(2)(A)'),
  step('greater','Greater of 10% of surplus or NGFO',mx(R('surplus_test'),I('ngfo',1)),'§ 3685(c)(3)'),
  step('limit','Ordinary limit – paid only from unassigned surplus',pos(mn(R('greater'),I('uf'))),'§ 3685(c)(3)')],'result':'limit',
 'notes':['The statute excludes dividends paid only from unassigned surplus up to the greater-of amount; the calculator applies that amount to the preceding 12 months like the main test (assumption).']},
 {'id':'vt-life-stacking','label':'§ 3685(c)(2)–(3) – stacking: ordinary lesser-of dividend plus a separate unassigned-surplus dividend (interpretation)',
 'citation':'8 V.S.A. § 3685(c)(2)–(3)','url':VT_URL,'lookback':'none',
 'approval':'30 days after notice, unless the Commissioner disapproves (§ 3685(c)(1))',
 'notice':'Unassigned-surplus part: notify within 5 business days after declaration and at least 10 days before payment',
 'steps':[step('surplus_test','10% of surplus',mul(0.1,I('surplus')),'§ 3685(c)(2)(A)'),
  step('ord_limit','Ordinary limit – lesser of 10% of surplus or NGFO',pos(mn(R('surplus_test'),I('ngfo',1))),'§ 3685(c)(2)'),
  step('ord_paid','Ordinary dividends in the last 12 months (all 12-month dividends less those paid under the unassigned-surplus exclusion)',pos(sub(I('paid_12m'),I('vt_unassigned_12m'))),'§ 3685(c)(2)'),
  step('ord_room','Room under the ordinary limit',pos(sub(R('ord_limit'),R('ord_paid')))),
  step('greater','Greater of 10% of surplus or NGFO',mx(R('surplus_test'),I('ngfo',1)),'§ 3685(c)(3)'),
  step('ua_limit','Unassigned-surplus limit – greater-of, capped at unassigned funds',pos(mn(R('greater'),I('uf'))),'§ 3685(c)(3)'),
  step('ua_room','Room under the unassigned-surplus limit (less excluded dividends paid in the last 12 months)',pos(sub(R('ua_limit'),I('vt_unassigned_12m'))),'interpretation'),
  step('limit','Total capacity – ordinary room + unassigned-surplus room',add(R('ord_room'),R('ua_room')),'interpretation')],'result':'limit',
 'notes':['Interpretation, not stated in the statute (modelling decision, 8 Dec 2026): dividends paid only from unassigned surplus are left out when testing ordinary dividends, so the two limits add up. Each limit is still measured over the preceding 12 months.',
          'Dividends already paid are split using the input for 12-month dividends paid under the unassigned-surplus exclusion; the rest are treated as ordinary. The capacity already reflects them, so nothing further is deducted.',
          'The unassigned-surplus part needs its own notice; the cap uses unassigned funds at the prior 31 December, not reduced for dividends paid since.']}]

wi_pc=[{'id':'wi-pc','label':'§ 600.03(19) – lesser of 10% of surplus or the greater of two income measures',
 'citation':'Wis. Stat. § 600.03(19)','url':WI_URL,'default':True,'lookback':'12m',
 'approval':'Report at least 30 days before payment; the Commissioner may disapprove (§ 617.225)','notice':'Board action authorizing any distribution is reported in writing (§ 617.22)',
 'steps':[step('surplus_test','10% of surplus',mul(0.1,I('surplus')),'§ 600.03(19)(a)'),
  step('one_year','Prior-year net income less realized gains',xr(1),'§ 600.03(19)(b)2.a'),
  step('three_year','3-year net income less realized gains, less dividends paid in years −3 and −2',sub(add(xr(1),xr(2),xr(3)),I('div',2),I('div',3)),'§ 600.03(19)(b)2.b'),
  step('income','Greater of the two income measures',mx(R('one_year'),R('three_year')),'§ 600.03(19)(b)2'),
  step('limit','Ordinary limit – lesser of 10% of surplus or income',pos(mn(R('surplus_test'),R('income'))))],'result':'limit',
 'notes':['Only general corporate-law limits apply to the source of funds (§ 611.69).']}]
wi_life=[{'id':'wi-life','label':'§ 600.03(19) – lesser of 10% of surplus or net income less realized gains',
 'citation':'Wis. Stat. § 600.03(19)','url':WI_URL,'default':True,'lookback':'12m',
 'approval':'Report at least 30 days before payment; the Commissioner may disapprove (§ 617.225)','notice':'Board action authorizing any distribution is reported in writing (§ 617.22)',
 'steps':[step('surplus_test','10% of surplus',mul(0.1,I('surplus')),'§ 600.03(19)(a)'),
  step('limit','Ordinary limit – lesser of 10% of surplus or net income less realized gains',pos(mn(R('surplus_test'),xr(1))),'§ 600.03(19)(b)1')],'result':'limit',
 'notes':['Wisconsin uses net income less realized gains for life insurers, not net gain from operations.']}]

def ut(life):
    income = I('ngfo',1) if life else add(xr(1),cf2_pc)
    prior = I('ngfo',1) if life else I('ni',1)
    return [{'id':'ut-'+('life' if life else 'pc'),'label':'§ 31A-16-106(2) lesser-of test, within the § 31A-5-418 limits',
 'citation':'Utah Code §§ 31A-16-106(2), 31A-5-418','url':UT_URL,'default':True,'lookback':'12m',
 'approval':'30 days after notice, unless the Commissioner disapproves','notice':'None stated',
 'steps':[step('surplus_test','10% of surplus',mul(0.1,I('surplus')),'§ 31A-16-106(2)'),
  step('income','Income test: '+('NGFO' if life else 'net income less realized gains + 2-yr carryforward'),income,'§ 31A-16-106(2)'),
  step('test','Lesser of the two',mn(R('surplus_test'),R('income'))),
  step('rbc_room','Total adjusted capital above company action level RBC (2 × ACL)',sub(I('tac'),mul(2,I('acl'))),'§ 31A-5-418(1)(a)'),
  step('excess_surplus','Excess surplus: lesser of TAC above 2.5 × minimum capital and TAC above 3 × ACL',pos(mn(sub(I('tac'),mul(2.5,I('ut_min_capital'))),sub(I('tac'),mul(3,I('acl'))))),'§ 31A-5-418(1)(b)'),
  step('income_cap','Larger of prior-year '+('NGFO' if life else 'net income')+' and excess surplus',mx(prior,R('excess_surplus')),'§ 31A-5-418(1)(b)'),
  step('limit','Ordinary limit',pos(mn(R('test'),R('rbc_room'),R('income_cap'))))],'result':'limit',
 'notes':['If minimum capital is left at 0, excess surplus falls back to TAC above 3 × ACL.']}]

ONCE_DIV1=pos(sub(I('div',1),I('div1_in_12m')))   # year −1 dividends not already in the 12-month test
cf2_pc_once=pos(sub(add(xr(2),xr(3)),ONCE_DIV1,I('div',2)))
cf2_life_once=pos(sub(add(I('ngfo',2),I('ngfo',3)),ONCE_DIV1,I('div',2)))
ONCE_NOTE='Interpretation, not stated in the statute (modelling decision, 8 Dec 2026): a dividend paid in the preceding calendar year that also falls in the 12-month window is deducted only in the 12-month test, not again from the carryforward. The statute text supports the default pathway.'

def ms(life, newer, once=False):
    cfp, cfl = (cf2_pc_once, cf2_life_once) if once else (cf2_pc, cf2_life)
    income = (I('ngfo',1) if life else add(xr(1),cfp)) if newer else (add(I('ngfo',1),cfl) if life else add(xr(1),cfp))
    d = {'id':'ms-'+('21' if newer else '25')+'-'+('life' if life else 'pc')+('-once' if once else ''),
     'label':('§ 83-6-21(7) (holding company act, amended 2025)' if newer else '§ 83-6-25 (last amended 2001)')+' – lesser of 10% of surplus or income'+(', dividends counted once (interpretation)' if once else ''),
     'citation':'Miss. Code § 83-6-21(7)' if newer else 'Miss. Code § 83-6-25','url':MS_URL,'lookback':'12m',
     'approval':'30 days after notice, unless the Commissioner disapproves' if newer else 'Written request; 45 days unless the Commissioner disapproves',
     'notice':'None stated',
     'steps':[step('surplus_test','10% of surplus',mul(0.1,I('surplus'))),
      step('income','Income: '+('NGFO' if life else 'net income less realized gains')+(' + 2-yr carryforward' if (not life or not newer) else ''),income),
      step('test','Lesser of the two',mn(R('surplus_test'),R('income'))),
      step('net_surplus','"Actual net surplus" – unassigned funds less unrealized gains (proxy)',sub(I('uf'),I('ug')),'§ 83-19-65'),
      step('limit','Ordinary limit',pos(mn(R('test'),R('net_surplus'))))],'result':'limit',
     'notes':['Mississippi has two conflicting sections; § 83-6-21(7) is newer and is the default.' + ('' if newer else ' § 83-6-25 also lets life insurers carry forward NGFO from years −2 and −3, less dividends paid in years −1 and −2. Text checked against Lexis (current through the 2026 Regular and First Extraordinary Sessions) on 8 Dec 2026.'),
              '"Actual net surplus" is not defined in the Code; unassigned funds less unrealized gains is a modelling choice.']}
    if once: d['notes'].insert(0,ONCE_NOTE)
    elif newer: d['default']=True
    return d

# ---------------- Remaining jurisdictions: one statutory pathway each, generated from the Parameters and Survey data ----------------
HERE=os.path.dirname(os.path.abspath(__file__))
DATA=next(d for d in [os.path.join(HERE,'..','..','data'),os.path.join(HERE,'..','..','repo','dividend-capacity','data')] if os.path.exists(os.path.join(d,'parameters.csv')))
PARAMS={r['Code']:r for r in csv.DictReader(open(os.path.join(DATA,'parameters.csv'),encoding='utf-8'))}
SURVEY={r['Jurisdiction']:r for r in csv.DictReader(open(os.path.join(DATA,'survey.csv'),encoding='utf-8'))}
def split_link(v):
    m=re.match(r'\s*(.*?)\s*<(\S+)>\s*$',v or '')
    return (m.group(1),m.group(2)) if m else ((v or '').strip(),None)

INC_NAME={'NI':'net income','NI_XRCG':'net income less realized gains','NGFO':'NGFO','NII':'net investment income',
 'NII_CFNI':'net investment income','NI_CFX':'net income','SD':'net income less realized gains, plus realized gains up to 20% of the change in unrealized gains',
 'SDL':'NGFO plus realized gains up to 20% of the change in unrealized gains'}
def inc(code,y):
    if code=='NI': return I('ni',y)
    if code=='NI_XRCG': return xr(y)
    if code=='NGFO': return I('ngfo',y)
    if code=='NII': return I('nii',y)
    if code=='NII_CFNI': return I('nii',y) if y==1 else xr(y)
    if code=='NI_CFX': return I('ni',y) if y==1 else xr(y)
    sd=mn(pos(I('rcg',y)),pos(mul(0.2,I('ug_change'))))
    if code=='SD': return add(xr(y),sd)
    if code=='SDL': return add(I('ngfo',y),sd)
    raise ValueError(code)
CF_INC={'NII_CFNI':'net income less realized gains','NI_CFX':'net income less realized gains'}
CAPS={'UF':('Unassigned funds',lambda: I('uf')),
 'UF_XUG':('Unassigned funds less unrealized gains',lambda: sub(I('uf'),I('ug'))),
 'UF_25':('Unassigned funds less 25% of unrealized gains',lambda: sub(I('uf'),mul(0.25,I('ug')))),
 'UF_50AVR':('Unassigned funds less 50% of unrealized gains and the equity AVR',lambda: sub(I('uf'),mul(0.5,I('ug')),I('avr_eq'))),
 'LA_CAP':('Surplus less 115% of capital stock less initial minimum surplus',lambda: sub(I('surplus'),mul(1.15,I('capital')),I('la_min_surplus')))}
TEST_WORD={'GREATER':'greater','LESSER':'lesser'}

def generic(code,life,once=False):
    P=PARAMS[code]; name=P['Jurisdiction']; S=SURVEY[name]
    test=P['Test – Life' if life else 'Test – P&C']; icode=P['Income – Life' if life else 'Income – P&C']
    cf=P['Carryforward yrs – Life' if life else 'Carryforward yrs – P&C']; cap=P['Cap rule – Life' if life else 'Cap rule – P&C']
    pct=float(P['% of surplus']); cit,url=split_link(S['Primary citation (link)']); scit,surl=split_link(S['Source-of-funds citation (link)'])
    cit=re.sub(r'\s*\((?:official [^)]*|NMOneSource|OSCN|official Title 26 PDF)\)','',cit); scit=re.sub(r'\s*\((?:official [^)]*|NMOneSource|OSCN|official Title 26 PDF)\)','',scit)
    steps=[step('surplus_test',f'{pct:.0%} of surplus',mul(pct,I('surplus')),cit)]
    label_inc=''
    if test!='SURPLUS_ONLY':
        steps.append(step('income1',f'Prior-year {INC_NAME[icode]}',inc(icode,1)))
        ref='income1'
        if cf in ('2','3'):
            n=int(cf); yrs=list(range(2,2+n)); dyrs=list(range(1,1+n))
            divs=[ONCE_DIV1 if (once and y==1) else I('div',y) for y in dyrs]
            cfexpr=pos(sub(add(*[inc(icode,y) for y in yrs]),*divs))
            ylab=' and '.join(f'−{y}' for y in yrs) if n==2 else '−2 to −4'
            dlab=' and '.join(f'−{y}' for y in dyrs) if n==2 else '−1 to −3'
            what=CF_INC.get(icode,INC_NAME[icode])
            lab=f'Carryforward: {what}, years {ylab}, less dividends paid in years {dlab}'+(' (year −1 dividends already in the 12-month test not deducted again)' if once else '')
            steps.append(step('carryforward',lab,cfexpr,cit))
            steps.append(step('income','Income test: prior-year income + carryforward',add(R('income1'),R('carryforward'))))
            ref='income'; label_inc=f' + {n}-yr carryforward'
        if test=='GREATER': steps.append(step('test','Greater of the two',mx(R('surplus_test'),R(ref))))
        else: steps.append(step('test','Lesser of the two',mn(R('surplus_test'),R(ref))))
        tref='test'
    else:
        tref='surplus_test'
    if cap in CAPS:
        lab,f=CAPS[cap]; ex=f()
        if cap=='UF_50AVR' and not life:   # the asset valuation reserve exists only for life insurers
            lab,ex='Unassigned funds less 50% of unrealized gains',sub(I('uf'),mul(0.5,I('ug')))
        steps.append(step('cap','Source-of-funds cap: '+lab,ex,scit or None))
        if cap=='LA_CAP':
            steps.append(step('limit','Ordinary limit (no cap when surplus is at least 2 × the Code minimum)',
                pos(iff(op('>=',I('surplus'),mul(2,I('la_code_min'))),R(tref),mn(R(tref),R('cap'))))))
        else:
            steps.append(step('limit','Ordinary limit',pos(mn(R(tref),R('cap')))))
    else:
        steps.append(step('limit','Ordinary limit',pos(R(tref))))
    if test=='SURPLUS_ONLY': desc=f'{pct:.0%} of surplus (no income test)'
    else: desc=f'{TEST_WORD[test]} of {pct:.0%} of surplus or {INC_NAME[icode]}{label_inc}'
    notes=[]
    if once: notes.append(ONCE_NOTE)
    if P['Calculator notes']: notes.append(P['Calculator notes'])
    if S['State-specific twists / notes']: notes.append(S['State-specific twists / notes'])
    if S['Research confidence']!='Official text – verified': notes.insert(0,'Research confidence: '+S['Research confidence']+'. '+S['Current through / last amended']+'.')
    if cap=='NONE': notes.append('No source-of-funds cap applied: '+(S['Source-of-funds restriction'] or 'none found')+'.')
    d={'id':code.lower()+'-'+('life' if life else 'pc')+('-once' if once else ''),
       'label':(cit or name)+' – '+desc+(', dividends counted once (interpretation)' if once else ''),
       'citation':cit,'url':url,'lookback':'12m','approval':S['Extraordinary approval period'] or P['Approval period'],
       'notice':S['Ordinary dividend notice'] or 'Not stated','steps':steps,'result':'limit','notes':notes}
    if not once: d['default']=True
    return d

DONE={'NY','FL','MS','UT','VT','WI'}
GENERATED={}
for code,P in PARAMS.items():
    if code in DONE: continue
    types={}
    for life in (False,True):
        cf=P['Carryforward yrs – Life' if life else 'Carryforward yrs – P&C']
        test=P['Test – Life' if life else 'Test – P&C']
        pw=[generic(code,life)]
        if cf in ('2','3') and test!='SURPLUS_ONLY': pw.append(generic(code,life,True))
        types['life' if life else 'pc']={'pathways':pw}
    GENERATED[code]={'name':P['Jurisdiction'],'types':types}
assert len(GENERATED)==45, len(GENERATED)

rules={'version':'0.3.0','as_of':'2026-12-08','source':'Verified against official statute text 5–8 Dec 2026 (North Carolina from a secondary source)','jurisdictions':{
 'NY':{'name':'New York','types':{'pc':{'pathways':ny_pc},'life':{'pathways':ny_life}}},
 'FL':{'name':'Florida','types':{'pc':{'pathways':[fl_2(False),fl_3]},'life':{'pathways':[fl_2(True),fl_3]}}},
 'MS':{'name':'Mississippi','types':{'pc':{'pathways':[ms(False,True),ms(False,True,True),ms(False,False),ms(False,False,True)]},'life':{'pathways':[ms(True,True),ms(True,False),ms(True,False,True)]}}},
 'UT':{'name':'Utah','types':{'pc':{'pathways':ut(False)},'life':{'pathways':ut(True)}}},
 'VT':{'name':'Vermont','types':{'pc':{'pathways':vt_pc},'life':{'pathways':vt_life}}},
 'WI':{'name':'Wisconsin','types':{'pc':{'pathways':wi_pc},'life':{'pathways':wi_life}}}}}
rules['jurisdictions'].update(GENERATED)
out=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','rules','rules.json')
json.dump(rules,open(out,'w'),indent=1,ensure_ascii=False); print('wrote',out)
