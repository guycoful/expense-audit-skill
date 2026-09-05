# Context without an interrogation

Start with what the user already provided. Reuse earlier answers in this case.

Suggested opening in Hebrew: “כדי להתאים את הניתוח: מה היית רוצה לשפר כרגע, האם זה חשבון אישי/משותף/עסקי, והאם ההכנסה שלך קבועה או משתנה ? אם יש הוצאה גדולה בקרוב או משהו שחשוב לך לשמור עליו, תציין גם אותו. אפשר להתחיל עם הקובץ שכבר שלחת.”

Do not ask for every item below at once. Ask the next question only when it changes an interpretation or action.

## Minimum useful context

- Goal: avoid an overdraft, stabilize a volatile month, understand spending, reduce a specific cost or fund a known commitment.
- Scope: individual, shared household, self-employed activity or business. Keep household and business views distinguishable.
- Income pattern and timing: regular paydays, irregular invoices, known interruptions. Do not infer current employment from historical payroll.
- Constraints: protected essentials, client/system dependencies, dates that cannot move, and the user's priorities.
- Source map: account/card aliases, owner-authorized scope, settlement account, currency, exact period. Full account/card numbers are unnecessary.

Optional later context: upcoming annual bills, existing debt terms, dependants' needs expressed by the user, support arrangements, savings the user considers available, cash spending, expense reimbursements, revenue cycle, tax reserves for a business. Do not infer taxes from deposit totals.

Allow “unknown”, “prefer not to say” and estimates. Mark estimates and their date. Do not ask for ID numbers, passwords, full card numbers, account credentials or unrelated health details.

## Coverage-driven collection

Maintain `sources.json`: one row per export with account and period, including a `complete` flag and its basis. Mark whether completeness comes from provider statement metadata or the user's declaration. List expected-but-missing sources separately. A file's first and last transaction are not proof that its statement covers every day in between.

Request by expected value:

1. Large unexplained card settlement → that card's **billing** statement and matching period.
2. Apparent own-account transfers → the counterpart account for the same dates, with only relevant neighboring dates when needed.
3. Debt-service burden → schedule or statement with principal outstanding, interest, remaining term, fees and due date.
4. Seasonal/annual claim → additional months, including prior renewal periods. No annualized “actual saving” from a single charge.
5. Irregular business receipts → invoice/payment status or receipts, only for the authorized business scope.

For each request: what is missing, why it matters, precise source/range, acceptable format, what you can still conclude without it. Do not repeat a declined request unless a new material reason arises.

## Collection choices

Files first. CSV/XLSX are preferable for numbers. PDF or screen capture can fill gaps. Preserve the originals and page/row references. Password-protected files should be unlocked by the user without storing the password.

When the user wants browser assistance, inspect available browser capabilities. Let the user log in and confirm completion; avoid capturing credentials. Use navigation, visible tables and provider export controls permitted by the host. Do not require an API, MCP bank connector, scraping bypass, hidden state or credential extraction. Stop automated attempts after two concrete failures for that source and offer a manual export while continuing other available work.

For a joint review, establish authorized scope for each person's data. Do not imply that one person's login grants access to every family member's private account. Share reports only with the user-selected recipients and authorization.

