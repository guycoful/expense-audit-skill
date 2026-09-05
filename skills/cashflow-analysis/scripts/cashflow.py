"""Evidence-preserving local cash-flow helpers. Python 3.10+, optional openpyxl.

No provider APIs, fixed FX rates, automated classifications or external actions.
Every output uses exclusive creation so previous case evidence stays intact.
"""
import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = ['id', 'source_id', 'source_row', 'account_id', 'role', 'date', 'amount',
          'currency', 'status', 'kind', 'description', 'provider_id', 'statement_id']
KINDS = {'unclassified', 'earned_income', 'business_receipts', 'benefits', 'support',
         'expense', 'business_outlay', 'refund', 'reimbursement', 'financing_in',
         'debt_service', 'savings_transfer', 'internal_transfer', 'card_settlement',
         'cash_transfer', 'asset_sale'}
ECONOMIC = {'earned_income', 'business_receipts', 'benefits', 'support', 'expense',
            'business_outlay', 'refund', 'reimbursement', 'asset_sale'}
ZERO = Decimal('0')


def money(value):
    try:
        amount = Decimal(str(value).strip())
        if not amount.is_finite() or abs(amount) > Decimal('1e15'):
            raise ValueError('Invalid or unsupported amount')
        if amount != amount.quantize(Decimal('0.01')):
            raise ValueError('Amount requires at most two decimal places')
        return amount
    except (InvalidOperation, TypeError):
        raise ValueError('Invalid amount') from None


def iso(value):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(value)):
        raise ValueError('Date must use YYYY-MM-DD')
    return date.fromisoformat(value)


def currency(value):
    if not re.fullmatch(r'[A-Z]{3}', str(value)):
        raise ValueError('Use an explicit three-letter currency code')
    return value


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_json(path, obj):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(obj, stream, ensure_ascii=False, indent=2,
                  default=lambda x: str(x) if isinstance(x, (Decimal, date)) else str(x))


def parse_amount(value, config):
    if value is None or str(value).strip() == '':
        return None
    text = str(value).strip()
    negative = text.startswith('(') and text.endswith(')')
    if negative:
        text = '-' + text[1:-1]
    decimal = config.get('decimal_separator', '.')
    thousands = config.get('thousands_separator', '')
    if decimal not in {'.', ','} or (thousands and thousands == decimal):
        raise ValueError('Invalid numeric separator mapping')
    if thousands:
        integer = text.split(decimal)[0].lstrip('+-')
        if thousands in integer and not re.fullmatch(r'\d{1,3}(?:' + re.escape(thousands) + r'\d{3})+', integer):
            raise ValueError('Invalid thousands grouping')
        text = text.replace(thousands, '')
    text = text.replace(decimal, '.')
    if not re.fullmatch(r'[+-]?\d+(?:\.\d+)?', text):
        raise ValueError('Amount format does not match explicit mapping')
    return money(text)


