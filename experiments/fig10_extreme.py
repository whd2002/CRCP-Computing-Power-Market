from copy import deepcopy
import pandas as pd
from market.data import load_slots
from .common import arguments, run, save, select_pool


SCENARIOS = {'10a': ('supply', 0.5), '10b': ('supply', 2.0), '10c': ('demand', 0.5), '10d': ('demand', 2.0)}


def perturb(slots, selected, side, multiplier):
    result = deepcopy(slots)
    for slot in result:
        participants = slot.sellers if side == 'supply' else slot.buyers
        for participant in participants:
            if (participant.region, participant.gpu) != selected:
                continue
            participant.quantity *= multiplier
            if side == 'supply':
                participant.available *= multiplier
                participant.remaining = participant.available
            else:
                participant.budget *= multiplier
    return result


def recovery(prices, target, tolerance=0.05):
    values = prices.to_numpy()
    for index in range(len(values)):
        if all(abs(value - target) <= tolerance * target for value in values[index:]):
            return index
    return None


def main():
    args = arguments('Figure 10: supply and demand shocks with cross-regional recovery')
    slots = list(load_slots(args.data))
    selected = select_pool(slots, args)
    tables, recovery_rows = {}, []
    for panel, (side, multiplier) in SCENARIOS.items():
        shifted = perturb(slots, selected, side, multiplier)
        for name in args.methods:
            transactions, timing, prices = run(shifted, name, args)
            filtered = prices[(prices.region == selected[0]) & (prices.gpu == selected[1])].copy() if len(prices) else pd.DataFrame(columns=['time', 'trade', 'region', 'gpu', 'price'])
            tables[f'{name}_{panel}'] = filtered
            for time, group in filtered.groupby('time'):
                lower, upper = next(slot.bounds[selected] for slot in slots if slot.time == time)
                equilibrium = 4 * lower * upper / (lower ** 0.5 + upper ** 0.5) ** 2
                recovery_rows.append({'method': name, 'panel': panel, 'time': time,
                                      'recovery_trade': recovery(group.price, equilibrium), 'target': equilibrium})
    tables['recovery'] = pd.DataFrame(recovery_rows)
    save(args, tables)
    if args.plot:
        from .plotting import plot_figure10
        plot_figure10(args, tables)


if __name__ == '__main__':
    main()
