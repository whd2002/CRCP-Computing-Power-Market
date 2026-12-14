# Experimental setting

This document collects the manuscript's experimental parameters and separates them from implementation defaults needed to construct executable experiments.

## Geography and workloads

The manuscript uses 9,318 computing service nodes and 131,311 computing users from the Australian EUA dataset, partitioned into 37 regions. Seven GPU classes produce 259 region-class pools. The horizon is 168 hourly slots. Supply is proportional to idle server capacity; demand is proportional to positive workload increases relative to the preceding hour.

The paper does not specify the exact seven-day slice, geography clustering seed, node-to-workload assignment, LP deposits, or hourly cloud-price files. These must be preserved as input provenance when available. The repository does not download or synthesize a replacement dataset automatically.

## Token and market parameters

One C-Token represents one standard GPU-class server-hour; one M-Token equals one CNY. The source uses α ∈ [0.7, 1.6], supply ∈ [0.5, 28.9], demand ∈ [0.2, 27.1], and a 0.3% swap fee. Acquisition and rental prices are per-pool, per-hour external observations. Initial LP C-Token amounts must be supplied; matching M-Token amounts follow the equilibrium formula.

## Communication

Wireless access uses Shannon capacity, bandwidth in [1, 10] MHz, transmit power in [0.2, 1] W, and noise −174 dBm/Hz. The path-loss expression is `128.1 + 37.6 log10(distance_km)`. Rayleigh fading power is an exponential random variable with mean one. Uplink and downlink realizations should be independent. FDMA corresponds to zero co-channel interference.

The paper places base stations by user density with coverage 150–300 m and uses an Erdős–Rényi wired graph. The edge probability and station-allocation realization are not supplied. The network module accepts an explicit probability and seed; disconnected pairs remain disconnected. Wired rate lies in [80, 120] Mbps. End-to-end rates use the minimum wireless and wired-hop rate. Input `links.csv` preserves the final link realizations shared across methods.

## Evaluation families

| Family | Independent variable | Measurements |
|---|---|---|
| Basic | Transaction progress and manipulation target | Demand-weighted completion, buyer/seller HHI, pool prices, attack capital proxy. |
| Scalability | Participant count ×0.5, ×1.0, ×1.5, ×2.0 | Total buyer/seller utilities, price samples, transaction and amortized runtime. |
| Extreme | Selected-pool supply/demand ×0.5 or ×2.0 | Within-slot prices and recovery to a declared equilibrium band. |
| Preferences | Rate-oriented vs money-oriented profile mixture | Utilities, price distribution, completion, and HHI. |

All methods receive copies of the same input slots for a given condition. Sampling and preference assignment use a recorded seed. This release does not add confidence intervals to the paper's figures, since per-run result arrays were not supplied. Future repeated-seed runs should report variability from measured data.

## Reported vs selected parameters

[`configs/paper.json`](../configs/paper.json) lists paper values and groups extra values under `implementation_defaults_not_in_paper`. GTA grid resolution and iteration limit, DAM Monte Carlo sample count and risk/attendance model, CTF architecture and type values, and the attack search are adaptation choices. These must not be represented as original author hyperparameters.
