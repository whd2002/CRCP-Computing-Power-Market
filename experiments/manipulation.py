from copy import deepcopy
import math
import pandas as pd
from .common import mechanism


def attack_sweep(source, name, args, selected, max_multiplier=128.0, iterations=18):
    """Replay-based order-volume attack proxy; exact original attack protocol was not supplied."""
    def evaluate(factor, upward):
        slot = deepcopy(source)
        affected = []
        if upward:
            for buyer in slot.buyers:
                if (buyer.region, buyer.gpu) == selected:
                    buyer.quantity *= factor
                    buyer.budget *= factor
                    affected.append(buyer.identity)
        else:
            for seller in slot.sellers:
                if (seller.region, seller.gpu) == selected:
                    seller.quantity *= factor
                    seller.available *= factor
                    seller.remaining = seller.available
                    affected.append(seller.identity)
        engine = mechanism(name, args)
        trades = engine.run(slot)
        logs = [row['price'] for row in engine.price_log if (row['region'], row['gpu']) == selected]
        if not logs:
            return math.nan, math.nan
        if upward:
            capital = sum(trade.payment for trade in trades if trade.buyer in affected and not trade.external)
        else:
            capital = sum(seller.quantity * slot.bounds[selected][0] for seller in slot.sellers if seller.identity in affected)
        return logs[-1], capital

    rows = []
    for multiplier in [0.1, 0.5, 1.5, 2.0]:
        upward = multiplier > 1
        baseline, baseline_capital = evaluate(1.0, upward)
        target = baseline * multiplier
        lower, upper = 1.0, max_multiplier
        price, capital = evaluate(upper, upward)
        reached = math.isfinite(price) and math.isfinite(target) and (price >= target if upward else price <= target)
        if reached:
            for _ in range(iterations):
                middle = (lower + upper) / 2
                trial, trial_capital = evaluate(middle, upward)
                success = math.isfinite(trial) and (trial >= target if upward else trial <= target)
                if success:
                    upper, price, capital = middle, trial, trial_capital
                else:
                    lower = middle
        rows.append({'multiplier': multiplier, 'capital': max(0.0, capital - baseline_capital) if reached else math.nan,
                     'reached': reached, 'achieved_price': price, 'target_price': target,
                     'protocol': 'order-volume-replay-proxy', 'searched_factor': upper})
    return pd.DataFrame(rows)
