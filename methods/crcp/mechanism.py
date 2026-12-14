from time import perf_counter
from market.model import Trade, external_trade
from .pool import Pool
from .economics import shortfall_penalty, lp_utility


class CRCP:
    def __init__(self, fee=0.003, beta=1.1):
        self.fee = fee
        self.beta = beta
        self.pools = {}
        self.settlements = []
        self.price_log = []
        self.attack_log = []

    def run(self, slot):
        started_slot = perf_counter()
        self.pools = {key: Pool(*bounds, fee=self.fee) for key, bounds in slot.bounds.items()}
        deposits = {}
        for key, pool in self.pools.items():
            c_tokens = slot.liquidity[key]
            deposits[key] = (c_tokens, pool.add_liquidity('aggregate-lp', c_tokens))
        seller_ledger = {}
        for seller in slot.sellers:
            pool = self.pools[seller.region, seller.gpu]
            try:
                proceeds, fee = pool.sell(seller.quantity)
            except ValueError:
                seller.remaining = 0.0
                continue
            seller.remaining = min(seller.quantity, seller.available)
            seller_ledger[seller.identity] = [seller, proceeds, fee, 0.0]
        trades = []
        for buyer in slot.buyers:
            started = perf_counter()
            candidates = []
            for seller in slot.sellers:
                if seller.identity not in seller_ledger or not slot.eligible(buyer, seller):
                    continue
                pool = self.pools[seller.region, seller.gpu]
                try:
                    payment = pool.quote_buy(buyer.quantity) * (1 + self.fee)
                except ValueError:
                    continue
                if slot.affordable(buyer, payment):
                    candidates.append((slot.score(buyer, seller, payment), seller.identity, seller))
            if not candidates:
                trades.append(external_trade(slot, buyer, started))
                continue
            seller = min(candidates, key=lambda item: (item[0], item[1]))[2]
            pool = self.pools[seller.region, seller.gpu]
            payment, fee = pool.buy(buyer.quantity)
            seller.remaining -= buyer.quantity
            entry = seller_ledger[seller.identity]
            entry[3] += buyer.quantity
            revenue = (entry[1] - entry[2]) * buyer.quantity / seller.quantity
            upper = slot.bounds[buyer.region, buyer.gpu][1]
            lower = slot.bounds[seller.region, seller.gpu][0]
            trades.append(Trade(buyer.identity, seller.identity, seller.region, seller.gpu, buyer.quantity,
                                payment + fee, revenue, upper * buyer.quantity - payment - fee,
                                revenue - lower * buyer.quantity, payment / buyer.quantity, False,
                                (perf_counter() - started) * 1000))
            self.price_log.append({'time': slot.time, 'trade': len(trades), 'region': seller.region,
                                   'gpu': seller.gpu, 'price': pool.price})
        for key, pool in self.pools.items():
            for multiplier in [0.1, 0.5, 1.5, 2.0]:
                self.attack_log.append({'time': slot.time, 'region': key[0], 'gpu': key[1],
                                        'multiplier': multiplier, 'capital': pool.manipulation_capital(multiplier)})
        for seller, proceeds, fee, sold in seller_ledger.values():
            pool = self.pools[seller.region, seller.gpu]
            unsold = seller.quantity - sold
            ratio = unsold / seller.quantity
            pool.return_unsold(unsold, proceeds * ratio, fee * ratio)
            penalty = shortfall_penalty(seller.quantity, seller.available, pool.upper, self.beta)
            self.settlements.append({'time': slot.time, 'seller': seller.identity, 'unsold': unsold,
                                     'refund_fee': fee * ratio, 'return_m': proceeds * ratio, 'penalty': penalty})
            related = [trade for trade in trades if trade.seller == seller.identity]
            if related:
                related[0].seller_utility -= penalty
        self.lp_utilities = {}
        for key, pool in self.pools.items():
            lower = pool.lower
            allocations = pool.finalize()
            final_c, final_m = allocations['aggregate-lp']
            self.lp_utilities[key] = lp_utility(lower, *deposits[key], final_c, final_m)
        self.slot_elapsed_ms = (perf_counter() - started_slot) * 1000
        return trades
