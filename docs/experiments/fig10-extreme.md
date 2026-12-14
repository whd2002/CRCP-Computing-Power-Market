# Figure 10 — Extreme supply-demand imbalance

This document defines the four local perturbations and the price-recovery quantities derived from the selected pool's transaction history.

![Original manuscript Figure 10](../../assets/paper/fig-10.png)

| Panel | Perturbation | Expected initial pressure discussed in the paper |
|---|---|---|
| (a) | Computing supply ×0.5 | Scarcity raises price. |
| (b) | Computing supply ×2.0 | Abundance lowers price. |
| (c) | Computing demand ×0.5 | Reduced purchases lower price. |
| (d) | Computing demand ×2.0 | Increased purchases raise price. |

Source: [`experiments/fig10_extreme.py`](../../experiments/fig10_extreme.py). `SCENARIOS` defines all four panels, `perturb` modifies the chosen pool, and `recovery` computes the first recorded transaction after which prices remain within 5% of the equilibrium target.

## Scope of the disturbance

Only participants whose region and GPU match the selected pool are scaled. Supply shocks scale reported and available service together. Demand shocks scale quantity and budget together, preserving the initial budget-per-token ratio. All other regional pools remain accessible for normal cross-regional routing. Bounds and LP deposits are unchanged by the shock.

The simulator repeats the configured condition for each supplied hourly slot; it does not carry dissolved liquidity pools across slot boundaries. Price trajectories are logged by time and transaction. The recovery table is computed separately within each slot. Its 5% tolerance is a documented convention, not an original paper parameter.

## Paper interpretation

The manuscript reports the fastest recovery for CRCP in all four scenarios. It attributes this to reserve-driven regional price signals and economically motivated cross-regional participation. No recovery time is inferred by tracing pixels, and no new trajectory is manufactured to illustrate that conclusion.

## Future invocation

```bash
python -m experiments.fig10_extreme --data data/processed --output results/fig10 --checkpoint checkpoints/ctf.pt --pool-region 0 --pool-gpu A100
```

The selected pool must exist in the input. Outputs include each method/panel's price records and a recovery table. Missing recovery remains missing. `--plot` optionally draws newly computed trajectories in `results/`, leaving the original manuscript figure unchanged.
