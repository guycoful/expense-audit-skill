import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('legacy', Path(__file__).resolve().parents[1]/'references/analyze_expenses.py')
legacy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(legacy)


class LegacyTests(unittest.TestCase):
    def test_no_guessed_rates_or_zero_for_invalid_amount(self):
        with self.assertRaises(ValueError):
            legacy.to_local(10, 'USD')
        for value in ('bad', None, 'NaN', 'Infinity'):
            with self.assertRaises(ValueError):
                legacy.to_local(value, 'ILS')
        self.assertEqual(legacy.to_local('12.50', 'ILS'), 12.5)

    def test_preserves_day_and_source_filename(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'card_april.json'
            path.write_text(json.dumps([dict(purchaseDate='15/04/2026',merchant='Synthetic',amount=10,currency='ILS')]),encoding='utf-8')
            row = legacy.load_card_generic(path)[0]
            self.assertEqual(row['date'],'2026-04-15')
            self.assertEqual(row['source'],'card_april.json')
