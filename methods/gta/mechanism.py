from time import perf_counter
import numpy as np
from market.model import direct_trade, external_trade


class GTA:
    """Finite-grid noncooperative price competition adapted to the common market."""

    def __init__(self, grid_size=21, max_rounds=30, tolerance=1e-5):
        self.grid_size = grid_size
        self.max_rounds = max_rounds
        self.tolerance = tolerance
        self.price_log = []

    def allocation(self, slot, prices):
        remaining = {seller.identity: seller.available for seller in slot.sellers}
        allocations = {}
        for buyer in slot.buyers:
            candidates = []
            for seller in slot.sellers:
                payment = prices[seller.identity] * buyer.quantity
                if (slot.eligible(buyer, seller) and remaining[seller.identity] >= buyer.quantity
                        and slot.affordable(buyer, payment)):
                    candidates.append((slot.score(buyer, seller, payment), seller.identity))
            if candidates:
                identity = min(candidates)[1]
                remaining[identity] -= buyer.quantity
                allocations[buyer.identity] = identity
        return allocations

    def run(self, slot):
        start = perf_counter()
        prices = {seller.identity: sum(slot.bounds[seller.region, seller.gpu]) / 2 for seller in slot.sellers}
        self.converged = False
        for round_number in range(self.max_rounds):
            largest_change = 0.0
            for seller in slot.sellers:
                lower, upper = slot.bounds[seller.region, seller.gpu]
                lower = max(lower, seller.ask)
                if lower > upper:
                    prices[seller.identity] = lower
                    continue
                previous = prices[seller.identity]
                best = (-float('inf'), previous)
                for price in np.linspace(lower, upper, self.grid_size):
                    prices[seller.identity] = float(price)
                    assignment = self.allocation(slot, prices)
                    volume = sum(buyer.quantity for buyer in slot.buyers
                                 if assignment.get(buyer.identity) == seller.identity)
                    payoff = (price - seller.ask) * volume
                    if payoff > best[0]:
                        best = (payoff, float(price))
                prices[seller.identity] = best[1]
                largest_change = max(largest_change, abs(best[1] - previous))
            if largest_change <= self.tolerance:
                self.converged = True
                break
        self.rounds = round_number + 1
        self.pricing_ms = (perf_counter() - start) * 1000
        assignment = self.allocation(slot, prices)
        sellers = {seller.identity: seller for seller in slot.sellers}
        trades = []
        for buyer in slot.buyers:
            started = perf_counter()
            identity = assignment.get(buyer.identity)
            if identity is None:
                trades.append(external_trade(slot, buyer, started))
                continue
            seller = sellers[identity]
            trades.append(direct_trade(slot, buyer, seller, prices[identity], prices[identity], started))
            self.price_log.append({'time': slot.time, 'trade': len(trades), 'region': seller.region,
                                   'gpu': seller.gpu, 'price': prices[identity]})
        return trades
