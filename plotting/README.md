# Experimental figure plotting

This directory separates figure rendering from experiment execution. It contains drawing code for every panel of Figures 8–11 and the paper's original experimental figures under [`paper_results/`](paper_results/).

**Nothing in this directory has been executed for this release. No new chart has been generated.** Importing the package does not simulate a market, train a model, or render a figure.

## Directory contents

| File or folder | Purpose |
|---|---|
| `common.py` | Consistent method colors, legends, grouped bars, boxplots, normalization, export, and provenance. |
| `fig08.py` | Completion and HHI curves, dual-axis supply-demand response, and manipulation-capital bars. |
| `fig09.py` | Buyer/seller utility bars, grouped price distributions, and separate runtime measurement scopes. |
| `fig10.py` | Four price-recovery panels restricted to one selected hourly pool lifetime. |
| `fig11.py` | Preference-specific utilities, price distributions, completion, and concentration. |
| `render.py` | Independent command-line interface for loading already-produced CSV tables and rendering figures. |
| `paper_results/` | Original Figures 8–11, a provenance manifest, and a partial table of paper-reported numeric observations. |

## Later use with computed results

After producing experiment CSV files, rendering can be invoked separately. These commands are provided for future use and have not been run:

```bash
python -m plotting.render --figure 8 --input results/fig08 --output results/charts/fig08
python -m plotting.render --figure 9 --input results/fig09 --output results/charts/fig09
python -m plotting.render --figure 10 --input results/fig10 --output results/charts/fig10 --time 0
python -m plotting.render --figure 11 --input results/fig11 --output results/charts/fig11
```

PNG and vector PDF are the default export formats. Use `--formats png pdf svg`, `--dpi 300`, and `--methods CRCP GTA DAM CTF` to control export. A subset of methods is supported. Method colors and group positions remain consistent across panels. Plot outputs use `figure-N-computed` filenames and cannot target the original manuscript-image directories.

## Table requirements

| Figure | Required files | Main columns |
|---|---|---|
| 8 | `{method}_8a.csv` through `{method}_8d.csv` | Trade fraction/completion; fraction/HHI; time/price/demand-supply; target/capital/reached. |
| 9 | `summary.csv`, `{method}_{scale}_9c.csv` | Method/scale/utilities/runtime; individual price observations. |
| 10 | `{method}_10a.csv` through `{method}_10d.csv` | Hourly slot and recorded pool price; original row order is preserved. |
| 11 | `summary.csv`, `{method}_{mode}_11b.csv` | Method/mode/utilities/completion/HHI; individual price observations. |

The experiment programs already produce these files. The renderer does not accept the partial `paper_results/reported_values.csv` as a replacement for full measured data. Empty price distributions remain empty, unreachable attack targets remain missing, and a missing required summary file raises an explicit input error.

## Scientific presentation conventions

- Raw metric units are used unless a fixed positive normalization constant is supplied with `--reference`. One constant is shared across methods for each metric; no method is independently rescaled to look better.
- Figure 11 uses a shared `utility` reference for its combined buyer/seller panel. Figure 9 accepts separate `buyer_utility` and `seller_utility` constants because they occupy separate panels.
- Boxplots use actual price observations. Runtime error bars show recorded minimum/maximum values around the mean, not a confidence interval. Full-slot amortized timing is shown separately with dotted lines.
- Figure 10 uses `--time` or the earliest recorded slot and records that selection in metadata. Different hourly pools are never silently joined into a single recovery trajectory.
- Figure 8(d) is labeled as a replay proxy because the source manuscript does not fully specify its original adversarial experiment. An unreachable target is not plotted as zero capital.
- Every exported figure has accompanying JSON listing options, source tables, row counts, and source-file hashes when loaded from disk. No paper outcome is injected into computed results.

The existing `--plot` option in experiment entry points delegates to this directory. Original result figures remain available in the dedicated experiment documents and in [`paper_results/`](paper_results/README.md).
