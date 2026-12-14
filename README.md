# CRCP: Cross-Regional Computing Power Market

**Liquidity Provision for Cross-Regional Computing Power Market via Automated Market Makers**

Hengdi Wang · Yebo Feng · Konglin Zhu · Lin Zhang · Jiahua Xu

Research software for a computing-service market that combines regional automated market makers, concentrated liquidity, communication-aware routing, and explicit settlement accounting.

![Scenario of the cross-regional computing power market, reproduced directly from Figure 1 of the manuscript](assets/paper/fig-01.png)

*Figure 1 from the manuscript. Fragmented computing services are aggregated into regional pools; buyers can access remote resources when local supply is insufficient.*

**Release status:** implementation-only research release. No experiments, training, execution checks, or tests have been run for this release. The figures displayed here are extracted from the supplied manuscript. Numerical results quoted below are **paper-reported results**, not outputs produced by this repository. The three baselines are independent adaptations; the original authors' implementations and trained checkpoints are not bundled. See [implementation scope](docs/implementation-notes.md) before interpreting a future comparison.

[中文导读](docs/README.zh-CN.md) · [Method](docs/method.md) · [Experimental setup](docs/experimental-setup.md) · [Figure-to-code map](docs/figure-index.md) · [Baseline sources](docs/baselines.md)

## Research motivation

Computing resources are geographically distributed, heterogeneous, and frequently underutilized. A region with excess GPU capacity may coexist with another region experiencing expensive, unmet demand. Fragmented provider participation and isolated local markets make these imbalances difficult to resolve. Fixed tariffs can obscure supply-demand changes; periodic matching mechanisms can delay price discovery.

The paper investigates whether a continuously priced, distributed market can aggregate fragmented resources and make cross-regional service purchases economically attractive. Its design addresses three connected objectives:

1. **Participation:** enable independent providers to contribute standardized computing services and compensate liquidity providers for supporting market depth.
2. **Price discovery:** let regional service prices respond to the availability of computing capacity and payment liquidity.
3. **Cross-regional access:** allow buyers to select remote services while respecting GPU compatibility, communication requirements, and payment constraints.

The market is a service-allocation mechanism. C-Tokens represent the right to consume a quantity of a particular GPU-class computing service; M-Tokens represent monetary settlement. This code models those economic and scheduling interactions. It does not deploy a blockchain or execute real financial transfers.

## Proposed mechanism

CRCP establishes one liquidity pool for each region and GPU class. A pool holds computing-service reserves and monetary reserves, and its price is determined by their ratio. Cloud acquisition and rental prices define external fallback benchmarks. Virtual reserves concentrate liquidity inside those bounds, reducing price impact without treating virtual tokens as deliverable computing capacity.

![The three stages of CRCP, extracted from Figure 5](assets/paper/fig-05.png)

*Figure 5 from the manuscript. Initialization, transaction processing, and finalization form a complete market operation for each time slot.*

### Stage 1: initialization

The system loads a lower acquisition price and an upper rental price for each regional GPU pool. Liquidity providers deposit real C-Tokens and M-Tokens at the equilibrium price. The implementation uses the manuscript's concentrated-liquidity formulas:

$$
\rho_{eq}=\frac{4\rho_{lo}\rho_{up}}{(\sqrt{\rho_{lo}}+\sqrt{\rho_{up}})^2},\qquad
C_{virt}=\frac{L}{\sqrt{\rho_{up}}},\qquad M_{virt}=L\sqrt{\rho_{lo}}.
$$

Real and virtual reserves satisfy the pricing invariant. Only real reserves can be exchanged. Each LP's contribution determines its share of the final settlement.

### Stage 2: transactions and routing

Sellers submit supply to the pool for their own region and GPU class. Buyers evaluate compatible service offers across regions. Candidate services must provide sufficient capacity, satisfy minimum uplink and downlink rates, and fit the buyer's budget and external-cloud price cap.

The common routing objective follows the paper's weighted formulation:

$$
\min\;w_1 X_{money}^{nor}-w_2 X_{uplink}^{nor}-w_3 X_{downlink}^{nor}.
$$

