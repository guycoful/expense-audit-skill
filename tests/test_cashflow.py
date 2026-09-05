import csv
import importlib.util
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('cashflow', ROOT/'skills/cashflow-analysis/scripts/cashflow.py')
engine = importlib.util.module_from_spec(spec); spec.loader.exec_module(engine)


def source(sid, account, role='bank', cur='ILS', **extra):
    return dict(id=sid,account_id=account,role=role,currency=cur,start='2026-04-01',end='2026-04-30',complete=True,coverage_basis='Synthetic full statement',**extra)


def row(rid, amount, kind='unclassified', source_id='s', account='A', role='bank', cur='ILS', **extra):
    return dict(id=rid,source_id=source_id,source_row='2',account_id=account,role=role,date='2026-04-10',amount=str(amount),currency=cur,status='posted',kind=kind,description='Example',provider_id='',statement_id='',**extra)


class CashflowTests(unittest.TestCase):
    def test_card_spending_and_bank_payment_once_with_refund(self):
        rows=[row('bill',-90,'card_settlement'),row('purchase',-100,'expense','c','C','card'),row('refund',10,'refund','c','C','card')]
        inv=dict(sources=[source('s','A'),source('c','C','card')])
        links=dict(settlements=[dict(bank_row='bill',card_rows=['purchase','refund'],evidence='Verified bill X')])
        result=engine.analyze(rows,inv,links); m=result['months'][0]
        self.assertEqual(m['bank_out'],90)
        self.assertEqual(sum(m['economic'].values()),-90)
        self.assertEqual(m['unresolved_settlement_abs'],0)

    def test_unmatched_bank_card_debit_not_consumption(self):
        m=engine.analyze([row('b',-2400,'card_settlement')],dict(sources=[source('s','A')]))['months'][0]
        self.assertEqual(m['bank_out'],2400); self.assertEqual(m['economic'],{})
        self.assertEqual(m['unresolved_settlement_abs'],2400)

    def test_internal_transfer_keeps_account_movement(self):
        rows=[row('out',-500,'internal_transfer'),row('in',500,'internal_transfer','b','B')]
        inv=dict(sources=[source('s','A'),source('b','B')])
        result=engine.analyze(rows,inv,dict(transfers=[dict(rows=['out','in'],evidence='User confirms own transfer')]))
        self.assertEqual(result['months'][0]['external_out'],0)
        self.assertEqual(result['months'][0]['bank_out'],500)
        self.assertEqual(result['accounts'][0]['net_movement'],-500)

    def test_identical_real_purchases_preserved_until_verified_duplicate(self):
        rows=[row('a',-50,'expense'),row('b',-50,'expense')]; inv=dict(sources=[source('s','A')])
        r=engine.analyze(rows,inv)
        self.assertEqual(r['months'][0]['bank_out'],100)
        self.assertEqual(r['duplicate_candidates'],[['a','b']])
        r=engine.analyze(rows,inv,dict(duplicates=[dict(duplicate='b',original='a',evidence='Repeated export row confirmed')]))
        self.assertEqual(r['months'][0]['bank_out'],50)

    def test_bad_duplicate_or_settlement_fails(self):
        inv=dict(sources=[source('s','A'),source('c','C','card')])
        rows=[row('b',-100,'card_settlement'),row('c',-90,'expense','c','C','card')]
        with self.assertRaises(ValueError): engine.analyze(rows,inv,dict(settlements=[dict(bank_row='b',card_rows=['c'],evidence='bill')]))
        with self.assertRaises(ValueError): engine.analyze(rows,inv,dict(duplicates=[dict(duplicate='c',original='b',evidence='bad')]))

    def test_pending_and_financing_not_earned_income(self):
        rows=[row('loan',5000,'financing_in'),row('pay',2000,'earned_income'),row('pending',-300,'expense')]
        rows[-1]['status']='pending'
        m=engine.analyze(rows,dict(sources=[source('s','A')]))['months'][0]
        self.assertEqual(m['bank_in'],7000);self.assertEqual(m['bank_out'],0)
        self.assertEqual(m['economic']['earned_income'],2000)

    def test_currency_never_mixed(self):
        r=engine.analyze([row('a',10),row('b',10,source_id='u',account='U',cur='USD')],dict(sources=[source('s','A'),source('u','U',cur='USD')]))
        self.assertEqual(len(r['months']),2)
        self.assertEqual({m['currency'] for m in r['months']},{'ILS','USD'})

    def test_balance_and_missing_sources(self):
        inv=dict(sources=[source('s','A',opening_balance='100',closing_balance='70')],expected_accounts=['A','C'])
        r=engine.analyze([row('a',-20)],inv)
        self.assertEqual(r['reconciliations'][0]['difference'],-10)
        self.assertEqual(r['missing_accounts'],['C'])

    def test_empty_statement_can_reconcile(self):
        r=engine.analyze([],dict(sources=[source('s','A',opening_balance='100',closing_balance='100')]))
        self.assertEqual(r['reconciliations'][0]['difference'],0)
        self.assertEqual(r['row_counts']['posted_active'],0)

    def test_money_rejects_lossy_or_nonfinite_values(self):
        for value in ['NaN','Infinity','1.001','n/a']:
            with self.assertRaises(ValueError): engine.money(value)

    def test_mapped_csv_preserves_dates_and_signs(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'input.csv';p.write_text('Date,Debit,Credit,Merchant\n10/04/2026,"1,200.50",,Example\n11/04/2026,,2000,Payroll\n',encoding='utf-8')
            mapping=dict(source_id='s',account_id='A',role='bank',currency='ILS',date_format='%d/%m/%Y',status='posted',thousands_separator=',',columns=dict(date='Date',debit='Debit',credit='Credit',description='Merchant'))
            rows=engine.import_file(p,mapping)
            self.assertEqual(rows[0]['amount'],'-1200.50');self.assertEqual(rows[1]['date'],'2026-04-11')
            self.assertEqual(rows[0]['kind'],'unclassified')

    def test_missing_amount_unknown_currency_bad_date_do_not_become_zero(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'input.csv'
            mapping=dict(source_id='s',account_id='A',role='bank',currency='ILS',date_format='%d/%m/%Y',status='posted',sign_multiplier=1,columns=dict(date='Date',amount='Amount'))
            for text in ['Date,Amount\n10/04/2026,\n','Date,Amount\n31/04/2026,10\n']:
                p.write_text(text,encoding='utf-8')
                with self.assertRaises(ValueError):engine.import_file(p,mapping)
        with self.assertRaises(ValueError):engine.currency('unknown')

    def test_forecast_catches_pre_payday_and_conditional_income(self):
        config=dict(as_of='2026-04-01',end='2026-04-03',balances=[dict(account_id='A',currency='ILS',amount='100')],events=[
            dict(id='bill',account_id='A',currency='ILS',date='2026-04-02',amount='-200',certainty='confirmed',evidence='Bill'),
            dict(id='bonus',account_id='A',currency='ILS',date='2026-04-02',amount='300',certainty='conditional',evidence='Unconfirmed bonus'),
            dict(id='pay',account_id='A',currency='ILS',date='2026-04-03',amount='400',certainty='confirmed',evidence='Payday')])
        result=engine.forecast(config)['scenarios']
        self.assertEqual(result['conservative']['daily'][0]['closing_balance'],-100)
        self.assertEqual(result['with_conditional_inflows']['daily'][0]['closing_balance'],200)
        self.assertEqual(result['conservative']['daily'][-1]['closing_balance'],300)

    def test_forecast_asof_and_duplicate_events_reject(self):
        config=dict(as_of='2026-04-01',end='2026-04-02',balances=[dict(account_id='A',currency='ILS',amount='100')],events=[dict(id='x',account_id='A',currency='ILS',date='2026-04-01',amount='10',certainty='confirmed',evidence='x')])
        with self.assertRaises(ValueError):engine.forecast(config)

    def test_xlsx_import_when_available(self):
        try:import openpyxl
        except ImportError:self.skipTest('optional openpyxl unavailable')
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'test.xlsx';w=openpyxl.Workbook();s=w.active;s.title='Transactions';s.append(['Date','Billed']);s.append(['10/04/2026',120]);w.save(p);w.close()
            config=dict(source_id='c',account_id='C',role='card',currency='ILS',date_format='%d/%m/%Y',status='posted',sign_multiplier=-1,sheet='Transactions',columns=dict(date='Date',amount='Billed'))
            self.assertEqual(engine.import_file(p,config)[0]['amount'],'-120')


if __name__=='__main__':unittest.main()
