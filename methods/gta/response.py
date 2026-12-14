import math
import numpy as np


def score_switching_prices(game, identity, prices):
    """Prices at which a reachable buyer becomes indifferent to another provider."""
    lower, upper = game.bounds[identity]
    values = set()
    money_lower, money_upper = game.slot.normalization['money']
    spread = money_upper - money_lower
    if spread <= 0:
        return values
    seller = game.sellers[identity]
    for buyer_id in game.customers[identity]:
        buyer = game.buyers[buyer_id]
        slope = buyer.weights[0] * buyer.quantity / spread
        if slope <= 0:
            continue
        intercept = game.slot.score(buyer, seller, 0.0)
        for competitor in game.edges[buyer_id]:
            if competitor == identity:
                continue
            payment = prices[competitor] * buyer.quantity
            if not game.slot.affordable(buyer, payment):
                continue
            score = game.slot.score(buyer, game.sellers[competitor], payment)
            crossing = (score - intercept) / slope
            if math.isfinite(crossing) and lower <= crossing <= upper:
                values.add(float(crossing))
                below = float(np.nextafter(crossing, -np.inf))
                above = float(np.nextafter(crossing, np.inf))
                if lower <= below <= upper:
                    values.add(below)
                if lower <= above <= upper:
                    values.add(above)
    return values


def response_summary(identity, current_price, observations, current_profit):
    if not observations:
        return {'seller': identity, 'evaluated_prices': 0, 'current_price': current_price,
                'current_profit': current_profit, 'best_sampled_profit': current_profit,
                'sampled_regret': 0.0, 'profitable_deviations': 0}
    best_price, best_profit = max(observations.items(), key=lambda item: (item[1], -abs(item[0] - current_price)))
    return {'seller': identity, 'evaluated_prices': len(observations), 'current_price': current_price,
            'current_profit': current_profit, 'best_sampled_price': best_price,
            'best_sampled_profit': best_profit, 'sampled_regret': max(0.0, best_profit - current_profit),
            'profitable_deviations': sum(profit > current_profit + 1e-10 for profit in observations.values())}


def provider_market_report(game, prices, assignment, volumes):
    rows = []
    for identity, seller in game.sellers.items():
        capacity = min(seller.quantity, seller.available)
        volume = volumes.get(identity, 0.0)
        customers = [game.buyers[buyer] for buyer, provider in assignment.items() if provider == identity]
        remote_volume = sum(buyer.quantity for buyer in customers if buyer.region != seller.region)
        rows.append({'time': game.slot.time, 'seller': identity, 'region': seller.region, 'gpu': seller.gpu,
                     'price': prices[identity], 'unit_cost': seller.ask, 'capacity': capacity,
                     'allocated': volume, 'unused': capacity - volume,
                     'utilization': volume / capacity if capacity > 0 else 0.0,
                     'revenue': prices[identity] * volume, 'profit': (prices[identity] - seller.ask) * volume,
                     'served_buyers': len(customers), 'cross_region_volume': remote_volume})
    return rows
