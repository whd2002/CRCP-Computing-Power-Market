import pandas as pd
from market.data import load_slots
from .common import arguments, run, save, summarize, preferences


def panel_a_utility(transactions):
    result = summarize(transactions)
    return {'buyer_utility': result['buyer_utility'], 'seller_utility': result['seller_utility']}


def panel_b_price(prices):
    return prices.copy()


def panel_c_completion(transactions):
    return summarize(transactions)['completion']


def panel_d_hhi(transactions):
    result = summarize(transactions)
    return {'hhi_buyer': result['hhi_buyer'], 'hhi_seller': result['hhi_seller']}


def main():
    args = arguments('Figure 11: rate-oriented and money-oriented buyer populations')
    slots = list(load_slots(args.data))
    tables, rows = {}, []
    for mode in ['rate', 'money']:
        configured = preferences(slots, mode, args.seed)
        for name in args.methods:
            transactions, timing, prices = run(configured, name, args)
            rows.append(dict(method=name, mode=mode, completion=panel_c_completion(transactions),
                             **panel_a_utility(transactions), **panel_d_hhi(transactions)))
            tables[f'{name}_{mode}_11b'] = panel_b_price(prices)
            tables[f'{name}_{mode}_trades'] = transactions
    tables['summary'] = pd.DataFrame(rows)
    save(args, tables)
    if args.plot:
        from .plotting import plot_figure11
        plot_figure11(args, tables)


if __name__ == '__main__':
    main()
