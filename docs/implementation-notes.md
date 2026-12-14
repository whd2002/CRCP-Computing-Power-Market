# Implementation scope, choices, and unresolved details

This document records decisions that materially affect scientific interpretation. The release was written without running experiments, training, tests, compilation, or code-validation commands, as requested.

## Relationship to the manuscript

The code is an implementation draft derived from the supplied manuscript, not the authors' original experimental artifact. Original data, preprocessing scripts, hyperparameters, trained models, and result arrays were not supplied. All result images are direct PDF crops. All numeric claims in the README are explicitly attributed to the manuscript. Computed outputs, if produced later, are written to a separate ignored `results/` directory.

## CRCP accounting choices

1. **Fees:** equations (23) and (30) add fees to the monetary reserve, while the discussion otherwise treats the concentrated-liquidity product as fixed. This implementation keeps fees in a separate balance and distributes them at finalization, preserving the pricing invariant. It is not the literal fee-compounding version of those two equations.
2. **Bounds:** real reserves limit exchanges; virtual reserves cannot be withdrawn. The code checks real reserve availability rather than clipping a computed price after an infeasible trade.
3. **Boundary text:** the prose before (17) associates zero real M-Tokens with the upper price, while the reserve formulas associate that state with the lower price. Implementation follows equations (10), (14), (15), and (18).
4. **Settlement units:** the manuscript describes a refund of `C_return + F_return` C-Tokens even though fees are M-Tokens. Code returns unsold C-Tokens and monetary fee refunds in their respective units.
5. **LP delivery:** LP reserves contribute depth. Anonymous LP service is not directly scheduled without a corresponding explicit seller offer. Named LP contributions can be supplied to CRCP and are accounted for individually throughout initialization and finalization. Without named contributions, one aggregate LP per pool is used.
6. **Atomic orders:** requests are matched to a single seller, without splitting across providers. Seller orders that exceed pool monetary capacity are rejected in full. No extra liquidity is silently minted to accept them.
7. **External fallback:** unmatched demand is counted as cloud demand at the local upper price. This is an accounting outcome; cloud billing and end-user credit are outside the simulation.

## Penalties and theoretical claims

Shortfall penalties follow (39) with β > 1. The code exposes externality penalties using honest and misreported utility vectors supplied by the caller. Equations (42) and (45) label `honest utility − reported utility` as the deviator's profit; the text's gain interpretation suggests the opposite sign. The function provides `literal` and `deviation_gain` conventions explicitly. Standard honest-order experiments do not call a counterfactual penalty without the required counterfactual run.

The manuscript's statements about unique dominant strategies are theoretical claims. This implementation does not purport to prove them. Equality cases, counterfactual observability, enforcement, and the fee convention all require additional author clarification before stronger software-level guarantees can be asserted.

## Metrics

- Completion is completed **C-Token volume / total requested C-Token volume**, including external fallback demand in the denominator; it is not a count of accepted orders.
- HHI uses squared **normalized market shares**, separately for buyers and sellers. Equation (47) displays volumes without an explicit denominator even though the prose defines market shares. Raw HHI values are returned; displayed paper-normalized HHI needs a supplied reference constant.
- Buyer utility uses the buyer's local cloud price as its fallback benchmark. Equation (37)'s indices can also be read as the destination pool price; this choice is exposed here.
- Seller utility includes realized proceeds net of seller fees minus the acquisition-price value of sold service. In ordinary honest traces, shortfall penalties are zero. Unmatched seller penalties and DAM compensation liabilities are retained as utility adjustments and included in experiment summaries, even when a seller has no completed trade.
- Runtime outputs include per-buyer processing and end-to-end amortized slot cost. Baseline price optimization and pool initialization are included only in the latter. Comparing only buyer-loop times would omit important work.

## Figure-specific assumptions

