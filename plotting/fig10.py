import numpy as np
from .common import canvas, require, numeric, normalized, ylabel, line, export


PANELS = {'10a': 'Supply reduced by half', '10b': 'Supply doubled',
          '10c': 'Demand reduced by half', '10d': 'Demand doubled'}


def resolve_slot(tables, options):
    available = set()
    for method in options.methods:
        for panel in PANELS:
            table = require(tables[f'{method}_{panel}'], ['time', 'price'], panel)
            available.update(table.time.unique())
    if not available:
        raise ValueError('No recorded pool prices are available for the extreme-condition figure')
    selected = options.time if options.time is not None else min(available)
    if selected not in available:
        raise ValueError('Selected hourly slot is absent from the supplied price histories')
    options.selected_time = int(selected)
    return selected


def trajectory(axis, tables, options, panel, time):
    for method in options.methods:
        table = tables[f'{method}_{panel}']
        selected = table[table.time == time]
        if selected.empty:
            continue
        progress = np.linspace(0, 1, len(selected))
        line(axis, progress, normalized(numeric(selected, 'price'), 'price', options), method)
    letter = panel[-1]
    axis.set(title=f'({letter}) {PANELS[panel]}', xlabel='Within-slot observation progress', ylabel=ylabel('price', options))
    axis.text(0.02, 0.03, f'Hourly slot {time}', transform=axis.transAxes, fontsize=8)
    axis.legend(fontsize=8, frameon=False)


def render(tables, options):
    time = resolve_slot(tables, options)
    figure, axes = canvas()
    for axis, panel in zip(axes, PANELS):
        trajectory(axis, tables, options, panel, time)
    export(figure, 10, options, tables)
