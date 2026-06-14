# expense-audit

A Claude Code skill that maps your subscriptions and recurring expenses, finds what you forgot you pay for, and helps you decide what to cancel — **without ever handing your bank password to a third party.**

## The difference: you keep the keys

Most financial tools ask you to hand over your bank password and log in on your behalf. This skill is the opposite:

- **You type every password and OTP yourself.** The agent never sees them and never stores them.
- The agent opens the browser and reads your data, but **it never opens a session by itself** — only after you are logged in.
- **Every action that changes something stops and waits for your approval** before it happens. Reading is autonomous; cancelling, paying, or changing anything is not.

It works only on **your own accounts**, accessed by **you**. It's a personal audit tool, not a way to access anyone else's data.

## What it does

1. **Collects** a year of transactions from your credit-card and account exports (assisted, in the browser).
2. **Maps** recurring charges — grouping by vendor and periodicity, with FX tolerance so a USD subscription billed in a local currency is still recognized as one subscription.
3. **Interviews** you subscription by subscription: when did you last use it, what does it give that another tool doesn't, cancel or keep ?
4. **Maintains** a live subscriptions table and a monthly update that flags new charges, price hikes, and upcoming renewals.

It catches the things a dashboard misses: overlapping tools doing the same job, dead subscriptions billed months after you stopped using them, and the one tool you were sure was essential.

## Files

- `SKILL.md` — the skill (5 modes, iron rules, the method).
- `references/export-guides.md` — how to export your transactions from each source.
- `references/analyze_expenses.py` — merges raw exports, converts FX, identifies recurring charges.

## Install

Copy the folder into your Claude Code skills directory, then trigger with "expense audit" / "subscription review" / "map my expenses".

## Legal

Use only on your own accounts. You log in yourself. Respect each provider's terms of service. This tool reads your own financial data to help you control your own spending.

## License

MIT
