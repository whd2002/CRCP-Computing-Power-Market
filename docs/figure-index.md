# Complete manuscript figure and implementation index

This document maps every original figure to its documentation and all sixteen experimental panels to concrete code. Figures 1–7 explain the mechanism; Figures 8–11 report experiments.

## Original explanatory figures

| Figure | Content | Location |
|---|---|---|
| 1 | Cross-regional computing market scenario | [Project introduction](../README.md), [Chinese guide](README.zh-CN.md) |
| 2 | Selling and buying price dynamics | [Method](method.md), `methods/crcp/pool.py` |
| 3 | Cross-regional liquidity | [Method](method.md), `methods/crcp/mechanism.py` |
| 4 | Time-slot windows and cloud price bounds | [Method](method.md), `CRCP.run` |
| 5 | Three-stage architecture | [Project introduction](../README.md), [Method](method.md) |
| 6 | Buy-sell matching | [Method](method.md), `market/model.py`, `CRCP.run` |
| 7 | Participant information flow and settlement | [Method](method.md), `Pool.return_unsold`, `Pool.finalize` |

## Experimental panels

| Panel | Measurement | Implementation | Documentation |
|---|---|---|---|
| 8(a) | Completion over trade progress | `fig08_basic.panel_a_completion` | [Basic evaluation](experiments/fig08-basic.md) |
| 8(b) | Market concentration | `fig08_basic.panel_b_hhi` | [Basic evaluation](experiments/fig08-basic.md) |
| 8(c) | Supply-demand price response | `fig08_basic.panel_c_response` | [Basic evaluation](experiments/fig08-basic.md) |
| 8(d) | Manipulation capital | `fig08_basic.panel_d_manipulation`, `manipulation.attack_sweep` | [Basic evaluation](experiments/fig08-basic.md) |
| 9(a) | Buyer utility by participant scale | `fig09_scalability.panel_ab_utilities` (buyer output) | [Scalability](experiments/fig09-scalability.md) |
| 9(b) | Seller utility by participant scale | `fig09_scalability.panel_ab_utilities` (seller output) | [Scalability](experiments/fig09-scalability.md) |
| 9(c) | Price distribution by scale | `fig09_scalability.panel_c_prices` | [Scalability](experiments/fig09-scalability.md) |
| 9(d) | Transaction runtime | `fig09_scalability.panel_d_runtime` | [Scalability](experiments/fig09-scalability.md) |
| 10(a) | Supply ×0.5 | `fig10_extreme.perturb`, `SCENARIOS['10a']` | [Extreme cases](experiments/fig10-extreme.md) |
| 10(b) | Supply ×2.0 | `fig10_extreme.perturb`, `SCENARIOS['10b']` | [Extreme cases](experiments/fig10-extreme.md) |
| 10(c) | Demand ×0.5 | `fig10_extreme.perturb`, `SCENARIOS['10c']` | [Extreme cases](experiments/fig10-extreme.md) |
| 10(d) | Demand ×2.0 | `fig10_extreme.perturb`, `SCENARIOS['10d']` | [Extreme cases](experiments/fig10-extreme.md) |
| 11(a) | Buyer/seller utility by preference | `fig11_preferences.panel_a_utility` | [Preferences](experiments/fig11-preferences.md) |
| 11(b) | Price distribution by preference | `fig11_preferences.panel_b_price` | [Preferences](experiments/fig11-preferences.md) |
| 11(c) | Completion by preference | `fig11_preferences.panel_c_completion` | [Preferences](experiments/fig11-preferences.md) |
| 11(d) | HHI by preference | `fig11_preferences.panel_d_hhi` | [Preferences](experiments/fig11-preferences.md) |

Module names above are under `experiments/`. Each program runs mechanism code on supplied data and exports measurements. Drawing implementations are in [`plotting/`](../plotting/), with separate modules for Figures 8–11. [`experiments/plotting.py`](../experiments/plotting.py) delegates optional plotting to that directory. No plot code was executed.

All eleven original images are in [`assets/paper/`](../assets/paper/). The [manifest](../assets/paper/manifest.json) records PDF page, crop coordinates, and hashes. No illustrative synthetic graph or reconstructed result curve is included.

The four original experimental figures are additionally collected in [`plotting/paper_results/`](../plotting/paper_results/), alongside a partial table of explicitly reported values. These source-paper assets are kept separate from measured CSV inputs expected by the rendering CLI.