def import_file(path, config):
    path = Path(path)
    columns = config['columns']
    for field in ['source_id', 'account_id', 'role', 'currency', 'date_format']:
        if not config.get(field):
            raise ValueError('Mapping missing ' + field)
    if config['role'] not in {'bank', 'card'}:
        raise ValueError('Map aggregator/wallet evidence to bank/card roles before import')
    currency(config['currency'])
    if 'date' not in columns:
        raise ValueError('Date column mapping required')
    signed = 'amount' in columns
    if signed == ('debit' in columns or 'credit' in columns):
        raise ValueError('Choose amount OR both debit and credit columns')
    if not signed and not {'debit', 'credit'} <= set(columns):
        raise ValueError('Both debit and credit mappings are required')
    if signed and config.get('sign_multiplier') not in [1, -1]:
        raise ValueError('Explicit sign_multiplier 1 or -1 required')
    header_row = config.get('header_row', 1)
    if not isinstance(header_row, int) or header_row < 1:
        raise ValueError('header_row must be a positive integer')
    if path.suffix.lower() == '.csv':
        with path.open(encoding=config.get('encoding', 'utf-8-sig'), newline='') as stream:
            raw = list(csv.reader(stream, delimiter=config.get('delimiter', ',')))
    elif path.suffix.lower() == '.xlsx':
        try:
            import openpyxl
        except ImportError:
            raise ValueError('XLSX needs openpyxl; use an installed copy or export CSV') from None
        workbook = openpyxl.load_workbook(path, read_only=True, data_only=False)
        try:
            if 'sheet' not in config:
                raise ValueError('Explicit XLSX sheet name required')
            raw = list(workbook[config['sheet']].values)
        finally:
            workbook.close()
    else:
        raise ValueError('CSV/XLSX only; extract PDFs/images with provenance first')
    if len(raw) < header_row:
        raise ValueError('Header row absent')
    headers = [str(x).strip() if x is not None else '' for x in raw[header_row-1]]
    indices = {}
    for field, header in columns.items():
        if headers.count(header) != 1:
            raise ValueError('Missing or ambiguous mapped header: ' + header)
        indices[field] = headers.index(header)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    output = []
    for number, values in enumerate(raw[header_row:], header_row + 1):
        if all(v is None or str(v).strip() == '' for v in values):
            continue
        try:
            def cell(field):
                index = indices.get(field)
                return values[index] if index is not None and index < len(values) else None
            date_value = cell('date')
            if isinstance(date_value, datetime):
                day = date_value.date().isoformat()
            elif isinstance(date_value, date):
                day = date_value.isoformat()
            else:
                day = datetime.strptime(str(date_value).strip(), config['date_format']).date().isoformat()
            if signed:
                amount = parse_amount(cell('amount'), config)
                if amount is None:
                    raise ValueError('Missing amount')
                amount *= config['sign_multiplier']
            else:
                debit = parse_amount(cell('debit'), config)
                credit = parse_amount(cell('credit'), config)
                if debit is None and credit is None:
                    raise ValueError('Both amounts missing')
                debit, credit = debit or ZERO, credit or ZERO
                if debit < 0 or credit < 0 or (debit and credit):
                    raise ValueError('Debit/credit columns require one nonnegative movement')
                amount = credit - debit
            cur = currency(str(cell('currency')).strip()) if 'currency' in indices else config['currency']
            if cur != config['currency']:
                raise ValueError('Split multi-currency exports into per-currency mapped sources')
            if 'status' in indices:
                status = config.get('status_map', {}).get(str(cell('status')).strip())
            else:
                status = config.get('status')
            if status not in {'posted', 'pending'}:
                raise ValueError('Explicit posted/pending status or status_map required')
            output.append(dict(id=f"{config['source_id']}:{digest}:{number}",
                               source_id=config['source_id'], source_row=str(number),
                               account_id=config['account_id'], role=config['role'], date=day,
                               amount=str(amount), currency=cur, status=status, kind='unclassified',
                               description=str(cell('description') or ''),
                               provider_id=str(cell('provider_id') or ''),
                               statement_id=str(cell('statement_id') or config.get('statement_id', ''))))
        except (ValueError, TypeError) as error:
            raise ValueError(f'Source row {number}: {error}') from None
    return output


def validate_sources(inventory):
    sources = {}
    for src in inventory['sources']:
        if not src.get('id') or src['id'] in sources:
            raise ValueError('Missing/duplicate source id')
        if src.get('role') not in {'bank', 'card'}:
            raise ValueError('Source role must be bank/card')
        currency(src['currency'])
        if not src.get('account_id'):
            raise ValueError('Source account alias required')
        if iso(src['start']) > iso(src['end']):
            raise ValueError('Source coverage dates reversed')
        if type(src.get('complete')) is not bool:
            raise ValueError('Source complete must be explicit true/false')
        if src['complete'] and not src.get('coverage_basis'):
            raise ValueError('Completeness needs coverage_basis')
        for key in ['opening_balance', 'closing_balance']:
            if key in src:
                money(src[key])
        sources[src['id']] = src
    return sources


