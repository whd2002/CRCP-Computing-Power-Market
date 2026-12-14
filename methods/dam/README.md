# DAM — Two-stage overbooking auction

This directory implements a source-informed adaptation of Wu et al.'s two-stage computing-resource auction ([DOI](https://doi.org/10.1109/TSC.2025.3621697), [public manuscript](https://arxiv.org/abs/2501.04507)).

`auction.py` provides participant sorting, pivotal restrictions, capacity-constrained knapsack selection, critical-price search, and reservation-overload estimation. `mechanism.py` chooses an overbooking rate, executes reservations against actual capacity, and runs a backup auction for residual demand.

`risk.py` implements common attendance/availability scenarios, overload probability, conditional buyer-failure probability, expected welfare, and expected auctioneer margin. `contracts.py` records reservation terms, fulfillment status, default/no-show transfers, exclusions, and participant utility adjustments. See [baseline research](../../docs/baselines.md) before using the code for comparative claims. No truthfulness guarantee is asserted for this adaptation.

## Reservation stage

Compatible GPU classes are auctioned separately. Buyer ranking uses average pair bids; a scalar bid is used where pair bids are absent. Pivotal indices restrict admitted participants, and a conservative quantity discretization feeds the 0–1 knapsack. Buyer critical prices and seller rewards are found through repeated allocation calls under altered bids or asks.

Each candidate overbooking rate is evaluated with the same pre-sampled scenarios. This avoids ranking candidates using different random demand realizations. Both maximum seller overload and maximum conditional buyer failure must satisfy configured thresholds. Expected welfare chooses among feasible rates; expected auctioneer margin must be nonnegative. These are the adaptation's explicit risk definitions, not all source-paper risk functions.

## Contracts and real-time execution

Reservation construction rejects individually unaffordable or loss-making terms. Realized capacity is taken from the supplied trace. Fulfilled contracts settle their buyer payment and seller reward; unfulfilled capacity commitments create configured seller-to-buyer compensation. The backup auction accepts residual demand against remaining actual capacity. Its transfers are separately identifiable by stage.

The contract-book API also represents buyer absence penalties, but the ordinary slot schema contains only observed requests and therefore does not randomly remove buyers during execution. The source's detailed volunteer mechanism is not inferred from missing data. Counterpart compensation is retained even when the defaulting seller has no completed trade.

## Inputs and outputs

Optional pair bids use `(buyer_id, seller_id)` keys in Python or `buyer|seller` keys in JSON. The scenario count, attendance and availability probabilities, risk thresholds, quantity quantum, and compensation rate are configurable. `--audit` exports overbooking candidates, expected risks/welfare, reservation status, excluded contracts, compensation transfers, and residual utility adjustments.

## Capacity selection and price-search detail

`selection.py` combines conservative quantity discretization with a Pareto-frontier 0–1 allocation routine. A state is removed only if another uses no more grid capacity and supplies at least as much value. Reports retain selected real quantity, reserved grid quantity, unused capacity, frontier size, and allocation value, exposing discretization and search costs.

Buyer critical-price searches respect pair bids, budgets, and local cloud caps. Their winning predicate retains the selected seller, rather than treating a switch of counterparty as the same contract. Final lower/upper search bounds and iteration counts are recorded. These searches remain independent adaptations; a binary search alone does not establish allocation monotonicity or truthfulness.

Each report identifies its GPU class and reservation-rate or backup context, distinguishing candidate allocations from contracts selected for actual execution.
