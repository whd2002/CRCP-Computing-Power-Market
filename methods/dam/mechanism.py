from copy import deepcopy
from time import perf_counter
import numpy as np
from market.model import direct_trade, external_trade
from .auction import members, critical_prices, estimate_overload


class DAM:
    """Two-stage auction adaptation with risk-aware reservations and backup clearing."""

    def __init__(self, seed=2026, attendance=0.9, risk_limit=0.1, scenarios=128, quantum=0.1):
        self.random = np.random.default_rng(seed)
        self.attendance = attendance
        self.risk_limit = risk_limit
        self.scenarios = scenarios
        self.quantum = quantum
        self.price_log = []

    def clear(self, slot, capacities):
        assignments = members(slot, capacities, quantum=self.quantum)
        payments, revenues = critical_prices(slot, capacities, assignments, self.quantum)
        return assignments, payments, revenues

    def run(self, slot):
        start = perf_counter()
        best = None
        for rate in np.linspace(0.0, 1.0, 11):
            capacities = {seller.identity: seller.quantity * (1 + rate) for seller in slot.sellers}
            assignments, payments, revenues = self.clear(slot, capacities)
            risk = estimate_overload(slot, assignments, self.attendance, self.scenarios, self.random)
            if risk > self.risk_limit:
                continue
            welfare = sum((buyer.bid - next(seller.ask for seller in slot.sellers
                           if seller.identity == assignments[buyer.identity])) * buyer.quantity
                          for buyer in slot.buyers if buyer.identity in assignments)
            if best is None or welfare > best[0]:
                best = (welfare, assignments, payments, revenues, float(rate))
        self.pricing_ms = (perf_counter() - start) * 1000
        self.overbooking_rate = best[4] if best else 0.0
        assignments, payments, revenues = best[1:4] if best else ({}, {}, {})
        sellers = {seller.identity: seller for seller in slot.sellers}
        completed = {}

        def execute(buyers, mapping, buyer_prices, seller_prices):
            for buyer in buyers:
                started = perf_counter()
                identity = mapping.get(buyer.identity)
                if identity is None:
                    continue
                seller = sellers[identity]
                price = buyer_prices[buyer.identity]
                revenue = seller_prices[identity]
                if (price + 1e-8 < revenue or not slot.eligible(buyer, seller)
                        or not slot.affordable(buyer, price * buyer.quantity)):
                    continue
                completed[buyer.identity] = direct_trade(slot, buyer, seller, price, revenue, started)
                self.price_log.append({'time': slot.time, 'trade': len(completed), 'region': seller.region,
                                       'gpu': seller.gpu, 'price': price})

        execute(sorted(slot.buyers, key=lambda buyer: -buyer.bid), assignments, payments, revenues)
        backup = deepcopy(slot)
        backup.buyers = [buyer for buyer in slot.buyers if buyer.identity not in completed]
        capacities = {seller.identity: seller.remaining for seller in slot.sellers}
        backup_assignment, backup_payments, backup_revenues = self.clear(backup, capacities)
        execute(backup.buyers, backup_assignment, backup_payments, backup_revenues)
        return [completed.get(buyer.identity) or external_trade(slot, buyer, perf_counter()) for buyer in slot.buyers]