Normalization uses explicit historical bounds supplied with the input data. A higher monetary weight favors inexpensive service; higher communication weights favor faster feasible links. Buyers without a feasible internal match use the external cloud fallback and remain visible in completion-rate accounting.

### Stage 3: finalization

Unsold seller service is returned. The corresponding monetary proceeds and swap fees are reversed proportionally. Remaining real assets and accumulated fees are distributed to LPs according to their liquidity contribution. The implementation records seller settlement entries and LP utilities rather than treating deposited supply as completed demand.

### Economic accounting

Buyer utility measures savings relative to cloud rental; seller utility measures revenue above the acquisition-price opportunity cost; LP utility compares final and initial portfolio value. Shortfall and counterfactual externality penalty functions are provided separately. The manuscript contains several notation and accounting ambiguities, including the externality-gain sign and fee placement. Their explicit implementation choices are documented in [implementation notes](docs/implementation-notes.md); this release does not claim that numerical software validates the manuscript's incentive-compatibility proof.

## Repository organization

The proposed method and each baseline have their own implementation folder.

| Path | Purpose |
|---|---|
| [`methods/crcp/`](methods/crcp/) | Concentrated-liquidity pools, cross-regional matching, seller/LP settlement, and economic penalties. |
| [`methods/gta/`](methods/gta/) | Noncooperative provider-price competition using finite-grid best responses. |
| [`methods/dam/`](methods/dam/) | Overbooking-aware reservations, critical-price searches, and residual backup auctions. |
| [`methods/ctf/`](methods/ctf/) | Diffusion actor, GAN-regularized twin critics, contract constraints, training, and checkpoint-based inference. |
| [`market/`](market/) | Shared participants, communication model, trace loading, trade records, and metrics. |
| [`experiments/`](experiments/) | Dedicated experiment programs for every panel of Figures 8–11. |
| [`configs/paper.json`](configs/paper.json) | Paper settings and separately identified implementation defaults. |
| [`assets/paper/`](assets/paper/) | Original manuscript figure crops and their provenance manifest. |
| [`docs/`](docs/) | Method explanation, baseline research, data requirements, and figure-specific experiment documentation. |

## Experimental setting in the paper

The evaluation combines geographic computing-market traces, GPU workload traces, cloud prices, AMM settings, and communication models.

| Component | Manuscript setting |
|---|---|
| Geographic source | Australian EUA dataset, Melbourne metropolitan area |
| Computing providers | 9,318 seller nodes |
| Computing users | 131,311 buyer nodes |
| Geographic regions | 37 |
| GPU classes | H20, H800, A10, A30, A100, A800, L20 |
| Regional service pools | 259 = 37 regions × 7 GPU classes |
| Evaluation horizon | 168 consecutive hourly slots over seven days |
| Workload source | Alibaba GPU cluster trace referenced by the manuscript |
| Provider supply | 0.5–28.9 C-Tokens |
| Buyer demand | 0.2–27.1 C-Tokens |
| Service normalization | One C-Token = one standard server-hour of the relevant GPU class |
| Monetary unit | One M-Token = one CNY |
| Configuration conversion | α in [0.7, 1.6] |
| Swap fee | 0.3% of the corresponding M-Token amount |
| Wireless bandwidth | 1–10 MHz |
| Transmission power | 0.2–1 W |
| Noise spectral density | −174 dBm/Hz |
| Wired links | 80–120 Mbps |
| Participant multipliers | 0.5×, 1.0×, 1.5×, 2.0× |
| Extreme cases | Supply ×0.5/×2.0 and demand ×0.5/×2.0 |

The code accepts explicit prepared traces so that missing source data, cloud prices, or network realizations are not silently replaced by synthetic observations. Raw data and the authors' original result arrays were not supplied. [Data documentation](docs/data.md) defines the required files, units, and provenance information. The supplied PDF's result curves are preserved as images, not reverse-engineered into fabricated measurement tables.

## Baselines and source research

The three baselines are identified from Section VI-A and references [4], [32], and [46] of the manuscript. Publication metadata was actively searched using Crossref and OpenAlex; GitHub repository searches were performed for each paper title.

