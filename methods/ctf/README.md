# CTF — Contract learning with diffusion policies

This directory implements an independent DiffGAN-TD3-style adaptation of Peng et al.'s contract-theoretic computing-power trading framework ([DOI](https://doi.org/10.1109/TMC.2026.3732503)).

| File | Purpose |
|---|---|
| `networks.py` | Deterministic diffusion actor, twin Q critics, and conditional return discriminator. |
| `contracts.py` | Contract decoding, type utilities, IC/IR violation measures, and revenue-based reward. |
| `trainer.py` | Replay-based TD3 updates, GAN critic regularization, target updates, and checkpoint export. |
| `mechanism.py` | Checkpoint loading, contract filtering, and common-market service selection. |

Install the optional `learning` dependency before later use. Training is explicit:

```bash
python -m methods.ctf.trainer --replay data/processed/ctf_replay.npz --output checkpoints/ctf.pt
```

The default adapter uses six state features and three types, hence six action components. Architecture sizes, type utilities, state normalization, and the conversion of contract options to unit prices are declared adaptation choices. Neither a trained checkpoint nor a training claim is supplied. Inference fails if a compatible checkpoint is absent. See [data requirements](../../docs/data.md) and [baseline research](../../docs/baselines.md).
