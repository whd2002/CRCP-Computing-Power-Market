# CRCP: Cross-Regional Computing Power Market

**Liquidity Provision for Cross-Regional Computing Power Market via Automated Market Makers**

Hengdi Wang · Yebo Feng · Konglin Zhu · Lin Zhang · Jiahua Xu

**A distributed market for connecting fragmented computing supply with demand across regions.**

[Overview](#research-overview) · [Evaluation](#evaluation-design) · [Results](#results-reported-in-the-paper) · [Repository](#repository-guide) · [Documentation](#documentation) · [中文导读](docs/README.zh-CN.md)

<p align="center"><img src="assets/paper/fig-01.png" width="640" alt="Cross-regional computing power market connecting computing users and regional service providers"></p>

## Research overview

Computing infrastructure is expanding rapidly, but access to that infrastructure remains uneven. Idle capacity in one region can coexist with expensive or unmet demand in another. Independent providers often operate in isolated markets, and local prices do not always reflect the availability of resources elsewhere. These conditions make it difficult to use distributed computing capacity efficiently and to offer users a consistent choice of services.

This paper introduces **CRCP**, a cross-regional computing power market based on distributed automated market makers. It brings regional computing services into a connected market, allowing buyers to access resources beyond their local providers while accounting for service compatibility, communication requirements, and monetary cost.

The research examines a broader market-design question: **can continuous regional pricing and shared access to liquidity improve service availability, competition, and participant outcomes at the same time?** Its evaluation considers ordinary market operation, changes in participant scale, severe local supply-demand imbalances, and differences in buyer preferences.

### Research contributions

| Area | Contribution |
|---|---|
| Resource participation | A common market structure that enables fragmented computing-service providers to participate in regional trading. |
| Adaptive pricing | Service prices that respond to local supply and demand, with external cloud services providing a reference for participation. |
| Cross-regional access | A distributed pool network that makes remote computing capacity accessible to buyers facing local shortages. |
| Economic incentives | An analysis of buyer, seller, and liquidity-provider utilities, together with mechanisms addressing service shortfalls and misreporting. |
| Empirical evaluation | A trace-based study of completion, market concentration, economic utility, price response, and robustness against three comparison approaches. |

## System at a glance

CRCP organizes computing services by geographic region and GPU class. Providers offer services through their regional market, while buyers can consider compatible offers across regions. Liquidity providers support market operation and receive a share of the associated returns.

<p align="center"><img src="assets/paper/fig-05.png" width="960" alt="CRCP system overview showing initialization, service transactions, and final settlement"></p>

Market operation follows three stages: establishing regional liquidity, processing service purchases, and settling participants' remaining assets. This lifecycle connects service discovery, pricing, and economic accounting within a single framework.

The project focuses on the interaction between computing-service allocation and market incentives. Detailed mechanism descriptions and implementation choices are available in the [method documentation](docs/method.md); this introduction presents the research objectives and evaluation findings.

## Evaluation design

The manuscript evaluates CRCP using geographic computing-market data, GPU workload traces, cloud-price references, and communication settings. Four experiment families examine complementary aspects of market behavior.

| Evaluation dimension | Research question | Main measures |
|---|---|---|
| Basic market performance | How effectively does the market fulfill demand and distribute trading activity? | Service completion, market concentration, price response, and manipulation cost. |
| Scalability | How do participant outcomes change as the market grows? | Buyer and seller utilities, price distributions, and transaction time. |
| Extreme conditions | How quickly does the market recover from local supply-demand shocks? | Price adjustment and return toward equilibrium. |
| Buyer preferences | How sensitive are the outcomes to cost and communication priorities? | Utilities, prices, completion, and market concentration. |

### Study setting

| Component | Setting reported in the manuscript |
|---|---|
| Geographic data | Australian EUA dataset, Melbourne metropolitan area |
| Market population | 9,318 computing-service providers and 131,311 computing users |
| Geographic coverage | 37 regions |
| Service diversity | Seven GPU classes: H20, H800, A10, A30, A100, A800, and L20 |
| Market structure | 259 regional service pools |
| Evaluation horizon | Seven days, organized into 168 hourly slots |
| Workload source | Alibaba GPU cluster trace cited in the manuscript |
| Market scale | Four participant settings, from half to twice the reference population |
| Stress conditions | Local supply or demand reduced by half or doubled |
| Preference settings | Rate-oriented and money-oriented buyer populations |

The [experimental-setup document](docs/experimental-setup.md) provides the full parameter specification. The [data guide](docs/data.md) describes input sources, preparation requirements, and the distinction between manuscript settings and implementation defaults.

### Comparison approaches

The evaluation compares CRCP with three approaches representing different market-design strategies.

| Method | Approach | Reference |
|---|---|---|
| **CRCP** | Distributed automated market makers for cross-regional computing services | Proposed in this paper |
| **GTA** | Game-theoretic provider pricing | Rahman et al., *Symbiotic Resource Pricing in the Computing Continuum Era*, IEEE TMC, 2025. [DOI](https://doi.org/10.1109/TMC.2025.3542017) |
| **DAM** | Two-stage double auctions with overbooking | Wu et al., *Effective Two-Stage Double Auction for Dynamic Resource Provision Over Edge Networks via Discovering the Power of Overbooking*, IEEE TSC, 2025. [DOI](https://doi.org/10.1109/TSC.2025.3621697) |
| **CTF** | Contract-theoretic trading with learned policies | Peng et al., *Contract-Theoretic Computing-Power Trading via Diffusion Policies With GAN Critics in Mobile Edge Environments*, IEEE TMC, 2026. [DOI](https://doi.org/10.1109/TMC.2026.3732503) |

The repository provides separate implementations for all four methods. Baseline source research and adaptation boundaries are documented in [baseline references](docs/baselines.md).

## Results reported in the paper

**The results below summarize the supplied manuscript. They are not measurements from an executed reproduction of this repository.** Original result figures are preserved in the corresponding experiment documents.

### Service completion and market competition

At the reported full trade scale, CRCP achieves the highest completion rate and the lowest normalized market concentration among the compared methods.

| Measure | CRCP | GTA | DAM | CTF |
|---|---:|---:|---:|---:|
| Service completion rate — higher is better | **97.2%** | 95.7% | 91.9% | 93.4% |
| Normalized HHI — lower is better | **0.61** | 1.00 | 0.89 | 0.73 |

Completion measures the share of requested computing-service volume fulfilled within the market, with external-cloud demand included in the total. HHI measures the concentration of internal trading activity; the table retains the manuscript's reported normalization.

CRCP's completion advantage is **1.5 percentage points over GTA**, **5.3 points over DAM**, and **3.8 points over CTF**. The manuscript reports corresponding HHI reductions of **39.0%**, **31.5%**, and **16.4%**. Together, these measures indicate that the reported improvement in service fulfillment accompanies a less concentrated distribution of market activity.

The same evaluation reports closer price tracking of supply-demand changes and a higher cost of price manipulation for CRCP. These findings are presented as qualitative comparisons here because their interpretation depends on the specific experimental protocol.

[Basic evaluation: original Figure 8, metric definitions, and experiment scope →](docs/experiments/fig08-basic.md)

### Economic outcomes across market scales

The scalability study examines whether the economic benefits persist as the number of participants changes. The manuscript reports higher buyer and seller utility for CRCP at every evaluated scale.

| Participant scale | Buyer utility improvement | Seller utility improvement | Reported mean CRCP transaction time |
|---|---:|---:|---:|
| 0.5× | 14.6% | 16.7% | 102 ms |
| 1.0× | 7.4% | 9.6% | 155 ms |
| 1.5× | 9.7% | 15.8% | 198 ms |
| 2.0× | 13.1% | 16.3% | 246 ms |

Utility improvements are relative to the best-performing competing baseline at each scale, as reported in the manuscript. Buyer utility reflects savings against the cloud alternative; seller utility reflects net proceeds above the acquisition-price opportunity cost.

The study also reports more concentrated prices for CRCP and a maximum observed transaction time of 274 ms. Timing results refer to the manuscript's stated server equipped with an NVIDIA A800 PCIe 80 GB GPU. They describe that experimental setting and should not be treated as a performance guarantee for the repository.

[Scalability: original Figure 9, population scaling, and timing methodology →](docs/experiments/fig09-scalability.md)

### Resilience to local supply-demand shocks

The stress study examines four disturbances: a reduction in supply, an increase in supply, a reduction in demand, and an increase in demand. These scenarios represent both scarcity-driven price increases and surplus-driven price decreases.

| Local disturbance | Market condition examined | Finding reported for CRCP |
|---|---|---|
| Supply reduced by half | Capacity shortage | Faster recovery from elevated prices. |
| Supply doubled | Excess service availability | Faster adjustment from depressed prices. |
| Demand reduced by half | Weaker purchasing activity | Faster restoration toward equilibrium. |
| Demand doubled | Sudden demand pressure | Faster recovery from elevated prices. |

The manuscript reports the fastest price recovery for CRCP across all four cases. It attributes this behavior to regional price signals that encourage buyers and providers to respond to local imbalances. The result supports the paper's argument that cross-regional market access can improve resilience as well as ordinary service allocation.

No exact recovery duration is inferred from the plotted curves. The dedicated experiment document distinguishes the paper's observations from the recovery measurements implemented in this repository.

[Extreme conditions: original Figure 10 and scenario definitions →](docs/experiments/fig10-extreme.md)

### Sensitivity to buyer priorities

The preference study considers two populations: one placing greater emphasis on communication performance, and another placing greater emphasis on monetary cost. It examines whether the reported benefits remain present when buyers pursue different objectives.

| Measure reported for CRCP | Rate-oriented population | Money-oriented population |
|---|---:|---:|
| Service completion rate | 97% | 96% |
| Buyer utility improvement | 14.5% | 11.7% |
| Seller utility improvement | 5.9% | 17.5% |

Utility improvements are reported relative to competing baselines in the respective preference setting. The money-oriented population produces a larger seller-utility improvement and a more concentrated price distribution. The rate-oriented population achieves slightly higher completion and lower reported market concentration.

These findings illustrate a trade-off between cost-oriented resource selection and communication-oriented access. The manuscript reports advantages for CRCP in both populations, while showing that the distribution of those benefits depends on buyer priorities.

[Buyer preferences: original Figure 11 and population definitions →](docs/experiments/fig11-preferences.md)

## Repository guide

The repository separates the proposed method, comparison methods, shared market components, and experiment programs.

| Location | Purpose |
|---|---|
| [CRCP](methods/crcp/) | Proposed market mechanism, participant accounting, routing, and settlement. |
| [GTA](methods/gta/) | Provider-price competition and strategic decision records. |
| [DAM](methods/dam/) | Reservation auctions, risk assessment, compensation, and backup clearing. |
| [CTF](methods/ctf/) | Contract learning, training interfaces, and checkpoint-based inference. |
| [Shared market components](market/) | Data loading, participant models, communication, and common metrics. |
| [Experiment programs](experiments/) | Implementations corresponding to all sixteen experimental panels. |
| [Paper settings](configs/paper.json) | Manuscript parameters and separately identified implementation defaults. |
| [Method configuration](configs/methods.json) | Configurable settings for the four implementations. |
| [Original figures](assets/paper/) | Manuscript image crops and source-provenance records. |

## Getting started

Python 3.10 or newer is required. Install the base package from the repository root:

```bash
python -m pip install -e .
```

CTF additionally requires the optional learning dependencies:

```bash
python -m pip install -e ".[learning]"
```

Prepare the inputs described in the [data guide](docs/data.md), then select an experiment from the [figure-to-code index](docs/figure-index.md). Each experiment document provides its invocation and explains the resulting measurements.

The experiment programs write result tables and metadata. Plotting requires an explicit option; original manuscript figures are kept separate from future computed outputs. CTF inference requires a compatible trained checkpoint.

## Release status and research scope

This is an **implementation-only research release**. Experiments, training, tests, compilation, and code validation have not been run for this release. Original experimental data, result arrays, and trained CTF checkpoints are not bundled.

The three baselines are independent adaptations with documented source references. They are not presented as official author implementations. See [implementation notes](docs/implementation-notes.md) for modeling assumptions and differences relevant to future comparisons.

## Documentation

| Document | Scope |
|---|---|
| [中文导读](docs/README.zh-CN.md) | 项目说明、目录导航与交付范围。 |
| [Method overview](docs/method.md) | CRCP design, original method illustrations, and source-code mapping. |
| [Experimental setup](docs/experimental-setup.md) | Study population, workloads, market settings, and communication assumptions. |
| [Data requirements](docs/data.md) | Input schemas, units, provenance, and training-data interfaces. |
| [Baseline references](docs/baselines.md) | Source publications, research evidence, and adaptation decisions. |
| [Implementation notes](docs/implementation-notes.md) | Modeling choices, limitations, and release status. |
| [Figure-to-code index](docs/figure-index.md) | Navigation from every experimental panel to its implementation and documentation. |
| [Basic evaluation](docs/experiments/fig08-basic.md) | Completion, concentration, price response, and manipulation-cost measurements. |
| [Scalability evaluation](docs/experiments/fig09-scalability.md) | Population scaling, participant utilities, price distributions, and runtime. |
| [Extreme-condition evaluation](docs/experiments/fig10-extreme.md) | Local supply-demand disturbances and price recovery. |
| [Preference evaluation](docs/experiments/fig11-preferences.md) | Buyer priorities and their effects on market outcomes. |

## Citation

Please cite the manuscript when referring to the proposed CRCP mechanism:

> Hengdi Wang, Yebo Feng, Konglin Zhu, Lin Zhang, and Jiahua Xu.  
> *Liquidity Provision for Cross-Regional Computing Power Market via Automated Market Makers.*

Machine-readable citation information is available in [CITATION.cff](CITATION.cff). Cite the relevant baseline publications separately when using their implementations. Publication venue and acceptance status for the CRCP manuscript are not inferred from the supplied PDF.

## License and attribution

Original repository code is distributed under the [MIT License](LICENSE). Manuscript figures retain the original authors' rights, and third-party datasets remain subject to their own licenses.

All included figure assets originate from the supplied manuscript. Their source pages, crop coordinates, and file hashes are recorded in the [figure manifest](assets/paper/manifest.json).
