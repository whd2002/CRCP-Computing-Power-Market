from copy import deepcopy
from time import perf_counter
import numpy as np
from market.model import direct_trade, external_trade
from .auction import members, critical_prices
from .risk import RiskProfile, ScenarioBank
from .contracts import ContractBook


class DAM:
    """Two-stage auction adaptation with risk-aware reservations and backup clearing."""

    def __init__(self, seed=2026, attendance=0.9, risk_limit=0.1, scenarios=128, quantum=0.1,
                 pair_bids=None, compensation=0.1, buyer_risk_limit=0.1, availability=1.0):
        self.random = np.random.default_rng(seed)
        self.attendance = attendance
        self.risk_limit = risk_limit
        self.scenarios = scenarios
        self.quantum = quantum
        self.price_log = []
        self.allocation_report, self.pricing_report = [], []
        self.pair_bids = {tuple(key.split('|', 1)) if isinstance(key, str) else key: value
                          for key, value in (pair_bids or {}).items()}
        self.compensation = compensation
        self.profile = RiskProfile(attendance, availability, risk_limit, buyer_risk_limit, scenarios, seed)

    def clear(self, slot, capacities, context='unspecified'):
        assignments, payments, revenues = {}, {}, {}
        for gpu in sorted({buyer.gpu for buyer in slot.buyers}):
            group = deepcopy(slot)
            group.buyers = [buyer for buyer in slot.buyers if buyer.gpu == gpu]
            group.sellers = [seller for seller in slot.sellers if seller.gpu == gpu and capacities[seller.identity] > 0]
            allocation_report, pricing_report = [], []
            selected = members(group, capacities, quantum=self.quantum, pair_bids=self.pair_bids,
                               diagnostics=allocation_report)
            buyer_prices, seller_prices = critical_prices(group, capacities, selected, self.quantum,
                                                          pair_bids=self.pair_bids, diagnostics=pricing_report)
            self.allocation_report.extend(dict(row, context=context) for row in allocation_report)
            self.pricing_report.extend(dict(row, context=context, gpu=gpu) for row in pricing_report)
            assignments.update(selected)
            payments.update(buyer_prices)
            revenues.update(seller_prices)
        return assignments, payments, revenues

    def run(self, slot):
        start = perf_counter()
        self.allocation_report, self.pricing_report = [], []
        best = None
        scenario_bank = ScenarioBank(slot, self.profile)
        search_log = []
        for rate in np.linspace(0.0, 1.0, 11):
            capacities = {seller.identity: seller.quantity * (1 + rate) for seller in slot.sellers}
            assignments, payments, revenues = self.clear(slot, capacities, f'reservation_rate_{rate:.2f}')
            risk = scenario_bank.evaluate(assignments, payments, revenues)
            search_log.append(dict(risk, time=slot.time, overbooking_rate=float(rate), reserved=len(assignments)))
            if not risk['feasible']:
                continue
            welfare = risk['expected_welfare']
            if best is None or welfare > best[0]:
                best = (welfare, assignments, payments, revenues, float(rate))
        self.pricing_ms = (perf_counter() - start) * 1000
        self.overbooking_rate = best[4] if best else 0.0
        assignments, payments, revenues = best[1:4] if best else ({}, {}, {})
        book = ContractBook(slot, assignments, payments, revenues, self.compensation)
        assignments = {identity: contract.seller for identity, contract in book.contracts.items()}
        sellers = {seller.identity: seller for seller in slot.sellers}
        completed = {}

        def execute(buyers, mapping, buyer_prices, seller_prices, stage):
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
                    if stage == 'reservation':
                        book.default(buyer.identity, 'seller_capacity_or_service_default')
                    continue
                completed[buyer.identity] = direct_trade(slot, buyer, seller, price, revenue, started)
                if stage == 'reservation':
                    book.contracts[buyer.identity].status = 'fulfilled'
                self.price_log.append({'time': slot.time, 'trade': len(completed), 'region': seller.region,
                                       'gpu': seller.gpu, 'price': price, 'stage': stage})

        execute(sorted(slot.buyers, key=lambda buyer: -buyer.bid), assignments, payments, revenues, 'reservation')
        backup = deepcopy(slot)
        backup.buyers = [buyer for buyer in slot.buyers if buyer.identity not in completed]
        capacities = {seller.identity: seller.remaining for seller in slot.sellers}
        backup_assignment, backup_payments, backup_revenues = self.clear(backup, capacities, 'backup')
        execute(backup.buyers, backup_assignment, backup_payments, backup_revenues, 'backup')
        trades = [completed.get(buyer.identity) or external_trade(slot, buyer, perf_counter()) for buyer in slot.buyers]
        buyer_adjustments, seller_adjustments = book.utility_adjustments()
        allocated_adjustments = set()
        for trade in trades:
            trade.buyer_utility += buyer_adjustments.get(trade.buyer, 0.0)
            if not trade.external and trade.seller not in allocated_adjustments:
                trade.seller_utility += seller_adjustments.get(trade.seller, 0.0)
                allocated_adjustments.add(trade.seller)
        self.utility_adjustments = [{'time': slot.time, 'seller': identity, 'seller_utility': amount,
                                     'reason': 'unmatched seller compensation'}
                                    for identity, amount in seller_adjustments.items() if identity not in allocated_adjustments]
        self.utility_summary = {'buyer_utility': sum(trade.buyer_utility for trade in trades),
                                'seller_utility': sum(trade.seller_utility for trade in trades)
                                + sum(row['seller_utility'] for row in self.utility_adjustments)}
        self.diagnostics = {'overbooking_search': search_log, 'reservations': book.records(slot.time),
                            'capacity_allocation': self.allocation_report, 'critical_price_search': self.pricing_report,
                            'compensation': [dict(row, time=slot.time) for row in book.transfers],
                            'excluded_contracts': [dict(row, time=slot.time) for row in book.excluded],
                            'utility_adjustments': self.utility_adjustments}
        return trades
