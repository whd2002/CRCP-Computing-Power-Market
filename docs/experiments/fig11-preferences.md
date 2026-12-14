# Figure 11 — Sensitivity to buyer preferences

This document specifies buyer-weight mixtures and the utility, price, completion, and concentration measurements for each preference population.

![Original manuscript Figure 11](../../assets/paper/fig-11.png)

## Preference profiles

| Profile | Monetary weight | Uplink weight | Downlink weight |
|---|---:|---:|---:|
| Balanced | 1.0 | 1.0 | 1.0 |
| Money-sensitive | 1.0 | 0.2 | 0.2 |
| Rate-sensitive | 0.2 | 1.0 | 1.0 |

Rate-oriented markets use proportions 20% balanced, 20% money-sensitive, and 60% rate-sensitive. Money-oriented markets use 20%, 60%, and 20%. Sampling is seeded and each buyer keeps its profile over all time slots. The weighted objective minimizes cost and rewards higher communication rates.

## Panel implementations

| Panel | Quantity | Function |
|---|---|---|
| (a) | Total buyer and seller utilities | `panel_a_utility` |
| (b) | Distribution of internal price observations | `panel_b_price` |
| (c) | Demand-volume-weighted internal completion | `panel_c_completion` |
| (d) | Buyer and seller market-share concentration | `panel_d_hhi` |

Source: [`experiments/fig11_preferences.py`](../../experiments/fig11_preferences.py). Population construction: `preferences` in [`experiments/common.py`](../../experiments/common.py).

## Reported observations

The manuscript reports CRCP completion of 97% for rate-oriented buyers and 96% for money-oriented buyers. Its buyer utility improvement is 14.5% and 11.7% respectively; seller improvement is 5.9% and 17.5%. It also reports more concentrated prices in the money-oriented setting and a slightly lower HHI for the rate-oriented CRCP setting.

These statements are paper results, not claims about an executed checkpoint or simulator run. The original figure preserves all baseline bars and labels; the software does not digitize them into synthetic measurements.

## Future invocation

```bash
python -m experiments.fig11_preferences --data data/processed --output results/fig11 --checkpoint checkpoints/ctf.pt
```

Outputs include a summary CSV for each method/mode combination, raw trades, price observations, and metadata. Raw HHI is the default; paper-style normalization requires an explicit reference. Optional plots are generated only by adding `--plot`.
