import numpy as np
from .common import canvas, require, numeric, normalized, ylabel, line, bars, export


def completion(axis, tables, options):
    for method in options.methods:
        table = require(tables[f'{method}_8a'], ['fraction', 'completion'], '8a').sort_values('fraction')
        values = numeric(table, 'completion')
        if np.any((values < 0) | (values > 1)):
            raise ValueError('Completion must be recorded as a fraction in [0,1]')
        line(axis, numeric(table, 'fraction'), values, method)
    axis.set(title='(a) Service completion', xlabel='Transaction progress', ylabel='Completion rate', ylim=(0, 1.03))


def concentration(axis, tables, options):
    for method in options.methods:
        table = require(tables[f'{method}_8b'], ['fraction', 'hhi_seller'], '8b').sort_values('fraction')
        line(axis, numeric(table, 'fraction'), normalized(numeric(table, 'hhi_seller'), 'hhi_seller', options), method)
    axis.set(title='(b) Market concentration', xlabel='Transaction progress', ylabel=ylabel('hhi_seller', options))


def response(axis, tables, options):
    reference = None
    for method in options.methods:
        table = require(tables[f'{method}_8c'], ['time', 'price', 'demand_supply'], '8c').sort_values('time')
        current = (numeric(table, 'time'), numeric(table, 'demand_supply'))
        if reference is None:
            reference = current
        elif not (np.array_equal(reference[0], current[0]) and np.allclose(reference[1], current[1], equal_nan=True)):
            raise ValueError('Supply-demand response methods must use the same time grid and market trace')
        line(axis, current[0], normalized(numeric(table, 'price'), 'price', options), method)
    secondary = axis.twinx()
    secondary.plot(reference[0], reference[1], color='#7754A2', linestyle='--', linewidth=1.3, label='Demand / supply')
    secondary.set_ylabel('Demand / supply', fontsize=9)
    secondary.legend(loc='upper left', fontsize=7, frameon=False)
    axis.set(title='(c) Price response', xlabel='Hourly slot', ylabel=ylabel('price', options))


def manipulation(axis, tables, options):
    targets = [0.1, 0.5, 1.5, 2.0]
    for index, method in enumerate(options.methods):
        table = require(tables[f'{method}_8d'], ['multiplier', 'capital', 'reached'], '8d').set_index('multiplier')
        if table.index.duplicated().any() or set(targets) - set(table.index):
            raise ValueError('Manipulation table needs one row per requested target')
        rows = table.loc[targets]
        reached = rows.reached.astype(str).str.lower().isin(['true', '1']).to_numpy()
        values = normalized(numeric(rows, 'capital'), 'capital', options)
        values = np.where(reached, values, np.nan)
        bars(axis, values, method, index, options)
    axis.set_xticks(range(4), ['0.1×', '0.5×', '1.5×', '2.0×'])
    axis.set(title='(d) Manipulation replay proxy', xlabel='Target price multiplier', ylabel=ylabel('capital', options))
    axis.text(0.02, 0.98, 'Missing bars: target not reached', transform=axis.transAxes, va='top', fontsize=7)


def render(tables, options):
    figure, axes = canvas()
    completion(axes[0], tables, options)
    concentration(axes[1], tables, options)
    response(axes[2], tables, options)
    manipulation(axes[3], tables, options)
    for axis in axes:
        axis.legend(fontsize=8, frameon=False, loc='best')
    export(figure, 8, options, tables)
