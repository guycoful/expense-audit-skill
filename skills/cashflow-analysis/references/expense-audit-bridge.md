# Cooperation contract

`expense-audit` is optional. It can collect original bank/card exports with the user's login and run the subscription-necessity interview. `cashflow-analysis` covers the wider picture, reconciliation, forecasts and improvement queue.

## Input handoff

Pass a small local object or equivalent text with:

- case folder and user-selected scope;
- objective and constraints already given;
- authorized account aliases/owners, not full account numbers;
- source inventory: file, provider, bank/card role, currency, posting/billing range, coverage/completeness;
- precise collection gap, e.g. “card C, April bill, merchants behind bank settlement B17”;
- recurring candidates with source row IDs, observed cadence and uncertainty;
- decisions already made and exact action authorizations, including expiry/scope.

Return original file paths and source metadata, not a flattened second financial ledger without provenance. Pass subscription findings as annotations keyed to transaction IDs. Keep the primary account/currency/amount/date/source-row records intact.

## Compatibility limits

The original `references/analyze_expenses.py` is a legacy recurring-charge helper. Its monthly-only dates and converted aggregates are not bank reconciliation evidence. Never use its outputs as a replacement for source rows. Read actual exports with the new mapped importer for full cash-flow analysis.

Existing `expense-audit` action approvals remain in force. A classification handoff is not a cancellation approval. Do not repeat login or intake if the same session already has the necessary authorized context.

If the companion is not installed, perform the file-based analysis and optionally guide manual export. Do not install it or require a bank integration just to make progress. If browser capabilities are restricted to visible UI, use export buttons and tables; no hidden endpoint, cookie or token workaround.

## Example collaboration

User provides a bank CSV with pay and a monthly card settlement. Cash-flow analysis produces cash movement and flags missing merchant detail. The user chooses assisted export. Expense audit helps obtain the matching card statement. Cash-flow analysis verifies the bank/card link. Expense audit asks about two recurring services and returns keep/cancel/downgrade decisions. Cash-flow analysis prepares dated net-impact actions, executes only specifically authorized supported changes and checks the next statement.