| Baseline | Source | Implementation in this release |
|---|---|---|
| GTA | Rahman et al., *Symbiotic Resource Pricing in the Computing Continuum Era*, IEEE TMC, 2025. [DOI](https://doi.org/10.1109/TMC.2025.3542017) | Independent noncooperative pricing adaptation; no claim of identical source equations. |
| DAM | Wu et al., *Effective Two-Stage Double Auction for Dynamic Resource Provision Over Edge Networks via Discovering the Power of Overbooking*, IEEE TSC, 2025. [DOI](https://doi.org/10.1109/TSC.2025.3621697) · [Public manuscript](https://arxiv.org/abs/2501.04507) | Source-informed two-stage adaptation; the accessible paper's Algorithms 1–3 and backup-auction description were consulted. |
| CTF | Peng et al., *Contract-Theoretic Computing-Power Trading via Diffusion Policies With GAN Critics in Mobile Edge Environments*, IEEE TMC, 2026. [DOI](https://doi.org/10.1109/TMC.2026.3732503) | Independent DiffGAN-TD3-style implementation with explicit contract constraints; a trained checkpoint is required. |

No matching official code repository was identified in the title searches. This is a search outcome, not a claim that no implementation exists. [Baseline research notes](docs/baselines.md) distinguish metadata confirmation, full-text access, and adaptation assumptions.

## Paper-reported results

The following observations are quoted or summarized from the manuscript. They describe the paper's evaluation, not a completed reproduction using the software in this repository.

### Basic market performance — Figure 8

![Original Figure 8: basic market evaluation](assets/paper/fig-08.png)

| Quantity at the reported full trade scale | CRCP | GTA | CTF | DAM |
|---|---:|---:|---:|---:|
| Order completion | 97.2% | 95.7% | 93.4% | 91.9% |
| Normalized HHI, as reported | 0.61 | 1.00 | 0.73 | 0.89 |

The completion-rate improvement over GTA is **1.5 percentage points**. The paper reports HHI reductions of 39.0%, 31.5%, and 16.4% relative to GTA, DAM, and CTF, respectively. It also reports closer price tracking of local demand/supply changes and a higher manipulation cost. The exact attack protocol and normalization constants are not provided in the supplied PDF, so the implemented attack experiment is explicitly labeled a replay-based proxy.

Read [the basic-evaluation document](docs/experiments/fig08-basic.md) for the original figure, metric definitions, four panel implementations, and the attack-model boundary.

### Scalability — Figure 9

![Original Figure 9: participant scalability](assets/paper/fig-09.png)

| Participant scale | Buyer utility gain over the best competing baseline | Seller utility gain over the best competing baseline |
|---|---:|---:|
| 0.5× | 14.6% | 16.7% |
| 1.0× | 7.4% | 9.6% |
| 1.5× | 9.7% | 15.8% |
| 2.0× | 13.1% | 16.3% |

The paper describes a more concentrated price distribution for CRCP. Its plotted mean transaction times are 102, 155, 198, and 246 ms across the four scales, with a reported maximum of 274 ms. These are manuscript measurements on the stated NVIDIA A800 PCIe 80 GB server, not performance guarantees for this Python implementation. The experiment code records both transaction time and end-to-end amortized time to expose initialization and optimization overhead.

Read [the scalability document](docs/experiments/fig09-scalability.md) for sampling semantics, utility definitions, and runtime measurement scope.

### Extreme supply-demand imbalance — Figure 10

![Original Figure 10: extreme supply and demand conditions](assets/paper/fig-10.png)

The paper studies four local disturbances: halving supply, doubling supply, halving demand, and doubling demand. CRCP is reported to restore prices toward equilibrium more rapidly than competing approaches. Cross-regional purchases connect inexpensive remote resources with scarce local markets, while concentrated liquidity limits abrupt reserve-driven price changes.

The corresponding code exposes all four perturbations and logs selected-pool prices. It also reports a configurable-style recovery statistic using a stated 5% equilibrium band. That band is an implementation convention, not a threshold claimed by the paper. See [the extreme-case document](docs/experiments/fig10-extreme.md).

### Buyer preferences — Figure 11

![Original Figure 11: buyer preference sensitivity](assets/paper/fig-11.png)

Three profiles define buyer objectives: balanced `(1, 1, 1)`, money-sensitive `(1, 0.2, 0.2)`, and rate-sensitive `(0.2, 1, 1)`. The rate-oriented population mixes these profiles in proportions 20%/20%/60%; the money-oriented population uses 20%/60%/20%.

The paper reports CRCP completion rates of 97% and 96% for these two populations. Reported buyer utility gains are 14.5% and 11.7%, while seller utility gains are 5.9% and 17.5%, respectively. The implementation preserves each buyer's sampled preference across time slots. See [the preference document](docs/experiments/fig11-preferences.md) for all four output panels.

## Installation and future execution

The commands below are provided for subsequent use. **They were not executed for this release.** Python 3.10 or newer is required.

```bash
python -m venv .venv
python -m pip install -e .
python -m pip install -e ".[learning]"
```

Prepare the CSV files described in [data requirements](docs/data.md), then run the desired experiment explicitly:

```bash
python -m experiments.fig08_basic --data data/processed --output results/fig08 --checkpoint checkpoints/ctf.pt
python -m experiments.fig09_scalability --data data/processed --output results/fig09 --checkpoint checkpoints/ctf.pt
python -m experiments.fig10_extreme --data data/processed --output results/fig10 --checkpoint checkpoints/ctf.pt
python -m experiments.fig11_preferences --data data/processed --output results/fig11 --checkpoint checkpoints/ctf.pt
```

CTF requires a compatible trained checkpoint; the program raises an error if one is missing. To evaluate only methods that do not require learned weights, pass `--methods CRCP GTA DAM`. Training code is supplied, but neither a checkpoint nor a claimed training result is fabricated.

Each experiment writes CSV measurements and metadata. New figures are generated only when the user explicitly adds `--plot`; the default produces no plots. The manuscript images in this README are never overwritten. Fixed normalization constants can be supplied through `--reference`; otherwise plots use raw values. No paper-reported outcome is used as an optimization target or injected into computed results.

## Documentation guide

| Document | What it explains |
|---|---|
| [Chinese guide](docs/README.zh-CN.md) | 中文说明、交付范围、目录导航与后续使用方式。 |
| [Method design](docs/method.md) | The token model, three market stages, original method figures, and equation-to-code mapping. |
| [Experimental setup](docs/experimental-setup.md) | Geographic, workload, pricing, communication, and preference settings used by the manuscript. |
| [Data contract](docs/data.md) | Exact input columns, units, historical normalization bounds, and missing raw-data requirements. |
| [Baseline research](docs/baselines.md) | Publication links, search evidence, source availability, and adaptation decisions for GTA, DAM, and CTF. |
| [Implementation notes](docs/implementation-notes.md) | Modeling ambiguities, explicit deviations, computational limits, and unverified release status. |
| [Figure index](docs/figure-index.md) | A complete mapping from every manuscript figure and experimental panel to documentation and source code. |
| [Figure 8](docs/experiments/fig08-basic.md) | Completion, concentration, supply-demand response, and manipulation-cost experiment definitions. |
| [Figure 9](docs/experiments/fig09-scalability.md) | Participant scaling, utility aggregation, price distributions, and timing methodology. |
| [Figure 10](docs/experiments/fig10-extreme.md) | Four supply-demand shocks and selected-pool recovery measurements. |
| [Figure 11](docs/experiments/fig11-preferences.md) | Buyer-profile mixtures and their utility, price, completion, and concentration outputs. |

## Citation

Use the manuscript title and author list when citing the proposed CRCP mechanism. Publication venue, DOI, and acceptance status are not inferred from the supplied PDF. Machine-readable draft citation metadata is provided in [`CITATION.cff`](CITATION.cff). Cite the original baseline papers separately when using their corresponding adaptations.

## License and figure provenance

Original repository code is released under the [MIT License](LICENSE). Manuscript figures retain their original authors' rights; the code license does not relicense the paper or third-party datasets. All eleven displayed figure assets are crops of the user-supplied PDF, with page coordinates and SHA-256 hashes in [`assets/paper/manifest.json`](assets/paper/manifest.json). No newly generated experimental image is included in this release.
