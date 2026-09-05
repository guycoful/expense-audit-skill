# Synthetic walkthrough

All names, amounts and records in this folder are invented test data. No data came from the author's personal statements or recording.

From the skill folder, choose a private, existing output directory and new filenames:

`python scripts/cashflow.py import examples/bank-export.csv --mapping examples/mapping.json --out <private-dir>/imported.csv`

`python scripts/cashflow.py analyze examples/ledger.csv --sources examples/sources.json --links examples/links.json --out <private-dir>/analysis.json`

`python scripts/cashflow.py forecast examples/forecast.json --out <private-dir>/forecast-result.json`

## Expected analysis

Two bank accounts and one card cover April. Bank gross credits are 4,000 ILS and debits 1,500 ILS. The verified 500 ILS internal transfer reduces external credits to 3,500 and external debits to 1,000; net movement is 2,500. The accounts reconcile from combined opening 1,000 to combined closing 3,500.

Only 2,500 is earned income. Another 1,000 is financing, so the balance improvement is not entirely operating income. The 600 card settlement appears once in bank cash. Its card detail is 450 groceries + 200 subscription − 50 refund. Combined economic outlay net of refund, including the 400 direct utility charge, is 1,000. The pending 80 hold does not enter posted actuals.

The forecast for account A falls to −200 on May 3 before the May 10 salary restores it to 2,300. A requested but unconfirmed 300 refund appears only in the alternate inflow scenario. The 500 in account B is not automatically transferred or silently treated as available in A.

## Example useful response

“The upcoming bill creates a timing gap even though the period ends positive. Source: annual event on May 3, starting balance 3,000, bill 3,200, payday May 10. The conservative gap is 200. A possible refund could change it, but it is not confirmed. I can prepare a due-date request and compare the transition fees, or show the two-account picture for a decision you make. Separately, the 200 subscription is a review candidate; I need usage, dependencies and terms before recommending cancellation.”

This response does not call the loan earnings, claim the refund already arrived, cancel the subscription or move money. After specific authorization it can submit a supported provider request, verify status and track the eventual result.

