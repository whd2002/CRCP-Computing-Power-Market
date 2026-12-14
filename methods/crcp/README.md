# CRCP — Proposed method

This directory implements concentrated-liquidity market initialization, cross-regional service matching, and final settlement for the proposed CRCP mechanism.

- `pool.py`: real/virtual reserves, equilibrium deposits, quotes, swaps, fee balances, and LP allocation.
- `mechanism.py`: seller submission, buyer feasibility/routing, external fallback, and participant accounting.
- `economics.py`: shortfall penalties, explicit counterfactual externality conventions, and LP utility.
- `ledger.py`: named-account C/M-Token transfers, opening balances, seller receipts, and conservation residuals.
- `routing.py`: sparse feasible-route lookup, per-pool quote reuse, rejection explanations, and slippage records.
- `counterfactual.py`: honest versus altered-report replay, utility externalities, and a deviation sweep API.

## Market lifecycle

`initialize(slot)` creates the pools, participant accounts, and named LP deposits. `submit_sellers()` quotes each offer, records provisional proceeds and fees, and creates its immutable economic terms in a seller receipt. `process_buyers()` chooses feasible routes and records real-asset transfers. `finalize(trades)` reverses unsold supply, records shortfall liabilities, and pays LPs pro rata. `run(slot)` coordinates these stages and exposes utility summaries and detailed diagnostics.

The ledger uses region/GPU-specific service assets. Virtual C/M reserves remain exclusively inside pricing calculations; they cannot be credited to a participant. External-cloud fallback is an outcome record rather than a fictitious transfer from an internal liquidity pool. Seller refund calculations use the original receipt, not the pool's final spot price.

## Named liquidity providers

CRCP accepts a mapping `lp_contributions[(time, region, gpu)] = {lp_identity: c_tokens}`. JSON configuration uses the equivalent string key `time:region:gpu`. Deposits must add up to prepared pool liquidity. The matching M-Token contribution follows the equilibrium formula. Individual final allocations and LP utilities use the same contribution shares.

## Counterfactual analysis

`compare_report(slot, role, identity, reported_quantity)` creates independent honest and altered-report market states. It returns honest utility, pre-externality utility, the externality charge, and post-charge deviation gain. `deviation_sweep` repeats this for explicit multipliers. These functions execute only when called; no strategic-deviation study was run. They evaluate a slot-level counterfactual and do not model strategic histories or enforce real-world fines.

## Detailed outputs

With `--audit`, figure programs export account postings, candidate rejection summaries, selected route details, seller settlement records, and unmatched-seller utility adjustments. Price histories include initialized, seller-submission, and buyer-execution states. Conservation residuals are calculated from real balances when the simulator is later run.

The [method document](../../docs/method.md) contains original Figures 2–7 and an equation-to-code map. The [implementation notes](../../docs/implementation-notes.md) explain fee segregation and other manuscript ambiguities. No execution or validation is claimed for this release.
