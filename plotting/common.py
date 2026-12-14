from dataclasses import dataclass, field, asdict
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


COLORS = {'CRCP': '#1676AD', 'GTA': '#D9812B', 'DAM': '#C75050', 'CTF': '#737373'}
MARKERS = {'CRCP': '^', 'GTA': 'o', 'DAM': 'v', 'CTF': 'D'}
LABELS = {'buyer_utility': 'Buyer utility (CNY)', 'seller_utility': 'Seller utility (CNY)',
          'price': 'Price (CNY / C-Token)', 'capital': 'Capital proxy (CNY)',
          'hhi_seller': 'Seller HHI', 'completion': 'Service completion rate'}


@dataclass
class PlotOptions:
    output: str
    methods: tuple = ('CRCP', 'GTA', 'DAM', 'CTF')
    formats: tuple = ('png', 'pdf')
    dpi: int = 300
    references: dict = field(default_factory=dict)
    time: int | None = None
    input_directory: str | None = None
    selected_time: int | None = None

    def __post_init__(self):
        if not self.methods or len(set(self.methods)) != len(self.methods) or set(self.methods) - set(COLORS):
            raise ValueError('Choose a nonempty, duplicate-free method list')
        if set(self.formats) - {'png', 'pdf', 'svg'} or not self.formats:
            raise ValueError('Supported export formats are PNG, PDF and SVG')
        if self.dpi < 72:
            raise ValueError('Export resolution must be at least 72 DPI')
        for name, value in self.references.items():
            if not np.isfinite(value) or value <= 0:
                raise ValueError(f'Normalization reference must be finite and positive: {name}')


def require(table, columns, name):
    missing = set(columns) - set(table.columns)
    if missing:
        raise ValueError(f'{name} is missing plot columns: {sorted(missing)}')
    return table


def numeric(table, column):
    return pd.to_numeric(table[column], errors='raise').to_numpy(dtype=float)


def normalized(values, metric, options):
    return np.asarray(values, dtype=float) / options.references.get(metric, 1.0)


def ylabel(metric, options):
    return f'Normalized {metric.replace("_", " ")}' if metric in options.references else LABELS[metric]


def canvas():
    figure, axes = plt.subplots(1, 4, figsize=(18, 4.3), layout='constrained')
    for axis in axes:
        axis.set_axisbelow(True)
        axis.grid(axis='y', alpha=0.22, linewidth=0.6)
        axis.spines['top'].set_visible(False)
        axis.spines['right'].set_visible(False)
        axis.tick_params(labelsize=9)
    return figure, axes


def line(axis, horizontal, vertical, method, label=None):
    axis.plot(horizontal, vertical, color=COLORS[method], marker=MARKERS[method],
              markersize=4.0, linewidth=1.6, label=label or method)


def bar_positions(group_count, method_index, method_count):
    width = 0.78 / method_count
    return np.arange(group_count) - 0.39 + width * (method_index + 0.5), width


def bars(axis, values, method, method_index, options):
    positions, width = bar_positions(len(values), method_index, len(options.methods))
    axis.bar(positions, values, width=width * 0.93, color=COLORS[method], edgecolor='white',
             linewidth=0.6, label=method)


def boxes(axis, groups, labels, options, metric='price'):
    for method_index, method in enumerate(options.methods):
        positions, width = bar_positions(len(labels), method_index, len(options.methods))
        for index, values in enumerate(groups[method]):
            values = normalized(values, metric, options)
            values = values[np.isfinite(values)]
            if not len(values):
                continue
            artists = axis.boxplot([values], positions=[positions[index]], widths=width * 0.8,
                                   patch_artist=True, manage_ticks=False,
                                   flierprops={'marker': '.', 'markersize': 2, 'alpha': 0.35})
            artists['boxes'][0].set(facecolor=COLORS[method], alpha=0.6, edgecolor=COLORS[method])
            artists['medians'][0].set(color='black', linewidth=1.1)
    axis.set_xticks(np.arange(len(labels)), labels)
    axis.set_ylabel(ylabel(metric, options))
    axis.legend(handles=[Patch(facecolor=COLORS[method], label=method, alpha=0.6) for method in options.methods],
                fontsize=8, frameon=False)


def export(figure, number, options, tables):
    output = Path(options.output)
    paper_assets = (Path(__file__).parent / 'paper_results').resolve()
    original_assets = (Path(__file__).parent.parent / 'assets' / 'paper').resolve()
    if any(output.resolve().is_relative_to(folder) for folder in [paper_assets, original_assets]):
        plt.close(figure)
        raise ValueError('Computed charts cannot overwrite original manuscript asset directories')
    output.mkdir(parents=True, exist_ok=True)
    try:
        for extension in options.formats:
            figure.savefig(output / f'figure-{number}-computed.{extension}', dpi=options.dpi, bbox_inches='tight')
        sources = []
        for name, table in tables.items():
            record = {'table': name, 'rows': len(table), 'columns': list(table.columns)}
            if options.input_directory:
                path = Path(options.input_directory) / f'{name}.csv'
                if path.is_file():
                    record['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            sources.append(record)
        metadata = {'figure': number, 'source': 'supplied-experiment-tables', 'paper_values_injected': False,
                    'options': asdict(options), 'tables': sources,
                    'uncertainty': 'No confidence intervals inferred from a single-run table'}
        (output / f'figure-{number}-computed.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    finally:
        plt.close(figure)
