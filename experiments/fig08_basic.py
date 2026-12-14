import numpy as np
import pandas as pd
from market.data import load_slots
from .common import arguments, run, save, summarize, select_pool
from .manipulation import attack_sweep


def panel_a_completion(transactions):
    return pd.DataFrame([dict(fraction=fraction, completion=summarize(transactions.iloc[:max(1, round(len(transactions) * fraction))])['completion'])
                         for fraction in [0.2, 0.4, 0.6, 0.8, 1.0]])


def panel_b_hhi(transactions):
    rows = []
    for fraction in [0.2, 0.4, 0.6, 0.8, 1.0]:
        values = summarize(transactions.iloc[:max(1, round(len(transactions) * fraction))])
        rows.append({'fraction': fraction, 'hhi_buyer': values['hhi_buyer'], 'hhi_seller': values['hhi_seller']})
    return pd.DataFrame(rows)


def panel_c_response(slots, prices, selected):
    rows = []
    for slot in slots:
        supply = sum(seller.available for seller in slot.sellers if (seller.region, seller.gpu) == selected)
        demand = sum(buyer.quantity for buyer in slot.buyers if (buyer.region, buyer.gpu) == selected)
        filtered = prices[(prices.time == slot.time) & (prices.region == selected[0]) & (prices.gpu == selected[1])] if len(prices) else prices
        rows.append({'time': slot.time, 'price': filtered.price.mean() if len(filtered) else np.nan,
                     'demand_supply': demand / supply if supply else np.nan})
    return pd.DataFrame(rows)


def panel_d_manipulation(slots, name, args, selected):
    return attack_sweep(slots[len(slots) // 2], name, args, selected)


def main():
    args = arguments('Figure 8: completion, concentration, supply-demand response, and manipulation capital')
    slots = list(load_slots(args.data))
    selected = select_pool(slots, args)
    tables = {}
    for name in args.methods:
        transactions, timing, prices = run(slots, name, args)
        tables[f'{name}_trades'] = transactions
        tables[f'{name}_timing'] = timing
        tables[f'{name}_8a'] = panel_a_completion(transactions)
        tables[f'{name}_8b'] = panel_b_hhi(transactions)
        tables[f'{name}_8c'] = panel_c_response(slots, prices, selected)
        tables[f'{name}_8d'] = panel_d_manipulation(slots, name, args, selected)
    save(args, tables)
    if args.plot:
        from .plotting import plot_figure8
        plot_figure8(args, tables)


if __name__ == '__main__':
    main()
