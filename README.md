# CRCP: Cross-Regional Computing Power Market

**Liquidity Provision for Cross-Regional Computing Power Market via Automated Market Makers**

Hengdi Wang · Yebo Feng · Konglin Zhu · Lin Zhang · Jiahua Xu

Research software for a computing-service market that combines regional automated market makers, concentrated liquidity, communication-aware routing, and explicit settlement accounting.

<p align="center"><img src="assets/paper/fig-01.png" width="640" alt="Cross-regional computing power market scenario"></p>

Fragmented computing services are aggregated into regional pools; buyers can access remote resources when local supply is insufficient.

**Release status:** implementation-only research release. No experiments, training, execution checks, or tests have been run for this release. The two explanatory images displayed here are cropped directly from the supplied manuscript; experimental result figures are kept in their dedicated documents. Numerical results quoted below are **paper-reported results**, not outputs produced by this repository. The three baselines are independent adaptations; the original authors' implementations and trained checkpoints are not bundled. See [implementation scope](docs/implementation-notes.md) before interpreting a future comparison.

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

<p align="center"><img src="assets/paper/fig-05.png" width="960" alt="Initialization, transaction, and finalization stages"></p>

Initialization, transaction processing, and finalization form a complete market operation for each time slot.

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

## Mathematical model and implementation

This section develops the market equations from service standardization through settlement. The symbols are simplified to one pool and one time slot where region, GPU class, and transaction indices are unnecessary. The implementation retains those indices in its data structures and logs.

### 1. Standardizing heterogeneous computing services

Let a device contribute an available service duration of $h_s$ hours. Within its GPU class, its standardized contribution is

$$
q_s=\alpha_s h_s,\qquad
\alpha_s=\frac{p_{\mathrm{configuration},s}}{p_{\mathrm{reference},j}}.
$$

The conversion factor accommodates differences in companion resources. It does not turn unlike GPU models into substitutes. Each submitted order retains its class, provider identity, region, and physically available capacity. Reported supply and deliverable supply are distinct fields so that shortfall accounting can be represented explicitly.

### 2. Constant-product quotes

For total pricing reserves $C$ and $M$, define the invariant and marginal price as

$$
K=CM,\qquad p=\frac{M}{C}.
$$

A buyer requesting $q$ computing tokens receives an exact-output quote, whereas a seller submitting $q$ tokens receives an exact-input quote:

$$
B(q)=\frac{K}{C-q}-M,\qquad
S(q)=M-\frac{K}{C+q}.
$$

These quotes account for movement along the reserve curve. A buyer therefore pays the average execution price $B(q)/q$, not simply the initial marginal price. Its relative slippage is

$$
\delta_{buy}(q)=\frac{B(q)/q-p}{p}=\frac{q}{C-q}.
$$

`Pool.quote_buy` and `Pool.quote_sell` calculate quotes without mutation; `Pool.buy` and `Pool.sell` execute reserve changes. This separation allows a buyer to compare pools before committing to one.

### 3. Concentrated liquidity and feasible capacity

The reserve curve includes virtual tokens but delivery and monetary settlement use only real tokens:

$$
C=C_r+\frac{L}{\sqrt{p_u}},\qquad
M=M_r+L\sqrt{p_l},\qquad CM=L^2.
$$

At a price $p$ within the cloud-price interval, the real reserves are

$$
C_r(p)=L\left(\frac{1}{\sqrt p}-\frac{1}{\sqrt{p_u}}\right),\qquad
M_r(p)=L\left(\sqrt p-\sqrt{p_l}\right).
$$

Consequently, the maximum feasible purchase and additional sale are bounded by

$$
q_{buy}^{max}=C_r,\qquad
q_{sell}^{max}=\frac{L}{\sqrt{p_l}}-C.
$$

At the upper boundary, real computing reserves are exhausted; at the lower boundary, real monetary reserves are exhausted. Virtual liquidity reduces price impact but never creates an extra deliverable GPU service. The implementation rejects infeasible swaps before their account transfers.

### 4. Equilibrium initialization and LP ownership

The chosen equilibrium balances computing-token capacity on the two sides of the feasible interval. Given an LP contribution $\Delta C_l$, the paired liquidity and monetary deposit are

$$
\Delta L_l=\frac{\Delta C_l}{1/\sqrt{p_{eq}}-1/\sqrt{p_u}},\qquad
\Delta M_l=\Delta L_l(\sqrt{p_{eq}}-\sqrt{p_l}).
$$

An LP's ownership share is

$$
\gamma_l=\frac{\Delta L_l}{\sum_{l'}\Delta L_{l'}}.
$$

