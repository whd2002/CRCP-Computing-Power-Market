# GTA — Noncooperative provider pricing

This directory implements a finite-grid best-response market inspired by the noncooperative branch of Rahman et al.'s *Symbiotic Resource Pricing in the Computing Continuum Era* ([DOI](https://doi.org/10.1109/TMC.2025.3542017)).

Each provider chooses a price to maximize its allocated-volume profit while other prices remain fixed. Buyers share CRCP's service compatibility, link-rate, budget, and weighted routing rules. `converged` reports whether the iteration tolerance was reached; hitting the iteration limit is not labeled an equilibrium.

`game.py` contains the strategic model and solver; `mechanism.py` integrates the resulting prices with common trade accounting. This is an independent adaptation, not official source code. The original paper's exact demand and update equations were not available in the supplied material. See [source research](../../docs/baselines.md) for the evidence and fidelity boundary.

## Capacity-coupled allocation

The game builds feasible edges once from GPU compatibility, observed service capacity, and communication requirements. Each price vector is evaluated by replaying deterministic buyer decisions against fresh capacity balances. A provider's price affects which buyers choose it and how much capacity remains for later buyers, so best-response payoffs are evaluated through the allocation rule rather than a fixed external demand curve.

## Best-response search

The search combines a uniform bounded grid, each reachable buyer's budget/bid/cloud-price breakpoint, and local refinements around the best sampled value. The current price is retained as a candidate, avoiding moves to a worse sampled payoff. Damping and warm starts are explicit constructor options. Warm starts are disabled by default.

## Stopping and diagnostics

The solver records each round's maximum price change, maximum sampled unilateral regret, total provider profit, matched-buyer count, and allocation-evaluation count. It distinguishes `sampled_best_response_stationary`, `price_cycle`, and `iteration_limit`. The provider-outcome table contains final price, allocated volume, sampled regret, and termination status. Sampled stationarity does not certify a Nash equilibrium over all real-valued prices.

Use `--method-config configs/methods.json --audit` with a figure entry point to configure and export these details. The module contains no automatic training, simulation, or validation run on import.

## Switching prices and repeated allocations

`response.py` derives prices where a buyer's cost/communication score becomes equal across two providers. The search includes these switching prices and adjacent floating-point values to represent deterministic tie breaking. Affordability thresholds and grid refinements remain candidates. Set `score_breakpoints=false` for an explicit ablation.

A bounded slot-local cache stores exact price-vector allocations and returns copies. Cache hits and actual allocation evaluations are reported separately; cached results are not reused across different slots. Final response reports include searched-price count, current and best sampled profits, and profitable sampled deviations.

Provider market reports distinguish capacity, allocated and unused volume, utilization, revenue, profit, served buyers, and cross-regional volume. These records explain the resulting prices rather than reporting only a scalar price vector.