def analyze(rows, inventory, links=None):
    sources = validate_sources(inventory)
    links = links or {}
    parsed = {}
    issues = []
    for raw in rows:
        row = dict(raw)
        rid = row.get('id')
        if not rid or rid in parsed:
            raise ValueError('Missing/duplicate ledger id')
        src = sources.get(row['source_id'])
        if not src:
            raise ValueError('Unknown source id for row ' + rid)
        for field in ['account_id', 'role', 'currency']:
            if row[field] != src[field]:
                raise ValueError('Row/source mismatch: ' + rid + ' ' + field)
        day = iso(row['date'])
        if not iso(src['start']) <= day <= iso(src['end']):
            raise ValueError('Row outside declared coverage: ' + rid)
        if row['status'] not in {'posted', 'pending'} or row['kind'] not in KINDS:
            raise ValueError('Invalid row status/kind: ' + rid)
        if not row.get('source_row'):
            raise ValueError('Source row/page reference required')
        row['amount'] = money(row['amount'])
        parsed[rid] = row
    excluded = {}
    for link in links.get('duplicates', []):
        if not link.get('evidence'):
            raise ValueError('Duplicate decision requires evidence')
        duplicate, original = link['duplicate'], link['original']
        if duplicate == original or duplicate in excluded:
            raise ValueError('Invalid duplicate mapping')
        if duplicate not in parsed or original not in parsed:
            raise ValueError('Duplicate row missing')
        a, b = parsed[duplicate], parsed[original]
        for key in ['account_id', 'role', 'date', 'amount', 'currency', 'status']:
            if a[key] != b[key]:
                raise ValueError('Duplicate records disagree: ' + key)
        excluded[duplicate] = original
    if any(original in excluded for original in excluded.values()):
        raise ValueError('Duplicate chains/cycles require a single canonical original')
    active = {key: row for key, row in parsed.items() if key not in excluded and row['status'] == 'posted'}
    transfer_ids, settled_card_ids, settlement_ids = set(), set(), set()
    def active_rows(ids):
        if len(ids) != len(set(ids)) or any(i not in active for i in ids):
            raise ValueError('Links require unique active posted row IDs')
        return [active[i] for i in ids]
    for link in links.get('transfers', []):
        if not link.get('evidence'):
            raise ValueError('Transfer link requires evidence')
        ids = link['rows']
        if len(ids) != 2:
            raise ValueError('Transfer requires two rows')
        a, b = active_rows(ids)
        if any(i in transfer_ids for i in ids):
            raise ValueError('Transfer row reused')
        if a['role'] != 'bank' or b['role'] != 'bank' or a['account_id'] == b['account_id']:
            raise ValueError('Transfer needs two distinct bank accounts')
        if a['currency'] != b['currency'] or a['amount'] + b['amount'] != ZERO or a['amount'] == 0:
            raise ValueError('Transfer amounts/currency do not match')
        if any(r['kind'] != 'internal_transfer' for r in [a, b]):
            raise ValueError('Confirmed transfer rows must have internal_transfer kind')
        transfer_ids.update(ids)
    for link in links.get('settlements', []):
        if not link.get('evidence'):
            raise ValueError('Settlement link requires statement evidence')
        bid, cids = link['bank_row'], link['card_rows']
        if not cids:
            raise ValueError('Settlement needs card rows')
        bank, *cards = active_rows([bid] + cids)
        if bid in settlement_ids or any(i in settled_card_ids for i in cids):
            raise ValueError('Settlement row reused')
        if bank['role'] != 'bank' or bank['kind'] != 'card_settlement' or any(r['role'] != 'card' for r in cards):
            raise ValueError('Settlement roles disagree')
        if len({r['account_id'] for r in cards}) != 1 or len({r['currency'] for r in [bank]+cards}) != 1:
            raise ValueError('Settlement requires one card account and currency')
        if sum((r['amount'] for r in cards), ZERO) != bank['amount']:
            raise ValueError('Settlement sum mismatch; partial bills need manual reconciliation')
        settlement_ids.add(bid)
        settled_card_ids.update(cids)
    candidate_map = defaultdict(list)
    provider_map = defaultdict(list)
    for rid, row in active.items():
        fingerprint = tuple(row[k] for k in ['account_id', 'role', 'date', 'amount', 'currency', 'description'])
        candidate_map[fingerprint].append(rid)
        if row.get('provider_id'):
            provider_map[(row['account_id'], row['provider_id'])].append(rid)
    candidates = {tuple(sorted(v)) for v in list(candidate_map.values())+list(provider_map.values()) if len(v)>1}
    months = {}
    def bucket(row):
        key = (row['date'][:7], row['currency'])
        if key not in months:
            months[key] = dict(month=key[0], currency=key[1], bank_in=ZERO, bank_out=ZERO,
                               bank_net=ZERO, external_in=ZERO, external_out=ZERO,
                               kinds=defaultdict(lambda: ZERO), economic=defaultdict(lambda: ZERO),
                               unclassified_abs=ZERO, unresolved_settlement_abs=ZERO,
                               unmatched_transfer_abs=ZERO, row_ids=[])
        return months[key]
    accounts = {}
    for rid, row in active.items():
        m = bucket(row)
        a = row['amount']
        m['row_ids'].append(rid)
        # All native-currency lenses retain source IDs. Economic values use
        # normalized date, so card exports must explicitly map their chosen basis.
        m['kinds'][row['role'] + ':' + row['kind']] += a
        if row['role'] == 'bank':
            key = (row['account_id'], row['currency'])
            accounts[key] = accounts.get(key, ZERO) + a
            m['bank_in' if a >= 0 else 'bank_out'] += abs(a)
            m['bank_net'] += a
            if rid not in transfer_ids:
                m['external_in' if a >= 0 else 'external_out'] += abs(a)
            if row['kind'] == 'card_settlement' and rid not in settlement_ids:
                m['unresolved_settlement_abs'] += abs(a)
                issues.append(dict(code='unmatched_card_settlement', rows=[rid], next_source='Matching card billing statement'))
            if row['kind'] == 'internal_transfer' and rid not in transfer_ids:
                m['unmatched_transfer_abs'] += abs(a)
                issues.append(dict(code='unmatched_transfer', rows=[rid], next_source='Counterpart account for these dates'))
        if row['kind'] in ECONOMIC:
            m['economic'][row['kind']] += a
        if row['kind'] == 'unclassified':
            m['unclassified_abs'] += abs(a)
        if row['role'] == 'card' and rid not in settled_card_ids:
            issues.append(dict(code='card_without_verified_bank_link', rows=[rid]))
    reconciliations = []
    for sid, src in sources.items():
        if not src['complete']:
            issues.append(dict(code='partial_source', source_id=sid))
        source_rows = [r for r in active.values() if r['source_id'] == sid]
        if not source_rows:
            issues.append(dict(code='no_posted_rows', source_id=sid, note='May be a genuinely empty statement; confirm coverage'))
        if src['role'] == 'bank' and {'opening_balance', 'closing_balance'} <= src.keys():
            # Duplicate evidence remains in its own source reconciliation, while
            # it is excluded once from consolidated totals.
            movements = sum((r['amount'] for r in parsed.values() if r['source_id']==sid and r['status']=='posted'), ZERO)
            expected = money(src['opening_balance']) + movements
            difference = money(src['closing_balance']) - expected
            reconciliations.append(dict(source_id=sid, expected_close=expected, reported_close=money(src['closing_balance']), difference=difference))
            if difference:
                issues.append(dict(code='balance_mismatch', source_id=sid, difference=difference))
    # Overlap is reported even when a few duplicates were resolved: the entire
    # overlap may not have been reconciled yet.
    source_list = list(sources.values())
    for i, a in enumerate(source_list):
        for b in source_list[i+1:]:
            if a['account_id']==b['account_id'] and a['currency']==b['currency'] and max(a['start'],b['start']) <= min(a['end'],b['end']):
                issues.append(dict(code='overlapping_source_ranges', sources=[a['id'],b['id']]))
    present = {s['account_id'] for s in sources.values()}
    missing = sorted(set(inventory.get('expected_accounts', [])) - present)
    return dict(scope='Observed normalized posted rows only. Coverage/links require review before broad conclusions.',
                date_basis='Bank posting dates and the explicitly mapped card date; do not treat as one accounting-profit calendar.',
                external_cash_note='Only verified own-bank transfer pairs are removed; unmatched asset/savings movements can remain in external gross amounts.',
                months=[months[k] for k in sorted(months)],
                accounts=[dict(account_id=k[0],currency=k[1],net_movement=v) for k,v in sorted(accounts.items())],
                row_counts=dict(input=len(parsed), posted_active=len(active), duplicates_excluded=len(excluded), pending=sum(r['status']=='pending' for r in parsed.values())),
                duplicate_candidates=[list(v) for v in sorted(candidates)], duplicate_decisions=excluded,
                reconciliations=reconciliations, issues=issues, missing_accounts=missing,
                sources=list(sources.values()))