Named LP deposits are supported by the lifecycle implementation; the prepared-data default aggregates them into one LP per pool. Multiple LP deposits must sum to the pool's declared initial computing liquidity. Ownership accounting, economic utility, and final transfers are retained per LP.

### 5. Communication feasibility and routing

Wireless uplink capacity follows the paper's Shannon model:

$$
\widetilde R_b^{up}=W_b^{up}\log_2\left(1+
\frac{P_b^{up}h_b^{up}}{N_0W_b^{up}+I_b^{up}}\right).
$$

An end-to-end service path is limited by its slowest access or wired link:

$$
R_{bs}^{up}=\min\left\{\widetilde R_b^{up},\min_m \overline R_{bsm}^{up}\right\},\qquad
R_{bs}^{down}=\min\left\{\widetilde R_b^{down},\min_m \overline R_{bsm}^{down}\right\}.
$$

For buyer $b$, the candidate set contains only sellers satisfying all of the following:

$$
\mathcal F_b=\left\{s:
j_s=j_b,\ q_s^{remaining}\ge q_b,\
R_{bs}^{up}\ge R_b^{up,min},\ R_{bs}^{down}\ge R_b^{down,min},\
B_s(q_b)(1+f)\le\min\{m_b,v_bq_b,p_{u,b}q_b\}
\right\}.
$$

The weighted objective introduced above selects a seller from this set. The routing implementation indexes the supplied sparse communication edges and reuses a pool quote when several eligible sellers share the same pool. Its diagnostics record rejected capacity, communication, liquidity, and affordability conditions. Successful selections record the score, slippage, achieved rates, and whether the service crosses a region boundary.

### 6. Fees, account transfers, and service rights

With swap fee $f$, a buyer pays $B(q)(1+f)$ and a seller receives $S(q)(1-f)$. Fee balances are held separately from reserves used for pricing. Each transfer records a source account, destination account, asset class, stage, participant reference, and amount.

$$
\Delta m_b=-B(q)(1+f),\qquad
\Delta m_s=S(q)(1-f),\qquad
\Delta F=fB(q)\ \text{or}\ fS(q).
$$

The real-asset ledger tracks computing tokens by originating pool and GPU class. Virtual reserves never enter the ledger. Purchased service rights are not reoffered for resale. Shortfall charges are recorded as liabilities when they exceed available seller proceeds; actual collateral collection is outside this simulator.

The account record also exposes the real-asset conservation residual

$$
\epsilon_a=\sum_x \mathrm{balance}_{x,a}^{final}
-\sum_x \mathrm{balance}_{x,a}^{initial},
$$

for every asset $a$. This is a runtime diagnostic that future executions can export, not a claim that a check has already been executed.

### 7. Unsold supply and final settlement

For a seller that submitted $q_s$ but sold only $q_s^{sold}$, the unsold quantity and proportional reversals are

$$
q_s^{return}=q_s-q_s^{sold},\quad
M_s^{return}=M_s^{sell}\frac{q_s^{return}}{q_s},\quad
F_s^{return}=F_s^{sell}\frac{q_s^{return}}{q_s}.
$$

The seller receives its unsold computing tokens and monetary fee refund, and returns the corresponding provisional proceeds. The pool then distributes remaining real assets and fee revenue to LPs:

$$
C_l^{left}=\gamma_l C^{left},\qquad
M_l^{left}=\gamma_l(M^{left}+F^{left}).
$$

The lifecycle uses explicit initialization, seller submission, buyer processing, and finalization methods. Seller receipts preserve the original proceeds and fee amounts, so refunds cannot accidentally be recomputed at a later pool price.

### 8. Utilities and misreporting analysis

The principal participant utilities are calculated from actual accounting entries:

$$
U_b=\sum_k\left(p_{u,b}q_{bk}-B_k(q_{bk})-F_{bk}\right)-\phi_b,
$$

$$
U_s=(M_s^{sell}-M_s^{return})-p_l(q_s-q_s^{return})
-(F_s^{sell}-F_s^{return})-\varphi_s-\phi_s,
$$

$$
U_l=p_l C_l^{left}+M_l^{left}-p_l C_l^{deposit}-M_l^{deposit}.
$$

The shortfall charge follows the paper's tolerance-based expression:

$$
\varphi_s=\beta p_u[q_s^{reported}-q_s^{delivered}-\eta]_+,\qquad\beta>1.
$$

The counterfactual module can replay the same slot under honest and altered reports. It compares participant utility vectors, calculates harm to other participants, and evaluates the chosen externality convention:

$$
H_d=\sum_{u\ne d}[U_u^{honest}-U_u^{reported}]_+,\qquad
\phi_d=\max\{0,H_d,G_d\}.
$$

