# CTF — Contract learning with diffusion policies

This directory implements an independent DiffGAN-TD3-style adaptation of Peng et al.'s contract-theoretic computing-power trading framework ([DOI](https://doi.org/10.1109/TMC.2026.3732503)).

| File | Purpose |
|---|---|
| `networks.py` | Deterministic diffusion actor, twin Q critics, and conditional return discriminator. |
| `contracts.py` | Contract decoding, type utilities, IC/IR violation measures, and revenue-based reward. |
| `trainer.py` | Replay-based TD3 updates, GAN critic regularization, target updates, and checkpoint export. |
| `mechanism.py` | Checkpoint loading, contract filtering, and common-market service selection. |
| `environment.py` | Chronological trace-conditioned contract decisions, full payments, capacity costs, and constraint penalties. |
| `replay.py` | Bounded experience storage, minibatch sampling, and explicit NPZ replay import/export. |
| `train_online.py` | Experience collection, exploration, online policy updates, training logs, and checkpoint management. |

Install the optional `learning` dependency before later use. Training is explicit:

```bash
python -m methods.ctf.trainer --replay data/processed/ctf_replay.npz --output checkpoints/ctf.pt
```

The default adapter uses six state features and three types, hence six action components. Architecture sizes, type utilities, state normalization, and transition semantics are declared adaptation choices. Neither a trained checkpoint nor a training claim is supplied. Inference fails if a compatible checkpoint is absent. See [data requirements](../../docs/data.md) and [baseline research](../../docs/baselines.md).

## Contract semantics

The raw decoder maps actor outputs to allocation/payment entries and measures constraint violations. The monotone-envelope decoder sorts allocations, sets the lowest type's rent, and recursively computes adjacent payment increments. A common scaling in log-service value and payment enforces the payment ceiling while preserving the adopted utility structure. Inference evaluates maximum IR and pairwise IC violations, so one badly violated entry cannot be hidden by averaging over a large menu.

New checkpoints execute full contract payments and reserve full chosen service quantities. Within a seller's menu, the buyer chooses the feasible option maximizing its modeled type utility. Across sellers, the common monetary/communication score selects the route. Overprovisioned service is logged and does not inflate completed requested demand. Legacy checkpoints are explicitly identified and retain their original unit-price interpretation.

## Training modes

Offline training consumes an existing replay archive; the supplied rewards must match the declared contract mode. Online experience collection consumes prepared chronological market states, type probabilities, costs, and capacities:

```bash
python -m methods.ctf.train_online --trace data/processed/ctf_states.npz --output checkpoints/online --episodes 100
```

The environment's next state is exogenous. The actor affects the current contract reward, service commitment, and constraint penalties, not the upstream trace. Exploration has an explicit warmup period and subsequent action noise. Training combines clipped target-policy smoothing, twin Bellman losses, GAN return discrimination, delayed policy updates, gradient clipping, and target-network interpolation.

## Persistence and diagnostics

Checkpoints include the actor, both critics, all target networks, discriminator, optimizer states, update count, type grid, contract mode, and scaling constants. Resume restores these values; online resume uses fresh replay and random streams and is not claimed to be an exact training continuation. Training logs report reward, losses, worst observed menu violations, and capacity violation. Market inference exports menu feasibility and selected allocation/payment details through `--audit`.
