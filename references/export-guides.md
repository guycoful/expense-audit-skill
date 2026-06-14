# Per-source export guide

For each source: URL, navigation path to the transactions screen, and how to download an export. Used both by the agent in Mode A and as a manual fallback. You access only your own personal area; you log in yourself.

## Visa Cal
- URL: https://www.cal-online.co.il
- Login: personal area (your password/OTP only)
- Navigate: transactions and statements → transaction detail → pick card
- Range: month by month, or "recent charges". For a yearly export, iterate month by month (the site limits the range)
- Export: Excel button above the transactions table
- Save as: `cal_<YYYY-MM-DD>.xlsx`

## Max
- URL: https://www.max.co.il
- Login: personal area
- Navigate: my cards → transaction detail
- Range: monthly billing selector; there is an annual-summary screen
- Export: Excel icon above the table
- Save as: `max_<YYYY-MM-DD>.xlsx`

## Isracard
- URL: https://www.isracard.co.il
- Login: personal area
- Navigate: transactions and charges → pick card and month
- Export: "export to Excel" button
- Save as: `isracard_<YYYY-MM-DD>.xlsx`

## PayPal
- URL: https://www.paypal.com → Activity → Statements → Custom
- Range: up to 12 months in one request, CSV format
- Save as: `paypal_<YYYY-MM-DD>.csv`

## RiseUp (account aggregator)
- An aggregator that centralizes transactions from your linked accounts and cards, with categories. Useful for direct bank-account standing orders that don't appear on cards.
- Export via the cashflow/transactions screen if available, or request a data export from support.
- Save as: `riseup_<YYYY-MM-DD>.<ext>`

## Parsing tips (Mode B)
- Israeli credit files arrive with header rows on top (card details, range). Skip to the real header row.
- Common columns: transaction date, charge date, merchant name, transaction amount, charge amount, currency, notes.
- FX transactions: keep both the source amount (e.g. USD) and the local charge amount.
- Encoding: older CSVs may be Windows-1255. In pandas try utf-8 then cp1255.
