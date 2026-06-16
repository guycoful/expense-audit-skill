---
name: expense-audit
description: >-
  Subscription and recurring-expense auditor. Maps all fixed expenses from your
  own credit-card and bank exports, identifies recurring charges, runs an
  interactive necessity interview, and maintains a live subscriptions table with
  monthly updates. Includes semi-autonomous browser collection (Playwright) with
  human approval for every state-changing click, Gmail enrichment, and SMS
  capture from a linked phone. Hebrew/Israeli context (Cal, Max, Isracard,
  PayPal, RiseUp) but the method generalizes to any provider.
  Triggers: "expense audit", "subscription review", "map my expenses".
---

# expense-audit: subscription and expense auditor

Goal: full control over your fixed expenses. Map, decide, maintain.

> ⚖️ **Legal / scope:** This skill operates only on **your own accounts**, accessed by **you**. You type every password and OTP yourself. Use it to review your own financial data. Respect each provider's terms of service. Do not use it to access anyone else's accounts.

## Files and locations
- Raw exports: `outputs/expenses/raw/`
- Live table: `outputs/expenses/subscriptions.md`
- Per-site export guide: `references/export-guides.md`
- Add `outputs/expenses/` to `.gitignore`. Financial data never goes into git.
- Security gotcha: Playwright `browser_evaluate`/`browser_take_screenshot` with `filename` save to the cwd, not to `raw/`. Move them to `outputs/expenses/raw/` and verify `git check-ignore` after every run.

## 🚨 Iron rules (non-negotiable)
1. **Passwords and OTP belong to the user only.** The agent never types, reads, or stores credentials. At a login page: stop, ask the user to log in inside the browser window, continue only after they confirm they are in.
2. **In a financial interface, only navigation, reading, and file download are autonomous.** Every other click (submit, confirm, settings change, cancel a subscription) stops for the user's explicit per-click approval before the click.
3. **Never, without per-click approval:** payment, transfer, changing personal details, an actual cancellation.
4. **Zero guessing.** An unidentified charge is marked "unidentified", never given an invented name. An unverified tier/plan is marked "unverified".
5. **Every recommendation is accountable:** decision + deadline (before the renewal date) + annual impact.
6. **Annual charges:** first mapping always covers 12-13 months back. Never less.

## Mode A: assisted collection (semi-autonomous)
For each source:
1. Open the source site with Playwright (`browser_navigate`). URLs and nav paths in `references/export-guides.md`.
2. At login: stop and tell the user. The user logs in (password + OTP). Continue only after their confirmation.
3. Navigate autonomously to the transactions screen, pick a 12-13 month range (first run) or last month (monthly update), and download the export (xlsx/csv).
4. Move the file to `outputs/expenses/raw/` with a clear name: `<source>_<YYYY-MM-DD>.<ext>`.
5. If a site blocks automation or fails twice: stop, give the user manual download instructions from `references/export-guides.md`, and continue from the file they download. Do not fight the site.

## Mode B: mapping
1. Read all files from `raw/` with python/pandas. Israeli formats vary, so detect columns dynamically by header (transaction date, merchant name, charge amount, source currency). Do not build a rigid parser.
2. Normalize merchant names (e.g. "ACME SUBSCRIPTION" and "ACME INC" = one vendor).
3. Identify recurring charges: group by normalized vendor + check periodicity (monthly/annual). **Amount tolerance up to 10% for foreign-currency charges** because the FX rate changes the local amount each month. Match by vendor + periodicity, not by identical amount.
4. Categorize (a local tax-category skill can help with deductions).
5. Unidentified recurring charge ? Search Gmail (`search_threads` by vendor name or amount) for receipts and charge confirmations to identify the service and tier. Gmail is enrichment only, not a primary source.
6. Write/update `outputs/expenses/subscriptions.md` sorted by annual cost, with columns: vendor, category, monthly cost, annual cost, currency, payment source, est. renewal date, **who depends on it** (a paying client / a live system, etc.), **generates income** (yes/no + how much), status, decision.

Critical columns: "who depends on it" prevents a blind cancellation from taking down a live system or a paying client. "generates income" makes the decision ROI-per-subscription, not cost alone.

## Mode C: necessity interview (interactive)
1. Go subscription by subscription, most expensive first. For each, ask the user:
   - When did you last use it ?
   - What does it give that another tool on the list doesn't ? (spot overlaps)
   - Which client or live system depends on it ?
   - Does it generate income ? How much ?
