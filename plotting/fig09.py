import numpy as np
from .common import COLORS, canvas, require, numeric, normalized, ylabel, bars, boxes, export


SCALES = [0.5, 1.0, 1.5, 2.0]


def summary_rows(tables, method):
    summary = require(tables['summary'], ['method', 'scale', 'buyer_utility', 'seller_utility',
                                          'minimum_ms', 'mean_ms', 'maximum_ms', 'amortized_ms'], 'Figure 9 summary')
    rows = summary[summary.method == method].set_index('scale')
    if rows.index.duplicated().any() or set(SCALES) - set(rows.index):
        raise ValueError(f'Expected one summary row per participant scale for {method}')
    return rows.loc[SCALES]


def utilities(axis, tables, options, metric, title):
    for index, method in enumerate(options.methods):
        rows = summary_rows(tables, method)
        bars(axis, normalized(numeric(rows, metric), metric, options), method, index, options)
    axis.set_xticks(range(4), [f'{scale:.1f}×' for scale in SCALES])
    axis.set(title=title, xlabel='Participant scale', ylabel=ylabel(metric, options))
    axis.legend(fontsize=8, frameon=False)


def prices(axis, tables, options):
    groups = {method: [numeric(require(tables[f'{method}_{scale}_9c'], ['price'], '9c'), 'price')
                       for scale in SCALES] for method in options.methods}
    boxes(axis, groups, [f'{scale:.1f}×' for scale in SCALES], options)
    axis.set(title='(c) Price distribution', xlabel='Participant scale')


def runtime(axis, tables, options):
    for method in options.methods:
        rows = summary_rows(tables, method)
        lower, mean, upper = [numeric(rows, key) for key in ['minimum_ms', 'mean_ms', 'maximum_ms']]
        finite = np.isfinite(lower) & np.isfinite(mean) & np.isfinite(upper)
        if np.any((lower[finite] > mean[finite]) | (mean[finite] > upper[finite])):
            raise ValueError('Runtime extrema must bracket the recorded mean')
        axis.errorbar(SCALES, mean, yerr=[mean - lower, upper - mean], color=COLORS[method],
                       marker='o', capsize=3, linewidth=1.3, label=f'{method}: buyer processing')
        axis.plot(SCALES, numeric(rows, 'amortized_ms'), color=COLORS[method], linestyle=':',
                   linewidth=1.2, label=f'{method}: full-slot amortized')
    axis.set(title='(d) Processing time', xlabel='Participant scale', ylabel='Time per buyer (ms)')
    axis.legend(fontsize=6.5, frameon=False)


def render(tables, options):
    figure, axes = canvas()
    utilities(axes[0], tables, options, 'buyer_utility', '(a) Buyer utility')
    utilities(axes[1], tables, options, 'seller_utility', '(b) Seller utility')
    prices(axes[2], tables, options)
    runtime(axes[3], tables, options)
    export(figure, 9, options, tables)