The module distinguishes the manuscript's literal sign from a deviation-gain interpretation of $G_d$. It returns both gross and post-charge deviations. This makes the modeling choice inspectable rather than silently substituting one theoretical interpretation for another.

## Baseline algorithms in the shared environment

Each baseline has its own internal decision process and diagnostic outputs. Shared data and metrics facilitate comparison; they do not imply that the original baseline papers used identical assumptions.

### GTA: strategic provider pricing

For provider $s$, let $Q_s(\mathbf p)$ be the capacity-constrained allocation obtained from buyers' feasible choices. The implemented noncooperative payoff and best response are

$$
\Pi_s(\mathbf p)=(p_s-c_s)Q_s(\mathbf p),\qquad
p_s^{BR}\in\arg\max_{p_s\in[\max(c_s,p_l),p_u]}\Pi_s(p_s,\mathbf p_{-s}).
$$

The solver constructs sparse feasible buyer-seller edges, evaluates a price grid and buyer affordability breakpoints, and refines around the best sampled price. Sequential updates optionally use damping and warm starts. It tracks allocations, provider profits, price changes, repeated price states, and sampled unilateral improvement:

$$
\widehat r_s=\max_{p\in\mathcal P_s^{searched}}\Pi_s(p,\mathbf p_{-s})-\Pi_s(\mathbf p).
$$

Termination distinguishes sampled stationarity, a price cycle, and an iteration limit. The sampled regret is not a certificate for the entire continuous strategy space. Solver details and source limitations are described in the [GTA folder](methods/gta/).

### DAM: reservations, uncertainty, and backup auctions

The auction groups compatible GPU classes, orders buyers and sellers by bids and asks, restricts participants through pivotal indices, and allocates admitted buyers using a discretized knapsack. For a seller with overbooking rate $\lambda$, reservation feasibility is represented by

$$
\sum_b q_b x_{bs}\le (1+\lambda)q_s^{reported},\qquad
\sum_s x_{bs}\le1,\qquad x_{bs}\in\{0,1\}.
$$

Bid matrices can encode pair-specific values. Critical-price searches repeatedly call the allocation rule under altered buyer bids or seller asks. Contract construction checks buyer affordability, seller individual rationality, and per-contract nonnegative auctioneer margin before execution.

Common Monte Carlo scenarios are reused across candidate overbooking rates. With attendance variable $A_b$ and available service $Q_s^{available}$, the risk calculation estimates

$$
\Pr\left(\sum_b A_b q_bx_{bs}>Q_s^{available}\right),
\qquad
\Pr(\text{buyer service failure}\mid A_b=1).
$$

Feasible candidate rates are ranked by expected welfare. At execution, reservations consume actual service capacity; unfulfilled reservations receive explicitly recorded compensation under the configured adaptation rule. Remaining buyers and available sellers enter a second auction. Contract status, rate-search outcomes, transfers, and residual utility adjustments can all be exported. See [DAM implementation](methods/dam/) for the distinction between these mechanisms and the source paper's complete stochastic contract model.

### CTF: contract menus and DiffGAN-TD3

The CTF implementation includes contract decoding, an explicit trace-conditioned decision environment, replay storage, offline and online training programs, and checkpoint-controlled inference. Its stated type utility is

$$
u_k(q_l,m_l)=\theta_k\log(1+q_l)-m_l.
$$

Contract feasibility evaluates individual rationality and all pairwise incentive constraints:

$$
u_k(q_k,m_k)\ge0,\qquad
u_k(q_k,m_k)\ge u_k(q_l,m_l)\quad\forall k,l.
$$

An optional monotone-envelope decoder constructs increasing allocations and adjacent payment increments consistent with the adopted single-crossing utility. The alternative raw decoder retains unconstrained actor outputs and uses explicit feasibility penalties. Checkpoint metadata records which contract semantics were used during training.

The deterministic diffusion actor produces a contract action through a finite reverse denoising sequence. Twin critics use the clipped target-policy target

$$
y=r+\gamma(1-d)\min_{i=1,2}Q_i^{target}
\left(s',\operatorname{clip}(\pi^{target}(s')+\varepsilon)\right).
$$

Critic training combines Bellman error with a conditional GAN term comparing target returns and predicted returns. Actor updates are delayed; target networks use Polyak averaging:

$$
\mathcal L_Q=\sum_{i=1}^{2}\mathbb E[(Q_i(s,a)-y)^2]
+\lambda_{GAN}\mathcal L_{adversarial},\qquad
\psi^{target}\leftarrow\tau\psi+(1-\tau)\psi^{target}.
$$

