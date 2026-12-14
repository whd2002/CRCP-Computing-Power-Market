# Input data contract and provenance

This document defines the concrete files required to run the implementation. No synthetic trace is shipped, and missing observations cause input errors instead of being silently replaced.

## Original sources cited by the paper

- [Australian EUA dataset](https://github.com/PhuLai/eua-dataset): geographical seller and buyer locations.
- [Alibaba GPU cluster trace](https://github.com/alibaba/clusterdata/tree/master/cluster-trace-gpu-v2026): GPU classes, server configurations, availability, and workload timing, as cited by the manuscript.
- [Alibaba trace schema](https://github.com/alibaba/clusterdata/blob/master/cluster-trace-gpu-v2026/docs/schema.md): workload and server field definitions cited by the manuscript.
- [Alibaba Cloud price calculator](https://www.aliyun.com/price/product#/ecs/detail/vm): external service-price references.
- [Spot-price history API](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-describespotpricehistory): time-varying price observations.
- [Uniswap fees](https://docs.uniswap.org/concepts/protocol/fees): fee-setting background.

These data-source URLs are transcribed from the manuscript and are not a claim that a particular snapshot has been downloaded or validated. Dataset access, licensing, historical prices, and exact date ranges must be resolved when preparing the actual experiment.

## Required prepared files

Place these files under `data/processed/` or another directory passed to `--data`. Each row belongs to an integer hourly `time`. Identities are strings; region IDs are integers; GPU names use the seven class labels.

### `buyers.csv`

```csv
time,identity,region,gpu,quantity,budget,bid,min_up,min_down
```

`quantity` is requested C-Tokens, `budget` is total CNY available, `bid` is maximum CNY/C-Token, and minimum rates are Mbps. Identity must be unique per slot. An unmatched request is recorded as external demand at the local upper price; that external outcome represents the paper's fallback accounting, not an actual payment authorization.

### `sellers.csv`

```csv
time,identity,region,gpu,quantity,ask,available
```

`quantity` is reported service supply, `available` is true deliverable capacity, and `ask` is CNY/C-Token. Honest inputs set reported and available capacity equal. A lower available value permits explicit CRCP shortfall-accounting scenarios. Idle service capacity is measured over the full hour and scaled by α before tokenization.

### `pools.csv`

```csv
time,region,gpu,lower,upper,lp_c
```

`lower` and `upper` are acquisition/rental prices in CNY/C-Token, with `0 < lower < upper`. `lp_c` is positive real LP computing-token liquidity. Supply an entry for every participant's region/GPU class in each slot, including fallback-only pools. LP M-Token deposits are calculated from the pool equilibrium; they are not estimated from manuscript outcome figures.

### `links.csv`

```csv
time,buyer,seller,up,down
```

`up` and `down` are end-to-end Mbps for a buyer-seller pair. Missing pairs are infeasible. This sparse representation avoids requiring a dense 131,311 × 9,318 matrix for every hour. Export only physically reachable candidate pairs; use the same realized links for all four methods.

### `normalization.json`

Supply `money`, `up`, and `down`, each containing `[historical_min, historical_max]`. Monetary bounds refer to **whole-order cost**, not unit price. These are historical calibration values; fit them before the evaluation period and preserve their provenance. Constant ranges produce a normalized component of zero. Values outside historical bounds are not clipped, so a future evaluation must disclose distribution shift.

## Preparation helpers

[`market/preparation.py`](../market/preparation.py) supplies geography clustering, price-ratio conversion, within-entity workload increments, supply/demand scaling, and density-ranked assignments for canonical input tables. It does not guess unknown column mappings of a particular upstream trace version. [`market/network.py`](../market/network.py) supplies wireless and wired-rate calculations. Export the resulting files using the schema above.

## Files not supplied

The source PDF does not include raw CSV traces, LP histories, historical normalization ranges, per-trade outcome arrays, or CTF replay/checkpoint files. Exact numerical reconstruction requires those artifacts and any author-specific preprocessing choices. The current release supplies the computation path and documents these dependencies rather than claiming bitwise reproduction.

## CTF training archive

`python -m methods.ctf.trainer --replay data/processed/ctf_replay.npz --output checkpoints/ctf.pt` accepts arrays `state[N,6]`, `action[N,2K]`, `reward[N,1]`, `next_state[N,6]`, and `done[N,1]`. States use the feature order in `methods/ctf/mechanism.py`; actions are in [−1,1]. Rewards should be produced by the documented contract objective, with type probabilities and cost supplied by the training dataset. The trainer never manufactures a trained checkpoint without performing the requested training.
