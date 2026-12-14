from dataclasses import dataclass, field
from time import perf_counter
import math


@dataclass
class Seller:
    identity: str
    region: int
    gpu: str
    quantity: float
    ask: float
    available: float
    remaining: float = field(init=False)

    def __post_init__(self):
        self.remaining = self.available


@dataclass
class Buyer:
    identity: str
    region: int
    gpu: str
    quantity: float
    budget: float
    bid: float
    min_up: float
    min_down: float
    weights: tuple = (1.0, 1.0, 1.0)


@dataclass
class Trade:
    buyer: str
    seller: str
    region: int
    gpu: str
    quantity: float
    payment: float
    seller_revenue: float
    buyer_utility: float
    seller_utility: float
    price: float
    external: bool
    elapsed_ms: float


@dataclass
class Slot:
    time: int
    buyers: list
    sellers: list
    bounds: dict
    liquidity: dict
    links: dict
    normalization: dict

    def rates(self, buyer, seller):
        return self.links.get((buyer.identity, seller.identity), (0.0, 0.0))

    def eligible(self, buyer, seller, quantity=None):
        quantity = buyer.quantity if quantity is None else quantity
        up, down = self.rates(buyer, seller)
        return (buyer.gpu == seller.gpu and seller.remaining + 1e-10 >= quantity
                and up >= buyer.min_up and down >= buyer.min_down)

    def score(self, buyer, seller, payment):
        up, down = self.rates(buyer, seller)
        values = [payment, up, down]
        normalized = []
        for key, value in zip(['money', 'up', 'down'], values):
            lower, upper = self.normalization[key]
            normalized.append(0.0 if upper == lower else (value - lower) / (upper - lower))
        return (buyer.weights[0] * normalized[0] - buyer.weights[1] * normalized[1]
                - buyer.weights[2] * normalized[2])

    def affordable(self, buyer, payment):
        ceiling = self.bounds[buyer.region, buyer.gpu][1] * buyer.quantity
        return payment <= min(buyer.budget, buyer.bid * buyer.quantity, ceiling) + 1e-10


def external_trade(slot, buyer, started):
    price = slot.bounds[buyer.region, buyer.gpu][1]
    return Trade(buyer.identity, 'external-cloud', buyer.region, buyer.gpu, buyer.quantity,
                 price * buyer.quantity, 0.0, 0.0, 0.0, price, True,
                 (perf_counter() - started) * 1000)


def direct_trade(slot, buyer, seller, buyer_price, seller_price, started):
    quantity = buyer.quantity
    seller.remaining -= quantity
    payment = buyer_price * quantity
    revenue = seller_price * quantity
    local_upper = slot.bounds[buyer.region, buyer.gpu][1]
    seller_lower = slot.bounds[seller.region, seller.gpu][0]
    return Trade(buyer.identity, seller.identity, seller.region, seller.gpu, quantity,
                 payment, revenue, local_upper * quantity - payment,
                 revenue - seller_lower * quantity, buyer_price, False,
                 (perf_counter() - started) * 1000)


def hhi(trades, side='seller'):
    volumes = {}
    for trade in trades:
        if not trade.external:
            identity = getattr(trade, side)
            volumes[identity] = volumes.get(identity, 0.0) + trade.quantity
    total = sum(volumes.values())
    return sum((volume / total) ** 2 for volume in volumes.values()) if total else math.nan


def metrics(trades):
    total = sum(trade.quantity for trade in trades)
    internal = sum(trade.quantity for trade in trades if not trade.external)
    return {'completion': internal / total if total else math.nan,
            'hhi_buyer': hhi(trades, 'buyer'), 'hhi_seller': hhi(trades, 'seller'),
            'buyer_utility': sum(trade.buyer_utility for trade in trades),
            'seller_utility': sum(trade.seller_utility for trade in trades)}
