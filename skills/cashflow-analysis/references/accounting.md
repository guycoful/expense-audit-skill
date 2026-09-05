# Reconciliation and interpretation

## Three lenses

1. **Bank cash**: posted bank rows by bank posting date, account and currency. Opening balance plus signed movements should equal closing balance for a declared complete interval. Cash flows are not profit.
2. **Economic purpose**: expense/income categories, with loans, repayments, asset movements and unknown items separately visible. Card purchases explain consumption; bank settlements explain when cash leaves. Keep these calendars distinct.
3. **Decisions and commitments**: what the user wanted, what funded it, contractual future amounts and outcomes. Noncash benefits can matter even without revenue.

## Linking rules

Duplicate exports: use provider transaction ID **scoped to account/provider**, or corroborated source identity and row content. Date + amount + merchant is only a candidate, even on the same card. Preserve both real purchases when two identical purchases happened. Verified suppression keeps `duplicate_of` provenance and checks matching account, date, amount and currency.

Bank ↔ card: link the bank settlement to a statement group including purchases, refunds, fees and installment amounts. Require amount/currency agreement and evidence that these rows belong to that bill. The exact amount alone is not enough to confirm the relationship. The bank cash lens keeps the debit once. The consumption lens uses the card rows once. If detail is missing, report unresolved settlement cash separately; do not label the bill “shopping”. A part-paid bill stays unresolved in this engine until a supported allocation is supplied.

Transfers: two own bank accounts, opposite amounts, same currency, plausible dates and owner-confirmed relationship. The engine removes verified pairs from consolidated external gross cash, while preserving each account's movements. Unmatched transfers stay visible and flagged. For FX transfers, keep separate currencies and reconcile both legs plus fees outside the same-currency matcher; do not force equal numbers.

Wallets/PayPal: establish whether the source is merchant detail or another asset account. A top-up is not spending on top of the linked purchase. The basic engine accepts only bank/card row roles; do not feed aggregator or wallet rows directly until an agent has mapped their role and verified duplication/funding relationships.

Refunds/reimbursements: retain date, sign and source. Link to the original event for event-level net cost, preserving cash in its real month. Shared-cost payments do not automatically become revenue. Do not assume household ownership percentages; keep joint expenses joint unless an allocation is given.

Installments: use each statement's actually billed amount in its period, never multiply the full purchase by the installment count. Future installments go into a separate forecast once their dates and amounts are known. Treat a credit-card repayment plan as debt and avoid treating a reversed original settlement as new operating income.

Pending authorizations: exclude from posted actuals; show separately if relevant to near-term planning. Do not add pending and posted versions. A pending amount is not an executed expense.

Savings withdrawals and pension proceeds: distinguish principal, interest, fees and withheld taxes only where supported. Gross proceeds are not recurring earnings. Do not recommend pension liquidation from a cash-flow table.

Debt: receipts are financing; payments contain principal/interest/fees if the source specifies them. A larger new loan refinancing an old one is not increased income. Original loan sums across years are not debt outstanding. Lower installments can mean higher total cost and longer exposure.

## Numbers that are easy to misstate

- A salary containing two pay periods or a bonus is not the recurring monthly baseline.
- Annual fees need a cash-payment view and optionally a monthly accrual/provision view; never add both to total cost.
- Days in overdraft need balances over time and complete coverage. An average over transaction rows is not a time-weighted average balance.
- Account balances are not net worth. Credit limits are not assets. Restricted savings are not freely available cash.
- A household surplus differs from a business accounting profit. Inventory, VAT/sales tax, receivables, depreciation and loan principal need different treatment; do not invent them from merchant names.
- Keep native-currency totals separate unless settled base-currency amounts or dated, sourced FX conversions exist. Preserve the original amount and conversion provenance.
- Use exact decimal arithmetic. A bank balance displayed with one decimal does not justify claiming a reconciliation accurate to a cent.
- Missing categories, months or accounts need an amount/count-based quality explanation. The unknown share is a coverage signal, not a reason to force a label.

## Insight checks

Compare equivalent full periods. With partial periods, state dates and do not silently extrapolate. Separate facts, hypotheses and user judgement. Before claiming an expense “caused” debt, examine timing, simultaneous changes and other missing accounts.

Useful patterns include cash shortfalls before payday despite a positive month; outflows sustained by financing; late reimbursements; repeated annual surprises; unused subscriptions after checking dependencies; business spending with no corresponding known receipts; and a material difference between gross shared payments and personal cost. Investigate rather than presuppose each pattern.

