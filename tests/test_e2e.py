"""Distribution-to-analysis regression using only invented transaction fixtures.

Classification/link decisions are fixture ground truth, not an autonomous model evaluation.
"""
import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class DistributionE2E(unittest.TestCase):
    def test_fresh_zip_import_reconcile_forecast_and_action_handoff(self):
        with tempfile.TemporaryDirectory() as directory:
            case = Path(directory)
            spec = importlib.util.spec_from_file_location('packager', ROOT/'scripts/package_skills.py')
            packager = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(packager)
            packager.ROOT = case
            (case/'LICENSE').write_bytes((ROOT/'LICENSE').read_bytes())
            source = ROOT/'skills/cashflow-analysis'
            files = [source/'SKILL.md', source/'agents/openai.yaml']
            for folder, patterns in [('scripts',['*.py']),('references',['*.md']),('examples',['*.json','*.csv','*.md'])]:
                for pattern in patterns:
                    files.extend((source/folder).glob(pattern))
            packager.package('cashflow-analysis',source,files)
            with zipfile.ZipFile(case/'dist/cashflow-analysis.zip') as archive:
                self.assertIsNone(archive.testzip())
                self.assertFalse(any('outputs/' in name or '__pycache__' in name for name in archive.namelist()))
                archive.extractall(case/'installed')
            skill = case/'installed/cashflow-analysis'

            def command(script, *args, expected=0):
                result = subprocess.run([sys.executable,str(skill/'scripts'/script),*map(str,args)],capture_output=True,text=True,encoding='utf-8',errors='replace')
                self.assertEqual(result.returncode,expected,result.stdout+result.stderr)
                return result

            with (skill/'examples/ledger.csv').open(encoding='utf-8-sig',newline='') as handle:
                truth=list(csv.DictReader(handle))
            inventory=json.loads((skill/'examples/sources.json').read_text())
            combined=[]; aliases={}
            for source_info in inventory['sources']:
                sid=source_info['id']
                items=[r for r in truth if r['source_id']==sid]
                raw=case/f'{sid}.csv'
                with raw.open('w',encoding='utf-8',newline='') as handle:
                    writer=csv.DictWriter(handle,fieldnames=['Date','Amount','Description','Status'])
                    writer.writeheader()
                    for row in items:
                        writer.writerow(dict(Date=row['date'],Amount=row['amount'],Description=row['description'],Status=row['status']))
                mapping=dict(source_id=sid,account_id=source_info['account_id'],role=source_info['role'],currency='ILS',date_format='%Y-%m-%d',sign_multiplier=1,status_map={'posted':'posted','pending':'pending'},columns=dict(date='Date',amount='Amount',description='Description',status='Status'))
                mapping_path=case/f'{sid}.json'; mapping_path.write_text(json.dumps(mapping))
                output=case/f'{sid}-normalized.csv'
                command('cashflow.py','import',raw,'--mapping',mapping_path,'--out',output)
                with output.open(encoding='utf-8-sig',newline='') as handle:
                    imported=list(csv.DictReader(handle))
                self.assertTrue(all(row['kind']=='unclassified' for row in imported))
                for actual, expected_row in zip(imported,items):
                    self.assertEqual(actual['amount'],expected_row['amount'])
                    self.assertEqual(actual['description'],expected_row['description'])
                    aliases[expected_row['id']]=actual['id']
                    actual['kind']=expected_row['kind']  # explicit synthetic review decisions
                    combined.append(actual)
                command('cashflow.py','import',raw,'--mapping',mapping_path,'--out',output,expected=2)
            ledger=case/'reviewed.csv'
            with ledger.open('w',encoding='utf-8',newline='') as handle:
                writer=csv.DictWriter(handle,fieldnames=combined[0].keys()); writer.writeheader(); writer.writerows(combined)
            links=dict(transfers=[dict(rows=[aliases['b4'],aliases['t1']],evidence='Synthetic same transfer')],settlements=[dict(bank_row=aliases['b3'],card_rows=[aliases[key] for key in ('c1','c2','c3')],evidence='Synthetic billing statement')])
            link_path=case/'links.json'; link_path.write_text(json.dumps(links))
            analysis=case/'analysis.json'
            command('cashflow.py','analyze',ledger,'--sources',skill/'examples/sources.json','--links',link_path,'--out',analysis)
            result=json.loads(analysis.read_text())
            month=result['months'][0]
            self.assertEqual(month['bank_net'],'2500.00')
            self.assertEqual(month['economic']['earned_income'],'2500.00')
            self.assertEqual(month['economic']['expense'],'-1050.00')
            self.assertEqual(month['economic']['refund'],'50.00')
            self.assertEqual(result['row_counts']['pending'],1)
            self.assertFalse(result['issues'])
            forecast=case/'forecast.json'
            command('cashflow.py','forecast',skill/'examples/forecast.json','--out',forecast)
            rows=json.loads(forecast.read_text())['scenarios']['conservative']['daily']
            self.assertTrue(any(r['date']=='2026-05-03' and r['closing_balance']=='-200' for r in rows))
            draft=case/'due-date-request.txt'
            draft.write_text('Synthetic draft: request moving the 3,200 ILS bill from May 3 to after May 10 payday. Confirm transition fees and next two bill dates before any change. Nothing sent.')
            action=dict(id='timing',finding='May 3 balance reaches -200 before May 10 payday',source_ids=['annual','pay'],next_step='Review exact request and authorize sending',status='ready',execution_mode='service',artifact=draft.name,waiting_for='authorization',request='Approve sending this draft to the synthetic provider')
            record=case/'actions.json'; record.write_text(json.dumps(dict(actions=[action])))
            command('check_actions.py',record)
            action.update(status='approved',authorization='Synthetic test permission for exact request',capability_available=True)
            record.write_text(json.dumps(dict(actions=[action])))
            command('check_actions.py',record,expected=1)


if __name__ == '__main__':
    unittest.main()
