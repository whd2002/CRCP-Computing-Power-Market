from collections import defaultdict
from dataclasses import dataclass
import numpy as np
from .response import score_switching_prices, response_summary


@dataclass
class GameConfig:
    grid_size: int = 21
    refinement_levels: int = 2
    max_rounds: int = 30
    price_tolerance: float = 1e-5
    regret_tolerance: float = 1e-4
    damping: float = 1.0
    seed: int = 2026
    randomized_updates: bool = False
    score_breakpoints: bool = True

    def __post_init__(self):
        if self.grid_size < 3 or self.max_rounds < 1 or self.refinement_levels < 0:
            raise ValueError('Invalid best-response search resolution')
        if not 0 < self.damping <= 1:
            raise ValueError('Damping must be in (0, 1]')


class PricingGame:
    """Capacity-coupled provider game over sparse feasible buyer-seller edges."""

    def __init__(self, slot):
        self.slot = slot
        self.sellers = {seller.identity: seller for seller in slot.sellers}
        self.buyers = {buyer.identity: buyer for buyer in slot.buyers}
        self.edges = defaultdict(list)
        self.customers = defaultdict(list)
        for (buyer_id, seller_id), (up, down) in slot.links.items():
            if buyer_id not in self.buyers or seller_id not in self.sellers:
                continue
            buyer, seller = self.buyers[buyer_id], self.sellers[seller_id]
            if (buyer.gpu == seller.gpu and min(seller.quantity, seller.available) >= buyer.quantity
                    and up >= buyer.min_up and down >= buyer.min_down):
                self.edges[buyer_id].append(seller_id)
                self.customers[seller_id].append(buyer_id)
        self.bounds = {identity: (max(seller.ask, slot.bounds[seller.region, seller.gpu][0]),
                                  slot.bounds[seller.region, seller.gpu][1])
                       for identity, seller in self.sellers.items()}
        self.evaluations = 0
        self.cache_hits = 0
        self.allocation_cache = {}
        self.seller_order = tuple(sorted(self.sellers))

    def allocate(self, prices):
        key = tuple(float(prices[identity]) for identity in self.seller_order)
        cached = self.allocation_cache.get(key)
        if cached is not None:
            self.cache_hits += 1
            return cached[0].copy(), cached[1].copy()
        capacity = {identity: min(seller.quantity, seller.available) for identity, seller in self.sellers.items()}
        assignment, volumes = {}, defaultdict(float)
        for buyer in self.slot.buyers:
            candidates = []
            for identity in self.edges[buyer.identity]:
                payment = prices[identity] * buyer.quantity
                if capacity[identity] + 1e-10 >= buyer.quantity and self.slot.affordable(buyer, payment):
                    candidates.append((self.slot.score(buyer, self.sellers[identity], payment), identity))
            if candidates:
                identity = min(candidates)[1]
                capacity[identity] -= buyer.quantity
                volumes[identity] += buyer.quantity
                assignment[buyer.identity] = identity
        self.evaluations += 1
        if len(self.allocation_cache) >= 256:
            self.allocation_cache.pop(next(iter(self.allocation_cache)))
        self.allocation_cache[key] = (assignment.copy(), dict(volumes))
        return assignment, dict(volumes)

    def payoff(self, identity, prices):
        _, volumes = self.allocate(prices)
        return (prices[identity] - self.sellers[identity].ask) * volumes.get(identity, 0.0)

    def breakpoints(self, identity):
        values = []
        for buyer_id in self.customers[identity]:
            buyer = self.buyers[buyer_id]
            values.append(min(buyer.bid, buyer.budget / buyer.quantity,
                              self.slot.bounds[buyer.region, buyer.gpu][1]))
        return values


class BestResponseSolver:
    def __init__(self, game, config):
        self.game, self.config = game, config
        self.random = np.random.default_rng(config.seed)
        self.history = []
        self.regrets = {}
        self.responses = {}

    def best_response(self, identity, prices):
        lower, upper = self.game.bounds[identity]
        original = prices[identity]
        if lower > upper or not self.game.customers[identity]:
            return original, 0.0, 0.0
        trial = prices.copy()
        baseline = self.game.payoff(identity, prices)
        best_price, best_payoff = original, baseline
        candidates = set(np.linspace(lower, upper, self.config.grid_size))
        candidates.add(original)
        candidates.update(value for value in self.game.breakpoints(identity) if lower <= value <= upper)
        if self.config.score_breakpoints:
            candidates.update(score_switching_prices(self.game, identity, prices))
        observations = {original: baseline}
        for level in range(self.config.refinement_levels + 1):
            for candidate in sorted(candidates):
                trial[identity] = float(candidate)
                if candidate in observations:
                    payoff = observations[candidate]
                else:
                    payoff = self.game.payoff(identity, trial)
                    observations[float(candidate)] = payoff
                if payoff > best_payoff + 1e-10:
                    best_price, best_payoff = float(candidate), payoff
            width = (upper - lower) / (self.config.grid_size - 1) ** (level + 1)
            candidates = set(np.linspace(max(lower, best_price - width), min(upper, best_price + width), self.config.grid_size))
        self.responses[identity] = response_summary(identity, original, observations, baseline)
        return best_price, best_payoff, max(0.0, best_payoff - baseline)

    def solve(self, initial=None):
        prices = {}
        for identity, (lower, upper) in self.game.bounds.items():
            prices[identity] = float(np.clip((initial or {}).get(identity, (lower + upper) / 2), lower, max(lower, upper)))
        seen, termination = set(), 'iteration_limit'
        for round_number in range(self.config.max_rounds):
            order = list(prices)
            if self.config.randomized_updates:
                self.random.shuffle(order)
            maximum_change = 0.0
            for identity in order:
                best_price, payoff, regret = self.best_response(identity, prices)
                updated = prices[identity] + self.config.damping * (best_price - prices[identity])
                maximum_change = max(maximum_change, abs(updated - prices[identity]))
                prices[identity] = updated
            self.regrets = {identity: self.best_response(identity, prices)[2] for identity in prices}
            maximum_regret = max(self.regrets.values(), default=0.0)
            assignment, volumes = self.game.allocate(prices)
            profit = sum((prices[identity] - seller.ask) * volumes.get(identity, 0.0)
                         for identity, seller in self.game.sellers.items())
            self.history.append({'time': self.game.slot.time, 'round': round_number + 1,
                                  'maximum_price_change': maximum_change, 'maximum_sampled_regret': maximum_regret,
                                  'provider_profit': profit, 'matched_buyers': len(assignment),
                                  'allocation_evaluations': self.game.evaluations, 'cache_hits': self.game.cache_hits})
            if maximum_change <= self.config.price_tolerance and maximum_regret <= self.config.regret_tolerance:
                termination = 'sampled_best_response_stationary'
                break
            signature = tuple(round(prices[identity], 8) for identity in sorted(prices))
            if signature in seen:
                termination = 'price_cycle'
                break
            seen.add(signature)
        return prices, termination
