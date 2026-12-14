from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
from .common import reference


def finish(figure, args, number):
    figure.tight_layout()
    figure.savefig(Path(args.output) / f'figure-{number}-computed.png', dpi=300)
    plt.close(figure)


def plot_figure8(args, tables):
    figure, axes = plt.subplots(1, 4, figsize=(18, 4))
    for name in args.methods:
        for index, panel, key, horizontal in [(0, '8a', 'completion', 'fraction'), (1, '8b', 'hhi_seller', 'fraction'),
                                               (2, '8c', 'price', 'time'), (3, '8d', 'capital', 'multiplier')]:
            table = tables[f'{name}_{panel}']
            divisor = reference(args, key) if key != 'completion' else 1
            axes[index].plot(table[horizontal], table[key] / divisor, marker='o', label=name)
            axes[index].set(xlabel=horizontal, ylabel=key + (' (normalized)' if args.reference and divisor != 1 else ''))
    response = tables[f'{args.methods[0]}_8c']
    secondary = axes[2].twinx()
    secondary.plot(response.time, response.demand_supply, color='black', linestyle=':', label='demand/supply')
    secondary.set_ylabel('Demand / supply')
    for axis in axes:
        axis.legend()
    finish(figure, args, 8)


def plot_figure9(args, tables):
    figure, axes = plt.subplots(1, 4, figsize=(18, 4))
    summary = tables['summary']
    for offset, name in enumerate(args.methods):
        rows = summary[summary.method == name]
        positions = np.arange(len(rows)) + offset * 0.18
        for index, key in enumerate(['buyer_utility', 'seller_utility']):
            axes[index].bar(positions, rows[key] / reference(args, key), width=0.18, label=name)
            axes[index].set_xticks(np.arange(4) + 0.27, ['0.5', '1.0', '1.5', '2.0'])
            axes[index].set(xlabel='Participant scale', ylabel=key)
        for scale_index, scale in enumerate([0.5, 1.0, 1.5, 2.0]):
            prices = tables[f'{name}_{scale}_9c'].price / reference(args, 'price')
            if len(prices):
                axes[2].boxplot(prices, positions=[scale_index + offset * 0.18], widths=0.14)
        axes[3].errorbar(rows.scale, rows.mean_ms,
                         yerr=[rows.mean_ms - rows.minimum_ms, rows.maximum_ms - rows.mean_ms], label=name)
    axes[2].set(xlabel='Scale (grouped by method)', ylabel='Price')
    axes[2].set_xticks(np.arange(4) + 0.27, ['0.5', '1.0', '1.5', '2.0'])
    axes[3].set(xlabel='Participant scale', ylabel='Transaction time (ms)')
    for axis in [axes[0], axes[1], axes[3]]:
        axis.legend()
    finish(figure, args, 9)


def plot_figure10(args, tables):
    figure, axes = plt.subplots(1, 4, figsize=(18, 4))
    for axis, panel in zip(axes, ['10a', '10b', '10c', '10d']):
        for name in args.methods:
            table = tables[f'{name}_{panel}']
            axis.plot(np.linspace(0, 1, len(table)), table.price / reference(args, 'price'), label=name)
        axis.set(title=panel, xlabel='Transaction progress', ylabel='Price')
        axis.legend()
    finish(figure, args, 10)


def plot_figure11(args, tables):
    figure, axes = plt.subplots(1, 4, figsize=(18, 4))
    summary = tables['summary']
    for offset, name in enumerate(args.methods):
        rows = summary[summary.method == name].set_index('mode').loc[['rate', 'money']]
        positions = np.arange(2) + offset * 0.18
        for role_index, key in enumerate(['buyer_utility', 'seller_utility']):
            axes[0].bar(positions + role_index * 3, rows[key] / reference(args, key), width=0.18,
                        label=name if role_index == 0 else None)
        for index, mode in enumerate(['rate', 'money']):
            prices = tables[f'{name}_{mode}_11b']
            if len(prices):
                axes[1].boxplot(prices.price / reference(args, 'price'), positions=[positions[index]], widths=0.14)
        axes[2].bar(positions, rows.completion, width=0.18, label=name)
        axes[3].bar(positions, rows.hhi_seller / reference(args, 'hhi_seller'), width=0.18, label=name)
    axes[0].set_xticks([0.27, 1.27, 3.27, 4.27], ['Rate buyer', 'Money buyer', 'Rate seller', 'Money seller'])
    for axis in axes[1:]:
        axis.set_xticks([0.27, 1.27], ['Rate-oriented', 'Money-oriented'])
    for axis, label in zip(axes, ['Utility', 'Price', 'Completion rate', 'Seller HHI']):
        axis.set_ylabel(label)
    for axis in [axes[0], axes[2], axes[3]]:
        axis.legend()
    finish(figure, args, 11)
