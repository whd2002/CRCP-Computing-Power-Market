import numpy as np
from .common import canvas, require, numeric, normalized, ylabel, bars, boxes, export


MODES = ['rate', 'money']
MODE_LABELS = ['Rate-oriented', 'Money-oriented']


def summary_rows(tables, method):
    summary = require(tables['summary'], ['method', 'mode', 'buyer_utility', 'seller_utility',
                                          'completion', 'hhi_seller'], 'Figure 11 summary')
    rows = summary[summary.method == method].set_index('mode')
    if rows.index.duplicated().any() or set(MODES) - set(rows.index):
        raise ValueError(f'Expected one row for each preference population: {method}')
    return rows.loc[MODES]


def utilities(axis, tables, options):
    for index, method in enumerate(options.methods):
        rows = summary_rows(tables, method)
        values = []
        for mode in MODES:
            values.extend([rows.loc[mode, 'buyer_utility'], rows.loc[mode, 'seller_utility']])
        if 'utility' in options.references:
            values = normalized(values, 'utility', options)
        bars(axis, values, method, index, options)
    axis.set_xticks(range(4), ['Rate\nbuyer', 'Rate\nseller', 'Money\nbuyer', 'Money\nseller'])
    axis.set(title='(a) Participant utility', ylabel='Normalized utility' if 'utility' in options.references else 'Utility (CNY)')
    axis.legend(fontsize=8, frameon=False)


def prices(axis, tables, options):
    groups = {method: [numeric(require(tables[f'{method}_{mode}_11b'], ['price'], '11b'), 'price')
                       for mode in MODES] for method in options.methods}
    boxes(axis, groups, MODE_LABELS, options)
    axis.set_title('(b) Price distribution')


def market_metric(axis, tables, options, metric, title):
    for index, method in enumerate(options.methods):
        rows = summary_rows(tables, method)
        values = numeric(rows, metric)
        if metric == 'completion' and np.any((values < 0) | (values > 1)):
            raise ValueError('Completion must be a fraction in [0,1]')
        values = normalized(values, metric, options) if metric != 'completion' else values
        bars(axis, values, method, index, options)
    axis.set_xticks(range(2), MODE_LABELS)
    axis.set(title=title, ylabel=ylabel(metric, options))
    if metric == 'completion':
        axis.set_ylim(0, 1.03)
    axis.legend(fontsize=8, frameon=False)


def render(tables, options):
    figure, axes = canvas()
    utilities(axes[0], tables, options)
    prices(axes[1], tables, options)
    market_metric(axes[2], tables, options, 'completion', '(c) Service completion')
    market_metric(axes[3], tables, options, 'hhi_seller', '(d) Market concentration')
    export(figure, 11, options, tables)
