# CRCP — Proposed method

This directory implements concentrated-liquidity market initialization, cross-regional service matching, and final settlement for the proposed CRCP mechanism.

- `pool.py`: real/virtual reserves, equilibrium deposits, quotes, swaps, fee balances, and LP allocation.
- `mechanism.py`: seller submission, buyer feasibility/routing, external fallback, and participant accounting.
- `economics.py`: shortfall penalties, explicit counterfactual externality conventions, and LP utility.

The [method document](../../docs/method.md) contains original Figures 2–7 and an equation-to-code map. The [implementation notes](../../docs/implementation-notes.md) explain fee segregation and other manuscript ambiguities. No execution or validation is claimed for this release.