def forecast(config):
    as_of, end = iso(config['as_of']), iso(config['end'])
    if end < as_of or (end-as_of).days > 366:
        raise ValueError('Forecast horizon must be 0–366 days after as_of')
    balances, thresholds = {}, {}
    for entry in config['balances']:
        key = (entry['account_id'], currency(entry['currency']))
        if key in balances:
            raise ValueError('Duplicate forecast balance')
        balances[key] = money(entry['amount'])
        thresholds[key] = money(entry.get('threshold', '0'))
    if not balances:
        raise ValueError('Forecast needs as-of balances')
    events = defaultdict(list)
    ids = set()
    for event in config.get('events', []):
        if not event.get('id') or event['id'] in ids:
            raise ValueError('Duplicate/missing forecast event id')
        ids.add(event['id'])
        day = iso(event['date'])
        key = (event['account_id'], currency(event['currency']))
        if key not in balances or not as_of < day <= end:
            raise ValueError('Event outside balances/horizon; as-of day already belongs in starting balance')
        if event['certainty'] not in {'confirmed', 'conditional'} or not event.get('evidence'):
            raise ValueError('Event needs certainty and evidence/assumption')
        events[day].append({**event, 'amount': money(event['amount'])})
    # Conservative: include all supplied outflows, even conditional; only
    # confirmed inflows. Scenario: all supplied events. Never invent a cadence.
    result = {}
    for scenario in ['conservative', 'with_conditional_inflows']:
        current = dict(balances)
        daily, breaches = [], []
        for key, value in current.items():
            if value < thresholds[key]:
                breaches.append(dict(date=as_of, account_id=key[0],currency=key[1],balance=value,reason='starting_balance'))
        day = as_of + timedelta(days=1)
        while day <= end:
            for key in current:
                selected = [e for e in events[day] if (e['account_id'],e['currency'])==key and (scenario=='with_conditional_inflows' or e['certainty']=='confirmed' or e['amount']<0)]
                # Outflows-first low point is a same-day timing stress, not a
                # claim about actual bank posting order.
                low = current[key] + sum((e['amount'] for e in selected if e['amount']<0), ZERO)
                current[key] += sum((e['amount'] for e in selected), ZERO)
                daily.append(dict(date=day,account_id=key[0],currency=key[1],closing_balance=current[key],outflows_first_low=low,event_ids=[e['id'] for e in selected]))
                if low < thresholds[key]:
                    breaches.append(dict(date=day,account_id=key[0],currency=key[1],balance=low,reason='outflows_first_stress'))
            day += timedelta(days=1)
        result[scenario] = dict(daily=daily,threshold_breaches=breaches)
    return dict(as_of=as_of,end=end,scope='Only explicit supplied accounts/events. No inferred recurring income or expenses.',
                timing_note='Daily closing balance plus a conservative outflows-first stress; actual intraday order is unknown.',scenarios=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    imp = sub.add_parser('import'); imp.add_argument('input'); imp.add_argument('--mapping', required=True); imp.add_argument('--out', required=True)
    ana = sub.add_parser('analyze'); ana.add_argument('input'); ana.add_argument('--sources', required=True); ana.add_argument('--links'); ana.add_argument('--out', required=True)
    fore = sub.add_parser('forecast'); fore.add_argument('input'); fore.add_argument('--out', required=True)
    args = parser.parse_args()
    if Path(args.out).exists():
        parser.error('Output already exists; choose a new revision filename')
    try:
        if args.command == 'import':
            rows = import_file(args.input, load_json(args.mapping))
            with Path(args.out).open('x',encoding='utf-8-sig',newline='') as stream:
                writer = csv.DictWriter(stream,fieldnames=FIELDS);writer.writeheader();writer.writerows(rows)
        elif args.command == 'analyze':
            with Path(args.input).open(encoding='utf-8-sig',newline='') as stream:
                result = analyze(csv.DictReader(stream),load_json(args.sources),load_json(args.links) if args.links else None)
            write_json(args.out,result)
        else:
            write_json(args.out,forecast(load_json(args.input)))
    except (ValueError, KeyError, OSError, csv.Error) as error:
        parser.exit(2, f'Cannot complete {args.command}: {error}\n')
    print('Created', args.out)


if __name__ == '__main__':
    main()
