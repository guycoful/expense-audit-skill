# -*- coding: utf-8 -*-
"""
Merges transaction JSON files from outputs/expenses/raw/, normalizes, converts
FX to local currency, and identifies recurring charges. Part of expense-audit Mode B.

Input: JSON files in outputs/expenses/raw/ (one per source; see load_* helpers).
Output: all_transactions.csv + recurring.md (candidates sorted by observed net cost).
FX estimates require explicit dated rates via --rates. See --help.
"""
import json, csv, collections, glob, os, re, argparse
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

# No implicit foreign-currency conversion.
RATES = {'ILS': 1, '₪': 1}
RAW = os.path.join(os.path.dirname(__file__), '..', 'outputs', 'expenses', 'raw')

def _load(path):
    with open(path, encoding='utf-8') as handle:
        raw = json.load(handle)
    return json.loads(raw) if isinstance(raw, str) else raw

def to_local(amount, currency):
    if currency not in RATES:
        raise ValueError(f'No explicit ILS conversion rate for {currency!r}')
    try:
        value = Decimal(str(amount))
        rate = Decimal(str(RATES[currency]))
    except InvalidOperation as exc:
        raise ValueError('Invalid amount or rate') from exc
    if not value.is_finite() or not rate.is_finite() or rate <= 0:
        raise ValueError('Amount must be finite; rate must be positive and finite')
    return float((value * rate).quantize(Decimal('0.01')))

# Each loader maps a provider's raw shape to a common record.
# Adapt the field names to your provider's export. Examples:

def load_card_generic(path, date_field='purchaseDate', merchant_field='merchant',
                      amount_field='amount', currency_field='currency'):
    out = []
    for t in _load(path):
        cur = t.get(currency_field)
        d = str(t.get(date_field, ''))
        # accept YYYY-MM... or DD/MM/YYYY
        ym = (date.fromisoformat(d).isoformat() if re.fullmatch(r'\d{4}-\d{2}-\d{2}', d)
              else datetime.strptime(d, '%d/%m/%Y').date().isoformat())
        out.append({'source': os.path.basename(path),
                    'merchant': (t.get(merchant_field) or '').strip(), 'date': ym,
                    'orig_amount': t.get(amount_field), 'orig_currency': cur,
                    'amount_local': to_local(t.get(amount_field), cur)})
    return out

def main():
    parser = argparse.ArgumentParser(description='Legacy recurring-candidate helper. Inputs must already be deduplicated, use purchaseDate/merchant/amount/currency, and use positive amounts for charges. Not a reconciliation engine.')
    parser.add_argument('--raw', default=RAW, help='Directory of normalized provider JSON arrays')
    parser.add_argument('--rates', help='Optional JSON with as_of (ISO date), source, and rates mapping to ILS. Conversion is an estimate; prefer actual settled amounts.')
    args = parser.parse_args()
    raw_dir = os.path.abspath(args.raw)
    rate_note = 'ILS only; no FX conversion.'
    if args.rates:
        metadata = _load(args.rates)
        date.fromisoformat(metadata['as_of'])
        if not str(metadata.get('source', '')).strip():
            raise ValueError('Rates require a source')
        for currency, rate in metadata['rates'].items():
            value = Decimal(str(rate))
            if not value.is_finite() or value <= 0:
                raise ValueError('Invalid exchange rate')
            if currency in ('ILS', '₪') and value != 1:
                raise ValueError('ILS rate must equal 1')
            RATES[currency] = value
        rate_note = f"Estimated FX using rates dated {metadata['as_of']}, source: {metadata['source']}. Not historical settled cost."
    txs = []
    files = sorted(glob.glob(os.path.join(raw_dir, '*.json')))
    if not files:
        raise ValueError('No input JSON files')
    output_csv = os.path.join(raw_dir, '..', 'all_transactions.csv')
    output_md = os.path.join(raw_dir, '..', 'recurring.md')
    if any(os.path.exists(p) for p in (output_csv, output_md)):
        raise FileExistsError('Outputs already exist; choose a new case directory')
    for f in files:
        txs += load_card_generic(f)
    print('total tx merged:', len(txs))

    with open(output_csv, 'x', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['source', 'merchant', 'date', 'orig_amount', 'orig_currency', 'amount_local'])
        w.writeheader(); w.writerows(txs)

    g = collections.defaultdict(list)
    for t in txs: g[t['merchant']].append(t)
    rows = []
    for m, items in g.items():
        months = sorted(set(t['date'][:7] for t in items if t['date']))
        amt = [t['amount_local'] for t in items if t['amount_local']]
        rows.append({'merchant': m, 'months': len(months), 'count': len(items),
                     'avg': round(sum(amt)/len(amt), 2) if amt else 0,
                     'observed_total': round(sum(amt), 2),
                     'last': months[-1] if months else ''})
    rows.sort(key=lambda r: -r['observed_total'])
    with open(output_md, 'x', encoding='utf-8') as fh:
        fh.write('# Recurring candidates (2+ observed months)\n\n')
        fh.write('Review cadence and source coverage before calling these subscriptions or estimating annual savings. Refunds retain their sign. No automatic deduplication.\n\n' + rate_note + '\n\n')
        fh.write('| vendor | months | count | avg | observed net total (ILS) | last month |\n|---|---|---|---|---|---|\n')
        for r in rows:
            if r['months'] >= 2:
                merchant = re.sub(r'[\r\n|]', ' ', r['merchant'])
                fh.write(f"| {merchant} | {r['months']} | {r['count']} | {r['avg']:.2f} | {r['observed_total']:.2f} | {r['last']} |\n")
    print('wrote all_transactions.csv + recurring.md')

if __name__ == '__main__':
    main()
