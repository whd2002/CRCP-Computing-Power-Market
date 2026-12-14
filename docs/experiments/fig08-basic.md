# Figure 8 — Basic market evaluation

This document explains completion, concentration, price response, and manipulation-capital measurements and links each original result panel to its implementation.

![Original manuscript Figure 8](../../assets/paper/fig-08.png)

## Panel definitions

| Panel | Quantity | Implementation and output |
|---|---|---|
| (a) | Internal C-Token volume divided by internal plus external volume | `panel_a_completion`; `{method}_8a.csv` |
| (b) | Sum of squared participant volume shares, separately for buyer/seller | `panel_b_hhi`; `{method}_8b.csv` |
| (c) | Selected-pool mean price per hour and local demand/supply ratio | `panel_c_response`; `{method}_8c.csv` |
| (d) | Incremental capital proxy to reach a target terminal price multiplier | `panel_d_manipulation`; `{method}_8d.csv` |

Code: [`experiments/fig08_basic.py`](../../experiments/fig08_basic.py), [`experiments/manipulation.py`](../../experiments/manipulation.py), and [`market/model.py`](../../market/model.py).

## Reported observations

The manuscript reports final completion rates of 97.2% (CRCP), 95.7% (GTA), 93.4% (CTF), and 91.9% (DAM). It reports normalized HHI values of 0.61, 1.00, 0.73, and 0.89 respectively. CRCP's price follows supply-demand variation more closely and its reported manipulation cost is highest. Those observations belong to the paper; no such results have been computed in this release.

## Operational definition

Panels (a) and (b) use cumulative transaction-prefix fractions 0.2–1.0. Buyers falling back to the cloud remain in the completion denominator but not in internal market shares. Panel (c) accepts `--pool-region` and `--pool-gpu`; without them it selects the median supplied-volume pool. This deterministic convention substitutes for an unspecified original pool identity.

Panel (d) is explicitly a **replay-based proxy**, because the manuscript does not supply its full adversarial protocol. Targets are price multipliers 0.1, 0.5, 1.5, and 2.0. The algorithm scales selected-pool demand upward or supply upward, reruns the selected mechanism, and searches for a terminal target. Capital measures extra internal payments for upward pressure or added acquisition-value service for downward pressure. Unreachable targets produce missing values and `reached=false`. This does not establish minimum whole-network attack capital or reproduce the paper's inset multipliers.

## Future invocation

```bash
python -m experiments.fig08_basic --data data/processed --output results/fig08 --checkpoint checkpoints/ctf.pt --pool-region 0 --pool-gpu A100
```

The region/GPU pair is illustrative and must exist in the input. `--plot` is optional and was not used. Output includes raw trades, timings, four panel tables, and metadata. A supplied `--reference` JSON can normalize `hhi_seller`, `price`, and `capital`; absent references, values remain raw.
