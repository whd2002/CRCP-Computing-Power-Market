from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Route:
    seller_id: str
    pool_key: tuple
    quantity: float
    base_payment: float
    fee: float
    score: float
    up_mbps: float
    down_mbps: float
    pretrade_price: float
    slippage: float


class Router:
    def __init__(self, slot, pools, receipts):
        self.slot, self.pools, self.receipts = slot, pools, receipts
        self.sellers = {seller.identity: seller for seller in slot.sellers}
        self.reachable = defaultdict(list)
        for (buyer_id, seller_id), rates in slot.links.items():
            if seller_id in receipts:
                self.reachable[buyer_id].append((seller_id, rates))
        self.rejections, self.routes = [], []

    def select(self, buyer):
        candidates, reasons, quotes = [], defaultdict(int), {}
        for seller_id, (up, down) in self.reachable.get(buyer.identity, []):
            seller = self.sellers[seller_id]
            key = seller.region, seller.gpu
            if seller.gpu != buyer.gpu:
                reasons['gpu_class'] += 1
                continue
            if seller.remaining + 1e-10 < buyer.quantity:
                reasons['service_capacity'] += 1
                continue
            if up < buyer.min_up or down < buyer.min_down:
                reasons['communication'] += 1
                continue
            pool = self.pools[key]
            if key not in quotes:
                try:
                    quotes[key] = pool.quote_buy(buyer.quantity)
                except ValueError:
                    quotes[key] = None
            payment = quotes[key]
            if payment is None:
                reasons['pool_liquidity'] += 1
                continue
            fee = payment * pool.fee
            if not self.slot.affordable(buyer, payment + fee):
                reasons['budget_or_cloud_cap'] += 1
                continue
            candidates.append(Route(seller_id, key, buyer.quantity, payment, fee,
                                    self.slot.score(buyer, seller, payment + fee), up, down,
                                    pool.price, payment / buyer.quantity / pool.price - 1))
        if not candidates:
            self.rejections.append({'time': self.slot.time, 'buyer': buyer.identity,
                                     'reason': 'no_feasible_internal_offer',
                                     'reachable_offers': len(self.reachable.get(buyer.identity, [])), **reasons})
            return None
        selected = min(candidates, key=lambda route: (route.score, route.seller_id))
        self.routes.append({'time': self.slot.time, 'buyer': buyer.identity, 'seller': selected.seller_id,
                            'region': selected.pool_key[0], 'gpu': selected.pool_key[1],
                            'score': selected.score, 'slippage': selected.slippage,
                            'cross_region': buyer.region != selected.pool_key[0],
                            'up': selected.up_mbps, 'down': selected.down_mbps})
        return selected
