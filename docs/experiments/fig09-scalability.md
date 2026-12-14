# Figure 9 — Scalability with participant count

This document explains the participant-scaling protocol, buyer/seller utility aggregation, price distributions, and runtime measurement scope.

![Original manuscript Figure 9](../../assets/paper/fig-09.png)

## Panel implementations

| Panel | Measurement | Source |
|---|---|---|
| (a) | Total buyer savings against local cloud rental | `panel_ab_utilities`, buyer output |
| (b) | Total seller net proceeds above acquisition opportunity cost | `panel_ab_utilities`, seller output |
| (c) | Recorded internal price samples for each participant scale | `panel_c_prices` |
| (d) | Minimum, mean, maximum buyer-processing milliseconds and amortized end-to-end cost | `panel_d_runtime` |

All panel functions are in [`experiments/fig09_scalability.py`](../../experiments/fig09_scalability.py). Participant resampling is implemented in [`experiments/common.py`](../../experiments/common.py).

## Scaling protocol

The experiment uses scales 0.5, 1.0, 1.5, and 2.0. Scaling down samples unique buyer and seller identities. Scaling up samples with replacement and assigns each clone a distinct identity. The identity mapping is fixed across the entire time horizon. Communication links follow original identities; LP computing-token deposits scale with the population factor. The unscaled trace remains unchanged at 1.0.

This protocol is an explicit implementation choice; the supplied manuscript does not specify its exact resampling method. It avoids changing only order volumes while incorrectly calling that participant scaling.

## Reported results

| Scale | Buyer utility improvement | Seller utility improvement | Plotted CRCP average time |
|---|---:|---:|---:|
| 0.5× | 14.6% | 16.7% | 102 ms |
| 1.0× | 7.4% | 9.6% | 155 ms |
| 1.5× | 9.7% | 15.8% | 198 ms |
| 2.0× | 13.1% | 16.3% | 246 ms |

The utility improvements are relative to the best competing baseline, as described in the manuscript. The reported hardware is an NVIDIA A800 PCIe 80 GB server. These source measurements are not benchmark results for this repository.

## Timing scope and output

`elapsed_ms` records the measured processing path for each buyer. `amortized_ms` includes the full slot run divided by buyer count, exposing initialization, market optimization, and finalization overhead. Do not compare a baseline's buyer-loop time to another method's end-to-end time. Training time is not included in CTF inference time.

```bash
python -m experiments.fig09_scalability --data data/processed --output results/fig09 --checkpoint checkpoints/ctf.pt
```

The output includes a summary CSV, raw trades, and per-scale price samples. Optional plotting uses actual samples for boxplots and actual measured durations for error bars; it never substitutes the paper's reported runtime values.
