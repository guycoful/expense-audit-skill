# -*- coding: utf-8 -*-
"""
Merges transaction JSON files from outputs/expenses/raw/, normalizes, converts
FX to local currency, and identifies recurring charges. Part of expense-audit Mode B.

Input: JSON files in outputs/expenses/raw/ (one per source; see load_* helpers).
Output: all_transactions.csv + recurring.md (recurring charges sorted by annual cost).
FX rates are edited manually or pulled from a rates source.
"""
import json, csv, collections, glob, os, re

# Edit these to current rates, or wire to a live source.
RATES = {'USD': 3.7, '$': 3.7, 'EUR': 4.0, '€': 4.0, 'ILS': 1.0, '₪': 1.0, 0: 1.0}
RAW = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'expenses', 'raw')

def _load(path):
    raw = json.load(open(path, encoding='utf-8'))
    return json.loads(raw) if isinstance(raw, str) else raw

def to_local(amount, currency):
    if not isinstance(amount, (int, float)): return 0.0
    return round(amount * RATES.get(currency, 1.0), 2)

# Each loader maps a provider's raw shape to a common record.
# Adapt the field names to your provider's export. Examples:

def load_card_generic(path, date_field='purchaseDate', merchant_field='merchant',
                      amount_field='amount', currency_field='currency'):
    out = []
    for t in _load(path):
        cur = t.get(currency_field)
        d = str(t.get(date_field, ''))
        # accept YYYY-MM... or DD/MM/YYYY
        ym = d[:7] if '-' in d[:7] else (f"{d[6:10]}-{d[3:5]}" if len(d) >= 10 else '')
        out.append({'source': os.path.basename(path).split('_')[0],
                    'merchant': (t.get(merchant_field) or '').strip(), 'date': ym,
                    'orig_amount': t.get(amount_field), 'orig_currency': cur,
                    'amount_local': to_local(t.get(amount_field), cur)})
    return out

def main():
    txs = []
    for f in glob.glob(os.path.join(RAW, '*.json')):
        try:
            txs += load_card_generic(f)
        except Exception as e:
            print('skip', f, e)
    print('total tx merged:', len(txs))

    with open(os.path.join(RAW, '..', 'all_transactions.csv'), 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['source', 'merchant', 'date', 'orig_amount', 'orig_currency', 'amount_local'])
        w.writeheader(); w.writerows(txs)

    g = collections.defaultdict(list)
    for t in txs: g[t['merchant']].append(t)
    rows = []
    for m, items in g.items():
        months = sorted(set(t['date'] for t in items if t['date']))
        amt = [t['amount_local'] for t in items if t['amount_local']]
        rows.append({'merchant': m, 'months': len(months), 'count': len(items),
                     'avg': round(sum(amt)/len(amt), 2) if amt else 0,
                     'annual': round(sum(amt)/len(months)*12, 2) if months else 0,
                     'last': months[-1] if months else ''})
    rows.sort(key=lambda r: -r['annual'])
    with open(os.path.join(RAW, '..', 'recurring.md'), 'w', encoding='utf-8') as fh:
        fh.write('# Recurring charges (2+ months), sorted by annual cost\n\n')
        fh.write('| vendor | months | count | avg | annual | last |\n|---|---|---|---|---|---|\n')
        for r in rows:
            if r['months'] >= 2:
                fh.write(f"| {r['merchant']} | {r['months']} | {r['count']} | {r['avg']:.0f} | {r['annual']:.0f} | {r['last']} |\n")
    print('wrote all_transactions.csv + recurring.md')

if __name__ == '__main__':
    main()