**Figure 8(d):** the paper does not specify the attacker's order placement, arbitrage response, target persistence, chosen pool, or exact normalization. `experiments/manipulation.py` implements a declared replay proxy: expand selected-pool buyer demand for upward attacks or seller supply for downward attacks, rerun the mechanism, and search for a terminal target price. Added payments or opportunity-cost capacity approximate attack capital. Binary search assumes a monotone response that can fail in discrete auctions; results are not global minimum attack costs. Unreachable targets are missing values, never invented zero-cost attacks. The pool class also provides a direct single-pool AMM capital formula, which is not mislabeled as whole-network adversarial cost.

**Figure 9:** scales below one sample identities without replacement; scales above one clone sampled identities with new names. Link realizations follow original identities and LP liquidity scales proportionally. This is a reproducible scaling convention, not proof of the source paper's exact sampling protocol. At 1.0× the original trace is retained.

**Figure 10:** shocks affect a chosen pool in every supplied hourly slot; pools still reset per slot as in the mechanism. Recovery is measured within each slot against equation (18), using a 5% band that must hold for the remaining recorded prices. Concatenated plotting progress is descriptive and should not be mistaken for a single continuous AMM spanning all 168 pool resets.

**Figure 11:** preferences persist per identity across the horizon. The objective maximizes rate benefits by subtracting normalized rates. Section VI-E's phrase “favors low transmission rate” conflicts with that objective; code follows the mathematical direction.

## Baseline fidelity

GTA and CTF are architecture-level adaptations supported by confirmed metadata and abstracts. DAM is informed by the accessible source algorithm text. Pair-specific bids, seller availability, conditional buyer failure, and compensation accounting are now implemented, but its risk distribution and compensation rule remain explicit adaptations rather than recovered original parameters. None is official author code. CTF requires a checkpoint trained against the same state/action conventions; untrained random weights are never silently substituted. Full-text availability and code-search evidence are recorded in [baseline research](baselines.md).

## Expanded method execution

CRCP now runs separate initialization, seller submission, buyer routing, and finalization phases. Every real-asset movement has paired account entries; virtual reserves are excluded. Sparse routing indexes avoid scanning disconnected seller pairs, and same-pool quotes are reused within a buyer decision. Seller receipts preserve original terms for proportional reversals. Shortfall liabilities can produce negative seller monetary balances; these are recorded obligations, not a modeled collateral-enforcement system. Counterfactual replay is a separate explicitly invoked analysis and is not run by default.

GTA records sampled unilateral regret in addition to price changes and stops separately on stationarity, cycles, or iteration limits. Adaptive grid refinement and affordability breakpoints improve the search without claiming a continuous Nash-equilibrium certificate. Warm starts are opt-in, so an hourly experiment does not silently inherit previous prices.

DAM partitions incompatible GPU classes before sorting participants. It uses the same attendance and capacity realizations for every candidate overbooking rate. Conditional failure probabilities refer to attended buyers; realized execution uses the supplied trace, not a fresh simulated population. Contracts failing IR, affordability, or per-contract nonnegative margin are excluded. Capacity defaults incur configurable compensation; no-show handling is exposed by the contract book but not applied to absent participants that do not appear in the slot schema.

CTF supports raw and monotone-envelope contract decoders. New checkpoints use full contract payments and reserve the entire chosen allocation; only requested service counts toward completed demand. Extra reserved service appears in the audit log. Legacy checkpoints retain an explicitly labeled unit-price mode. Type values can be supplied per buyer; otherwise the buyer bid is used as the adapter's type proxy. The preference score compares feasible sellers after within-menu type-utility maximization. These demand restrictions and cross-provider choices are additional modeling assumptions beyond unconstrained contract self-selection.

The trace-conditioned CTF learning environment is a finite-horizon decision model with exogenous next states. It is not a physical GPU scheduler or a general online market simulator. Online training means collecting policy experience from supplied chronological states. Resume restores model, target, optimizer, and update state; it starts a fresh replay buffer and is not a bitwise continuation of prior random-number streams.

## Computational limits

This Python implementation prioritizes an inspectable specification. Buyer-seller scans, finite-grid best responses, repeated critical-price auctions, and sparse knapsack states can be expensive at full EUA scale. No subsecond throughput or practical full-trace scalability is claimed for this unexecuted draft. Indexing, vectorization, and specialized optimizers can be added after the requested initial implementation is reviewed and execution is authorized.