2. Propose one of five decisions: **cancel / downgrade / switch to annual / bill the client / keep**. A subscription serving a paying project isn't cancelled, it's billed to the client.
3. Update the table and summarize: total expected annual saving + action list, each action with a deadline before its renewal date.
4. Offer calendar reminders 14 days before each annual renewal (with approval).
5. Actual cancellation: navigating to the cancel page is allowed, but the click on "cancel" is the user's, or by explicit per-click approval (iron rule 2).

## Mode D: SMS capture from a linked phone
Goal: early detection of a new charge between monthly updates.
1. Check what's actually available, don't assume: is a phone-link desktop app installed and synced ? Is the phone Android (then a web SMS interface is fully controllable via Playwright and preferable) ?
2. Pull messages from credit-card-company senders and extract vendor, amount, date.
3. Cross-check against `subscriptions.md`: a charge from a vendor not on the list = alert the user.
4. SMS complements the export, it doesn't replace it. The export stays the source of truth.

## Mode E: monthly update
1. Run mode A on the last month only (or take a manual file) + cross-check SMS from mode D if available.
2. Compare to `subscriptions.md` and report: new subscriptions, price increases beyond the FX tolerance, annual renewals in the next 45 days, subscriptions marked "cancel" still being charged.
3. Update the table and the "updated" date.
4. Standing reminder at the end of each report: **a new subscription enters only if an existing one leaves.**

## Method: reading your data directly (the fast path)

Manual export from a credit-card site often omits the merchant name (a "bank charges summary" gives only date/card/amount). The richer path, once the user has logged in manually:

1. The provider's web app loads your data by calling its own internal JSON endpoints. After **you** log in, the agent can read **your** data from the same endpoints using `fetch` from inside the page (`browser_evaluate`, `credentials:"include"`), exactly as the site itself does on your behalf.
2. Discover the request shape generically with `browser_network_requests` + `browser_network_request` (method, body, headers) — don't hardcode provider-specific endpoints.
3. Cookie-based sites need no token capture; `credentials:"include"` is enough. Token-based sites use a short-lived session token that the page already holds after login.
4. Responses are often deeply nested. A generic deep-walk that collects any object with a merchant/amount field, de-duplicated by a transaction id, is more robust than a per-provider parser.

**Security note (consistent with iron rule 1):** the password and OTP are never exposed — the user types them. A session token, if used, is temporary, read in-memory for the API call only, never written to a file, and never printed into permanent outputs. The agent never opens a session by itself; it only reads after the user is logged in.

## Mode F: household cash-flow audit

Goal: find where the household's money actually goes. A different cut from Mode B (which covers only recurring subscriptions): a full categorization of **all** spending, per person, plus the top merchants.

**Input:** all bank accounts and all credit cards of both partners.

**Extra iron rules for Mode F:**
1. **Each partner's consent (hard rule):** each partner types their own passwords and OTP themselves, at every login, with explicit consent before collection. No credentials are stored for anyone. Same model as iron rule 1.
2. **No double counting (hard rule):** a charge can appear both in a card export and in an aggregator's feed. Pick one source of truth per transaction: card transactions from the cards, direct bank charges only from the bank/aggregator. De-duplicate by amount + date + last-4 before aggregating.

**Processing:**
1. Collect (Mode A) from every source of both partners. Tag each source to its owner.
2. Map each transaction to a category by merchant name. Use ~13 categories (not 7, so "other" doesn't swallow 30-40%): groceries, restaurants & cafes, car & fuel, housing & municipal tax, utilities, telecom, loans, insurance, health & pharmacy, education & kids, shopping, entertainment, other.
3. Maintain a `merchant -> category` map (`outputs/expenses/merchant_categories.md`) that grows each run.
4. **Report the share of spending that fell into "other" as a quality metric.** Above 15% = extend the mapping table.

**Output 1: category table** (`outputs/expenses/household_cashflow.md`)

| category | partner 1 | partner 2 | shared | total |

Use a "shared" column for the joint account. Do not force a 50/50 split; what's shared stays shared.

**Output 2: top 20 merchants**

| merchant | annual amount |

Sorted descending. This reveals where the money actually goes, not just subscriptions.

**Focus:** Mode F is read-only over the data. No budgeting logic (targets, alerts). Full budgeting belongs in a separate budget skill, not here.

## Companion tools
- A local tax-category skill for deduction percentages.
- Gmail (read) for enrichment and identification.
- Playwright for modes A and D.
- `references/analyze_expenses.py`: merges all JSON files from `raw/`, converts FX, identifies recurring charges. Run: `python references/analyze_expenses.py`.
