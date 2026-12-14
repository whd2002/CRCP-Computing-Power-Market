# CRCP mechanism and equation map

This document explains the proposed method, links its equations to source code, and preserves the original explanatory figures.

## Tokenized computing services

One C-Token represents one standard server-hour within a GPU class. Configuration conversion factor α maps companion-resource differences to standardized capacity. M-Tokens represent CNY. Different GPU classes are not interchangeable; the market contains a separate pool for each `(region, gpu)` pair.

![Original Figure 2: selling and buying](../assets/paper/fig-02.png)

Selling adds computing tokens and lowers the reserve-based price. Buying removes computing tokens and raises the price. The software maintains deliverable real reserves separately from virtual reserves.

![Original Figure 3: cross-regional liquidity](../assets/paper/fig-03.png)

Sellers submit to their own regional pool. Buyers inspect feasible services across regions. Cross-regional movement is represented by service routing, not by physically moving devices or allowing sellers to deposit into arbitrary remote pools.

## Time-slot lifecycle

![Original Figure 4: temporal windows](../assets/paper/fig-04.png)

Each slot is initialized independently using that hour's cloud price bounds and liquidity deposits. Seller offers are processed before buyer requests, matching Algorithm 2's two situations. The paper does not provide a complete interleaving policy, so the implementation uses source-row order within each group.

![Original Figure 5: system architecture](../assets/paper/fig-05.png)

| Paper equations / algorithm | Code | Responsibility |
|---|---|---|
| (1)–(8) | `methods/crcp/pool.py`: quote and trade methods | Constant-product quotes and reserve updates. |
| (9)–(20), Algorithm 1 | `Pool.add_liquidity`, reserve properties | Virtual reserves, equilibrium price, and paired LP deposits. |
| (21)–(24), (29)–(30), Algorithm 2 | `methods/crcp/mechanism.py`: `CRCP.run` | Seller deposits, feasible buyer routing, swaps, and trade records. |
| (25)–(28) | `market/network.py` | Wireless rates and wired-path bottlenecks. |
| (31)–(35), Algorithm 3 | `Pool.return_unsold`, `Pool.finalize` | Seller reversals and pro-rata LP asset distribution. |
| (36)–(38) | `CRCP.run`, `economics.lp_utility` | Buyer, seller, and LP utility accounting. |
| (39)–(45) | `methods/crcp/economics.py` | Shortfall and counterfactual externality penalty functions. |

## Service matching

![Original Figure 6: matching examples](../assets/paper/fig-06.png)

A candidate must match GPU class, have enough remaining service, provide the required communication rates, and satisfy affordability. Whole-order matching is the default. The common objective minimizes normalized monetary cost minus normalized uplink/downlink benefits. Stable identity ordering resolves score ties.

The current simulator matches buyer demand to explicit seller offers. LP C-Tokens provide market depth but are not independently schedulable offers unless a backing seller is present in the input. This conservative interpretation avoids inventing delivery endpoints for anonymous LP reserves.

## Settlement and economic interpretation

![Original Figure 7: information flow](../assets/paper/fig-07.png)

Unsold seller quantities return at the seller's original average proceeds, with a proportional fee refund. Fee balances are segregated from the pricing invariant. LP shares are proportional to their deposited liquidity. The high-level loader currently provides one aggregate LP per pool, while `Pool.add_liquidity` supports multiple named LPs directly.

The externality function requires honest and reported utility vectors from explicit counterfactual replays. Ordinary honest-market experiments do not invent such counterfactual observations. Economic conclusions depend on modeling choices documented in [implementation notes](implementation-notes.md).
