# Verification report: cashflow-analysis beta

Verified on 2026-09-05. All financial data in these checks is invented.

## Automated distribution E2E

`python -m unittest discover -s tests` passes 25 tests locally. `tests/test_e2e.py` builds a new distribution ZIP, extracts it into an isolated folder and executes the packaged CLI. It imports three CSV exports, checks original amounts and pending status, applies explicit synthetic classification/link decisions, reconciles two banks and one card, forecasts a dated shortfall and prepares/checks an actionable request. It also verifies that existing outputs cannot be overwritten and an approved action cannot silently remain idle.

Expected results: bank net movement 2,500 ILS; earned income 2,500 ILS with another 1,000 recorded as financing; economic expenses 1,050 less refund 50; pending hold excluded; forecast reaches -200 on May 3 before May 10 payday. The mapping explicitly declares sign conventions and source-status mappings. Classification and reconciliation links are fixture ground truth, not a benchmark of autonomous extraction.

## Agent-operated browser execution

The implementation agent reviewed the invented subscription at a loopback-only provider created by `tests/mock_provider.py`, selected its visible cancellation control and re-read the visible result. Before submission: active plan at 200 ILS/month, no cancellation fee, no refund, no data deletion or dependent services in this invented scenario. After submission: cancelled effective May 1 and receipt DEMO-CANCEL-001. The server recorded one submission. See [synthetic receipt](synthetic-browser-receipt.json).

The resulting local action record passed the packaged check_actions CLI with the exact verified claim and zero realized savings. Initial browser-call parameter errors produced no provider submission; the supported numeric element-index call completed the action. This was an agent-operated controlled demonstration, not an independent model evaluation.

To reproduce the browser portion, run `python tests/mock_provider.py --out <new-private-test-folder>` and open the loopback URL it prints. Use a fresh output folder for a new run. Only invented records belong in this test. Review active terms, click the cancellation button once and verify both UI status and the saved receipt.

## What is not established

No real bank or merchant was contacted. No live cancellation, payment, transfer or real saving was tested. Real provider layouts, MFA, permissions, PDF/OCR quality, arbitrary bank formats, autonomous interpretation and every supported host still need pilot validation. The skill gives the host agent a workflow; it cannot guarantee model compliance. The state checker validates records, not truth or consent. A recorded contract reduction is not realized savings.

GitHub Actions runs the automated suite and creates installable ZIPs on Windows and Linux. Inspect the actual workflow result for the commit being installed.
