# DAM — Two-stage overbooking auction

This directory implements a source-informed adaptation of Wu et al.'s two-stage computing-resource auction ([DOI](https://doi.org/10.1109/TSC.2025.3621697), [public manuscript](https://arxiv.org/abs/2501.04507)).

`auction.py` provides participant sorting, pivotal restrictions, capacity-constrained knapsack selection, critical-price search, and reservation-overload estimation. `mechanism.py` chooses an overbooking rate, executes reservations against actual capacity, and runs a backup auction for residual demand.

Scalar bids, Monte Carlo overload risk, and omitted volunteer-compensation terms distinguish this implementation from the original algorithm. See [baseline research](../../docs/baselines.md) before using the code for comparative claims. No truthfulness guarantee is asserted for this adaptation.