The learning reward accounts for provider revenue, expected service cost, IC/IR violation, and excess capacity commitments. Online training consumes supplied chronological market states rather than inventing demand traces. Checkpoints include model parameters, target networks, optimizers, type ordering, scaling constants, and training counters. Inference checks worst-case menu violations and, for new checkpoints, reserves the purchased contract quantity at its full payment. Any excess over requested demand is recorded separately and excluded from fulfilled-demand inflation.

The detailed architecture and exact mathematical choices remain an independent adaptation where original source details were unavailable. See [CTF implementation](methods/ctf/) and [baseline research](docs/baselines.md).

## Algorithm-to-output workflow

| Step | CRCP | GTA | DAM | CTF |
|---|---|---|---|---|
| Initialize | Bounds, real/virtual reserves, LP accounts | Feasible graph and initial prices | Bid/ask sets and common uncertainty scenarios | Checkpoint, type grid, normalization |
| Decide | Reserve quote and buyer routing | Refined best-response iteration | Reservation allocation and critical prices | Diffusion action and feasible contract selection |
| Execute | Real-asset transfers and service rights | Fixed-price service assignment | Reservations followed by backup clearing | Full contract payment and capacity reservation |
| Finalize | Seller reversals, fee allocation, LP utilities | Provider payoff and sampled-regret report | Compensation and auctioneer-margin report | Menu violations and excess-service report |
| Export | Ledger, routing, rejection, settlement | Iteration history and provider outcomes | Risk search, contracts, compensation | Menu feasibility and contract choices |

All experiment families call these implementations through a common execution interface. The `--audit` option exports detailed method-specific tables, while ordinary experiment outputs retain the per-panel measurement interface. [`configs/methods.json`](configs/methods.json) supplies constructor parameters for the expanded implementations. It is distinct from the manuscript's reported settings.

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


| Quantity at the reported full trade scale | CRCP | GTA | CTF | DAM |
|---|---:|---:|---:|---:|
| Order completion | 97.2% | 95.7% | 93.4% | 91.9% |
| Normalized HHI, as reported | 0.61 | 1.00 | 0.73 | 0.89 |

The completion-rate improvement over GTA is **1.5 percentage points**. The paper reports HHI reductions of 39.0%, 31.5%, and 16.4% relative to GTA, DAM, and CTF, respectively. It also reports closer price tracking of local demand/supply changes and a higher manipulation cost. The exact attack protocol and normalization constants are not provided in the supplied PDF, so the implemented attack experiment is explicitly labeled a replay-based proxy.

Read [the basic-evaluation document](docs/experiments/fig08-basic.md) for the original figure, metric definitions, four panel implementations, and the attack-model boundary.

### Scalability — Figure 9


| Participant scale | Buyer utility gain over the best competing baseline | Seller utility gain over the best competing baseline |
|---|---:|---:|
| 0.5× | 14.6% | 16.7% |
| 1.0× | 7.4% | 9.6% |
| 1.5× | 9.7% | 15.8% |
| 2.0× | 13.1% | 16.3% |

The paper describes a more concentrated price distribution for CRCP. The original figure’s mean transaction times are 102, 155, 198, and 246 ms across the four scales, with a reported maximum of 274 ms. These are manuscript measurements on the stated NVIDIA A800 PCIe 80 GB server, not performance guarantees for this Python implementation. The experiment code records both transaction time and end-to-end amortized time to expose initialization and optimization overhead.

Read [the scalability document](docs/experiments/fig09-scalability.md) for sampling semantics, utility definitions, and runtime measurement scope.

### Extreme supply-demand imbalance — Figure 10


The paper studies four local disturbances: halving supply, doubling supply, halving demand, and doubling demand. CRCP is reported to restore prices toward equilibrium more rapidly than competing approaches. Cross-regional purchases connect inexpensive remote resources with scarce local markets, while concentrated liquidity limits abrupt reserve-driven price changes.

The corresponding code exposes all four perturbations and logs selected-pool prices. It also reports a configurable-style recovery statistic using a stated 5% equilibrium band. That band is an implementation convention, not a threshold claimed by the paper. See [the extreme-case document](docs/experiments/fig10-extreme.md).

### Buyer preferences — Figure 11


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

To use the expanded method configuration and export detailed account/decision records, append `--method-config configs/methods.json --audit` to an experiment command. CTF also provides an explicitly invoked trace-conditioned training program, `python -m methods.ctf.train_online --trace data/processed/ctf_states.npz --output checkpoints/online`. The required arrays and training semantics are described in the [data contract](docs/data.md). No training or evaluation command has been run as part of this update.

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
