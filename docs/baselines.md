# Baseline identification and source research

This document records how the three comparison methods were identified, what sources were accessible, and how their independent implementations relate to the cited work.

## Search procedure

Search date: **2026-12-14**. The supplied manuscript explicitly names GTA, DAM, and CTF in Section VI-A and maps them to references [4], [32], and [46]. These names were not selected arbitrarily.

For each title, Crossref's title-query API was used to locate the publication DOI. OpenAlex DOI records were consulted for abstracts and open-access locations. GitHub's public repository search API was queried for the distinguishing paper-title phrase. All three title searches returned zero repositories during this session. Title search can miss repositories with unrelated names or unpublished code; therefore the result is recorded as **official implementation not located**, not **official implementation does not exist**.

| Label | GitHub repository search phrase | Returned repositories |
|---|---|---:|
| GTA | `Symbiotic Resource Pricing` | 0 |
| DAM | `Effective Two-Stage Double Auction` | 0 |
| CTF | `Contract-Theoretic Computing-Power Trading` | 0 |

## GTA — Game-Theoretic Approach

**Reference:** A. B. Rahman, P. Charatsaris, E. E. Tsiropoulou, and S. Papavassiliou, “Symbiotic Resource Pricing in the Computing Continuum Era,” *IEEE Transactions on Mobile Computing*, vol. 24, no. 7, pp. 6474–6487, 2025.

- [DOI](https://doi.org/10.1109/TMC.2025.3542017)
- [Publisher record](https://ieeexplore.ieee.org/document/10887114/)
- [Crossref metadata](https://api.crossref.org/works/10.1109/TMC.2025.3542017)
- [OpenAlex record](https://api.openalex.org/works/https://doi.org/10.1109/TMC.2025.3542017)

The accessible abstract describes symbiotic pricing across cloud, edge, and fog providers, with both noncooperative and cooperative pricing families. CRCP's manuscript selects the noncooperative branch as its GTA baseline. OpenAlex did not identify an open-access full-text location during the search. Exact original demand functions, equilibrium updates, and adaptation settings were not available in the supplied material.

The implementation in [`methods/gta/game.py`](../methods/gta/game.py) performs sequential best responses over a price grid, affordability breakpoints, and local refinements. A provider chooses a price to maximize `(price − ask) × allocated quantity`, with other provider prices held fixed. Buyer assignment uses sparse communication-aware candidate edges. The solver records sampled regret, optionally damps updates, and distinguishes sampled stationarity, cycles, and iteration limits. This is an explicit noncooperative **adaptation**, not a verified reproduction of the original equilibrium algorithm.

## DAM — Double Auction Mechanism

**Reference:** S. Wu, M. Liwang, D. Wang, X. Wang, C. Wu, J. Tang, L. Li, and X. Xia, “Effective Two-Stage Double Auction for Dynamic Resource Provision Over Edge Networks via Discovering the Power of Overbooking,” *IEEE Transactions on Services Computing*, vol. 18, no. 6, pp. 3723–3735, 2025.

- [DOI](https://doi.org/10.1109/TSC.2025.3621697)
- [Publisher record](https://ieeexplore.ieee.org/document/11204540/)
- [Public manuscript](https://arxiv.org/abs/2501.04507)
- [Crossref metadata](https://api.crossref.org/works/10.1109/TSC.2025.3621697)

The public manuscript was downloaded into the local research workspace and its algorithm sections were read. Stage I is OPDAuction: participant sorting, pivotal indices, knapsack-based member assignment, binary-search contract pricing, and risk-aware overbooking. Stage II is RBDAuction, which clears residual demand and capacity after reservation execution.

[`methods/dam/auction.py`](../methods/dam/auction.py) implements bid/ask sorting, a pivotal participant restriction, discretized 0–1 knapsack, critical-price searches, and overload estimation. [`methods/dam/mechanism.py`](../methods/dam/mechanism.py) searches an overbooking grid, executes feasible reservations, and clears remaining requests in a backup auction.

Pair-specific bids are supported, with scalar bids as a fallback. Independent Bernoulli attendance and availability define common scenarios for seller-overload and conditional buyer-failure estimates. Observed trace demand is used for actual execution. A reservation book records fulfillment, default compensation, and utility transfers; the full source volunteer-selection procedure and original risk distributions are not claimed to be recovered. Infeasible or deficit-producing contracts are rejected. The public paper's guarantee cannot automatically be transferred to this adapted allocator. No truthfulness or approximation-ratio claim is made for this code.

## CTF — Contract-Theoretic Framework

**Reference:** Y. Peng, Q. Li, and W. Jin, “Contract-Theoretic Computing-Power Trading via Diffusion Policies With GAN Critics in Mobile Edge Environments,” *IEEE Transactions on Mobile Computing*, vol. 25, no. 12, pp. 24267–24282, 2026.

- [DOI](https://doi.org/10.1109/TMC.2026.3732503)
- [Publisher record](https://ieeexplore.ieee.org/document/11684496/)
- [Crossref metadata](https://api.crossref.org/works/10.1109/TMC.2026.3732503)
- [OpenAlex record](https://api.openalex.org/works/https://doi.org/10.1109/TMC.2026.3732503)

The accessible abstract names **DiffGAN-TD3**, deterministic diffusion actors, GAN-regularized critics, compact state features, and rewards incorporating incentive compatibility and individual rationality. OpenAlex did not provide an open-access full-text location during the search. Exact network sizes, state definitions, type distributions, reward coefficients, and training data were not recovered.

[`methods/ctf/`](../methods/ctf/) supplies a clearly identified independent implementation: deterministic denoising actor, clipped target-policy smoothing, twin Q critics, delayed actor updates, Polyak targets, a conditional return discriminator, trace-conditioned experience collection, replay storage, and resumable model/optimizer checkpoints. Its type-utility function is `theta × log(1 + quantity) − payment`, a stated adaptation choice. Raw and monotone-envelope decoders are available. Inference rejects menus exceeding the configured maximum pairwise IC/IR violation tolerance and requires a supplied checkpoint. New checkpoints preserve full menu quantities and payments; explicitly identified legacy checkpoints retain unit-price conversion. Original type distributions, state transitions, and hyperparameters remain unconfirmed.

## Shared comparison boundary

All four methods use the same prepared participants, GPU classes, links, external-cloud limits, preference objective, and demand-weighted completion definition. Each receives an independent copy of a slot, preventing one method's reserve changes from contaminating another. Source algorithms differ in their original market assumptions, so this shared environment is itself an adaptation. The repository records these boundaries instead of labeling independent code as official baseline software.
