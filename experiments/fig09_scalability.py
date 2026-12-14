import pandas as pd
from market.data import load_slots
from .common import arguments, run, save, summarize, resample


def panel_ab_utilities(transactions):
    values = summarize(transactions)
    return values['buyer_utility'], values['seller_utility']


def panel_c_prices(prices):
    return prices[['time', 'region', 'gpu', 'price']].copy() if len(prices) else pd.DataFrame(columns=['time', 'region', 'gpu', 'price'])


def panel_d_runtime(transactions, timing):
    latency = transactions.elapsed_ms
    return {'minimum_ms': latency.min(), 'mean_ms': latency.mean(), 'maximum_ms': latency.max(),
            'amortized_ms': timing.slot_ms.sum() / max(1, len(transactions))}


def main():
    args = arguments('Figure 9: buyer/seller utilities, price distributions, and measured runtime')
    slots = list(load_slots(args.data))
    rows, tables = [], {}
    for scale in [0.5, 1.0, 1.5, 2.0]:
        scaled = resample(slots, scale, args.seed) if scale != 1 else slots
        for name in args.methods:
            transactions, timing, prices = run(scaled, name, args)
            buyer, seller = panel_ab_utilities(transactions)
            rows.append(dict(method=name, scale=scale, buyer_utility=buyer, seller_utility=seller,
                             **panel_d_runtime(transactions, timing)))
            tables[f'{name}_{scale}_9c'] = panel_c_prices(prices)
            tables[f'{name}_{scale}_trades'] = transactions
    tables['summary'] = pd.DataFrame(rows)
    save(args, tables)
    if args.plot:
        from .plotting import plot_figure9
        plot_figure9(args, tables)


if __name__ == '__main__':
    main()
