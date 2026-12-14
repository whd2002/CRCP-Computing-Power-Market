# GTA — Noncooperative provider pricing

This directory implements a finite-grid best-response market inspired by the noncooperative branch of Rahman et al.'s *Symbiotic Resource Pricing in the Computing Continuum Era* ([DOI](https://doi.org/10.1109/TMC.2025.3542017)).

Each provider chooses a price to maximize its allocated-volume profit while other prices remain fixed. Buyers share CRCP's service compatibility, link-rate, budget, and weighted routing rules. `converged` reports whether the iteration tolerance was reached; hitting the iteration limit is not labeled an equilibrium.

`mechanism.py` is an independent adaptation, not official source code. The original paper's exact demand and update equations were not available in the supplied material. See [source research](../../docs/baselines.md) for the evidence and fidelity boundary.
